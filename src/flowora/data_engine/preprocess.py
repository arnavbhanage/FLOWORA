"""Shared Parquet publication and aggregate profiling."""
import os
import tempfile
from pathlib import Path


def literal(value):
    return "'" + str(value).replace("'", "''") + "'"


def csv(path, options=''):
    return f'read_csv({literal(path)}, header=true{options})'


def publish(db, out, report, name, query):
    target = out / f'{name}.parquet'
    with tempfile.TemporaryDirectory(dir=out) as folder:
        staged = Path(folder) / target.name
        db.execute(f'COPY ({query}) TO {literal(staged)} (FORMAT PARQUET, COMPRESSION ZSTD)')
        relation = f'read_parquet({literal(staged)})'
        columns = db.execute(f'DESCRIBE SELECT * FROM {relation}').fetchall()
        fields = [row[0] for row in columns]
        quoted = ['"' + col.replace('"', '""') + '"' for col in fields]
        counts = ', '.join(f'count(*) - count({col})' for col in quoted)
        row = db.execute(f'SELECT count(*), {counts} FROM {relation}').fetchall()[0]
        report[name] = {'rows': row[0], 'columns': len(fields), 'bytes': staged.stat().st_size,
                        'missing': dict(zip(fields, row[1:])),
                        'types': {c[0]: c[1] for c in columns}}
        os.replace(staged, target)


def electricity(db, raw, out):
    from flowora.ml.recurring.electricity.preprocess import run
    return run(db, raw, out)


def rent(db, raw, out):
    report = {}
    publish(db, out, report, 'singapore_approvals', f"""
        SELECT 'Singapore' country, 'Singapore' city, trim(town) region,
               try_cast(rent_approval_date || '-01' AS DATE) observation_date,
               try_cast(monthly_rent AS DECIMAL(14,2)) rent_amount,
               'SGD' currency, 'monthly' rent_frequency,
               coalesce(nullif(trim(flat_type), ''), 'unknown') property_type,
               block, street_name, 'HDB' source, 'approved_rent' observation_type,
               count(*) OVER (PARTITION BY rent_approval_date, town, block, street_name, flat_type, monthly_rent) > 1 repeated_public_row
        FROM {csv(raw/'hdb.csv', ', all_varchar=true')}
    """)
    publish(db, out, report, 'seoul_contracts', f"""
        SELECT * EXCLUDE (deal_date, monthly_rent, deposit),
               try_cast(deal_date AS DATE) observation_date,
               monthly_rent * 10000 rent_amount, deposit * 10000 deposit_krw,
               monthly_rent original_monthly_rent_10000_krw,
               deposit original_deposit_10000_krw, exclusive_area floor_area_m2,
               monthly_rent * 10000 / nullif(exclusive_area, 0) rent_per_m2,
               'South Korea' country, 'Seoul' city, 'KRW' currency,
               'monthly' rent_frequency, 'apartment' property_type,
               'MOLIT via kpubdata' source, 'contract_rent' observation_type
        FROM read_parquet({literal(raw/'seoul.parquet')})
    """)
    publish(db, out, report, 'canada_rent_indicators', f"""
        SELECT try_cast(REF_DATE || '-01' AS DATE) observation_date, GEO region, DGUID region_id,
               "Rental unit type" property_type, Estimates observation_type, try_cast(VALUE AS DOUBLE) rent_amount,
               'CAD' currency, 'monthly' rent_frequency, 'quarterly' observation_frequency,
               'Statistics Canada' source, STATUS, SYMBOL
        FROM {csv(raw/'statcan/46100092.csv', ', all_varchar=true')}
    """)
    import pandas as pd
    zillow = csv(raw/'zillow_city.csv')
    publish(db, out, report, 'zillow_asking', f"""
        SELECT RegionID region_id, RegionName city, State region,
               CAST(month AS DATE) observation_date, amount rent_amount,
               'USD' currency, 'monthly' rent_frequency, 'asking_rent' observation_type,
               'Zillow ZORI' source
        FROM ({zillow} UNPIVOT INCLUDE NULLS (amount FOR month IN (
              COLUMNS('^[0-9]{{4}}-[0-9]{{2}}-[0-9]{{2}}$')
              )))
    """)
    db.register('greix_sheet', pd.read_excel(raw/'greix.xlsx', engine='calamine'))
    publish(db,out,report,'greix_asking', """
        SELECT City city, make_date(Year, CAST(Month AS INT), 1) observation_date,
               AVG_PRICE_SQM rent_per_m2, 'EUR' currency,
               'monthly' rent_frequency, 'asking_rent' observation_type, 'GREIX' source
        FROM greix_sheet WHERE Month IS NOT NULL AND Inflation_adjusted=0
    """)
    db.register('ons_sheet', pd.read_excel(raw/'ons.xlsx', sheet_name='Table 1', header=2, engine='calamine'))
    publish(db,out,report,'ons_rent_indicators', """
        SELECT TRY_CAST("Time period" AS DATE) observation_date, "Area code" region_id,
               "Area name" region, "Region or country name" parent_region,
               TRY_CAST("Rental price" AS DOUBLE) rent_amount, 'GBP' currency,
               'monthly' rent_frequency, 'ONS PIPR' source
        FROM ons_sheet WHERE TRY_CAST("Time period" AS DATE) IS NOT NULL
    """)
    return report


def groceries(db, raw, out):
    import pyreadr
    report = {}
    db.register('transactions', pyreadr.read_r(raw/'transactions.rds')[None])
    sales = """SELECT *, CAST(transaction_timestamp AS DATE) observation_date,
               quantity < 0 OR sales_value < 0 negative_quantity_or_value FROM transactions"""
    publish(db, out, report, 'journey_transactions', sales)
    for freq in ('day', 'week', 'month'):
        publish(db, out, report, f'journey_{freq}', f"""
            SELECT household_id, CAST(date_trunc('{freq}', observation_date) AS DATE) period,
                   sum(sales_value) retailer_sales_value, sum(quantity) quantity,
                   count(*) lines, count(sales_value) priced_lines,
                   count(DISTINCT basket_id) baskets,
                   'observed_transactions_only' coverage_basis
            FROM ({sales}) WHERE observation_date IS NOT NULL GROUP BY ALL
        """)
    wfp = csv(raw/'wfp_food_prices_ind.csv', ', all_varchar=true, quote=' + literal(chr(34)))
    query = f"""
        SELECT * EXCLUDE (date, market, commodity, unit, price),
               try_cast(date AS DATE) observation_date, trim(market) market,
               trim(commodity) commodity, upper(trim(unit)) unit,
               try_cast(price AS DOUBLE) price
        FROM {wfp}
    """
    publish(db, out, report, 'wfp_prices', query)
    publish(db, out, report, 'wfp_monthly', f"""
        SELECT CAST(date_trunc('month', observation_date) AS DATE) period,
               market_id, commodity_id, unit, pricetype, currency,
               avg(price) mean_reported_price, count(price) quotes
        FROM ({query}) GROUP BY ALL
    """)
    publish(db, out, report, 'wfp_regional_monthly', f"""
        SELECT CAST(date_trunc('month', observation_date) AS DATE) period,
               admin1, commodity_id, unit, pricetype, currency,
               median(price) median_reported_quote, count(price) quotes,
               count(DISTINCT market_id) markets
        FROM ({query}) GROUP BY ALL
    """)
    return report


def fuel(db, raw, out):
    report = {}
    prices = f"""SELECT CAST(date AS DATE) date, trim(city) city,
                lower(trim(fuel_type)) fuel_type, CAST(inr_per_litre AS DECIMAL(10,2)) inr_per_litre
                FROM {csv(raw/'ppac_metros.csv')}"""
    rows, keys, dates, bad = db.execute(f"""
        SELECT count(*), count(DISTINCT (date, city, fuel_type)), count(DISTINCT date),
               count(*) FILTER (WHERE inr_per_litre IS NULL OR inr_per_litre <= 0)
        FROM ({prices})
    """).fetchall()[0]
    if (rows, keys, dates, bad) != (27672, 27672, 3459, 0):
        raise ValueError('Unexpected PPAC coverage')
    publish(db, out, report, 'ppac_daily', prices)
    for freq in ('week', 'month'):
        publish(db, out, report, f'ppac_{freq}', f"""
            SELECT CAST(date_trunc('{freq}', date) AS DATE) period, city, fuel_type,
                   avg(inr_per_litre) average_inr_per_litre,
                   arg_max(inr_per_litre,date) last_reported_inr_per_litre,
                   max(date) last_observation, count(*) observed_days
            FROM ({prices}) GROUP BY ALL
        """)
    publish(db, out, report, 'single_vehicle_fillups', f"""
        SELECT *, CAST(Date AS DATE) refuelling_date,
               NumGallons * 3.785411784 litres, TotalMiles * 1.609344 odometer_km,
               TotalMiles < lag(TotalMiles) OVER (ORDER BY CAST(Date AS DATE)) odometer_decreased,
               CAST(NULL AS DOUBLE) expenditure, 'unknown' tank_fill_type
        FROM {csv(raw/'fillups.csv')}
    """)
    from flowora.data_engine.ved import summarize
    summarize(db, raw, out, report)
    return report


