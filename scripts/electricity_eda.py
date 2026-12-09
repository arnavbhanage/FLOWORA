"""Electricity EDA. Run from any directory with python scripts/electricity_eda.py."""
from pathlib import Path
import hashlib
import json
from io import BytesIO

import duckdb
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data/raw/electricity"
DATA = ROOT / "data/processed/electricity"
OUT = ROOT / "artifacts/metrics/electricity_eda"
# First validation and first test dates. EDA only examines consumption before validation.
CUTS = {"london": ("2013-09-01", "2013-12-01")}
DELHI_FILE = ROOT / "data/interim/electricity/delhi_Table_6_4_Final.tab"


def verify_inputs():
    profiles = ROOT / "docs/profiles"
    london = json.loads((ROOT / "docs/london-profile.json").read_text())
    files = {RAW / london["file"]: london}
    for name in ("london_weather.csv", "Tariffs.xlsx"):
        files[RAW / name] = json.loads((profiles / (name + ".json")).read_text())
    for path, info in files.items():
        with path.open("rb") as stream:
            assert hashlib.file_digest(stream, "sha256").hexdigest() == info["sha256"], path
    return len(files)


def explore(city, db):
    folder = OUT / city
    folder.mkdir(parents=True, exist_ok=True)
    def save(name, sql):
        frame = db.sql(sql).df()
        frame.to_csv(folder / (name + ".csv"), index=False)
        return frame
    for freq in ("daily", "week", "month", "weather"):
        db.read_parquet(str(DATA / f"{city}_{freq}.parquet")).create_view(freq, replace=True)
    start, test = CUTS[city]
    db.execute(f"create or replace temp view history as select * from daily where day < date '{start}'")
    save("audit", """select min(day) first_day, max(day) last_day, count(*) recorded_days,
         count(distinct meter_id) meters, count(*)-count(distinct (meter_id,day)) duplicate_keys,
         count(*) filter(where complete_day != (daily_kwh is not null)
           or (complete_day and daily_kwh is distinct from observed_kwh)) invalid_targets,
         count(*) filter(where not complete_day) incomplete, sum(blank_slots) blank_slots,
         sum(conflicting_slots) conflicts, sum(invalid_slots) invalid_slots,
         sum(excess_identical_rows) extra_rows, sum(ambiguous_clock_day::int) ambiguous,
         sum(off_grid_slots) off_grid_slots, sum(observed_kwh) observed_kwh,
         count(*) filter(where "temperature_2m_mean (°C)" is null) missing_temp from daily""")
    save("local_clock_days", """select day,expected_intervals,count(*) recorded_meters,
        count(daily_kwh) complete_meters from daily where expected_intervals<>48
        group by all order by day""")
    for freq in ("week", "month"):
        save(freq + "_audit", f"""with recalculated as (
            select meter_id,date_trunc('{freq}', day)::date period,count(*) AS n_days,
            count(daily_kwh) good,sum(daily_kwh) kwh from daily group by all)
            select count(*) compared,count(*) filter(where r.n_days is distinct from p.recorded_days
            or r.good is distinct from p.complete_days or p.period is null or r.period is null
            or (p.period_kwh is not null) != (r.good=date_diff('day',r.period,r.period+interval 1 {freq}))
            or abs(p.period_kwh-r.kwh)>0.000001) mismatches
            from recalculated r full join {freq} p using(meter_id,period)""")
        save(freq + "_coverage", f"""select case when period >= date '{test}' then 'test'
            when period >= date '{start}' and period+interval 1 {freq} <= date '{test}' then 'validation'
            when period+interval 1 {freq} <= date '{start}' then 'train' else 'crosses_boundary' end AS split_name,
            count(*) recorded, count(period_kwh) complete from {freq} group by all""")
    save("distribution", """select count(daily_kwh) complete, median(daily_kwh) median_kwh,
        quantile_cont(daily_kwh,0.99) p99, max(daily_kwh) maximum, countif(daily_kwh=0) zero_days,
        avg(daily_kwh) filter(where isodow(day)<6) weekday_mean,
        avg(daily_kwh) filter(where isodow(day)>=6) weekend_mean from history""")
    save("extremes", """select meter_id, day, daily_kwh from history where complete_day
        order by daily_kwh desc,meter_id,day limit 10""")
    days = save("days", """select day,avg(daily_kwh) kwh, count(daily_kwh) meters,
        max("temperature_2m_mean (°C)") temp from history group by day order by day""")
    hh = db.sql("""select avg(daily_kwh) mean_kwh, stddev_samp(daily_kwh) sd_kwh
        from history group by meter_id having count(daily_kwh)>=2""").df()
    hh.describe().to_csv(folder / "household_summary.csv")
    seasonal = save("seasonality", """select month(day) AS month,avg(daily_kwh) kwh,
        count(daily_kwh) meter_days from history group by all order by month""")
    # Pair exact calendar lags for diagnostics inside training only.
    save("lag_associations", """select corr(a.daily_kwh,b.daily_kwh) prior_day_r,
        count(b.daily_kwh) paired_days,corr(a.daily_kwh,c.daily_kwh) prior_week_r,
        count(c.daily_kwh) paired_weeks from history a left join history b on a.meter_id=b.meter_id
        and b.day=a.day-1 left join history c on a.meter_id=c.meter_id and c.day=a.day-7
        where a.complete_day""")
    fig, ax = plt.subplots(2, 3, figsize=(15,8),layout="constrained")
    days.plot(x="day",y="kwh",ax=ax[0,0],legend=False,title="Mean complete meter-day (kWh)")
    seasonal.plot.bar(x="month",y="kwh",ax=ax[0,1],legend=False,title="Mean daily kWh by calendar month")
    ax[0,2].hist(hh.mean_kwh, bins=35)
    ax[0,2].set(title="Meter means",xlabel="Daily kWh",ylabel="Meters")
    ax[1,0].scatter(days.temp,days.kwh,s=6,alpha=.5)
    ax[1,0].set(xlabel="Daily mean temperature (°C)",ylabel="Mean complete meter-day (kWh)")
    corr = days[["kwh","temp","meters"]].corr()
    corr.to_csv(folder / "city_day_correlations.csv")
    ax[1,1].imshow(corr,vmin=-1,vmax=1,cmap="coolwarm")
    for i in range(3):
        for j in range(3):
            ax[1,1].text(j,i,f"{corr.iloc[i,j]:.2f}",ha="center",va="center")
    ax[1,1].set(xticks=range(3),xticklabels=corr.columns,yticks=range(3),yticklabels=corr.columns,title="Across city dates")
    for freq in ("week","month"):
        table = save(freq + "_trend", f"""select period, avg(period_kwh) mean_kwh,count(period_kwh) meters,
            avg(period_kwh/expected_days) per_day from {freq} where period + interval 1 {freq} <= date '{start}'
            group by period order by period""")
        ax[1,2].plot(table.period,table.per_day,label=freq)
    ax[1,2].legend()
    ax[1,2].set_title("Complete periods (kWh/day)")
    fig.autofmt_xdate()
    fig.suptitle(city.title() + " | training history")
    fig.savefig(folder / "overview.png",dpi=120)
    plt.close(fig)
    # Choose up to 32 meters deterministically; join only complete training days.
    db.execute("""create or replace temp table eligible as select meter_id,day,daily_kwh from history
        where complete_day and meter_id in (select meter_id from history where complete_day group by meter_id
        order by md5(meter_id),meter_id limit 32)""")
    source = str(RAW / "CC_LCL-FullData.csv").replace("'", "''")
    db.execute(f"""create or replace temp view intervals as
        select LCLid meter_id, stdorToU cohort, cast(DateTime as timestamp) ts,
               try_cast("KWH/hh (per half hour)" as double) kwh
        from read_csv('{source}', all_varchar=true, nullstr='Null')""")
    db.execute("""create or replace temp table sample_slots as
        select distinct s.meter_id,s.cohort,s.ts,s.kwh,e.day,
            s.ts - interval 30 minute as start_gmt
        from intervals s join eligible e on s.meter_id=e.meter_id
          and timezone('Europe/London',timezone('UTC',s.ts-interval 30 minute))::date=e.day""")
    hourly = save("hourly", """with hours as (
        select meter_id,date_trunc('hour',start_gmt) hour_gmt,sum(kwh) kwh from sample_slots group by all
        having count(*)=2)
        , local_hours as (select timezone('Europe/London',timezone('UTC',hour_gmt)) t,kwh from hours)
        select isodow(t) weekday,hour(t) AS hour,avg(kwh) mean_kwh,count(*) meter_hours from local_hours group by all""")
    tariffs = pd.read_excel(RAW / "Tariffs.xlsx", sheet_name=0)
    tariffs["Tariff"] = tariffs["Tariff"].str.strip()
    db.register("tariff_schedule", tariffs)
    save("tariff_rates", """select Tariff,count(*) schedule_slots,
      case Tariff when 'High' then 67.20 when 'Low' then 3.99 when 'Normal' then 11.76 end pence_per_kwh
      from tariff_schedule group by Tariff order by Tariff""")
    save("flat_charge", """with meter_days as (
        select meter_id,day,sum(kwh) kwh from sample_slots where cohort='Std'
        and day>=date '2013-01-01' group by all)
        select count(distinct meter_id) sample_meters,count(*) complete_meter_days,
        median(kwh) median_daily_kwh, median(kwh)*.14228 median_daily_energy_gbp,
        quantile_cont(kwh,.9)*.14228 p90_daily_energy_gbp from meter_days""")
    fig, ax = plt.subplots(figsize=(9,3),layout="constrained")
    matrix = hourly.pivot(index="weekday",columns="hour",values="mean_kwh").sort_index()
    im = ax.imshow(matrix,aspect="auto")
    ax.set(xlabel="Local hour",ylabel="Monday to Sunday",yticks=range(7),yticklabels=range(1,8),
           title=city.title()+" | complete meter-hours in training sample")
    fig.colorbar(im,label="Mean kWh per hour")
    fig.savefig(folder/"hours.png",dpi=130)
    plt.close(fig)


def compare_august(db):
    """Compare shared pre-validation dates and keep one mean per observed home."""
    OUT.mkdir(parents=True, exist_ok=True)
    payload = DELHI_FILE.read_bytes()
    daily = pd.read_csv(BytesIO(payload), sep="\t", na_values=["."])
    daily["day"] = pd.to_datetime(daily["timestamp"]).dt.normalize()
    metrics = {"rows": len(daily), "apartments": daily.apt.nunique(),
               "first_day": str(daily.day.min().date()), "last_day": str(daily.day.max().date()),
               "missing_log_kwh": int(daily.lnenergy.isna().sum()),
               "duplicate_keys": int(daily.duplicated(["apt", "day"]).sum()),
               "source_sha256": hashlib.sha256(payload).hexdigest()}
    if metrics["duplicate_keys"]:
        raise ValueError("Delhi daily table has repeated apartment dates")
    (OUT / "delhi_source.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    delhi = daily.loc[(daily.post == 0) & (daily.day >= "2013-08-01")
                      & (daily.day < "2013-09-01") & daily.lnenergy.notna(),
                      ["apt", "day", "lnenergy"]]
    db.register("delhi_august", delhi)
    result = db.sql("""with samples as (
        select 'Delhi' city, apt::varchar meter_id, day::date AS "day", exp(lnenergy) kwh
        from delhi_august
        union all
        select 'London', meter_id, day, daily_kwh from daily
        where complete_day and day in (select day::date from delhi_august)
    ), homes as (
        select city,meter_id,avg(kwh) mean_kwh,count(*) observed_days
        from samples group by all
    )
    select city,count(*) homes,sum(observed_days)::bigint meter_days,
           min(observed_days) min_days,max(observed_days) max_days,
           median(mean_kwh) median_home_mean_kwh
    from homes group by city order by city""").df()
    result.to_csv(OUT / "august_2013_local_day_comparison.csv", index=False)


if __name__ == "__main__":
    print("Verified electricity input hashes:", verify_inputs(), flush=True)
    db = duckdb.connect(config={"threads":3,"memory_limit":"2GB"})
    for city in CUTS:
        explore(city, db)
        print(city, flush=True)
    compare_august(db)

