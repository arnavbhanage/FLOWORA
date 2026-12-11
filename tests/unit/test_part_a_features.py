import sys
from datetime import date
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
from build_part_a_features import split_conditions
from flowora.data_engine.part_a_features import monthly_price


def test_exact_month_lags_leave_missing_history_without_borrowing():
    quoted = """SELECT * FROM (VALUES
        ('a', DATE '2023-04-01', 10),
        ('a', DATE '2024-01-01', 50),
        ('a', DATE '2024-04-01', 80),
        ('a', DATE '2024-05-01', 999),
        ('b', DATE '2024-02-01', 1000),
        ('b', DATE '2024-04-01', 20)
    ) q(series_id,period,value)"""
    query = monthly_price(quoted, 2)
    with duckdb.connect() as db:
        result = db.sql(f"""
            SELECT series_id, buffered_prior_value, year_ago_value, latest_source_date
            FROM ({query}) WHERE target_start=DATE '2024-04-01' ORDER BY series_id
        """).fetchall()
    assert result == [("a", None, 10, date(2023, 4, 1)), ("b", 1000, None, date(2024, 2, 1))]


def test_grocery_week_crossing_cutoff_is_excluded():
    splits = split_conditions(date(2017, 10, 2), date(2017, 12, 4), date(2017, 12, 1))
    flags = ", ".join(f"({condition}) AS {key}" for key,condition in splits.items())
    with duckdb.connect() as db:
        rows = db.sql(f"""
            SELECT {flags}
            FROM (SELECT period::DATE AS target_start, period::DATE+7 AS target_end
                  FROM (VALUES (DATE '2017-09-25'), (DATE '2017-11-20'),
                               (DATE '2017-11-27'), (DATE '2017-12-04')) t(period))
            ORDER BY target_start
        """).fetchall()
    assert rows == [(True, False, False), (False, True, False),
                    (False, False, False), (False, False, True)]
