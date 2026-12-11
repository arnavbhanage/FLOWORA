"""Materialize chronological Part A feature tables from processed Parquet."""
import argparse
import json
from pathlib import Path
import sys
import tomllib

import duckdb

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from flowora.data_engine import part_a_features as queries
from flowora.data_engine.preprocess import literal, publish
from flowora.ml.recurring.electricity.features import MONTHLY_KWH

DATASETS = {
    "london_monthly_kwh": (MONTHLY_KWH, ("meter_id",)),
    **{name: (queries.monthly_price(sql, 2), ("series_id",))
       for name, sql in queries.RENT_SOURCES.items()},
    "journey_weekly_sales": (queries.JOURNEY, ("household_id",)),
    "wfp_monthly_retail_price": (queries.monthly_price(queries.WFP, 3), ("series_id",)),
    "ppac_daily_price": (queries.PPAC, ("city", "fuel_type")),
}

METADATA_COLUMNS = {"target_start", "target_end", "forecast_origin", "history_end_exclusive",
                    "latest_source_date", "geography", "unit", "market_id", "commodity_id"}


def split_conditions(validation_start, test_start, validation_end=None):
    validation_end = validation_end or test_start
    if not validation_start < validation_end <= test_start:
        raise ValueError("Expected validation_start < validation_end <= test_start")
    return {
        "train": f"target_end <= DATE '{validation_start}'",
        "validation": f"target_start >= DATE '{validation_start}' AND target_end <= DATE '{validation_end}'",
        "test": f"target_start >= DATE '{test_start}'",
    }


def validate(db, identifiers):
    key = ", ".join((*identifiers, "target_start"))
    missing_key = " OR ".join(f"{column} IS NULL" for column in identifiers)
    rows, distinct_keys, invalid_rows = db.execute(f"""
        SELECT count(*), count(DISTINCT ({key})),
            count(*) FILTER (WHERE {missing_key} OR target_start IS NULL OR target_end IS NULL
                OR forecast_origin IS DISTINCT FROM target_start
                OR history_end_exclusive IS NULL OR history_end_exclusive > forecast_origin
                OR latest_source_date >= history_end_exclusive OR target_start >= target_end
                OR target_value IS NULL OR NOT isfinite(target_value))
        FROM prepared
    """).fetchall()[0]
    if not rows or rows != distinct_keys or invalid_rows:
        raise ValueError(f"Invalid rows: {invalid_rows}, duplicate keys: {rows-distinct_keys}, rows: {rows}")


def build(db, data, name, config):
    query, identifiers = DATASETS[name]
    db.execute(f"CREATE OR REPLACE TEMP TABLE prepared AS {query}")
    validate(db, identifiers)
    out = data / config["category"] / "features" / name
    out.mkdir(parents=True, exist_ok=True)
    splits = split_conditions(config["validation_start"], config["test_start"], config.get("validation_end"))
    counts = {}
    for partition, where in splits.items():
        n, first, last = db.execute(
            f"SELECT count(*), min(target_start), max(target_end) FROM prepared WHERE {where}"
        ).fetchall()[0]
        if n == 0:
            raise ValueError(f"{name} has no {partition} rows")
        counts[partition] = {"rows": n, "first_start": first, "last_end_exclusive": last}
    for partition, where in splits.items():
        if partition == "test":
            # Keep the holdout separate and publish only its coverage metadata.
            destination = literal(out / "test.parquet")
            db.execute(f"COPY (SELECT * FROM prepared WHERE {where}) TO {destination} "
                       "(FORMAT PARQUET, COMPRESSION ZSTD, USE_TMP_FILE true)")
        else:
            profile = {}
            publish(db, out, profile, partition, f"SELECT * FROM prepared WHERE {where}")
            metrics = profile[partition]
            counts[partition]["columns"] = metrics["types"]
            counts[partition]["missing"] = metrics["missing"]
    counts["excluded_boundary_rows"] = db.execute("SELECT count(*) FROM prepared").fetchall()[0][0] - sum(
        counts[partition]["rows"] for partition in splits
    )
    counts["entity_keys"] = identifiers
    counts["target_column"] = "target_value"
    counts["candidate_predictors"] = [
        name for name in counts["train"]["columns"]
        if name not in METADATA_COLUMNS and name not in identifiers and name != counts["target_column"]
    ]
    manifest = out / "manifest.json"
    staged = out / ".manifest.json.tmp"
    staged.write_text(json.dumps(counts, indent=2, default=str) + "\n", encoding="utf-8")
    staged.replace(manifest)
    return counts


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("categories", nargs="*", help="electricity, rent, groceries or fuel. Default builds all.")
    args = parser.parse_args()
    config = tomllib.loads((ROOT / "configs/part-a-features.toml").read_text(encoding="utf-8"))
    categories = set(args.categories) or {value["category"] for value in config.values()}
    if unknown := categories - {value["category"] for value in config.values()}:
        parser.error(f"Unknown categories: {', '.join(sorted(unknown))}")
    data = ROOT / "data/processed"
    with duckdb.connect(config={"threads": 3, "memory_limit": "2GB"}) as db:
        for category in sorted(categories):
            for path in sorted((data / category).glob("*.parquet")):
                db.read_parquet(str(path)).create_view(path.stem, replace=True)
            for name, settings in config.items():
                if settings["category"] == category:
                    report = build(db, data, name, settings)
                    print(name, *(f"{s}={report[s]['rows']:,}" for s in ("train", "validation", "test")), flush=True)
