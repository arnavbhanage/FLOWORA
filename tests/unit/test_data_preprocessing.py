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
    rows = """SELECT 'a' meter_id, ts, '1' raw_kwh FROM (
         SELECT * FROM generate_series(TIMESTAMP '2013-03-31 00:30',
            TIMESTAMP '2013-04-01 23:00', INTERVAL 30 MINUTE) t(ts)
         UNION ALL
         SELECT * FROM generate_series(TIMESTAMP '2013-10-26 23:30',
            TIMESTAMP '2013-10-28 00:00', INTERVAL 30 MINUTE) t(ts)
         UNION ALL SELECT TIMESTAMP '2013-10-27 00:30'
    )"""
    assert duckdb.sql(f"""SELECT expected_intervals, complete_day, observed_kwh,
        excess_identical_rows FROM ({daily_query(rows, 48, True)}) ORDER BY day""").fetchall() == [
            (46, True, 46, 0), (48, True, 48, 0), (50, True, 50, 1)]


def test_london_off_grid_reading_cannot_replace_a_missing_slot():
    rows = """SELECT 'a' meter_id, ts, '1' raw_kwh
        FROM generate_series(TIMESTAMP '2013-01-01 00:30',
            TIMESTAMP '2013-01-02 00:00', INTERVAL 30 MINUTE) t(ts)
        WHERE ts <> TIMESTAMP '2013-01-01 00:30'
        UNION ALL SELECT 'a', TIMESTAMP '2013-01-01 00:30:01', '1'"""
    assert duckdb.sql(f"""SELECT absent_intervals, off_grid_slots, observed_kwh, complete_day
        FROM ({daily_query(rows, 48, True)})""").fetchall() == [(1, 1, 48, False)]
