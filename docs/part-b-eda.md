# Part B maintenance expenditure

11 December 2026. Of the three sources, the American Housing Survey comes closest to the intended personal finance question. It asks owners about routine upkeep in a typical year. Cincinnati supplies dated workshop costs and the Open Repair Alliance supplies repair outcomes. None of the three records a complete stream of dated personal maintenance payments for Mumbai, London, Delhi or Bengaluru.

## Data acquired

Each entry describes an original publisher CSV. File sizes refer to the extracted or downloaded bytes. The housing waves use survey years because there is no transaction date for the reported amount. The [manifest](profiles/part-b-sources.csv) contains download URLs, exact file members and SHA-256 hashes.

| Source | Coverage of original | Rows | Columns | Bytes |
|---|---|---:|---:|---:|
| Cincinnati fleet work orders | Cincinnati, Ohio. Orders opened 1 Jan 2008–9 Aug 2023 | 332,420 | 37 | 144,097,904 |
| AHS national v1.1 | US, 2019 wave | 63,185 | 1,088 | 439,212,414 |
| AHS national v1.0 | US, 2021 wave | 64,141 | 1,078 | 444,306,786 |
| AHS national v1.1 | US, 2023 wave | 55,669 | 1,180 | 410,231,472 |
| Open Repair Alliance electrical and electronic equipment | International community repair events, 12 Jun 2012–31 Jul 2026 | 416,282 | 14 | 80,391,622 |

- **Automotive.** The City of Cincinnati Fleet Services Division publishes the work-order export. Its catalogue metadata lists Public Domain. A current catalogue timestamp can accompany historical work orders. Use the observed dates in the file. [City dataset and source metadata](https://data.cincinnati-oh.gov/api/views/2a8x-bxjm)
- **Household.** The US Census Bureau and HUD publish anonymised public-use survey files for analysis and custom tabulations. Cite the survey and wave when reusing the data. The national files include housing-unit identifiers, weights and protected or top-coded public values. The publisher’s value labels identify the different upper categories across waves. [AHS public-use files](https://www.census.gov/programs-surveys/ahs/data/2023/ahs-2023-public-use-file--puf-/ahs-2023-national-public-use-file--puf-.html) · [2019 release files](https://www2.census.gov/programs-surveys/ahs/2019/) · [2021 release files](https://www2.census.gov/programs-surveys/ahs/2021/) · [2023 release files](https://www2.census.gov/programs-surveys/ahs/2023/) · [Census reuse and citation](https://www.census.gov/about/policies/citation.html)
- **Appliance.** Open Repair Alliance and its contributing repair groups, October 2026 release. The source and the filtered appliance table are available under CC BY-SA 4.0. FLOWORA selected 13 classes, omitted unused fields and parsed age and date. Preserve this attribution, the licence and the description of changes when sharing the adapted table. [Publisher and release](https://openrepair.org/open-data/downloads/) · [Licence](https://creativecommons.org/licenses/by-sa/4.0/) · [Pinned data and schema](https://github.com/openrepair/data/tree/d1b2ab5a7b05c96645f5d4afec7951fc912639e1)

## Cohort construction and checks

| Processed CSV | Rows × columns | Key | Coverage and quality |
|---|---:|---|---|
| `automotive/light_car_orders.csv` | 61,552 × 6 | Work order | 3,518 asset IDs, opened 2 Jan 2008–7 Aug 2023. Of 61,838 orders at the Light Car Shop, 61,664 had closed status. Removed 112 with missing or reversed dates. All retained fields are present. |
| `household/metro_owner_maintenance.csv` | 22,774 × 8 | Housing unit and survey wave | 8,042, 7,763 and 6,969 occupied-owner interviews in 2019, 2021 and 2023. Selected named metro areas for Boston, Chicago, Los Angeles, Miami, New York, San Francisco and Seattle. 2,765 spending values are missing. Other retained fields are complete. |
| `appliance/appliance_attempts.csv` | 192,403 × 8 | Repair attempt | 13 appliance classes, 33 countries, 20 Jun 2012–31 Jul 2026. Age is missing on 126,511 attempts. All other retained fields are present. |

All five source CSVs have complete, unique primary IDs within each file. Every processed key is complete and unique. Raw IDs stay within their source. The preprocessing notebooks show field types, blank counts and cohort filters. Census negative missing-value codes become blanks with a reason. Genuine zero amounts, top-coded amounts and the five signed fleet adjustments remain distinguishable.

## Findings and their financial meaning

**Automotive.** Of 56,201 orders closed before 2022, five had negative costs. Among the other orders, a repair had a median cost of **$185.91** and a 90th percentile of **$1,152.49** (42,301 orders). Preventive maintenance had a median of **$103.61** and a 90th percentile of **$235.89** (13,895 orders). The large repair tail matters for budgeting even when medians look close. The median gap between successive distinct shop days for the same asset was 51 days, with a middle half of 14–148 days. Service at other shops, mileage exposure and fleet entry or retirement are missing. Workshop-specific recurrence and cost are measurable. Private repair timing and retail prices need household evidence. [Preprocessing](../notebooks/automotive/01_preprocessing.ipynb) · [EDA and plots](../notebooks/automotive/02_eda.ipynb)

**Household.** The sample median for typical annual maintenance rose from **$602.50** in 2019 to **$780** in 2021. The denominators were 7,038 and 6,823 available responses, including 926 and 892 zeros. The corresponding survey-weighted respondent means were $1,298.22 and $1,484.80. These descriptive values pool the selected metros and omit missing responses. Among 4,768 housing units reporting both amounts, the median paired change was only **$13** and the rank correlation was **0.377**. Differences in composition matter when interpreting wave medians. Inflation, top coding and respondent changes also limit interpretation. The data support a typical-year owner budget. They provide no dated household repair events or monthly seasonality. [Preprocessing](../notebooks/household/01_preprocessing.ipynb) · [EDA and plots](../notebooks/household/02_eda.ipynb)

**Appliance.** Of 116,769 development-period attempts, **61,820 (52.94%)** were recorded as fixed. The denominator includes 3,882 unknown outcomes. Sewing machines were fixed in 69.38% of 9,560 attempts and kettles in 42.73% of 5,638. Age was missing in 65.71% of attempts, and three providers supplied no ages. A notebook sensitivity check fills blanks with the class mean using only the development sample. After omitting 21 ages over 100 years for this check, the age standard deviation falls from 11.52 to 7.81 years. Using those filled values as facts would understate variation. The source supports repair-outcome analysis conditional on attendance. An attempt ID cannot connect repeat failures of an appliance, and no field measures spending. [Preprocessing](../notebooks/appliance/01_preprocessing.ipynb) · [EDA and plots](../notebooks/appliance/02_eda.ipynb)

## Candidate variables for review

| Candidate and available evidence | When it could be known | Decision or limitation |
|---|---|---|
| Fleet job type. Repair p90 exceeded preventive p90 by $916.60. | At booking if the intended service was recorded then. | Review for conditional fleet cost. Verify that the final job code was known at booking. |
| Prior fleet service date. 46,611 within-asset gaps had a median of 51 days. | After an earlier visit has been logged. | Investigate recurrence once fleet exposure and other-shop service are available. Gaps alone do not establish predictive accuracy. |
| Prior typical-year home upkeep. Paired-unit rank correlation was 0.377. | Following the prior interview or a user’s earlier report. | Review for owner budgeting. Link dwellings only within AHS. Verify resident continuity for personal use. |
| Building vintage. In 2021, pre-1980 homes had median upkeep of $887 versus $592.50 for later construction. | Before a repair if the build era is known. | Review as context. Property condition, size, metro and wave composition could contribute. |
| Appliance class. Fixed share varied from 42.73% for kettles to 69.38% for sewing machines. | At intake. | Review for outcome analysis only. Cost differences require linked paid amounts. |
| Appliance age. Only 40,039 development attempts reported it. | At intake if the owner can supply it. | Investigate coverage and improbable values first. Provider-specific missingness limits interpretation. |
| Final order cost, labour and parts totals, closing date, final appliance outcome. | During or after work. | Exclude as predictors for a forecast issued before service. They can define retrospective outcomes or quality filters. |

The automotive EDA uses orders closed before 1 Jan 2022. Hold out the 5,060 orders opened from that date onward. Another 291 earlier openings closed across the boundary and are excluded from both groups. The housing EDA uses 2019/2021 and reserves 6,969 interviews in 2023. The appliance EDA ends in 2024 and reserves 75,634 attempts dated Jan 2025–Jul 2026. Counts on the reserved portions establish coverage. Outcome comparisons use the earlier periods.

## Gaps to resolve before feature engineering

1. For automotive spending, obtain dated private-vehicle invoices or service logs with repeat vehicle IDs, local currency, paid amount, mileage units and coverage dates. For appliance spending, add stable appliance IDs, purchase dates and invoice amounts net of warranties. Device age, attendance at a repair café and fleet pricing cannot substitute for these records.
2. For household maintenance, decide whether the product needs a typical annual budget, a next-repair amount or both. Annual AHS responses support the first question. Dated local payments and observation periods are needed for the second, including periods without expenditure.
3. Mumbai, Delhi, Bengaluru and London still lack verified city-specific personal spending cohorts in these files. India’s HCES 2023–24 has a durable-goods field combining repair/maintenance and construction inputs. The microdata portal requires login. The publisher cautions against sub-state estimates where the survey design cannot support them. The US BLS 2024 interview archive returned HTTP 403 during acquisition. Neither source contributed local rows. Keep amounts in their source currency and agree on the target and geography before building features. [HCES field dictionary](https://microdata.gov.in/NADA/index.php/catalog/237/data-dictionary/F12) · [Access conditions](https://microdata.gov.in/NADA/index.php/catalog/237/get-microdata) · [Survey guidance](https://mospi.gov.in/sites/default/files/publication_reports/Final_Report_HCES_2023-24L.pdf)

## Reproduce locally

From the repository root, use the existing data dependencies plus Jupyter, a Python kernel and Matplotlib. The execution used pandas 2.3.3, Matplotlib 3.11.2, nbformat 5.11.1 and nbclient 0.11.0.

```powershell
python scripts/download_part_b.py
python scripts/preprocess_part_b.py
```

Run each category’s `01_preprocessing.ipynb` followed by `02_eda.ipynb` in Jupyter. The preprocessing notebooks call the same script as the CLI. The downloader checks free space, verifies stored SHA-256 hashes and uses temporary archives for the Census files. The Cincinnati endpoint is mutable. If its bytes change, the downloader reports the mismatch for review. The processor reads only selected columns in 20,000-row chunks and writes one CSV per category. No GPU is needed.

```text
data/raw/                   automotive/  household/ahs_{2019,2021,2023}/  appliance/
data/processed/             automotive/  household/  appliance/
artifacts/metrics/part_b/   automotive_quality.json  household_quality.json  appliance_quality.json
notebooks/                  {automotive,household,appliance}/{01_preprocessing,02_eda}.ipynb
scripts/                    download_part_b.py  preprocess_part_b.py
docs/                       datasets.md  part-b-eda.md  profiles/part-b-sources.csv
```
