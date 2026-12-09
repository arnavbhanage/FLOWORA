"""Energy aggregation with missingness and timezone-aware London calendar days."""
import tempfile
from pathlib import Path

from flowora.data_engine.preprocess import csv, literal, publish


def run(db, raw, out):
    report = {}
    london = raw/'CC_LCL-FullData.csv'
    with tempfile.TemporaryDirectory(dir=out.parents[1]/'interim/electricity') as scratch:
        partitions = Path(scratch)/'london'
        db.execute(f"""
            COPY (SELECT LCLid meter_id, CAST(DateTime AS TIMESTAMP) ts,
                         "KWH/hh (per half hour)" raw_kwh, hash(LCLid)%48 bucket
                  FROM {csv(london, ', all_varchar=true')})
            TO {literal(partitions)} (FORMAT PARQUET, PARTITION_BY(bucket))
        """)
        daily = []
        transition_rows = []
        for part in sorted(partitions.iterdir()):
            name = Path(scratch)/(part.name+'.parquet')
            rows = f'SELECT meter_id, ts, raw_kwh FROM read_parquet({literal(part/"*.parquet")})'
            db.execute(f"COPY ({daily_query(rows, 48, True)}) TO {literal(name)} (FORMAT PARQUET)")
            transition_rows.extend(db.execute(f"""
                SELECT CAST(ts AS DATE) source_day, count(*) rows,
                       count(DISTINCT (meter_id, ts)) keys,
                       count(DISTINCT (meter_id, ts, raw_kwh)) variants,
                       count(DISTINCT meter_id) meters,
                       count(*) FILTER (WHERE extract(minute FROM ts) IN (0,30)
                                             AND date_trunc('minute', ts)=ts) grid_rows
                FROM ({rows}) WHERE ts::date IN ('2012-03-25','2012-10-28',
                    '2013-03-31','2013-10-27','2013-03-24','2013-10-20')
                GROUP BY 1
            """).fetchall())
            daily.append(name.as_posix())
        aggregate(db, out, report, 'london', f'SELECT * FROM read_parquet({daily!r})', raw/'london_weather.csv')
        report['london_clock_audit'] = {}
        for day, *counts in transition_rows:
            total = report['london_clock_audit'].setdefault(str(day), dict.fromkeys(
                ('rows', 'keys', 'variants', 'meters', 'grid_rows'), 0))
            for key, count in zip(total, counts):
                total[key] += count
    for region, weather in [('mathura','mathura_weather.csv'), ('bareilly','bareilly_weather.csv')]:
        names = [p.as_posix() for p in (raw/'ceew').glob('*.csv')
                 if 'Aggregated' not in p.name and
                 (region.capitalize() in p.name or ('MH2021' if region=='mathura' else 'BR2019') in p.name)]
        rows = f"SELECT meter meter_id, CAST(x_Timestamp AS TIMESTAMP) ts, t_kWh raw_kwh FROM read_csv({names!r}, all_varchar=true)"
        aggregate(db, out, report, region, daily_query(rows, 480, False), raw/weather)
    for weather in raw.glob('*_weather.csv'):
        publish(db, out, report, weather.stem, f'SELECT * FROM {csv(weather, ", skip=3")}')
    return report


def daily_query(rows, intervals, london):
    # London stamps the end of a half-hour in GMT year-round. Group by
    # the local date of its start, but deduplicate in the source time basis.
    day = """CAST(timezone('Europe/London', timezone('UTC',
                    ts - INTERVAL 30 MINUTE)) AS DATE)""" if london else "CAST(ts AS DATE)"
    expected = """date_diff('minute', timezone('Europe/London', day::TIMESTAMP),
                   timezone('Europe/London', (day+1)::TIMESTAMP)) // 30""" if london else str(intervals)
    grid = "extract(minute FROM ts) IN (0,30) AND date_trunc('minute', ts)=ts" if london else "true"
    return f"""
        WITH slots AS (
            SELECT meter_id, ts, count(*) records,
                   count(DISTINCT raw_kwh) + max((raw_kwh IS NULL)::INT) variants,
                   max(try_cast(raw_kwh AS DOUBLE)) reading
            FROM ({rows}) GROUP BY meter_id, ts
        ), days AS (
            SELECT meter_id, {day} AS "day",
                   sum(reading) FILTER (WHERE variants=1 AND isfinite(reading) AND reading>=0) observed_kwh,
                   count(*) FILTER (WHERE variants=1 AND isfinite(reading) AND reading>=0) valid_slots,
                   count(*) recorded_wall_slots,
                   count(*) FILTER (WHERE NOT ({grid})) off_grid_slots,
                   count(*) FILTER (WHERE variants>1) conflicting_slots,
                   count(*) FILTER (WHERE variants=1 AND reading IS NULL) blank_slots,
                   count(*) FILTER (WHERE variants=1 AND (reading<0 OR NOT isfinite(reading))) invalid_slots,
                   sum(records-variants) excess_identical_rows
            FROM slots GROUP BY ALL
        )
        SELECT *, {expected} expected_intervals, false ambiguous_clock_day,
               greatest(0, {expected}-(recorded_wall_slots-off_grid_slots)) absent_intervals,
               valid_slots={expected} AND conflicting_slots=0 AND off_grid_slots=0
                   AND recorded_wall_slots={expected} complete_day
        FROM days
    """


def aggregate(db, out, report, region, daily, weather):
    db.execute(f'CREATE OR REPLACE TEMP TABLE meter_days AS {daily}')
    publish(db, out, report, region+'_daily', f"""
        SELECT d.*, CASE WHEN complete_day THEN observed_kwh END daily_kwh,
               w.* EXCLUDE (time)
        FROM meter_days d LEFT JOIN {csv(weather, ', skip=3')} w ON d.day=w.time
    """)
    for freq in ('week','month'):
        publish(db,out,report,region+'_'+freq,f"""
            WITH totals AS (
                SELECT meter_id, CAST(date_trunc('{freq}',day) AS DATE) period,
                       sum(observed_kwh) observed_kwh, sum(valid_slots) valid_slots,
                       sum(expected_intervals) expected_intervals_on_recorded_days,
                       count(*) recorded_days, count(*) FILTER (WHERE complete_day) complete_days
                FROM meter_days GROUP BY ALL
            )
            SELECT *, date_diff('day', period, period + INTERVAL 1 {freq}) expected_days,
                   CASE WHEN complete_days=date_diff('day', period, period + INTERVAL 1 {freq})
                        THEN observed_kwh END period_kwh
            FROM totals
        """)
    summary = db.execute("""
        SELECT count(DISTINCT meter_id) meters, min(day) first_day, max(day) last_day,
               sum(blank_slots) blank_slots, sum(absent_intervals) absent_intervals_on_recorded_days,
               sum(conflicting_slots) conflicting_slots, sum(invalid_slots) invalid_slots,
               sum(excess_identical_rows) excess_identical_rows,
               sum(off_grid_slots) off_grid_slots,
               sum(observed_kwh) observed_kwh,
               min(observed_kwh) min_daily_subtotal,
               approx_quantile(observed_kwh, 0.5) approximate_median_daily_subtotal,
               approx_quantile(observed_kwh, 0.99) approximate_p99_daily_subtotal,
               max(observed_kwh) max_daily_subtotal
        FROM meter_days
    """)
    fields = [col[0] for col in summary.description]
    report[region+'_quality'] = dict(zip(fields, summary.fetchall()[0]))
