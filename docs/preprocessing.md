# FLOWORA preprocessing

Run from the project root with the dependencies in scripts/requirements-data.txt.

    python scripts/preprocess.py
    python -m pytest -q

Category arguments rerun selected stages. Outputs go to ignored Parquet files under data/processed. SQL processing uses CPU, three DuckDB threads and a 2 GB DuckDB memory setting. This setting is not a measurement of total process memory. London uses temporary meter partitions. VED reads one weekly file at a time. The ingestion inventory and original profiles document exact source sizes and schemas. Per-category JSON reports document output sizes, row and column counts and missingness.

## Electricity

London dates use source wall time and CEEW dates use Indian local time. The energy measure is interval kWh. Repeated identical readings are collapsed. Conflicting values at the same slot remain flagged and do not enter sums. London autumn clock changes can produce legitimate repeated local timestamps, so the pipeline withholds those daily targets without attempting offset reconstruction. Blank values and absent slots on recorded days have different indicators. Weekly and monthly output includes recorded-day counts, which exposes entirely missing days within represented periods. It does not generate rows for wholly absent periods. Daily weather is matched by location and date for retrospective inspection. Contemporaneous observations require forecast-time availability checks before use as features.

No values were imputed. A future forecasting pipeline can fit slot-level medians on a training window for meters with enough history. A median is less sensitive to genuine spikes than a mean. Short interpolation requires measured readings on both sides, which makes it suitable for retrospective quality checks with a separate flag. Here incomplete targets remain null. Observed partial totals stay available for diagnostics. Tariff schedules stay as reference sources pending a validated effective-date and eligibility model.

## Rent

Singapore approvals and Seoul contracts are separate property datasets. Singapore repeated public rows are flagged because their public fields cannot establish whether two leases are the same. Seoul preserves original amounts and converts units of 10,000 KRW into KRW. Zero monthly rent can occur in deposit-based contracts. Zillow and GREIX preserve asking rents, and ONS and Statistics Canada retain published area boundaries and source-specific measures. Rent amounts are never filled. The existing [50-city register](rent-coverage.md) identifies lower-frequency and proxy coverage. Remaining source-specific work includes harmonizing Hong Kong and Zurich tables, Japan survey sheets, Eurostat, ABS indices, the undated Mumbai snapshot and published rent reports. The current outputs do not constitute a harmonized panel for all 50 cities.

## Groceries

Complete Journey keeps recorded quantities, sales and discounts. Signed observations are preserved and flagged for follow-up, since they may reflect refunds or corrections. Household daily, Monday-start weekly and calendar monthly totals use observed transactions. An absent period has unknown coverage. Category-level spending requires verified product lookup data. The other grocery reference datasets remain in the acquisition inventory. WFP retains original commodity and market identifiers and separates retail and wholesale quotes, units and currencies. Monthly means summarize available quotes. Regional medians summarize reported quotes without implying a representative market basket. No missing price was forward-filled. The two grocery sources remain independent.

## Fuel

PPAC preserves separate daily city-fuel series and summarizes weekly and monthly prices with observed day counts and the last available price. VED trip, daily, weekly and monthly outputs describe observed telemetry only. Vehicle powertrains come from static metadata. Speed, RPM, negative fuel rates and repeated offsets have diagnostic counts. Fuel litres are deferred because sparse measurements and repeated offsets require a defensible integration policy. Fillups converts US gallons to litres and miles to kilometres, checks odometer order and preserves unspecified fill type and cost as unknown.

## Validation and limitations

The focused tests cover genuine zero values, missing readings, repeated rows, conflicts and London clock transitions. Genuine extreme observations are retained. No models were trained and no commits were made. Full outlier visualization, training-window imputation, billing-period matching, and harmonization of the remaining reference datasets are pending.

### Observed results

| Output | Rows | Notes |
|---|---:|---|
| London daily | 3,510,433 | 3,446,604 complete meter-days, 5,560 blank slots, 688,924 absent slots on recorded days with resolved coverage, 115,453 excess identical rows. |
| Mathura daily | 16,491 | 16,382 complete meter-days, 16,886 absent slots on recorded days. |
| Bareilly daily | 28,119 | 28,113 complete meter-days, 1,485 absent slots on recorded days. |
| HDB approvals | 218,650 | Repeated public rows preserved and flagged. |
| Seoul contracts | 1,220,346 | Registered rent and deposit values preserved. |
| Complete Journey monthly | 24,449 | Household-months with recorded purchases. |
| WFP prices | 216,151 | Market, commodity, unit and price type retained. |
| PPAC daily | 27,672 | Unique city, fuel and date observations. |
| VED trips | 32,552 | Observed trip starts, with fuel litres left null. |

No conflicting meter slots or invalid numeric readings were found in the processed electricity aggregation. London autumn days carry an explicit ambiguity flag. The full electricity run took 159.48 seconds. A Windows process check sampled a peak working set of 2,149,457,920 bytes while that process was active. Final per-category peak memory was not measured.
