"""Prepare independent maintenance cohorts from original CSVs. Run from any directory."""

import argparse
import csv
import json
from pathlib import Path
from tempfile import NamedTemporaryFile

import pandas as pd

from download_part_b import ORA_FILE, RAW, ROOT

METRICS = ROOT / "artifacts/metrics/part_b"
PROCESSED = ROOT / "data/processed"
METROS = {
    "14460": "Boston", "16980": "Chicago", "31080": "Los Angeles", "33100": "Miami",
    "35620": "New York", "41860": "San Francisco", "42660": "Seattle",
}
APPLIANCES = {
    "Aircon/dehumidifier", "Fan", "Kettle", "Large home electrical", "Small home electrical",
    "Small kitchen item", "Sewing machine", "Toaster", "Vacuum", "Coffee maker",
    "Food processor", "Hair dryer", "Iron",
}
FILES = {"automotive": "light_car_orders.csv", "household": "metro_owner_maintenance.csv",
         "appliance": "appliance_attempts.csv"}


def read_source(relative, columns, key):
    path = RAW / relative
    with path.open(encoding="utf-8-sig", newline="") as f:
        width = len(next(csv.reader(f)))
    parts = pd.read_csv(path, usecols=columns, dtype="string", chunksize=20000,
                        encoding="utf-8-sig", keep_default_na=False, na_values=[""])
    frame = pd.concat(parts, ignore_index=True)
    profile = {"path": relative, "bytes": path.stat().st_size, "rows": len(frame),
               "columns": width, "raw_key": key, "missing_key": int(frame[key].isna().sum()),
               "excess_nonblank_keys": int(frame[key].dropna().duplicated().sum()),
               "source_field_nulls": frame.isna().sum().to_dict()}
    return frame, profile


def automotive():
    fields = {"UNIQUE_WORK_ORDER_NO": "order_id", "EQ_EQUIP_NO": "asset_id",
              "LOC_WORK_ORDER_LOC_NAME": "shop", "JOB_TYPE": "job_type",
              "WORK_ORDER_STATUS": "status", "DATETIME_OPEN": "opened",
              "DATETIME_CLOSED": "closed", "TOTAL_COST": "cost_usd"}
    d, p = read_source("automotive/cincinnati_work_orders.csv", list(fields), "UNIQUE_WORK_ORDER_NO")
    d = d.rename(columns=fields)
    for col in ["opened", "closed"]:
        d[col] = pd.to_datetime(d[col], format="%m/%d/%Y %I:%M:%S %p %z", utc=True).dt.tz_convert(None)
    p["raw_opened_range"] = [str(d.opened.min()), str(d.opened.max())]
    d = d.loc[d.shop.eq("LIGHT CAR SHOP")].copy()
    p["orders_at_shop"] = len(d)
    d = d.loc[d.status.eq("CLOSED")].copy()
    p["closed_at_shop"] = len(d)
    valid_dates = d.opened.notna() & d.closed.ge(d.opened)
    p["missing_or_reversed_dates"] = int((~valid_dates).sum())
    d = d.loc[valid_dates].drop(columns=["shop", "status"])
    d["cost_usd"] = pd.to_numeric(d.cost_usd, errors="raise")
    p["negative_costs"] = int(d.cost_usd.lt(0).sum())
    return d, [p], ["order_id"]


def household():
    frames, profiles = [], []
    cols = ["CONTROL", "INTSTATUS", "TENURE", "OMB13CBSA", "YRBUILT", "MAINTAMT", "JMAINTAMT", "WEIGHT"]
    for wave in [2019, 2021, 2023]:
        d, p = read_source(f"household/ahs_{wave}/household.csv", cols, "CONTROL")
        for col in cols:
            d[col] = d[col].str.strip("'")
        d = d.loc[d.INTSTATUS.eq("1") & d.TENURE.eq("1")].copy()
        p["occupied_owner_interviews"] = len(d)
        d = d.loc[d.OMB13CBSA.isin(METROS)].copy()
        p["in_selected_metros"] = len(d)
        d["survey_year"] = wave
        d["metro"] = d.OMB13CBSA.map(METROS)
        d["amount_status"] = d.MAINTAMT.map({"-6": "not applicable", "-9": "not reported"}).fillna("published")
        d.loc[d.MAINTAMT.isna(), "amount_status"] = "blank"
        d["typical_annual_usd"] = pd.to_numeric(d.MAINTAMT.where(d.amount_status.eq("published")))
        ceiling = 99998 if wave == 2023 else 9998
        d.loc[d.typical_annual_usd.eq(ceiling).fillna(False), "amount_status"] = "top-coded"
        if d.typical_annual_usd.lt(0).any():
            raise ValueError("Unexpected negative AHS amount code")
        d["year_built_code"] = pd.to_numeric(d.YRBUILT.replace({"-6": pd.NA, "-9": pd.NA})).astype("Int64")
        d["survey_weight"] = pd.to_numeric(d.WEIGHT)
        d = d.rename(columns={"CONTROL": "housing_unit_id", "JMAINTAMT": "allocation_flag"})
        frames.append(d[["housing_unit_id", "survey_year", "metro", "year_built_code",
                         "typical_annual_usd", "amount_status", "allocation_flag", "survey_weight"]])
        profiles.append(p)
    return pd.concat(frames, ignore_index=True), profiles, ["survey_year", "housing_unit_id"]


def appliance():
    cols = ["id", "data_provider", "country", "product_category", "event_date",
            "product_age", "repair_status"]
    d, p = read_source(f"appliance/{ORA_FILE}", cols, "id")
    d["event_date"] = pd.to_datetime(d.event_date, format="%Y-%m-%d")
    p["raw_event_range"] = [str(d.event_date.min()), str(d.event_date.max())]
    d = d.loc[d.product_category.isin(APPLIANCES)].copy()
    p["in_selected_classes"] = len(d)
    d["product_age"] = pd.to_numeric(d.product_age)
    p["negative_ages"] = int(d.product_age.lt(0).sum())
    d.loc[d.product_age.lt(0), "product_age"] = pd.NA
    d["age_missing"] = d.product_age.isna()
    return d.rename(columns={"id": "attempt_id", "product_age": "age_years"}), [p], ["attempt_id"]


def prepare(category):
    transforms = {"automotive": automotive, "household": household, "appliance": appliance}
    d, sources, key = transforms[category]()
    missing = d[key].isna().any(axis=1)
    repeated = d.duplicated(key, keep=False) & ~missing
    clean = d.loc[~missing & ~repeated].copy()
    if clean.empty:
        raise ValueError(f"Empty cohort for {category}")
    folder = PROCESSED / category
    folder.mkdir(parents=True, exist_ok=True)
    out = folder / FILES[category]
    with NamedTemporaryFile(dir=folder, delete=False, suffix=".tmp") as tmp:
        staged = Path(tmp.name)
    try:
        clean.to_csv(staged, index=False)
        staged.replace(out)
    finally:
        staged.unlink(missing_ok=True)
    quality = {"sources": sources, "missing_key_rows_removed": int(missing.sum()),
               "ambiguous_key_rows_removed": int(repeated.sum()), "keys": key,
               "processed_rows": len(clean), "processed_columns": len(clean.columns),
               "processed_bytes": out.stat().st_size, "processed_nulls": clean.isna().sum().to_dict(),
               "types_before_csv_export": clean.dtypes.astype(str).to_dict()}
    METRICS.mkdir(parents=True, exist_ok=True)
    (METRICS / f"{category}_quality.json").write_text(json.dumps(quality, indent=2), encoding="utf-8")
    return quality


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("categories", nargs="*", metavar="CATEGORY")
    for category in parser.parse_args().categories or FILES:
        print(category, prepare(category)["processed_rows"])
