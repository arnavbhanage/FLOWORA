# FLOWORA preprocessing

Run from the project root with the dependencies in scripts/requirements-data.txt.

    python scripts/preprocess.py
    python -m pytest -q

Category arguments rerun selected stages. Outputs go to ignored Parquet files under data/processed. SQL processing uses CPU, three DuckDB threads and a 2 GB DuckDB memory setting. This setting is not a measurement of total process memory. London uses temporary meter partitions. VED reads one weekly file at a time. The ingestion inventory and original profiles document exact source sizes and schemas. Per-category JSON reports document output sizes, row and column counts and missingness.

## Electricity

London timestamps are recorded in GMT at the end of each half-hour. For local calendar analysis, subtract 30 minutes, interpret the start as UTC, then convert it to Europe/London before assigning its date. Compute expected coverage from elapsed time between local midnights. This gives 46 half-hours in spring and 50 in autumn, including the two distinct UTC intervals for each repeated local half-hour. Group duplicates on the original meter and timestamp. London off-grid timestamps remain counted as diagnostics and cannot replace an expected slot. CEEW continues to use source dates in Indian local time. Conflicting readings are flagged and do not enter observed sums. Incomplete days keep their observed subtotal and have no daily target. Weekly and monthly output tracks absent days within represented periods. See the [London clock investigation](electricity-eda.md) for source documentation and measured checks.

No values were imputed. A future forecasting pipeline can fit slot-level medians on a training window for meters with enough history. A median is less sensitive to genuine spikes than a mean. Short interpolation requires measured readings on both sides, which makes it suitable for retrospective quality checks with a separate flag. Here incomplete targets remain null. Observed partial totals stay available for diagnostics. Tariff schedules stay as reference sources pending a validated effective-date and eligibility model.

## Rent

Singapore approvals and Seoul contracts are separate property datasets. Singapore repeated public rows are flagged because their public fields cannot establish whether two leases are the same. Seoul preserves original amounts and converts units of 10,000 KRW into KRW. Zero monthly rent can occur in deposit-based contracts. Zillow and GREIX preserve asking rents, and ONS and Statistics Canada retain published area boundaries and source-specific measures. Rent amounts are never filled. The existing [50-city register](rent-coverage.md) identifies lower-frequency and proxy coverage. Remaining source-specific work includes harmonizing Hong Kong and Zurich tables, Japan survey sheets, Eurostat, ABS indices, the undated Mumbai snapshot and published rent reports. The current outputs do not constitute a harmonized panel for all 50 cities.

## Groceries

Complete Journey keeps recorded quantities, sales and discounts. Signed observations are preserved and flagged for follow-up, since they may reflect refunds or corrections. Household daily, Monday-start weekly and calendar monthly totals use observed transactions. An absent period has unknown coverage. Category-level spending requires verified product lookup data. The other grocery reference datasets remain in the acquisition inventory. WFP retains original commodity and market identifiers and separates retail and wholesale quotes, units and currencies. Monthly means summarize available quotes. Regional medians summarize reported quotes without implying a representative market basket. No missing price was forward-filled. The two grocery sources remain independent.

## Fuel

PPAC preserves separate daily city-fuel series and summarizes weekly and monthly prices with observed day counts and the last available price. VED trip, daily, weekly and monthly outputs describe observed telemetry only. Vehicle powertrains come from static metadata. The PHEV/EV workbook calls the field EngineType, now mapped to the same field as Vehicle Type in the ICE/HEV workbook. Speed, RPM, negative fuel rates and repeated offsets have diagnostic counts. Fuel litres are deferred because sparse measurements and repeated offsets require a defensible integration policy. Fillups converts US gallons to litres and miles to kilometres, checks odometer order and preserves unspecified fill type and cost as unknown.

## Validation and limitations

The focused tests cover genuine zero values, missing readings, repeated rows, conflicts and London clock transitions. Genuine extreme observations are retained. No models were trained and no commits were made. Full outlier visualization, training-window imputation, billing-period matching, and harmonization of the remaining reference datasets are pending.

### Observed results

| Output | Rows | Notes |
|---|---:|---|
| London daily | 3,503,190 | 3,465,851 complete meter-days, 5,560 blank slots, 349,905 absent slots on recorded days, 115,453 excess identical rows. |
| Mathura daily | 16,491 | 16,382 complete meter-days, 16,886 absent slots on recorded days. |
| Bareilly daily | 28,119 | 28,113 complete meter-days, 1,485 absent slots on recorded days. |
| HDB approvals | 218,650 | Repeated public rows preserved and flagged. |
| Seoul contracts | 1,220,346 | Registered rent and deposit values preserved. |
| Complete Journey monthly | 24,449 | Household-months with recorded purchases. |
| WFP prices | 216,151 | Market, commodity, unit and price type retained. |
| PPAC daily | 27,672 | Unique city, fuel and date observations. |
| VED trips | 32,552 | Observed trip starts, with fuel litres left null. |

The rebuilt London outputs preserve 35,539,823.306386 kWh in observed subtotals. There are 5,560 off-grid timestamp keys. The measured full electricity run took 189.36 seconds. Peak process memory was not measured. The preprocessing JSON includes raw transition-date counts and local-date aggregate diagnostics are available from the EDA script.
