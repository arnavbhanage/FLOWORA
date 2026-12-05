# FLOWORA

FLOWORA is a Python project for exploring and modeling recurring household
expenses, beginning with electricity bills.

## Project layout

- `data/raw/`: original, unmodified datasets by expense category
- `data/external/`: third-party data
- `data/interim/`: intermediate data produced during preprocessing
- `data/processed/`: analysis-ready data
- `src/flowora/`: reusable Python package code
- `notebooks/electricity/`: exploratory and modeling notebooks
- `artifacts/models/`: trained model artifacts
- `artifacts/metrics/`: evaluation outputs
- `configs/electricity.yaml`: electricity pipeline settings
- `tests/unit/`: unit tests
- `docs/`: dataset and methodology documentation

## Setup

Create and activate a virtual environment, then install the project and its
development dependencies:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -e ".[dev]"
```

## Development

Run unit tests with:

```powershell
pytest
```

The electricity modules and notebooks are scaffolding. Add a dataset and
document its schema before implementing preprocessing, feature engineering,
training, and prediction.
