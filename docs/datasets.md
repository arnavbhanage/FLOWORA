# FLOWORA dataset acquisition report

Inspected 5 December 2026. At initial acquisition the four raw folders contained **37 original files, 9,113,512,053 bytes**. Four were already present. The [50-city register](rent-coverage.md) identifies the geography, currency, rent basis and observation frequency for every requested city. Eleven cities have only three USD benchmark years. No household-level rent payment ledger was located.

The [Part A EDA report](part-a-eda.md) summarizes the measured relationships and links the four category notebooks.

## Part B maintenance datasets

Acquired 11 December 2026. The [Part B report](part-b-eda.md) records the sources, reuse terms, field definitions, cohort counts, missingness and findings. The [download manifest](profiles/part-b-sources.csv) records the exact public URLs, archive members, byte sizes and SHA-256 hashes.

| Category | Original public CSVs | Retained observations | Measurement |
|---|---|---:|---|
| Automotive | Cincinnati fleet work orders | 61,552 | Final signed municipal work-order cost at the Light Car Shop |
| Household | American Housing Survey national household files, 2019, 2021 and 2023 | 22,774 | Occupied owner interviews in seven US metros, including interviews with missing typical-year spending |
| Appliance | Open Repair Alliance electrical and electronic equipment, July 2026 cutoff | 192,403 | Community repair attempts in 13 domestic appliance classes |

## Electricity

The product EDA focuses on Mumbai, London, Delhi and Bengaluru. The [city coverage and comparison](electricity-eda.md) tracks source eligibility and measured results.

- UK Power Networks Low Carbon London, CC BY 4.0. The local CSV matches the publisher ZIP member length and CRC32. It contains 167,932,474 half-hours, 5,566 meter IDs, 115,453 excess identical rows and 5,560 missing kWh readings from November 2011 through February 2014. The publisher lists 5,567 households. Use the measured ID count. The 2013 tariff workbook has 17,520 half-hours. Apply price signals only to the ToU cohort. Standard customers had a flat 14.228 p/kWh rate. The resulting energy charge excludes any unobserved bill components. [London Datastore](https://data.london.gov.uk/dataset/smartmeter-energy-consumption-data-in-london-households-vqm0d)
- CEEW, CC0. Mathura and Bareilly have **21,394,429 three-minute observations across 84 meters**, May 2019 through October 2021. Mathura ends in February 2021. The archive also includes 44,610 daily summaries of the same study. Meter and timestamp identify interval records. The six files have no repeated meter-time keys. Use kWh for consumption and voltage to investigate outages. The UPPCL FY 2020–21 schedule includes slab and contracted-load charges. Actual billed amounts, customer eligibility and a complete effective-dated tariff history are missing. [CEEW](https://doi.org/10.7910/DVN/GOCHJH) · [Tariff publisher](https://www.uppcl.org/uppcl/en/article/tariff-details)
- Open-Meteo daily city-point reanalysis covers the London trial and the two Indian districts. There are 851 London days and 915 days per Indian location. Temperature and precipitation are area covariates. Free API use is noncommercial, with CC BY 4.0 attribution. [Terms](https://open-meteo.com/en/terms)
- Slovenia, CC BY 4.0. One household supplied 67,200 quarter-hour readings across 2024 and January–November 2025 in local calendar time. UTC interval endpoints are in the profiles. The UKPN feeder export returned a 15-column header and zero observations. The separate Swiss release offers a larger recent residential panel. [Slovenia](https://doi.org/10.5281/zenodo.19183126) · [UKPN](https://ukpowernetworks.opendatasoft.com/pages/smart-meters/) · [Switzerland](https://zenodo.org/records/21398769)

## Rent

Use city price levels for market forecasts, indices for changes, and contract records for rent agreed at signing. Repeated addresses or identical public rows can represent distinct units. No source here verifies a named tenant's monthly cash transfers.

| Provider | Basis and reuse |
|---|---|
| [Magicbricks](https://property.magicbricks.com/microsite/research-insights/rental-index/index.html) | Asking rents by furnishing in three 2024 quarters. Page 5 covers all ten requested Indian cities. Q1 visually checked. Public reports, open redistribution licence unverified. Existing Mumbai CSV has 23,405 undated listings and 3,111 excess duplicate rows. Its source and licence are unknown. Exclude from temporal evaluation. |
| [ONS](https://www.ons.gov.uk/peoplepopulationandcommunity/housing/methodologies/priceindexofprivaterentsqmi) and [Citylets](https://www.citylets.co.uk/research/reports/) | ONS OGL v3. England uses achieved rents. Scottish coverage uses broad rental areas, mainly advertised rents historically and mixed inputs since September 2025. Citylets supplies city-specific bedroom summaries. Its open reuse rights are unverified. |
| [GREIX](https://www.kielinstitut.de/research/research-centers/macroeconomics/macrofinance/rental-price-index/) and [Eurostat](https://ec.europa.eu/eurostat/cache/metadata/en/prc_colc_rents_esms.htm) | GREIX has 177 nominal monthly asking-rent observations for each requested German city. Open redistribution grant unverified. Eurostat annual agency survey covers specified expatriate-market dwellings. Attribute Eurostat under EU reuse terms. |
| [Zillow](https://www.zillow.com/research/market-data/) and [Statistics Canada](https://www150.statcan.gc.ca/t1/tbl1/en/tv.action?pid=4610009201) | US city-level ZORI tracks asking rents. Cite Data Provided by Zillow Group under its aggregate-data terms. Canadian CMA data separate average asking and paid rent and use the Statistics Canada Open Licence. |
| [HDB](https://data.gov.sg/datasets/d_c9f57187485a850908655db0e8cfe651/view) and [Hong Kong RVD](https://data.gov.hk/en-data/dataset/hk-rvd-tsinfo_rvd-property-market-statistics) | Singapore Open Data Licence. HDB has 218,650 approved flat-rental records with 1,742 excess identical public rows. Hong Kong fresh lettings use local floor-area units and territory subdivisions. Apply DATA.GOV.HK terms and retain provisional flags. |
| [Japan e-Stat](https://www.e-stat.go.jp/en/terms-of-use), [Seoul release](https://huggingface.co/datasets/kpubdata/seoul-apartment-rent), [ABS](https://www.abs.gov.au/statistics/economy/price-indexes-and-inflation/consumer-price-index-australia/oct-2026), [Zurich](https://data.stadt-zuerich.ch/dataset/bau_whg_mpe_mietpreis_raum_zizahl_gn_jahr_od5161) | Japan government reuse terms with attribution. Seoul is a CC BY 4.0 third-party release of Korean ministry contracts, including 52,749 excess identical rows. Separate monthly rent from deposit. ABS CC BY 4.0 rent indices measure relative change. Zurich CC0 survey includes sampling uncertainty. |
| [Deutsche Bank / Numbeo report](https://frankfurt-main-finance.com/wp-content/uploads/2025/07/Mapping_the_World_s_Prices_2025.pdf) | Figures 23 and 25 provide one- and three-bedroom city-centre benchmarks in 2012, 2020 and 2025. Crowdsourced, USD-converted, payment basis uncertain. Public reading copy, open redistribution rights unverified. |

## Groceries

- Complete Journey package edition has 1,469,307 transaction lines, 2,469 household IDs and 155,848 basket IDs. Package timestamps span January 2017 to January 2018. This one-year 84.51° edition is distinct from dunnhumby's original two-year release. The package declares CC0. Use within-retailer basket or weekly household sales value, accounting for coupons. Purchases elsewhere are unobserved. The pre-existing Breakfast at the Frat workbook instead has 524,950 store–UPC–week rows, January 2009 to January 2012, across stores in IN, KY, OH and TX. Its household field is a count. Publisher describes the files as representations for educational analysis. Separate open rights for Breakfast remain unverified. [Package](https://github.com/bradleyboehmke/completejourney) · [Publisher](https://www.dunnhumby.com/source-files/)
- USDA FoodAPS public-use survey provides 143,050 food-at-home item records and 15,998 at-home events in 2012–13. Household, event and item keys support one-week household acquisition totals. Some acquisitions are free. Survey weights and special codes matter. For recent microdata, BLS publishes 2024 and 2025 consumer expenditure diaries. The download returned HTTP 403 here. Diaries follow consumer units for up to two weeks. Open e-commerce offers 2018–22 Amazon user purchases, with incomplete grocery and household coverage. [FoodAPS](https://www.ers.usda.gov/data-products/foodaps-national-household-food-acquisition-and-purchase-survey) · [BLS](https://www.bls.gov/cex/pumd_data.htm) · [Open e-commerce](https://doi.org/10.7910/DVN/YGLYDY)
- WFP India, CC BY 3.0 IGO. 216,151 market prices from January 1994 through October 2026, spanning 170 market IDs and 41 commodity IDs. Separate retail and wholesale quotes, market, commodity and unit. Prices are INR context for a basket. Household quantities are absent. [WFP via HDX](https://data.humdata.org/dataset/wfp-food-prices-for-india)

## Fuel

- PPAC publishes IOC petrol and diesel retail prices in Delhi, Mumbai, Chennai and Kolkata. The PDF contains 3,459 paired daily rows from 16 June 2017 through 4 December 2026, with eight complete INR/litre price columns. Source is public government material. An explicit open licence was not verified. [PPAC](https://ppac.gov.in/retail-selling-price-rsp-of-petrol-diesel-and-domestic-lpg/rsp-of-petrol-and-diesel-in-metro-cities-since-16-6-2017)
- VED, Apache 2.0. The 54 weekly CSVs contain **22,436,808 telemetry rows and 384 distinct vehicle IDs** in Ann Arbor, November 2017–November 2018. The publisher describes 383 cars. Static workbooks contain 357 and 27 records. Vehicle, trip and offset identify the intended sample. Direct fuel rate is missing on 21,540,711 rows. Integrating a validated rate over elapsed time can estimate trip fuel use. It cannot identify fuel purchased. GPS remains in ignored raw archives. [Authors and data](https://github.com/gsoh/VED)
- CarMileageData has 205 actual gasoline fill-ups from October 1996 through January 1999. Single vehicle, odometer and gallons, no price or verified city. Suitable for interval and volume exploration only. The gvlma package declares GPL. [Author documentation](https://search.r-project.org/CRAN/refmans/gvlma/html/CarMileageData.html)

## Inspection, files and reproduction

See the [file inventory](inventory.md) for exact bytes, table sizes and individual profile links. Profiles record duplicate excess, column types, missing counts and field or table date ranges. Blank and recognised sentinel counts do not diagnose all survey nonresponse or missing timestamps. Numeric-looking identifiers can be stored as strings. Workbook headers, formatting and explanatory notes are excluded from observation counts. For PDFs the count covers the identified table. A regulatory document has pages and sections rather than a rectangular shape. No row totals are combined across unlike observation units.

    data/raw/{electricity,rent,groceries,fuel}/
    docs/{datasets.md,inventory.md,rent-coverage.md,london-profile.json,ved-profile.json}
    docs/profiles/                 per-file measurements and fingerprints
    scripts/                       download, verification and inspection
    data/interim/                  temporary inspection space

From the project root, with Python 3.11+ in an analysis environment:

    python -m pip install -r scripts/requirements-data.txt
    python scripts/download.py
    python scripts/verify_raw.py

The [download manifest](../scripts/sources.json) gives public retrieval URLs. The downloader preserves originals and skips existing files. Some publishers revise rolling exports or regenerate ZIP containers. Compare hashes before refreshing profiles. CEEW also has hashes for each data member. On a clean checkout, install zipfile-deflate64 and run scripts/restore_london.py for the official CSV. The two pre-existing files without verified automatic download routes are the Mumbai snapshot and Breakfast workbook. Use the publisher workflow for Breakfast. Preserve the original Mumbai file locally.

To repeat inspection, run scripts/profile_london.py, scripts/profile_ceew.py, scripts/profile_ved.py and scripts/profile_tables.py sequentially. London uses 64 meter partitions and a 2 GB DuckDB memory setting. CEEW processes one ZIP member at a time. VED processes one weekly table at a time. Free space before acquisition was 38,493,761,536 bytes. All 37 source paths and representative secret paths passed Git ignore checks with a temporary Git directory. The workspace has no Git index. No commits or model training were performed.

## Next phase

1. Start with meter-level daily kWh and within-retailer household weekly spend. Specify observation completeness, local calendar boundaries and discount treatment before building features.
2. For monetary electricity targets, validate billing dates, fixed charges, slabs and tariff eligibility against actual bills. Keep measured consumption and reconstructed charges in separate fields.
3. Prioritize local-currency monthly rental sources for the eleven benchmark-only cities. Retain geography codes, bedroom class, currency, unit, observation frequency and rent basis. Leave gaps explicit.
4. For personal fuel spending, seek a consented, dated vehicle-level panel with litres and transaction price in the same market. Indian pump prices and Michigan telemetry cannot identify an individual's spending.

## PPAC CSV conversion

The retained fuel CSV has 27,672 unique date–city–fuel prices in INR/litre. Every value was checked against two independent extractions from pages 1–34. Source PDF SHA-256: 854837cf6195c3602b1e027f5fbc710905a2b9eb0d21819f6536fa23c44e6481. The source PDF was removed after verification. Reproduce with `python scripts/download.py fuel/ppac_metros.csv` with pdftotext on PATH. [Original edition](https://ppac.gov.in/uploads/page-images/1796367329_PP_9_a_DailyPriceMSHSD_Metro_04.12.2026.pdf) · [CSV profile](profiles/ppac_metros.csv.json)
