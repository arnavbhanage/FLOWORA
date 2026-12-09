"""Build reproducible Part A descriptive tables and figures from recorded data."""
import argparse
from pathlib import Path

import duckdb
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
import pyreadr

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data/processed"
RAW = ROOT / "data/raw"
OUT = ROOT / "artifacts/metrics/part_a_eda"


class Analysis:
    def __init__(self, category):
        self.folder = OUT / category
        self.folder.mkdir(parents=True, exist_ok=True)
        self.db = duckdb.connect(config={"threads": 3, "memory_limit": "2GB"})
        for path in sorted((DATA / category).glob("*.parquet")):
            self.db.read_parquet(str(path)).create_view(path.stem)

    def save(self, name, sql):
        table = self.db.sql(sql).df()
        table.to_csv(self.folder / f"{name}.csv", index=False)
        return table

    def plot(self, name, fig):
        fig.savefig(self.folder / f"{name}.png", dpi=130)
        plt.close(fig)


def rent(a):
    db = a.db
    db.execute("""create view market as
        select 'Zillow asking' series, city || ', ' || region place, currency,
               last_day(observation_date) month_end, rent_amount::double value
          from zillow_asking where city in ('New York','Los Angeles','San Francisco','Chicago','Boston','Seattle','Miami')
           and region in ('NY','CA','IL','MA','WA','FL')
        union all
        select 'GREIX asking per m²',city,currency,last_day(observation_date),rent_per_m2
          from greix_asking where city in ('Berlin','Munich','Frankfurt','München','Frankfurt am Main')
        union all
        select 'ONS estimated rent',region,currency,last_day(observation_date),rent_amount
          from ons_rent_indicators where region_id in ('E12000007','E08000003','E08000025','E08000026')
        union all
        select 'StatCan ' || observation_type, split_part(region, ',', 1),currency,
               last_day(observation_date),rent_amount
          from canada_rent_indicators where (region like 'Toronto,%' or region like 'Vancouver,%')
            and property_type='Apartment - 2 bedrooms'""")
    a.save("market_coverage", """select series,place,currency,min(month_end) first_date,max(month_end) last_date,
        count(*) AS rows, count(value) observed, count(*)-count(distinct month_end) duplicate_months
        from market group by all order by series,place""")
    a.save("lease_coverage", """select 'Singapore approvals' source,count(*) AS rows,
        min(observation_date) first_date,max(observation_date) last_date,count(*)-count(rent_amount) missing_rent,
        countif(rent_amount=0) zero_rent,countif(repeated_public_row) flagged_rows
        from singapore_approvals union all select 'Seoul contracts',count(*),min(observation_date),max(observation_date),
        count(*)-count(rent_amount),countif(rent_amount=0),null from seoul_contracts""")
    db.execute("""create view market_development as select * from market
        where month_end < date '2025-11-01' and value>0""")
    a.save("growth", """with changes as (
        select x.*, 100*(x.value/y.value-1) yoy, 100*(x.value/m.value-1) mom
        from market_development x
        left join market_development y on x.series=y.series and x.place=y.place
          and last_day(x.month_end-interval 1 year)=y.month_end
        left join market_development m on x.series=m.series and x.place=m.place
          and last_day(x.month_end-interval 1 month)=m.month_end)
        select series,place,currency,count(*) periods, min(month_end) first_date,max(month_end) last_date,
        arg_min(value,month_end) first_value,arg_max(value,month_end) last_value,
        100*(arg_max(value,month_end)/arg_min(value,month_end)-1) total_change_pct,
        arg_max(yoy,month_end) latest_available_exact_yoy_pct,
        stddev_samp(mom) monthly_growth_sd_pp, count(mom) matched_mom
        from changes group by all order by series,place""")
    season = a.save("seasonality", """select x.series,x.place,month(x.month_end) month_number,
        median(100*(x.value/m.value-1)) median_mom_pct,count(*) AS matched_years
        from market_development x join market_development m on x.series=m.series and x.place=m.place
          and last_day(x.month_end-interval 1 month)=m.month_end
        group by all order by x.series,x.place,month_number""")
    asks = a.save("canada_paired", """select x.place,x.month_end,x.value asking_cad,p.value paid_cad,
        100*(x.value/p.value-1) premium_pct
        from market_development x join market_development p using(place,month_end)
        where x.series='StatCan Average asking rent' and p.series='StatCan Average paid rent'
        order by place,month_end""")
    hdb = a.save("hdb_types", """select property_type,count(*) n,median(rent_amount) median_sgd,
        quantile_cont(rent_amount,.25) q25,quantile_cont(rent_amount,.75) q75,
        quantile_cont(rent_amount,.99) p99,max(rent_amount) maximum
        from singapore_approvals where observation_date>=date '2024-01-01'
        and observation_date<date '2025-11-01' group by all order by median_sgd""")
    a.save("hdb_towns", """select region,count(*) n,median(rent_amount) median_sgd from singapore_approvals
        where property_type='4-ROOM' and observation_date>=date '2024-01-01'
        and observation_date<date '2025-11-01' group by all having count(*)>=100 order by median_sgd""")
    a.save("seoul_districts", """select district,count(*) n,countif(rent_amount=0) zero_rent,
        median(rent_per_m2) filter(where rent_amount>0) median_positive_krw_per_m2,
        median(deposit_krw) median_deposit_krw,max(rent_amount) maximum
        from seoul_contracts where observation_date>=date '2024-01-01'
          and observation_date<date '2024-10-01' group by all order by n desc""")
    a.save("seoul_relationships", """select count(*) n,corr(floor_area_m2,rent_amount) area_rent_r,
        corr(deposit_krw,rent_amount) deposit_rent_r, median(floor_area_m2) median_m2,
        median(rent_per_m2) median_krw_per_m2
        from seoul_contracts where observation_date>=date '2024-01-01' and observation_date<date '2024-10-01'
        and rent_amount>0 and floor_area_m2>0""")
    greix = pd.read_excel(RAW / "rent/greix.xlsx", engine="calamine")
    db.register("greix_workbook",greix)
    a.save("greix_real", """select City,Inflation_adjusted,
        arg_max("Index",make_date(Year,Month::int,1)) /
        arg_min("Index",make_date(Year,Month::int,1))*100-100 growth_pct,
        count(*) periods from greix_workbook where Month is not null and Year between 2015 and 2024
        and City in ('Berlin','Munich','München','Frankfurt','Frankfurt am Main') group by all order by 1,2""")
    hk = pd.read_csv(RAW / "rent/hk_rents.csv", skiprows=1)
    dates = pd.to_datetime(hk.Month, format="%m-%Y", errors="coerce")
    hk = hk.assign(month=dates).loc[dates.notna()]
    hk = hk.melt(id_vars="month", value_vars=["Class A Hong Kong", "Class A Kowloon",
        "Class A New Territories"], var_name="area", value_name="rent")
    db.register("hk", hk)
    a.save("hk_fresh_lettings", """select area,count(*) available_months,min(month) first_month,
        max(month) last_month,count(try_cast(rent as double)) numeric_months,
        arg_min(try_cast(rent as double),month) first_hkd_per_m2,
        arg_max(try_cast(rent as double),month) last_hkd_per_m2
        from hk where month>=date '2015-01-01' and month<date '2025-11-01' group by area""")
    zurich = pd.read_csv(RAW / "rent/zurich.csv")
    db.register("zurich", zurich)
    a.save("zurich_surveys", """select StichtagDatJahr survey_year,ZimmerLang room_class,
        GemeinnuetzigLang sector,qu50 median_chf,qu50l lower_bound,qu50u upper_bound
        from zurich where RaumeinheitLang='Ganze Stadt' and GliederungLang='Ganze Stadt'
        and EinheitLang='Wohnung' and PreisartLang='netto' and ZimmerSort in (2,3,4)
        order by room_class,sector,survey_year""")
    history = db.sql("""select *,100*value/first_value(value) over (
        partition by series,place order by month_end) indexed from market_development
        where month_end>=date '2015-01-01' and series not like 'StatCan%'
        and place in ('London','Berlin','New York, NY','San Francisco, CA') order by month_end""").df()
    fig, ax = plt.subplots(2,2,figsize=(12,8),layout="constrained")
    for place,g in history.groupby("place"):
        ax[0,0].plot(g.month_end,g.indexed,label=place)
    ax[0,0].set(title="Selected rent series, first observed month = 100",ylabel="Index")
    ax[0,0].legend()
    for place,g in asks.groupby("place"):
        ax[0,1].plot(g.month_end,g.premium_pct,marker="o",label=place)
    ax[0,1].set(title="Canadian two-bedroom asking premium",ylabel="% above average paid rent")
    if not asks.empty:
        ax[0,1].legend()
    ax[1,0].errorbar(hdb.property_type,hdb.median_sgd,
        yerr=[hdb.median_sgd-hdb.q25,hdb.q75-hdb.median_sgd],fmt="o")
    ax[1,0].tick_params(axis="x",rotation=25)
    ax[1,0].set(title="Singapore approvals, median and middle 50%",ylabel="SGD/month")
    for place,g in season[season.place.isin(["London","Berlin","New York, NY"])].groupby("place"):
        ax[1,1].plot(g.month_number,g.median_mom_pct,marker=".",label=place)
    ax[1,1].legend()
    ax[1,1].set(title="Median month-over-month change",xlabel="Calendar month",ylabel="%")
    a.plot("rent_overview",fig)


def groceries(a):
    db = a.db
    products = pyreadr.read_r(ROOT / "data/interim/groceries/products.rda")["products"]
    if products.product_id.isna().any() or products.product_id.duplicated().any():
        raise ValueError("Complete Journey product lookup must have unique, nonmissing IDs")
    db.register("products", products)
    a.save("source_coverage", """select 'Complete Journey' source,count(*) AS rows,
        min(observation_date) first_date,max(observation_date) last_date,
        count(distinct household_id) entities,count(*)-count(sales_value) missing_measure,
        countif(negative_quantity_or_value) signed_rows from journey_transactions
        union all select 'WFP markets',count(*),min(observation_date),max(observation_date),
        count(distinct market_id),count(*)-count(price),countif(price<=0) from wfp_prices""")
    db.execute("""create view lines as select * from journey_transactions
        where observation_date<date '2017-12-01'""")
    db.execute("""create view basket as select household_id,basket_id,min(observation_date) AS purchase_date,
        sum(sales_value) retailer_value,sum(sales_value-coupon_disc) coupon_adjusted,
        sum(quantity) quantity,count(*) lines,countif(coupon_disc>0) coupon_lines
        from lines group by all""")
    a.save("basket_summary", """select count(*) baskets,count(distinct household_id) households,
        median(retailer_value) median_usd, quantile_cont(retailer_value,.99) p99_usd,
        max(retailer_value) maximum, countif(retailer_value<=0) nonpositive,
        countif(coupon_lines>0) baskets_with_coupons,median(coupon_adjusted) median_coupon_adjusted_usd,
        corr(quantity,retailer_value) quantity_value_r,corr(lines,retailer_value) line_value_r
        from basket""")
    buy = a.save("household_month", """with h as (
         select household_id,date_trunc('month',purchase_date)::date period,
              count(*) baskets,sum(retailer_value) spend,sum(quantity) quantity,
              avg(retailer_value) mean_basket from basket
         where purchase_date>=date '2017-02-01' group by all)
        select period,count(*) active_households,median(spend) median_usd,median(baskets) median_baskets,
          avg(mean_basket) mean_basket_usd,corr(baskets,spend) basket_count_r,
          corr(quantity,spend) quantity_r,corr(mean_basket,spend) basket_value_r
        from h group by all order by period""")
    a.save("household_variability", """with h as (
        select household_id,count(*) observed_months, avg(retailer_sales_value) mean_value,
            stddev_samp(retailer_sales_value) sd from journey_month
        where period>=date '2017-02-01' and period<date '2017-12-01'
        group by all having count(*)>=6 and avg(retailer_sales_value)>0)
        select count(*) households, median(mean_value) median_household_mean,
          median(sd) median_household_sd,median(sd/mean_value) median_cv from h""")
    a.save("shopping_day", """select isodow(purchase_date) weekday,count(*) baskets,
        median(retailer_value) median_usd from basket group by all order by weekday""")
    a.save("observed_periods", """select 'day' AS frequency, count(*) observed_household_periods,
         median(retailer_sales_value) median_usd from journey_day where period<date '2017-12-01'
         union all select 'week',count(*),median(retailer_sales_value) from journey_week
         where period+interval 7 day<=date '2017-12-01'
         union all select 'month',count(*),median(retailer_sales_value) from journey_month
         where period>=date '2017-02-01' and period<date '2017-12-01'""")
    a.save("category_sales", """select coalesce(nullif(trim(product_category),''),'Unclassified') category,
        count(*) lines,sum(sales_value) retailer_usd,countif(p.product_id is null) unmatched_lines
        from lines l left join products p on l.product_id::varchar=p.product_id::varchar
        group by 1 order by retailer_usd desc""")
    a.save("discounts", """select case when coupon_disc>0 then 'manufacturer coupon' else 'no manufacturer coupon' end coupon,
        count(*) lines,sum(coupon_disc) discounts_usd,countif(retail_disc>0) loyalty_discount_lines,
        countif(coupon_match_disc>0) coupon_match_lines,median(sales_value) median_retailer_usd,
        countif(sales_value-coupon_disc<0) negative_coupon_adjusted
        from lines group by all""")
    a.save("quantity_audit", """select count(*) lines,median(quantity) median_qty,
        quantile_cont(quantity,.99) qty_p99,max(quantity) max_qty,
        countif(quantity=0) zero_qty,corr(quantity,sales_value) raw_qty_sales_r,
        corr(quantity,sales_value) filter (where quantity between 1 and 20) qty_1_to_20_sales_r
        from lines""")
    db.execute("""create view price_context as select * exclude(price),price/(case when unit='100 KG' then 100 else 1 end) price,
        case when lower(pricetype)='retail' then 'Retail' else 'Wholesale' end trade
        from wfp_prices where observation_date<date '2026-01-01' and observation_date>=date '2015-01-01'
        and price>0 and currency='INR' and ((unit='KG' and lower(pricetype)='retail')
          or (unit='100 KG' and lower(pricetype)='wholesale'))""")
    prices = a.save("commodity_trends", """select date_trunc('month',observation_date)::date period,
        commodity,trade,median(price) median_quote_inr_kg,count(*) quotes,count(distinct market_id) markets
        from price_context where commodity in ('Rice','Wheat','Onions','Tomatoes')
        group by all order by period,commodity,trade""")
    a.save("market_prices", """select admin1, market, commodity,trade,
        median(price) median_inr_kg,count(*) quotes from price_context
        where year(observation_date)=2025 and commodity in ('Rice','Onions','Tomatoes')
        group by all having count(*)>=6 order by commodity,trade,median_inr_kg""")
    a.save("quote_volatility", """with m as (
        select market_id,commodity,trade,date_trunc('month',observation_date)::date period,
            median(price) price from price_context group by all), changes as (
        select x.commodity,x.trade,100*(x.price/y.price-1) change_pct from m x
            join m y on x.market_id=y.market_id and x.commodity=y.commodity and x.trade=y.trade
            and x.period=y.period+interval 1 month)
        select commodity,trade,count(*) paired_market_months,median(abs(change_pct)) median_absolute_change_pct,
            quantile_cont(abs(change_pct), .9) p90_absolute_change_pct
        from changes where commodity in ('Rice','Wheat','Onions','Tomatoes') group by all order by 1,2""")
    a.save("market_seasonality", """with m as (
        select market_id,commodity,date_trunc('month',observation_date)::date period,
            median(price) price from price_context where trade='Retail' group by all)
        select x.commodity,month(x.period) month_number,count(*) paired_market_months,
            median(100*(x.price/y.price-1)) median_change_pct from m x join m y
          on x.market_id=y.market_id and x.commodity=y.commodity and x.period=y.period+interval 1 month
        where x.commodity in ('Rice','Wheat','Onions','Tomatoes')
        group by all order by 1,2""")
    a.save("retail_wholesale", """with m as (
        select market_id,commodity,trade,date_trunc('month',observation_date)::date period,median(price) price
        from price_context group by all)
        select r.commodity,count(*) pairs,median(100*(r.price/w.price-1)) median_markup_pct
        from m r join m w using(market_id,commodity,period)
        where r.trade='Retail' and w.trade='Wholesale' group by all order by pairs desc""")
    sample = db.sql("""select retailer_value from basket where retailer_value between 0 and 300
        order by md5(household_id::varchar||':'||basket_id::varchar) limit 15000""").df()
    fig, ax = plt.subplots(2,2,figsize=(12,8),layout="constrained")
    ax[0,0].hist(sample.retailer_value,bins=45)
    ax[0,0].set(title="Retailer basket value, sample from $0–300",xlabel="USD")
    ax[0,1].plot(buy.period,buy.median_usd,marker=".")
    ax[0,1].set(title="Median active household-month retailer sales",ylabel="USD")
    retail = prices[(prices.trade=="Retail") & (prices.period>=pd.Timestamp("2021-01-01"))]
    for item,g in retail.groupby("commodity"):
        ax[1,0].plot(g.period,g.median_quote_inr_kg,label=item)
    ax[1,0].legend()
    ax[1,0].set(title="Indian market quotes, changing market coverage",ylabel="INR/kg")
    ax[1,1].plot(buy.period,buy.basket_count_r,label="Basket count")
    ax[1,1].plot(buy.period,buy.basket_value_r,label="Mean basket value")
    ax[1,1].legend()
    ax[1,1].set(title="Within-month association with household total",ylabel="Pearson r")
    a.plot("groceries_overview",fig)


def ved_segments(a):
    """Summarize observed contiguous telemetry without filling gaps or crossing files."""
    db = a.db
    db.execute("""create table observed(vehicle_id bigint,trip_id bigint,km double,paired_km double,
        paired_litres double,seconds double,rate_seconds double, mean_rate double, speed_when_rate double,
        temp_when_rate double)""")
    for path in sorted((RAW / "fuel").glob("VED_DynamicData*/*.csv")):
        frame = pd.read_csv(path, usecols=["VehId","Trip","Timestamp(ms)",
            "Vehicle Speed[km/h]","Fuel Rate[L/hr]","OAT[DegC]"])
        db.register("week_raw", frame)
        db.execute("""insert into observed
            with slots as (
                select VehId vehicle_id, Trip trip_id, "Timestamp(ms)" ts,
                    avg("Vehicle Speed[km/h]") filter(where "Vehicle Speed[km/h]" between 0 and 250) speed,
                    avg("Fuel Rate[L/hr]") filter(where "Fuel Rate[L/hr]">=0
                        and isfinite("Fuel Rate[L/hr]")) rate,
                    avg("OAT[DegC]") filter(where "OAT[DegC]" between -50 and 60) temp
                from week_raw where VehId is not null and Trip is not null and "Timestamp(ms)" is not null
                group by all having count(*)=1
            ), intervals as (
                select *, (lead(ts) over w-ts)/1000.0 dt,
                    (lead(speed) over w+speed)/2 speed_mid,
                    (lead(rate) over w+rate)/2 rate_mid
                from slots window w as (partition by vehicle_id,trip_id order by ts)
            )
            select vehicle_id,trip_id,
                sum(dt*speed_mid/3600) filter(where dt<=5 and dt>0),
                sum(dt*speed_mid/3600) filter(where dt<=5 and dt>0 and rate_mid is not null),
                sum(dt*rate_mid/3600) filter(where dt<=5 and dt>0 and speed_mid is not null),
                sum(dt) filter(where dt<=5 and dt>0 and speed_mid is not null),
                sum(dt) filter(where dt<=5 and dt>0 and speed_mid is not null and rate_mid is not null),
                avg(rate),avg(speed) filter(where rate is not null),
                avg(temp) filter(where rate is not null)
            from intervals group by all""")
        db.unregister("week_raw")
    db.execute("""create view trip_context as
        select o.*, t.powertrain,t.trip_start_day,t.samples,
            100*paired_litres/nullif(paired_km,0) segment_l_per_100km
        from observed o join ved_trips t using(vehicle_id,trip_id)
        where t.source_file_parts=1 and t.trip_start_day<date '2018-09-01'""")


def fuel(a):
    db = a.db
    a.save("price_changes", """with p as (
        select *,inr_per_litre-lag(inr_per_litre) over (
            partition by city,fuel_type order by date) delta,
            lag(date) over (partition by city,fuel_type order by date) previous_date
        from ppac_daily where date<date '2026-01-01')
        select city,fuel_type,min(date) first_date,max(date) last_date,count(*) n,
            countif(date-previous_date=1 and delta<>0) change_days,
            countif(date-previous_date>1) date_gaps,
            avg(abs(delta)) filter(where date-previous_date=1 and delta<>0) mean_change_on_change_day,
            max(abs(delta)) filter(where date-previous_date=1) largest_change,
            stddev_samp(delta) filter(where date-previous_date=1) daily_change_sd,
            arg_min(inr_per_litre,date) first_inr_l,arg_max(inr_per_litre,date) last_inr_l
        from p group by all order by 1,2""")
    trend = a.save("fuel_price_trends", """select period,city,fuel_type,average_inr_per_litre
        from ppac_month where period<date '2026-01-01' order by period""")
    a.save("nov_2021_excise_window", """select x.city,x.fuel_type,y.inr_per_litre before_inr_l,
        x.inr_per_litre after_inr_l,x.inr_per_litre-y.inr_per_litre change_inr_l
        from ppac_daily x join ppac_daily y using(city,fuel_type)
        where x.date=date '2021-11-04' and y.date=date '2021-11-03' order by 1,2""")
    a.save("price_geography", """select fuel_type,
        min(city_gap) min_city_spread,median(city_gap) median_city_spread,max(city_gap) max_city_spread
        from (select date,fuel_type,max(inr_per_litre)-min(inr_per_litre) city_gap
            from ppac_daily where date<date '2026-01-01' group by all) group by all""")
    a.save("fuel_type_relationship", """select city,count(*) paired_days,median(p.inr_per_litre-d.inr_per_litre) median_gap,
        corr(p.inr_per_litre,d.inr_per_litre) price_level_r from ppac_daily p join ppac_daily d using(city,date)
        where p.fuel_type='petrol' and d.fuel_type='diesel' and date<date '2026-01-01' group by all""")
    a.save("price_seasonality", """with p as (
        select *, average_inr_per_litre-lag(average_inr_per_litre) over (
            partition by city,fuel_type order by period) change
        from ppac_month where period<date '2026-01-01')
        select city,fuel_type,month(period) month_of_year,count(change) AS matched_years,
            median(change) median_change_inr_l from p group by all order by 1,2,3""")
    a.save("telemetry_coverage", """select coalesce(powertrain,'unknown') powertrain,count(*) trips,
        count(distinct vehicle_id) vehicles,sum(samples)::bigint samples,
        sum(recorded_fuel_rate)::bigint rate_samples,sum(repeated_offsets_within_file)::bigint repeated_offsets,
        count(fuel_litres) integrated_trip_litres,min(trip_start_day) first_date,max(trip_start_day) last_date
        from ved_trips group by 1 order by 1""")
    a.save("month_coverage", """select period,count(*) observed_vehicles,sum(observed_trip_starts) observed_trip_starts
        from ved_month group by all order by period""")
    a.save("fillup_summary", """with f as (
        select *,refuelling_date-lag(refuelling_date) over(order by refuelling_date,odometer_km) gap_days
        from single_vehicle_fillups where refuelling_date<date '1998-10-01')
        select count(*) fills,min(refuelling_date) first_date,max(refuelling_date) last_date,
        median(litres) median_litres,quantile_cont(litres,.9) p90_litres,median(gap_days) median_gap_days,
        count(expenditure) monetary_records,countif(odometer_decreased) odometer_decreases,
        corr(gap_days,litres) gap_volume_r from f""")
    fillplot = db.sql("""select refuelling_date,litres from single_vehicle_fillups
        where refuelling_date<date '1998-10-01' order by refuelling_date""").df()
    ved_segments(a)
    a.save("observed_distances", """select powertrain,count(*) trips,count(km) with_distance,
        median(km) median_observed_km,quantile_cont(km,.95) p95_km,max(km) max_km
        from trip_context group by all""")
    a.save("rate_relationships", """select powertrain,count(*) trips,count(temp_when_rate) coobserved_temp,
        median(mean_rate) median_rate_l_h,corr(speed_when_rate,mean_rate) speed_rate_r,
        corr(temp_when_rate,mean_rate) temp_rate_r
        from trip_context where mean_rate is not null group by all""")
    a.save("segment_efficiency", """with eligible as (
        select * from trip_context where paired_km>=1 and rate_seconds>=.9*seconds
        and seconds >= .9*(select (last_offset_ms-first_offset_ms)/1000.0
            from ved_trips t where t.vehicle_id=trip_context.vehicle_id and t.trip_id=trip_context.trip_id)
    ), veh as (
        select powertrain,vehicle_id,count(*) trips,100*sum(paired_litres)/sum(paired_km) observed_l_per_100km
        from eligible group by all)
        select powertrain,count(*) vehicles,sum(trips) trips,median(observed_l_per_100km) median_l_per_100km,
            quantile_cont(observed_l_per_100km,.9) p90 from veh group by all""")
    sample = db.sql("""select powertrain,km,mean_rate,speed_when_rate from trip_context
        order by md5(vehicle_id::varchar||':'||trip_id::varchar) limit 10000""").df()
    fig, ax = plt.subplots(2,2,figsize=(12,8),layout="constrained")
    for (city,kind),g in trend.groupby(["city","fuel_type"]):
        if city in ["Delhi","Mumbai"]:
            ax[0,0].plot(g.period,g.average_inr_per_litre,label=f"{city} {kind}")
    ax[0,0].legend()
    ax[0,0].set(title="Posted pump price, monthly mean",ylabel="INR/litre")
    ax[0,1].hist(sample.km.dropna().clip(upper=sample.km.quantile(.99)),bins=40)
    ax[0,1].set(title="Observed segment distance, capped at sample p99",xlabel="km")
    for kind,g in sample.dropna(subset=["mean_rate","speed_when_rate"]).groupby("powertrain"):
        ax[1,0].scatter(g.speed_when_rate,g.mean_rate,s=6,alpha=.3,label=kind)
    ax[1,0].legend()
    ax[1,0].set(title="Trip-average co-observed rate and speed",xlabel="km/h",ylabel="L/h")
    ax[1,1].scatter(fillplot.refuelling_date,fillplot.litres,s=10)
    ax[1,1].set(title="One vehicle's recorded fills",ylabel="Litres")
    a.plot("fuel_overview",fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("categories", nargs="*")
    args = parser.parse_args()
    analyses = {"rent": rent, "groceries": groceries, "fuel": fuel}
    for category in args.categories or analyses:
        if category not in analyses:
            parser.error(f"Unknown category: {category}")
        analysis = Analysis(category)
        try:
            analyses[category](analysis)
        finally:
            analysis.db.close()
        print(category, "EDA complete",flush=True)



