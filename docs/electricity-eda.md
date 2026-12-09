# Electricity EDA for the target cities

The product comparison covers Mumbai, London, Delhi and Bengaluru. The wider acquisition registry retains previously collected research datasets.

| City | Residential data | Status |
|---|---|---|
| Mumbai | SEIL-R documents one year of 5 Hz data from residences in a single building. | The catalog lists public access with no stated license. A working publisher download and reuse terms remain to be verified. [IEEE catalog](https://ieee-pes-data-sharing.org/datasets/detail/1a8a72fb-bc65-4990-8003-ed42d9c7c2c8) |
| London | Low Carbon London has 5,566 measured meter IDs from 2011 to 2014. | Available locally. [London Datastore](https://data.london.gov.uk/dataset/smartmeter-energy-consumption-data-in-london-households-vqm0d) |
| Delhi | The IIIT-Delhi faculty housing experiment tracks 19 apartments and provides daily time series. | The public CC0 daily replication file contains 4,802 rows from 2 August 2013 to 12 May 2014, with zero duplicate apartment-days and zero missing log-kWh values in the published rows. [Harvard Dataverse](https://doi.org/10.7910/DVN/7MEXN4) |
| Bengaluru | TIDE documents a study using historical utility bills for participating households. | Public household histories remain unverified. NEEM has dashboard aggregates. A 2024–26 study reports one metered dwelling with data available from the authors on request. [NEEM](https://neemdashboard.in/introduction.php) · [Dwelling study](https://doi.org/10.1186/s42162-026-00679-w) · [TIDE study](https://tide-india.org/wp-content/uploads/2023/10/shifting-household-energy-use-bangalore-india.pdf) |

## Shared-date sample comparison

The shared window uses August 2–31, 2013, within the London training dates and before the Delhi intervention. Delhi energy comes from exponentiating the daily natural log of kWh in the replication table. London uses complete meter-days. Compute each meter's mean over available days, then take the median across meters so that meters with longer histories receive equal weight.

| Sample | Meters with eligible days | Recorded meter-days used | Median of meter mean kWh/day |
|---|---:|---:|---:|
| London trial | 5,294 | 157,032 | 6.70 |
| Delhi faculty housing | 18 | 516 | 9.28 |

The table preserves the original published cohort comparison. With the corrected London day boundary the count is 157,035 complete London meter-days and the median is 6.7039 kWh, still **6.70 kWh** to two decimal places. Delhi remains 9.28 kWh from 516 apartment-days. The samples differ in size, day coverage and dwelling selection. This shared window supports a cohort description with no seasonal or citywide inference.

## London clock investigation

The [UK Data Service trial guide](https://doc.ukdataservice.ac.uk/doc/7857/mrdoc/pdf/7857_userguide.pdf#page=4) defines the trial's timestamps as end-of-half-hour GMT. The [TU Delft reformat of the public export](https://research.tudelft.nl/en/datasets/low-carbon-london-smart-meter-data-refactored/) independently specifies GMT without summer adjustment and energy for the preceding half-hour. The [publisher catalogue](https://www.data.gov.uk/dataset/df8e55d4-c6d0-498e-abd8-f4c678766cbe/smartmeter-energy-consumption-data-in-london-households1) confirms the observation interval and source provenance. The 168-file and single-file options are publisher formats of the same release. This audit used the local official single CSV with the verified acquisition hash and did not separately obtain the 168-file archive.

Raw groups use the GMT date printed on the record. All rows in the six dates below are on the half-hour grid. The autumn 2013 repeats were identical in their source key and energy field. The comparison Sunday in March had more repeated records, and autumn 2012 had none. Distinct source keys and elapsed-hour windows agree with a fixed clock across the audited records.

| Raw GMT date | Records | Distinct meter + timestamp | Identical repeats | Meters |
|---|---:|---:|---:|---:|
| 2012-03-25 spring | 57,022 | 57,022 | 0 | 1,189 |
| 2012-10-28 autumn | 264,862 | 264,862 | 0 | 5,520 |
| 2013-03-24 ordinary | 265,350 | 259,934 | 5,416 | 5,416 |
| 2013-03-31 spring | 259,340 | 259,340 | 0 | 5,410 |
| 2013-10-20 ordinary | 248,935 | 248,935 | 0 | 5,195 |
| 2013-10-27 autumn | 254,296 | 249,109 | 5,187 | 5,194 |

The earlier code counted stamps on their printed date and compared them to UK local-day lengths. The corrected code deduplicates by the original GMT key, subtracts 30 minutes to get the measured interval's start, then assigns the date in Europe/London. A midnight end stamp belongs to the previous measured half-hour. The repeated autumn local hour represents separate GMT instants. On 31 March and 27 October 2013, respectively **5,402** and **5,176** meters now have complete local days. Observed subtotals remained at **35,539,823.306386 kWh** within 0.000002 kWh across the rebuild. London has 37,339 incomplete recorded meter-days, 115,453 excess identical records, and 5,560 blank off-grid readings. No missing values were filled. The source only supplies timestamps and energy, so meter-side reporting delays and actual bill boundaries remain unknown.

## Consumption and electricity charges

London training meter-days have median **7.71 kWh**, p99 **45.42 kWh** and maximum **331.64 kWh**. Weekend mean is **10.31 kWh** versus **9.87 kWh** on weekdays. London's daily city-mean temperature and consumption have Pearson **r = −0.89**. This pooled association includes seasonal and cohort effects. Within training, previous calendar-day and same-day previous-week associations are **0.91** and **0.86**. The daily, seasonal, hourly and household charts show dispersion that a single city average would hide.

At the trial's flat standard rate of 14.228p/kWh, the sampled 25 eligible standard meters have median daily energy use **8.58 kWh** and a corresponding median energy charge **£1.22** across 6,019 complete meter-days in January–August 2013. The 2013 time-of-use schedule has 788 high, 1,660 low and 15,072 normal half-hours. The published rates imply 67.20p, 3.99p and 11.76p respectively for one kWh. The schedule is summarized without assigning price rows to individual meter records. Total bills would need standing charges, tariff eligibility and billing dates. [Flat rate study](https://pmc.ncbi.nlm.nih.gov/articles/PMC7309066/) · [Trial tariff source](https://www.data.gov.uk/dataset/df8e55d4-c6d0-498e-abd8-f4c678766cbe/smartmeter-energy-consumption-data-in-london-households1)

London's candidate target is kWh per meter over a complete calendar month. Training ends August 2013, validation covers September–November 2013, and December 2013–February 2014 stays reserved. Counts are 64,154, 13,436 and 7,968 complete meter-months respectively before any future predictor coverage rule. The flat-rate example shows how a consumption forecast might be translated into an estimated charge when the tariff is known. Delhi needs a separate design that accounts for the intervention, missing dates and small cohort.

## Candidate variables for review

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
