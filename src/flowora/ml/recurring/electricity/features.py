"""London meter features for a complete local calendar-month target."""

MONTHLY_KWH = """
WITH history AS (
    SELECT m.meter_id, m.period,
           count(d.daily_kwh) AS observed_days_28,
           avg(d.daily_kwh) AS mean_daily_kwh_28,
           stddev_samp(d.daily_kwh) AS sd_daily_kwh_28,
           max(d.day) FILTER (WHERE d.daily_kwh IS NOT NULL) AS latest_daily_source_date
    FROM london_month m
    LEFT JOIN london_daily d ON d.meter_id=m.meter_id
        AND d.day >= m.period-29 AND d.day < m.period-1
    WHERE m.period_kwh IS NOT NULL
    GROUP BY m.meter_id, m.period
)
SELECT h.meter_id, h.period AS target_start,
       (h.period+INTERVAL 1 MONTH)::DATE AS target_end,
       h.period AS forecast_origin,
       (h.period-1)::DATE AS history_end_exclusive,
       month(h.period) AS target_month,
       date_diff('day',h.period,h.period+INTERVAL 1 MONTH) AS target_days,
       h.observed_days_28, h.mean_daily_kwh_28, h.sd_daily_kwh_28,
       prior.period_kwh AS kwh_two_months_back,
       greatest(h.latest_daily_source_date,
                CASE WHEN prior.period_kwh IS NOT NULL
                     THEN (prior.period+INTERVAL 1 MONTH)::DATE-1 END) AS latest_source_date,
       target.period_kwh AS target_value
FROM history h
JOIN london_month target USING(meter_id,period)
LEFT JOIN london_month prior ON prior.meter_id=h.meter_id
    AND prior.period=h.period-INTERVAL 2 MONTH
"""
