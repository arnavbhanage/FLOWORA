# Part A feature preparation

This build implements a first set of candidate inputs from the [Part A evidence review](part-a-eda.md). Each dataset defines one target at the level the source actually measures. Forecast origins are the start of each target day, Monday-start week or calendar month. The tables support retrospective, rolling-origin evaluation. Operational publication and receipt times are unavailable for some sources, as described below.

| Dataset | Target | Main candidate inputs | Train / validation / test rows |
|---|---|---|---:|
| London monthly kWh | Complete local calendar-month kWh per meter | Mean and sample SD over 28 available daily totals, complete-day count, exact two-month consumption, forecast month and days | 64,154 / 13,436 / 7,968 |
| ONS monthly rent | Estimated monthly rent in GBP, four English areas | Two-month and annual exact lags, month | 496 / 24 / 48 |
| Zillow monthly asking | Monthly asking rent in USD, seven US cities | Two-month and annual exact lags, month | 861 / 42 / 84 |
| GREIX monthly asking | Asking rent in EUR/m²/month, three German cities | Two-month and annual exact lags, month | 480 / 18 / 33 |
| HDB monthly approved rent | Median approved monthly rent in SGD by flat type, with at least 20 positive records in the month | Two-month and annual exact lags, month | 260 / 30 / 65 |
| Complete Journey weekly sales | Observed retailer sales in USD for a household-week with transactions | Exact previous-week sales and basket count, four-week mean sales and basket count, pooled mean basket value, observed-week count and calendar month | 51,811 / 10,801 / 5,367 |
| WFP monthly retail price | Arithmetic mean price quote for one market and commodity in INR/kg | Three-month and annual exact lags, month | 47,346 / 120 / 200 |
| PPAC daily price | Posted INR/litre price by city and fuel | Exact prior-day and prior-week prices, weekday | 23,496 / 1,472 / 2,704 |

## How to reproduce

Run from the repository root after generating the processed Parquet inputs. The builder uses DuckDB with three threads and a 2 GB memory setting.

```powershell
python scripts/build_part_a_features.py
python -m pytest -q
```

Add category names to the command to rebuild a subset. Each dataset is under `data/processed/<category>/features/<dataset>/` and has `train.parquet`, `validation.parquet`, `test.parquet` and `manifest.json`. These paths are ignored by Git. The manifest lists the grouping keys, candidate predictor columns and target column. It records input missingness in training and validation, and exposes only date ranges and row counts for test. Load the named predictors explicitly. Dates, market IDs and other audit columns are kept for alignment and evaluation. The table keys identify separate series, with scope documented above.

## Time alignment and missingness

- **Electricity.** London keeps complete measured calendar-month targets. The 28-day window includes up to 28 calendar days and ends one day before the forecast month, leaving one full day for an assumed reporting delay. Its mean uses complete days only and the count records coverage. Standard deviation needs at least two complete days. The two-month-back value uses the exact complete month. The meter archive has no delivery timestamps. To turn kWh into a validated bill, the product still needs user-specific billing dates, tariffs, eligibility and standing charges. The Delhi cohort remains separate from London's monthly series. Mumbai and Bengaluru lack verified usable household histories.
- **Rent.** Each source, geography and contract basis remains distinct. The two-month lag leaves one full month between measurement and origin. This is a calendar buffer. The downloaded data are snapshots that may contain revisions or late registrations, so vintage and first-publication data are needed for production-style backtesting. HDB medians group approvals by flat type. The 20-record threshold defines when a segment median is scored and is unavailable as a feature for its future month. Property-level or tenant-renewal prediction needs a separate design and source.
- **Groceries.** Each history calculation uses only weeks ending by the origin, assuming retailer records are available when the week closes. The pooled historical basket average is prior observed sales divided by prior basket count. Calendar gaps stay unknown. The four-week observation count distinguishes a thin history from a high or low spend level. The target is conditional on an observed shopping week and retains retailer revenue semantics. WFP uses a separate INR/kg retail series for Rice, Wheat, Onions and Tomatoes. The three-month lag leaves two full calendar months for publication, whose vintage is unverified. WFP has 678 observed training market–commodity series and 20 in each later split. A later evaluation should quantify that coverage change and avoid interpreting pooled scores as stable national coverage.
- **Fuel.** Published PPAC prices are assumed known by the end of the posted date. The source archive has no intraday release history. These tables forecast posted price and do not estimate a refuelling bill. Vehicle telemetry and the single-vehicle fill log are unsuitable as complete expenditure series. A spending target needs recorded purchase dates, litres and paid amounts for the same vehicle or household.

Inputs with unavailable history remain null. Counts are zero where an observation search finds no records. Predictor averages summarize observed history, and target values come from processed measurements or stated eligible aggregation. No global imputation, scaling or encoding has been fitted. An imputation experiment can fit training-only values inside each future evaluation fold. No observed future weather, future promotions, contemporaneous target-period totals or downstream financial outcomes enter the inputs.

## Split rules

[The split configuration](../configs/part-a-features.toml) defines origin dates. Each label ends within its partition, with an exclusive period end. London uses validation September–November 2013 and reserves December onward. The final complete London target is January 2014 because the source ends before February can qualify. Rent validation is May–October 2025 and the holdout begins November 2025. WFP and PPAC validate July–December 2025 and reserve 2026. Complete Journey validates from 2 October 2017 through the week of 20 November and reserves complete December weeks starting 4 December. The week starting 27 November crosses the exploratory cutoff, so all 1,322 rows for that week are excluded as targets. Past observations from that week can still enter histories when available. Weeks that straddle the start or end of the retailer archive are excluded.

Each prediction uses history as of its own origin. In a rolling-origin test that can include previously observed test-period history. A fixed-origin, multi-step comparison would need a different input plan. Only structural and coverage checks were run on test. Later model selection and fitted transformations belong in training and validation. The builder validates unique entity-period keys, finite labels and a source date strictly before the history cutoff.

## Review notebooks

- [Electricity](../notebooks/electricity/03_feature_engineering.ipynb)
- [Rent](../notebooks/rent/03_feature_engineering.ipynb)
- [Groceries](../notebooks/groceries/03_feature_engineering.ipynb)
- [Fuel](../notebooks/fuel/03_feature_engineering.ipynb)
