# Opioid Mortality and Unemployment Data Project

## Overview

This Python package aims to automate the retrieval, cleaning, and integration of U.S. synthetic opioid overdose mortality data from the Centers for Disease Control and Prevention (CDC) and state-level unemployment data from the Bureau of Labor Statistics (BLS). This pipeline standardizes reporting periods and state identifiers and merges the two datasets into an annual state-year panel for exploratory data analysis and quantitative social science research. The package is designed to support reproducible data collection and preparation.

## Data Source

| Source | Dataset | Variables | Access |
|---|---|---|---|
| CDC | Provisional Drug Overdose Death Counts | Synthetic opioid deaths (T40.4), reported and predicted counts | Socrata API |
| BLS | Local Area Unemployment Statistics (LAUS) | Annual state-level unemployment rates | BLS Public Data API v2 |

Note: both datasets are retrieved through their respective APIs. The pipeline uses December-ending mortality data and BLS annual averages to construct the state-year panel.

## Features

### Core functions
- Automated API retreival 
  - Retrieve synthetic opioid mortality data from the CDC Socrata API using offset-based pagination.
  - Fetch state-level unemployment data through the BLS API v2, with API key authentication and request batching.
- Data cleaning and standardization
  - Convert numeric variables and standardize reporting dates.
  - Preserve missing mortality observations and classify missingness using CDC footnotes
- Panel data construction and validation
  - Merge mortality and unemployment data using state-year identifiers.
  - Check for duplicate keys, unmatched observations, and missing data.
  - Validate the resulting dataset using automated tests and data quality checks.

### Special Features
- Temporal and geographic information alignment
  - Extract December-ending observations from CDC rolling 12-month mortality counts to construct annual data.
  - Use annual average (M13) unemployment rate from BLS.
  - Combine New York State and New York City mortality records into a single state-level observation.
- Reproducible data extraction and processing
  - Run the complete pipeline without manually downloading or merging datasets.
  - Retrieve the latest published source data whenever the pipeline is executed.

### Testing and Validations
- Data integrity check
  - Validate unique state-year identifiers and identify unmatched observations.
  - Check missing data and geographic coverage in the resulting dataset.
- Automated testing
  - Use pytest and mocked API responses to test pagination, batching, data transformation, merging, and error handling.

 ## Installation & Configuration

Clone the repository and install the project dependencies using `uv`:
```bash
git clone git@github.come: kiwi231215/opioid-mortality-unemployment-datapipeline.git
cd opioid-mortality-unemployment-datapipeline.git
uv sync
```

The BLS API v2 requires a registration key to retrieve unemployment data.
1. Request a free API key from the website [BLS API Registration page](https://data.bls.gov/registrationEngine/).
2. Create a `.env` file in the project root directory.
3. Add your API key to the file:

   ```dotenv
   BLS_API_KEY=your_api_key_here
   ```

4. Load the environment variable before running the pipeline.

The `.env` file is excluded from Git tracking to prevent accidental exposure of API credentials.

## Usage

### Generate the State-Yeal Panel

To retrieve and merge the latest published CDC mortality and BLS unemployment data, please run the following code:
```python
from dotenv import load_dotenv
from opioid_data_project.panel import update_panel

load_dotenv()
panel = update_panel()
print(panel.head())
```

If wants to specify a year range:
```python
panel = update_panel(start_year=2019, end_year=2020)
```

### Export the dataset

Specify output_path to save the panel as CSV or Parquet:

```python
panel = update_panel(
    start_year=2019,
    end_year=2020,
    output_path="data/opioid_panel.csv"
)
```

The exported dataset should include the folloing columns:

|  Columns  |  Description  |
| --- | ---
| state          | state abbreviation              |
| year               | calendar year                                |
| data_value                   | number of reported synthetic opioid mortality                                             |
| predicted_value                             | number of predicted synthetic opioid mortality                                                                                     |
| missing_reason                                            | reasons of missing observations                                                                                                                                   |
| unemployment_rate                                                          | average annual unemployment rate (%)                                                                                                                                                                  |


## Data Coverage & Limitations

In general, the available dataset provides a better understanding of data set variables and the relationships between them, but the causality between variables could not be established. This is for the preliminary research data collection.

- Temporal coverage: currently the earliest data on CDC start from 2015. Available years depend on the latest published CDC and BLS records.
- Geographic coverage: data for Louisiana (LA) was absent from the CDC dataset.
- Missing data: Some mortality counts are suppressed or flagged for low data quality.
- Provisional mortality counts: CDC observations are provisional counts, not finalized annual mortality rates.
- Data updates: the update_panel() function retrieves currently published API data, and the results may vary on different retreival dates.

## Testing & Documentation

### Testing

Run the automated tests using pytest in the `uv` environment:

```bash
uv run python -m pytest tests/ -v
```

The test suite covers API pagination, BLS request batching, missing-data handling, geographic harmonization, panel merging, and API error handling. Tests use mocked API responses and do not require an active internet connection or API key.

### Documentation

Build the Sphinx documentation locally:

```bash
uv run sphinx-build -b html docs docs/_build/html
```

Open `docs/_build/html/index.html` to view the API reference.

An example Jupyter notebook (vignette) demonstrates the complete data retrieval and processing workflow.

The full API documentation is available on [Read the Docs](https://opioid-mortality-unemployment-datapipeline.readthedocs.io/en/latest/#)
