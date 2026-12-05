import sys
from pathlib import Path
import duckdb

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'src'))
from flowora.ml.recurring.electricity.preprocess import daily_query


def test_blanks_conflicts_duplicates_and_zero():
    rows = """SELECT * FROM (VALUES
        ('a', TIMESTAMP '2020-01-01 00:00:00', '0'),
        ('a', TIMESTAMP '2020-01-01 00:00:00', '0'),
        ('a', TIMESTAMP '2020-01-01 00:03:00', 'Null'),
        ('a', TIMESTAMP '2020-01-01 00:06:00', '1'),
        ('a', TIMESTAMP '2020-01-01 00:06:00', '2')
        ) t(meter_id, ts, raw_kwh)"""
    query = daily_query(rows, 480, False)
    assert duckdb.sql(f"""SELECT observed_kwh, valid_slots, blank_slots,
        conflicting_slots, excess_identical_rows, absent_intervals, complete_day
        FROM ({query})""").fetchall() == [(0, 1, 1, 1, 1, 477, False)]


def test_london_clock_transition_coverage():
    rows = """SELECT * FROM (VALUES
        ('a', TIMESTAMP '2013-03-31 00:00:00', '1'),
        ('a', TIMESTAMP '2013-10-27 00:00:00', '1')
        ) t(meter_id, ts, raw_kwh)"""
    assert duckdb.sql(f"""SELECT expected_intervals, ambiguous_clock_day, absent_intervals
        FROM ({daily_query(rows, 48, True)}) ORDER BY day""").fetchall() == [
            (46, False, 45), (50, True, None)]
