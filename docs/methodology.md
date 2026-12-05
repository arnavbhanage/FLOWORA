# Methodology

The electricity workflow is organized into inspection, exploratory analysis,
feature engineering, baseline modeling, comparison, and evaluation stages.

1. Inspect source data and document its schema, quality issues, and time span.
2. Explore distributions, trends, seasonality, and missingness.
3. Define preprocessing and features using only information available at
   prediction time.
4. Establish a simple baseline before evaluating more complex models.
5. Use chronological splits for time-dependent data to avoid training on
   future observations.
6. Report metrics alongside the evaluation period, units, and any limitations.

No target definition, forecasting horizon, or production model is assumed by
this scaffold; those choices should be documented once the dataset and use case
are selected.
