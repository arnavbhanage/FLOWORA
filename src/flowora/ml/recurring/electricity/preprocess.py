"""Energy aggregation with missingness and London local-clock diagnostics."""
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
        for part in sorted(partitions.iterdir()):
            name = Path(scratch)/(part.name+'.parquet')
            rows = f'SELECT meter_id, ts, raw_kwh FROM read_parquet({literal(part/"*.parquet")})'
            db.execute(f"COPY ({daily_query(rows, 48, True)}) TO {literal(name)} (FORMAT PARQUET)")
            daily.append(name.as_posix())
        aggregate(db, out, report, 'london', f'SELECT * FROM read_parquet({daily!r})', raw/'london_weather.csv')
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
    # The London source has naive wall times. Flag autumn ambiguity instead
    # of assigning offsets or treating ambiguous observations as targets.
    transition = """month(day) IN (3,10) AND dayofweek(day)=0
                    AND dayofmonth(day + INTERVAL 7 DAY) < 8"""
    autumn = transition + ' AND month(day)=10' if london else 'false'
    expected = f"CASE WHEN {transition} THEN CASE WHEN month(day)=3 THEN 46 ELSE 50 END ELSE {intervals} END" if london else str(intervals)
    return f"""
        WITH slots AS (
            SELECT meter_id, ts, count(*) records,
                   count(DISTINCT raw_kwh) + max((raw_kwh IS NULL)::INT) variants,
                   max(try_cast(raw_kwh AS DOUBLE)) reading
            FROM ({rows}) GROUP BY meter_id, ts
        ), days AS (
            SELECT meter_id, CAST(ts AS DATE) AS "day",
                   sum(reading) FILTER (WHERE variants=1 AND isfinite(reading) AND reading>=0) observed_kwh,
                   count(*) FILTER (WHERE variants=1 AND isfinite(reading) AND reading>=0) valid_slots,
                   count(*) recorded_wall_slots,
                   count(*) FILTER (WHERE variants>1) conflicting_slots,
                   count(*) FILTER (WHERE variants=1 AND reading IS NULL) blank_slots,
                   count(*) FILTER (WHERE variants=1 AND (reading<0 OR NOT isfinite(reading))) invalid_slots,
                   sum(records-variants) excess_identical_rows
            FROM slots GROUP BY ALL
        )
        SELECT *, {expected} expected_intervals, ({autumn}) ambiguous_clock_day,
               CASE WHEN NOT ({autumn}) THEN greatest(0, {expected}-recorded_wall_slots) END absent_intervals,
               NOT ({autumn}) AND valid_slots={expected} AND conflicting_slots=0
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
               min(observed_kwh) min_daily_subtotal,
               approx_quantile(observed_kwh, 0.5) approximate_median_daily_subtotal,
               approx_quantile(observed_kwh, 0.99) approximate_p99_daily_subtotal,
               max(observed_kwh) max_daily_subtotal
        FROM meter_days
    """)
    fields = [col[0] for col in summary.description]
    report[region+'_quality'] = dict(zip(fields, summary.fetchall()[0]))
