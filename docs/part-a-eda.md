# FLOWORA Part A exploratory analysis

Part A now has descriptive analyses for electricity, rent, groceries and fuel. London consumption and the housing and pump-price series support well-defined future targets at their own measurement levels. Grocery purchases capture one retailer, and the vehicle sources have incomplete coverage or missing prices. A personal expenditure forecast needs records aligned to the user, billing period, geography and payment definition.

| Category | Evidence and coverage | Candidate outcome for review |
|---|---|---|
| Electricity | 5,566 London meters. Delhi contributes 19 faculty apartments in the released study, 18 in the shared August window. Mumbai and Bengaluru lack verified usable household histories. | Household kWh for a complete future calendar month. Convert to an energy charge once the tariff and billing basis are known. |
| Rent | 50 cities have varying evidence in the coverage register. Monthly price analysis uses selected US, English, German and Hong Kong series, two Canadian metro series and contract or approval records from Seoul and Singapore. Zurich has periodic surveys. | Market rent or index by source and geography. Agreed rent for a specified property segment where contracts support it. Individual renewals require longitudinal leases. |
| Groceries | 1,469,307 Complete Journey lines from 2,469 households. Separately, 216,151 WFP prices across 170 Indian market IDs. | Weekly or monthly retailer-specific sales or coupon-adjusted spending once validated. Separately, local market and commodity prices. |
| Fuel | PPAC has 3,459 dates across four metros and two fuels. VED has 32,552 trips and 384 vehicles. The separate refuelling log has 205 fills for one vehicle. | Posted pump price by city and fuel. For user spend, match paid receipts or verified quantities and station prices. |

## Electricity

Correcting the GMT interval-end convention preserved **35,539,823.306386 kWh** across the London rebuild and raised the number of complete training meter-months from 54,664 to 64,154. The historical London–Delhi comparison still rounds to **6.70 vs 9.28 kWh/day** for the two observed cohorts. London weekend consumption averaged 10.31 kWh versus 9.87 on weekdays. Temperature and city-day mean use had Pearson r = −0.89. This association supports investigating calendar and weather together. It does not isolate a heating response. The median estimated trial flat-rate energy charge in the standard-meter subsample was £1.22/day. The bill remains a separate outcome with charges and dates that the meters do not observe. [Electricity EDA and clock evidence](electricity-eda.md)

## Rent

Greater London's ONS estimated monthly rent rose from **GBP 1,580** in January 2015 to **GBP 2,265** in October 2025, a rise of **43.4%**. Within the same nominal asking basis, Berlin, Frankfurt and Munich reached EUR 15.87, 17.47 and 23.04 per m² in October 2025. Using the publisher's real index, Berlin's 2015–24 rise was **26.6%**, versus **63.8%** nominal. London, Berlin and New York show different calendar-month change profiles. The standard deviation of exact monthly growth was 0.40 percentage points for London's ONS series, 2.03 for GREIX Berlin and 0.89 for Zillow New York. The series differ in smoothing, source population and rent concept.

Canadian two-bedroom asking and paid estimates are matched by quarter and CMA. In the final development quarter, asking exceeded average paid rent by **24.8% in Toronto** and **29.8% in Vancouver**. These estimates cover different rental pools. In recent Singapore approvals, 3-room and 5-room flats had medians of **SGD 2,800 and 3,500**. Identical public rows cannot reliably identify duplicate leases. In Seoul, 728,491 records have zero monthly rent across the full dataset, consistent with the importance of deposit-based contracts. Within 79,042 positive-rent, positive-area records in January–September 2024, rent and area correlate at **0.55** and median monthly rent per m² is **KRW 15,026**. These associations support property segment analysis. They do not measure changes for the same tenant.

Hong Kong Class A fresh letting averages rose from HKD 407 to 490/m² on Hong Kong Island and from HKD 271 to 337/m² in the New Territories, January 2015 to October 2025. Zurich's citywide median for non-subsidized three-room units was CHF 1,713 in the 2022 survey and CHF 1,875 in 2024. Its sparse surveys keep their uncertainty bounds. The 50-city register also identifies benchmarks, indices and regional proxies. They remain separate evidence for their stated locations and observation dates. The available sources have no verified tenant payment history. [Rent notebook](../notebooks/rent/02_eda.ipynb) · [Coverage register](rent-coverage.md)

## Groceries

The pre-December 2017 sample contains **142,672 baskets** with a **USD 17.40** median retailer value and **USD 173.97** p99. Median active household day, week and month values were USD 22.03, 43.97 and 125.00 respectively, conditional on recorded activity. For households seen in at least six months, the median within-household monthly coefficient of variation was **0.55**. Calendar-month medians ranged from USD 119.16 to 129.13 across the ten full months used. With one year and incomplete activity tracking, those differences provide little evidence of recurring annual seasonality.

Basket frequency correlates more strongly with monthly total than average basket value does (0.62–0.65 versus 0.37–0.44), partly because both components determine the total. The maximum recorded single-line quantity is 89,638 compared with a p99 of 12. Mixed package units and high values make raw bulk-unit totals unreliable. The same-release product lookup identifies soft drinks, beef and fluid milk among high-value named grocery categories. The leading coupon/miscellaneous category requires a product-level audit before defining a food basket. A manufacturer coupon was recorded on 8,999 baskets. Subtracting manufacturer coupons leaves a USD 17.31 median proxy and 3,213 negative adjusted transaction lines. Coupon semantics and extreme lines matter before defining a cash-paid target.

WFP prices describe a separate Indian market dataset. The median absolute change between adjacent months in the same retail market was **0.83% for rice** and **17.91% for tomatoes**. Among markets with at least six 2025 qualifying quotes, median tomato prices ranged **INR 27.24–53.13/kg**. After converting wholesale 100 kg quotes to a per-kg basis, rice retail prices had a **19.1%** median premium across 280 matched market-months. Wholesale coverage stops in 2020. Changed markets, product mix and seasonal availability affect price comparisons. Connecting purchasing and price research would require local household quantities, product and pack-size mappings, market geography, timestamps and contemporaneously available prices. [Groceries notebook](../notebooks/groceries/02_eda.ipynb) · [Complete Journey guide](https://github.com/bradleyboehmke/completejourney/blob/master/vignettes/completejourney.Rmd) · [WFP India](https://data.humdata.org/dataset/wfp-food-prices-for-india)

## Fuel

Across 3,121 development dates per series, posted daily prices changed 890–905 times. Median price spreads across the four metros were **INR 9.13/L for petrol and 4.65/L for diesel**. Within-city petrol and diesel price levels correlate at 0.98–0.99, with shared trends likely contributing. Prices in the sample dropped sharply on 4 November 2021 when the central excise duty cut took effect. Delhi's observed drops were **INR 6.07/L petrol and 11.75/L diesel**. This is a dated comparison, with no decomposition of the separate tax and pricing effects. Policy shifts and price plateaus limit simple calendar-season interpretations. [Government announcement](https://www.pib.gov.in/PressReleasePage.aspx?PRID=1769306&lang=2&reg=48)

VED direct fuel rate is present for **896,097 of 22,436,808 telemetry rows (3.99%)**, including 894,275 PHEV measurements and only 1,822 ICE measurements. The static metadata header fix restored the type of 24 PHEVs and three EVs. Trapezoid distances on adjacent speed samples at most five seconds apart give median observed trip segments of **4.08 km for ICE and 5.02 km for PHEVs**. The same-segment litres/distance estimate has coverage for only 12 PHEV vehicles and one ICE vehicle under the documented thresholds. At PHEV trip level, coincident speed and temperature correlations with measured fuel rate are **0.10 and −0.20**. Positive and zero rates can reflect engine use during plug-in hybrid operation. These results are insufficient to estimate conventional vehicle fuel efficiency or complete monthly litres.

The separate vehicle log recorded **48.66 L** median volume and a **four-day** median gap over 175 development fills. It contains no price or paid amount. A fill volume measures fuel added to the tank. A pump-price scenario needs that quantity and the corresponding station or locality price. The Indian prices and international vehicle records have no shared entity or geographic basis. [Fuel notebook](../notebooks/fuel/02_eda.ipynb) · [VED source](https://github.com/gsoh/VED)

## Proposed predictors and review boundaries

| Category | Supported by observations | Promising with more evidence | Unsupported or unsuitable |
|---|---|---|---|
| Electricity | Previous household kWh, known calendar, published tariff for charge conversion | Forecast-vintage weather, comparable city data | Future actual weather or incomplete daily kWh treated as observed targets |
| Rent | Local market history and inflation, property segment and floor area where measured | Contract terms, payment histories by renewal | Applying aggregate city growth directly to one tenant |
| Groceries | Historical basket frequency and value, separate local commodity quotes | Comparable product quantities, prior or announced promotion context | Unrelated India–US household links or future realized purchase activity |
| Fuel | Posted price and location by fuel type | Past distance, speed, temperature and powertrain with representative coverage | Reading partial telemetry as full monthly use or expenditure |

Across the four categories, household or vehicle history is meaningful only at the observed entity and coverage level. Separating price from quantity can clarify consumption or spending changes when both are recorded on the same basis. Rent indices, observed usage and posted prices can each support distinct targets. Any later predictor must be available at forecast issuance. Begin with source-specific calendar and prior-observation candidates, establish definitions and cutoffs during review, and test on identical eligible periods before adding economic or weather context. [Detailed register](part-a-predictors.md)

Descriptive relationships use London dates through Aug 2013, rent market dates through Oct 2025 and Seoul contracts through Sep 2024, Complete Journey through Nov 2017, WFP and PPAC through Dec 2025, VED trips through Aug 2018, and fill-ups through Sep 1998. Later records were used for coverage and quality counts only in these series. Zurich surveys and the original London–Delhi comparison are descriptive case studies. Set precise validation and test origins by source before any predictive exploration. Preserve true zeros, retain measurement and coverage flags, and learn any future imputation from training inputs only. Consumption, finance and timestamps must retain their original scope.

## Reproduction

Install the existing dependencies in scripts/requirements-data.txt and Matplotlib, then run from the repository root. The Complete Journey CC0 product lookup is the publisher's 869,019-byte R data file, stored unchanged in the ignored interim directory. SHA-256 is A80C6DF33623B4AF296AE9F317A6647E369DB7E8CE7E7BAED0E1BF44B9D979E5.

```powershell
New-Item -ItemType Directory -Force data/interim/groceries | Out-Null
Invoke-WebRequest 'https://raw.githubusercontent.com/bradleyboehmke/completejourney/master/data/products.rda' -OutFile data/interim/groceries/products.rda
python -m pytest -q
python scripts/preprocess.py electricity fuel
python scripts/part_a_eda.py
python scripts/electricity_eda.py
```

See the electricity report for the Delhi source command. Non-electricity summaries and figures are under artifacts/metrics/part_a_eda. The routines read Parquet with DuckDB and scan one VED weekly CSV at a time. All charts and statistics are descriptive. [Dataset registry](datasets.md) · [Preprocessing quality report](preprocessing.md)
