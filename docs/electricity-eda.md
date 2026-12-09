# Electricity EDA for the target cities

The product comparison covers Mumbai, London, Delhi and Bengaluru. The wider acquisition registry retains previously collected research datasets.

| City | Residential data | Status |
|---|---|---|
| Mumbai | SEIL-R documents one year of 5 Hz data from residences in a single building. | The catalog lists public access with no stated license. A working publisher download and reuse terms remain to be verified. [IEEE catalog](https://ieee-pes-data-sharing.org/datasets/detail/1a8a72fb-bc65-4990-8003-ed42d9c7c2c8) |
| London | Low Carbon London has 5,566 measured meter IDs from 2011 to 2014. | Available locally. [London Datastore](https://data.london.gov.uk/dataset/smartmeter-energy-consumption-data-in-london-households-vqm0d) |
| Delhi | The IIIT-Delhi faculty housing experiment tracks 19 apartments and provides daily time series. | The public CC0 daily replication file contains 4,802 rows from 2 August 2013 to 12 May 2014, with zero duplicate apartment-days and zero missing log-kWh values in the published rows. [Harvard Dataverse](https://doi.org/10.7910/DVN/7MEXN4) |
| Bengaluru | TIDE documents a study using historical utility bills for participating households. | Public household-level longitudinal data are still unverified. [TIDE study](https://tide-india.org/wp-content/uploads/2023/10/shifting-household-energy-use-bangalore-india.pdf) |

## Shared-date sample comparison

The shared window uses August 2–31, 2013, within the London training dates and before the Delhi intervention. Delhi energy comes from exponentiating the daily natural log of kWh in the replication table. London uses complete meter-days. Compute each meter's mean over available days, then take the median across meters so that meters with longer histories receive equal weight.

| Sample | Meters with eligible days | Recorded meter-days used | Median of meter mean kWh/day |
|---|---:|---:|---:|
| London trial | 5,294 | 157,032 | 6.70 |
| Delhi faculty housing | 18 | 516 | 9.28 |

Coverage per meter ranged from 1 to 30 days in London and 24 to 30 in Delhi. The comparison describes the observed cohorts for one month. The small Delhi sample, building selection and unequal coverage limit citywide or seasonal conclusions. Missing dates stay missing. Mumbai and Bengaluru have no measured values in this table.

## London audit and forecast proposal

The audit found 63,829 incomplete recorded meter-days, 115,453 excess identical interval rows and 5,560 blank readings. Reaggregating the daily series reproduced the weekly and monthly outputs within 0.000001 kWh. The calendar coverage check still requires a source clock audit. On 31 March 2013, 5,399 meters have 48 distinct timestamps where the pipeline expects 46.

Within London's training history, mean daily use was 7.98 kWh in August and 12.67 in January. The correlation of city-date means with observed mean temperature was −0.89, and the pooled association with the previous day's kWh was 0.91. These are descriptive associations.

The proposed target is future measured kWh per meter, using a complete calendar month as a billing-period proxy. London training ends in August 2013, validation spans September–November 2013, and test spans December 2013–February 2014. Those periods have 54,664, 9,174 and 7,965 complete meter-months before imposing predictor coverage requirements. Use rolling validation and score dates in their assigned partitions. Delhi needs a separate design that accounts for the intervention, missing dates and small cohort.

## Proposed features for review

All trailing windows end strictly before the origin and use available readings from the same site and meter. Apply any actual reporting delay at inference. Averages below use only observations available by that origin. Keep the count of contributing days. Leave missing history null for the first experiment. A later optional mean fill must use training data available as of the origin, preserve a missingness flag, and be refit inside each validation fold.

| Proposed feature and source | Calculation and horizon | Reason and expected relationship | Availability, missingness and leakage control |
|---|---|---|---|
| Previous day and prior-week same day, meter daily | Exact calendar offsets of 1 and 7 days for daily forecasts | Persistence and weekly routines suggest positive association | Join by date. A missing date stays null. Shifting rows across gaps changes the horizon. |
| Previous period kWh, meter weekly or monthly | Previous complete calendar week or month for matching horizon | Prior demand level should predict future demand | Use exact adjacent period and complete labels only. Null when unavailable. |
| Recent daily mean, meter daily | Mean of complete kWh over the preceding 28 calendar days, for weekly and monthly targets | Recent household load should track period energy after accounting for length | Exclude target dates. Report valid-day count and retain null for no history. |
| Recent daily standard deviation, meter daily | Sample SD over the same 28 days, all horizons | High variability may imply wider forecast intervals | Requires two complete days. Leave null otherwise. |
| Historical coverage, meter daily | Number of complete days in the trailing 28 divided by 28, all horizons | Lower coverage reduces reliability. The direction of the effect on consumption is unknown. | Absent historical dates contribute zero to the count. Future target completeness is unavailable at origin. |
| Period length and calendar, source dates | Length in days and starting month for monthly and weekly forecasts. Weekday for daily forecasts. | More days generally imply higher total demand. Seasonal direction varies by site. | Known at origin. Avoid redundant month and season indicators in the first comparison. |
| Trailing temperature, site weather | Prior seven-day mean of published daily temperatures, all horizons | Recent weather can capture persistent heating or cooling demand | Use only if publication time is verified. Null for missing history. Never use target-period reanalysis. |

Defer trend, extrema and degree-day features until comparison against the smaller set. A single extreme may dominate a rolling maximum. Degree-day thresholds require local justification and historical weather available at forecast time. Use meter IDs only for grouping and evaluation. Reject future realized kWh, future weather, target-period coverage, centered windows and whole-history household means.

## Reproduction

From the repository root, fetch the 404 KB publisher file into the ignored interim directory and run the EDA with the existing data dependencies and Matplotlib.

```powershell
New-Item -ItemType Directory -Force data/interim/electricity | Out-Null
Invoke-WebRequest 'https://dataverse.harvard.edu/api/access/datafile/3055606' -OutFile data/interim/electricity/delhi_Table_6_4_Final.tab
python scripts/electricity_eda.py
```

The [notebook](../notebooks/electricity/02_eda.ipynb) reads the shared-date comparison, London plots and source audit from `artifacts/metrics/electricity_eda/`. The Delhi audit records the hash of the publisher file.
