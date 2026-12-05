# FLOWORA

**Context-aware personal financial intelligence and predictive liquidity management**

> Status: Dataset acquisition completed for Part A (reported); electricity data exploration and preprocessing are next. Other capabilities described below are planned, not implemented.

## Overview

FLOWORA is a research-oriented FinTech engineering project designed to anticipate personal cash-flow shortages before they occur. It combines historical financial activity with relevant external information to forecast expenditure, assess account-level liquidity risk, and recommend preventive financial actions.

The project will demonstrate consent-based transfers using independent simulated banking infrastructure and a post-quantum cryptographic security layer. It does not require a live banking partnership and does not move real money.

## Why FLOWORA?

Traditional financial dashboards primarily describe past spending and current balances. FLOWORA investigates whether category-specific forecasting and contextual information can help identify future funding shortages early enough for a customer to act.

For example, a forecast increase in electricity expenditure could leave a salary account short of funds for an upcoming EMI. FLOWORA would estimate the shortfall, identify an eligible funding source, explain the recommendation and notify the customer. A transfer could then be executed in the simulated banking environment after authorization.

## Project objectives

- Develop independently trained ML models for category-level expenditure forecasting.
- Evaluate whether blending financial and non-financial data improves forecasts.
- Predict account-level liquidity shortages and recommend feasible funding actions.
- Support useful notifications and manual recommendations independently of payment execution.
- Demonstrate consent, transaction validation, settlement and reconciliation through a virtual bank.
- Evaluate standardized post-quantum cryptography in simulated financial transactions.
- Provide mandatory explainability and a grounded conversational financial interface.
- Maintain reproducible experiments, explicit assumptions and measurable results.

## Development approach

Development is capability-based rather than deadline-driven. Each module progresses through data inspection, problem definition, baseline development, implementation, evaluation and integration. New ideas may be introduced as research and implementation evolve.

### Part A — Recurring but variable expenditure (current focus)

| Module | Prediction objective | Contextual inputs | Candidate methods |
| --- | --- | --- | --- |
| Electricity | Billing-period consumption (kWh) and estimated bill | Weather, historical consumption, calendar, tariffs | Linear regression, Random Forest, XGBoost, SARIMAX |
| Rent | Market rent trends; renewal increase probability and amount where suitable tenant data exists | City, lease details, historical rent, property features, inflation | Logistic regression, XGBoost classification/regression |
| Groceries | Future category spending or quantities | Purchase history, commodity prices, seasonality | Regression, Random Forest, XGBoost |
| Fuel | Future fuel consumption or expenditure | Vehicle/trip history, regional petrol and diesel prices | Regression, XGBoost, time-series methods |

Where feasible, consumption is predicted separately from price calculations. Electricity costs use applicable tariff structures; fuel expenditure uses relevant fuel prices. Historical behaviour is not assumed to generalize to present-day conditions without validation.

### Part B — Irregular but pattern-dependent expenditure (planned)

- Automotive maintenance and servicing.
- Household repair and maintenance expenditure.
- Predict event probability, timing and conditional cost where longitudinal data supports these targets.
- Candidate approaches: classification, survival analysis and regression.
- Genuinely unpredictable shocks are handled through scenario analysis and financial resilience assessment rather than unsupported event predictions.

### Part C — Behaviour-dependent expenditure (planned)

- Recreation, shopping, dining and other discretionary spending.
- Category-level spending forecasts, overspending risk and impact on upcoming obligations.
- Candidate approaches: classification, regression and anomaly detection.

### Financial intelligence (planned)

- Recurring obligation and income forecasting.
- Account-level cash-flow projections and uncertainty estimates.
- Liquidity shortage detection, warning lead time and funding recommendations.
- Constraints for account ownership, transfer eligibility, reserve balances and consent.
- Financial stress testing and a potential financial digital twin.
- Deterministic accounting and optimization rather than LLM-generated monetary calculations.

### Virtual banking infrastructure (planned)

A separate simulated banking service owns account balances and transaction records. FLOWORA interacts through defined APIs rather than directly modifying the bank database.

Planned capabilities include customer and account management, a double-entry ledger, consent, authorization, idempotent transfer processing, insufficient-funds checks, settlement simulation, reconciliation and audit records.

Two operating modes are proposed:

- **Personal finance mode:** voluntarily imported bank statements, read-only insights and manual transfer recommendations.
- **Banking simulation mode:** fictional accounts and test funds, consent-based transfer requests and simulated execution.

External banking sandboxes are optional integrations, subject to access and compatibility.

### Post-quantum security (planned)

| Primitive | Proposed role |
| --- | --- |
| ML-KEM-768 | Shared-secret establishment |
| ML-DSA-65 | Transaction signing and verification |
| AES-256-GCM | Authenticated symmetric encryption |
| SHA-256 | Hashing where appropriate |

The defaults are provisional. Evaluate ML-KEM-512/768/1024 and ML-DSA-44/65/87 against a defined minimum security policy. Use established libraries and authenticated protocols rather than inventing cryptographic primitives or a proprietary protocol.

Planned security controls: canonical transaction payloads, trusted key identities, signature verification, independent authorization, expiry, replay protection, downgrade resistance, key rotation/revocation and tamper detection. Benchmark latency, memory, CPU, object sizes, throughput and network/storage overhead at workloads of 100, 1,000, 10,000 and 100,000 simulated transactions.

The evaluated security boundary is the prototype and its simulated banking services. No claim of complete quantum safety, production certification or security of external payment networks is made.

### Explainability and interaction (mandatory, developed later)

- Explain model predictions, uncertainty and contributing factors using appropriate model-specific methods such as SHAP.
- Explain the financial constraints and calculations behind recommendations.
- Provide a locally hosted conversational assistant; Qwen is a candidate, not a finalized selection.
- Ground responses in validated structured outputs and controlled read-only financial tools.
- Keep the LLM outside transaction authorization and execution decisions.
- Preserve feature provenance and model metadata from the beginning to support later explanations.

### Future expansion

Multi-currency accounts, FX quotations and user-defined minimum exchange rates, simulated international settlement, optional payment sandbox integrations, and broader Open Finance coverage (insurance, investments and other obligations). INR is the initial operational currency. No blockchain or guaranteed FX reversal is planned.

## Proposed architecture

```mermaid
flowchart TD
    A[Historical financial data] --> C[Data and feature pipeline]
    B[External contextual data] --> C
    C --> D[Custom ML models]
    C --> E[Forecasting research benchmarks]
    D --> F[Evaluation and model selection]
    E --> F
    F --> G[Financial intelligence engine]
    G --> H[Notifications and recommendations]
    G --> I[Explainability and local assistant]
    H --> J[Customer consent]
    J --> K[PQC security layer]
    K --> L[Independent virtual bank API]
    L --> M[Bank ledger and simulated settlement]
    M --> N[Reconciliation and audit]
    I --> O[Customer portal]
    H --> O
    F --> P[Engineering and research console]
    N --> P
```

## Dataset status — Part A

The following figures come from the project's dataset acquisition report. Raw files have not been independently audited for this README.

| Raw directory | Files | Reported findings |
| --- | ---: | --- |
| `data/raw/electricity/` | 9 | London: 167,932,474 half-hour readings, 5,566 meter IDs, 115,453 excess duplicate rows and 5,560 missing kWh values. CEEW: 21,394,429 three-minute readings, 84 meters in Mathura and Bareilly. Weather and tariff files included. |
| `data/raw/rent/` | 18 | Historical evidence for all 50 selected cities. Singapore: 218,650 HDB rental approvals. Seoul: 1,220,346 apartment contract records. Coverage includes asking rents, agreed rents, survey estimates, indices and geographic proxies. |
| `data/raw/groceries/` | 4 | Complete Journey one-year edition: 1,469,307 transaction lines, 2,469 households. WFP India: 216,151 retail/wholesale price observations, 170 markets and 41 commodities, through October 2026. |
| `data/raw/fuel/` | 6 | Indian petrol/diesel prices: 3,459 days across four metros through December 4, 2026. VED: 22,436,808 telemetry rows. Separate single-vehicle log: 205 actual fill-ups. |
| **Total** | **37** | Dataset acquisition reported complete; suitability for specific prediction targets remains under evaluation. |

### Rental coverage (50 cities)

| Region | Cities |
| --- | --- |
| India | Mumbai, Delhi, Bengaluru, Chennai, Noida, Gurugram, Hyderabad, Pune, Kolkata, Ahmedabad |
| UK | London, Manchester, Coventry, Birmingham, Edinburgh, Glasgow |
| Europe | Berlin, Munich, Frankfurt, Paris, Amsterdam, Barcelona, Madrid, Milan, Zurich, Dublin |
| North America | New York, Los Angeles, San Francisco, Chicago, Boston, Seattle, Miami, Toronto, Vancouver |
| Asia-Pacific | Singapore, Hong Kong, Tokyo, Osaka, Seoul, Shanghai, Beijing, Bangkok, Sydney, Melbourne |
| Middle East, Africa, South America | Dubai, Abu Dhabi, Riyadh, Cape Town, São Paulo |

Coverage does not imply comparable observations or tenant-level longitudinal data for every city.

### Selected dataset sources

- [London Smart Meter Dataset](https://data.london.gov.uk/dataset/smartmeter-energy-consumption-data-in-london-households-vqm0d)
- [CEEW Indian Smart Meter Dataset](https://doi.org/10.7910/DVN/GOCHJH)
- [Dunnhumby Complete Journey](https://www.dunnhumby.com/source-files/)
- [WFP food prices](https://data.humdata.org/dataset/wfp-food-prices-for-india)
- [Vehicle Energy Dataset](https://github.com/gsoh/VED)
- [PPAC](https://ppac.gov.in/)
- [NASA POWER](https://power.larc.nasa.gov/)

These are reference sources, not a verified file-by-file download manifest. Record exact source URLs, versions, file sizes, acquisition dates, licences and checksums in `docs/datasets.md`. Use only free, openly accessible resources unless explicitly authorized otherwise; confirm permissions before redistribution.

## Research and evaluation

The main research question is whether contextual, category-specific models improve personal expenditure and liquidity forecasts over transaction-only baselines.

- Establish naive, seasonal and simple regression baselines before more complex models.
- Train custom ML models; compare XGBoost, Random Forest and other appropriate methods.
- Investigate Chronos-2 as a pretrained time-series benchmark, not an automatic replacement for custom models.
- Compare transaction-only and context-aware models; assess temporal drift using compatible historical and recent observations.
- Use chronological holdouts, leakage-safe feature engineering and held-out entities where appropriate.
- Report MAE/RMSE, classification precision/recall and calibration, quantile coverage and shortage detection metrics as applicable.
- Evaluate financial outcomes, security controls and end-to-end system performance separately.

**Data limitations:** rental indices and asking rents cannot be treated as actual tenant payments; retailer purchases do not represent all grocery spending; vehicle telemetry does not equal refuelling transactions. Never join unrelated household identities as if they represent one customer. Any integrated synthetic scenarios must be explicitly labelled.

## Proposed technology stack

| Domain | Candidates |
| --- | --- |
| Data processing | Python, DuckDB, Polars, Pandas, Parquet |
| ML | scikit-learn, XGBoost, LightGBM, statsmodels, PyTorch |
| Forecasting research | Chronos-2 and alternative models |
| Financial optimization | SciPy, OR-Tools where justified |
| Backend and storage | FastAPI, PostgreSQL |
| Frontend | React, TypeScript, Vite, Tailwind CSS, shadcn/ui, Recharts |
| PQC | OpenSSL 3.5+, compatible Python bindings, liboqs-python for experiments |
| Local interaction | Qwen 4B/8B candidate, llama.cpp or compatible runtime |
| Testing and infrastructure | pytest, GitHub Actions, Docker where needed |

Technology choices remain subject to experiments and compatibility testing.

## Development phases

| Phase | Capability | Completion criterion |
| --- | --- | --- |
| 0 | Research and acquisition | Relevant sources identified; access and limitations documented |
| 1 | Data foundation | Reproducible cleaning, validation and feature pipeline |
| 2A | Recurring variable expenses | Evaluated Part A models where data supports targets |
| 2B | Irregular expenses | Evaluated event risk and conditional cost models |
| 2C | Behaviour-dependent expenses | Evaluated discretionary forecasts and risk models |
| 3 | Financial intelligence | Shortage prediction and feasible recommendations |
| 4 | Virtual banking | Authorized, atomic simulated transfers and reconciliation |
| 5 | PQC | Tested cryptographic controls and measured overhead |
| 6 | Integration | End-to-end data-to-recommendation-to-transfer workflow |
| 7 | Frontend, explainability and interaction | Customer portal and grounded explanations/assistant; research console |
| 8 | Consolidated evaluation | Reproducible results, tests, documentation and demonstration |

These phases describe dependencies, not deadlines. Testing, research and documentation are continuous; independent domains can progress in parallel.

## Planned Git branches

Branches are proposed, not a listing of existing repository branches. Create them when their work begins and merge reviewed, tested increments. `develop` is the proposed integration branch; a simpler main-plus-feature workflow remains possible.

| Branch | Purpose |
| --- | --- |
| `main` | Stable tested versions |
| `develop` | Integrate completed features |
| `feature/project-setup` | Repository foundation |
| `feature/data-pipeline` | Ingestion, cleaning, validation |
| `feature/contextual-data` | External data sources and features |
| `feature/transaction-classification` | Transaction categorization |
| `feature/ml-electricity` | Electricity consumption forecasting |
| `feature/ml-rent` | Rental forecasting |
| `feature/ml-groceries` | Grocery expenditure forecasting |
| `feature/ml-fuel` | Fuel expenditure forecasting |
| `feature/ml-automotive` | Irregular vehicle expenditure |
| `feature/ml-discretionary` | Behavioural spending risk |
| `feature/ml-income` | Income forecasting |
| `feature/liquidity-engine` | Balance and shortage forecasts |
| `feature/risk-engine` | Financial risk and scenario modelling |
| `feature/funding-optimization` | Eligible transfer recommendations |
| `feature/notifications` | Independent financial alerts |
| `feature/banking-simulator` | Virtual bank service |
| `feature/transaction-ledger` | Ledger, settlement, reconciliation |
| `feature/consent` | Permissions and authorization |
| `feature/crypto-agility` | Versioned cryptographic policies |
| `feature/pqc-signatures` | ML-DSA signing and verification |
| `feature/pqc-key-establishment` | ML-KEM and secure communication |
| `feature/key-management` | Key lifecycle controls |
| `feature/backend` | Application API and integration |
| `feature/ui-foundation` | Frontend design system |
| `feature/frontend` | Customer and research interfaces |
| `feature/ml-explainability` | Model and decision explanations |
| `feature/local-llm` | Local inference integration |
| `feature/financial-assistant` | Grounded financial interaction |
| `research/blended-data` | Contextual feature experiments |
| `research/data-drift` | Temporal generalization experiments |
| `research/chronos` | Foundation model comparison |
| `research/model-benchmarks` | Comparative ML evaluation |
| `research/pqc-benchmarks` | Cryptographic evaluation |
| `feature/multi-currency` | Future multi-currency support |
| `feature/fx-engine` | Future FX quotes and conversion |
| `feature/fx-policy` | Future exchange-rate constraints |
| `feature/cross-border-settlement` | Future international simulation |
| `integration/wise-sandbox` | Optional future payment sandbox |

## Proposed repository layout

```text
FLOWORA/
├── data/
│   ├── raw/                  # electricity, rent, groceries, fuel
│   ├── external/             # weather, tariffs, prices, inflation
│   ├── interim/
│   ├── processed/
│   └── synthetic/
├── src/flowora/
│   ├── data_engine/
│   ├── ml/
│   │   ├── recurring/        # electricity, rent, groceries, fuel
│   │   ├── irregular/
│   │   ├── behavioural/
│   │   ├── income/
│   │   ├── evaluation/
│   │   └── explainability/
│   ├── financial_engine/
│   ├── security/
│   ├── assistant/
│   ├── notifications/
│   ├── integrations/
│   ├── api/
│   ├── database/
│   └── core/
├── services/virtual_bank/    # independent banking service
├── frontend/                # customer portal and research console
├── notebooks/
├── research/
├── artifacts/
├── benchmarks/
├── tests/
├── configs/
├── scripts/
├── docs/
├── infrastructure/
└── README.md
```

This is the intended layout, not a verified snapshot of the current repository. Create directories as required. Keep raw/processed data, large model weights, secrets and private keys outside Git tracking; track source metadata and reproducible scripts instead.

## Local development constraints

Target development hardware: AMD Ryzen 7 260, NVIDIA RTX 5050 Laptop GPU (115 W, 8 GB VRAM), 16 GB RAM, integrated Radeon GPU and AMD NPU. Prefer CPU-native PQC and memory-efficient data processing. Aggregate large CSVs with DuckDB or Polars before training; avoid loading the full London dataset into RAM. A 100–150 GB free SSD budget is a planning estimate, not a measured requirement.

Installation and execution instructions will be added when the corresponding runnable modules and dependency manifests exist.

## Current progress

- [x] Initial concept and proposed architecture
- [x] Part A dataset acquisition (reported)
- [ ] Electricity data inspection, cleaning decisions and EDA
- [ ] Electricity baseline, feature engineering and model evaluation
- [ ] Rent, groceries and fuel modules
- [ ] Parts B and C
- [ ] Financial intelligence and notifications
- [ ] Virtual banking infrastructure
- [ ] Post-quantum security and benchmarks
- [ ] Customer frontend, explainability and interaction
- [ ] Integrated evaluation and documentation

**Immediate next step:** inspect the electricity files, resolve duplicate/missing readings, assess meter coverage and define leakage-safe consumption forecasting targets before training any models.

## References

- [NIST FIPS 203 — ML-KEM](https://csrc.nist.gov/pubs/fips/203/final)
- [NIST FIPS 204 — ML-DSA](https://csrc.nist.gov/pubs/fips/204/final)
- [NIST Post-Quantum Cryptography Project](https://csrc.nist.gov/projects/post-quantum-cryptography)
- [BIS Project Leap](https://www.bis.org/about/bisih/topics/cyber_security/leap.htm)
- [Chronos forecasting repository](https://github.com/amazon-science/chronos-forecasting)
- [AI in Financial Services specialization](https://www.coursera.org/specializations/ai-financial-services-foundations-future-trends)

## Disclaimer and licensing

FLOWORA is an educational research and portfolio prototype, not a licensed banking service, investment advisory product or production payment system. No live money movement, validated financial advice or complete quantum-safety claim is made. A project software licence has not yet been selected; third-party datasets and models retain their respective licences.
