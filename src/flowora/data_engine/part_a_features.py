"""Calendar-aligned feature queries for FLOWORA Part A."""

RENT_SOURCES = {
    "ons_monthly_rent": """
        SELECT region_id::VARCHAR AS series_id, region AS geography,
               'GBP/month' AS unit, date_trunc('month',observation_date)::DATE AS period,
               rent_amount AS value
        FROM ons_rent_indicators
        WHERE region_id IN ('E12000007','E08000003','E08000025','E08000026')
    """,
    "zillow_monthly_asking": """
        SELECT region_id::VARCHAR AS series_id, city || ', ' || region AS geography,
               'USD/month' AS unit, date_trunc('month',observation_date)::DATE AS period,
               rent_amount AS value
        FROM zillow_asking
        WHERE (city,region) IN (('New York','NY'),('Los Angeles','CA'),('San Francisco','CA'),
               ('Chicago','IL'),('Boston','MA'),('Seattle','WA'),('Miami','FL'))
    """,
    "greix_monthly_asking_per_m2": """
        SELECT city AS series_id, city AS geography, 'EUR/m²/month' AS unit,
               observation_date AS period, rent_per_m2 AS value
        FROM greix_asking
        WHERE city IN ('Berlin','Munich','München','Frankfurt','Frankfurt am Main')
    """,
    "hdb_monthly_approved_rent": """
        SELECT property_type AS series_id, 'Singapore' AS geography, 'SGD/month' AS unit,
               observation_date AS period, median(rent_amount) AS value
        FROM singapore_approvals
        WHERE rent_amount>0 AND property_type<>'unknown'
        GROUP BY property_type, observation_date
        HAVING count(*)>=20
    """,
}


def monthly_price(quoted, months):
    """Use exact period keys with a reporting buffer for snapshot sources."""
    return f"""
        WITH quotes AS ({quoted})
        SELECT t.* EXCLUDE (period,value), t.period AS target_start,
               (t.period+INTERVAL 1 MONTH)::DATE AS target_end,
               t.period AS forecast_origin,
               (t.period-INTERVAL {months-1} MONTH)::DATE AS history_end_exclusive,
               month(t.period) AS target_month,
               p.value AS buffered_prior_value, y.value AS year_ago_value,
               greatest(p.period,y.period) AS latest_source_date, t.value AS target_value
        FROM quotes t
        LEFT JOIN quotes p ON p.series_id=t.series_id
                          AND p.period=t.period-INTERVAL {months} MONTH AND p.value>0
        LEFT JOIN quotes y ON y.series_id=t.series_id AND y.period=t.period-INTERVAL 12 MONTH
                         AND y.value>0
        WHERE t.value>0
    """


WFP = """
    SELECT concat_ws('|',market_id,commodity_id) AS series_id, market_id, commodity_id,
           'INR/kg' AS unit, period, mean_reported_price AS value
    FROM wfp_monthly
    WHERE unit='KG' AND currency='INR' AND pricetype='Retail'
      AND market_id IS NOT NULL AND commodity_id IS NOT NULL
      AND commodity_id IN (SELECT DISTINCT commodity_id FROM wfp_prices
                           WHERE commodity IN ('Rice','Wheat','Onions','Tomatoes'))
"""

JOURNEY = """
WITH weeks AS (
    SELECT *
    FROM journey_week WHERE period>=DATE '2017-01-02' AND period<DATE '2018-01-01'
),
history AS (
    SELECT t.household_id,t.period,
           count(h.retailer_sales_value) AS observed_weeks_4,
           avg(h.retailer_sales_value) AS mean_weekly_sales_4,
           avg(h.baskets) AS mean_weekly_baskets_4,
           sum(h.retailer_sales_value)/nullif(sum(h.baskets),0) AS mean_basket_value_4,
           max(h.period) AS latest_source_date
    FROM weeks t
    LEFT JOIN weeks h ON h.household_id=t.household_id
         AND h.period>=t.period-28 AND h.period<t.period
    GROUP BY t.household_id,t.period
)
SELECT t.household_id,t.period AS target_start,t.period+7 AS target_end,
       t.period AS forecast_origin,t.period AS history_end_exclusive,month(t.period) AS target_month,
       h.* EXCLUDE (household_id,period),
       p.retailer_sales_value AS prior_week_sales,p.baskets AS prior_week_baskets,
       t.retailer_sales_value AS target_value
FROM weeks t JOIN history h USING(household_id,period)
LEFT JOIN weeks p ON p.household_id=t.household_id AND p.period=t.period-7
WHERE t.retailer_sales_value IS NOT NULL
"""

PPAC = """
SELECT t.city,t.fuel_type,'INR/L' AS unit,t.date AS target_start,t.date+1 AS target_end,
       t.date AS forecast_origin,t.date AS history_end_exclusive,isodow(t.date) AS target_weekday,
       d.inr_per_litre AS prior_day_price,w.inr_per_litre AS prior_week_price,
       greatest(d.date,w.date) AS latest_source_date,t.inr_per_litre AS target_value
FROM ppac_daily t
LEFT JOIN ppac_daily d ON d.city=t.city AND d.fuel_type=t.fuel_type AND d.date=t.date-1
LEFT JOIN ppac_daily w ON w.city=t.city AND w.fuel_type=t.fuel_type AND w.date=t.date-7
WHERE t.inr_per_litre IS NOT NULL
"""
