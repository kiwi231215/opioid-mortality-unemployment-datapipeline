from datetime import date
from os import path
from pathlib import Path
#from morality import necessary developed functions
from opioid_data_project.mortality import (
    fetch_cdc_mortality,
    clean_cdc_mortality,
    to_annual_panel
)
#from unemployment import necessary developed functions
from opioid_data_project.unemployment import (
    fetch_bls_unemployment,
    STATE_FIPS
)
import pandas as pd

#function: merge CDC mortality and BLS unemployment data into a state-year panel
def merge_panel(mortality_df, unemployment_df):
    
    """
    Merge annual CDC mortality and BLS unemployment data.

    Perform a left merge on state and year, preserving all mortality
    observations. Validate that each state-year combination is unique
    in both datasets and that every mortality observation has a
    matching BLS unemployment record.

    Parameters
    ----------
    mortality_df : pandas.DataFrame
        Annual CDC mortality data containing state, year,
        data_value, predicted_value, and missing_reason.
    unemployment_df : pandas.DataFrame
        Annual BLS unemployment data containing state, year,
        and unemployment_rate.

    Returns
    -------
    pandas.DataFrame
        A state-year panel combining mortality counts, missingness
        information, and unemployment rates, sorted by state and year.

    Raises
    ------
    pandas.errors.MergeError
        If either input contains duplicate state-year keys.
    ValueError
        If any mortality observation has no matching BLS record.

    Notes
    -----
    A left merge preserves all state-year observations from the
    mortality dataset, including those with missing mortality counts.

    The merge uses validate="one_to_one" to enforce key uniqueness
    and indicator=True to identify unmatched records.

    Examples
    --------
    >>> annual = to_annual_panel(
    ...     clean_cdc_mortality(fetch_cdc_mortality())
    ... )
    >>> unemployment = fetch_bls_unemployment(
    ...     {"NY": "LAUST360000000000003"}, 2019, 2020
    ... )
    >>> ny_annual = annual[
    ...     (annual["state"] == "NY") & (annual["year"].between(2019, 2020))
    ... ]
    >>> panel = merge_panel(ny_annual, unemployment)
    >>> panel[["state", "year", "data_value", "unemployment_rate"]].head()
    """


    panel = pd.merge(
        mortality_df,
        unemployment_df,
        on=["state", "year"],
        how="left",
        validate="one_to_one",
        indicator=True
    )

    if (panel["_merge"] != "both").any():
        raise ValueError(
            "Some CDC observations have no matching BLS record"
        )

    return panel.drop(columns="_merge").sort_values(["state", "year"]).reset_index(drop=True)

#function2: update the state-year panel with the latest data from CDC and BLS
def update_panel(start_year=2015, end_year=None, output_path=None):
    
    """
    Retrieve, harmonize, and merge CDC mortality and BLS unemployment data.

    Run the complete data pipeline: fetch CDC synthetic opioid mortality
    records, clean and convert them to annual observations, retrieve
    annual BLS unemployment rates, and merge both sources into a
    validated state-year panel.

    Parameters
    ----------
    start_year : int, optional
        First year to include in the resulting panel. Default is 2015.
    end_year : int or None, optional
        Last year to include, inclusive. If None, use the earlier of
        the latest year available in the CDC annual data and the
        previous calendar year.
    output_path : str or pathlib.Path or None, optional
        Destination for the output dataset. Supported file formats
        are CSV (.csv) and Parquet (.parquet). If None, the panel
        is returned without being saved to disk.

    Returns
    -------
    pandas.DataFrame
        State-year panel containing reported and predicted synthetic
        opioid mortality counts, missingness classification, and
        annual unemployment rates.

    Notes
    -----
    The pipeline retrieves fresh data from the source APIs whenever
    the function is called. It does not run on a fixed schedule.

    A BLS_API_KEY environment variable is required for authentication.
    The key must not be stored in source code or committed to GitHub.

    CDC mortality observations are provisional counts, not mortality
    rates. Missing mortality counts are preserved as missing values.

    The output reflects available source coverage and is not
    guaranteed to contain every US state or every requested year.

    Examples
    --------
    >>> from opioid_data_project.panel import update_panel
    >>> panel = update_panel(start_year=2019, end_year=2020)
    >>> panel[["state", "year", "data_value", "unemployment_rate"]].head()

    To save the data as a CSV file:

    >>> panel = update_panel(
    ...     start_year=2019,
    ...     end_year=2020,
    ...     output_path="data/opioid_panel.csv"
    ... )
    """


    #fetch and process CDC mortality data using the developed functions
    raw_cdc = fetch_cdc_mortality()
    clean_cdc = clean_cdc_mortality(raw_cdc)
    annual_cdc = to_annual_panel(clean_cdc)

    #determine the latest complete calendar year
    latest_cdc_year = int(annual_cdc["year"].max())
    latest_completed_year = date.today().year - 1

    if end_year is None:
        end_year = min(latest_cdc_year, latest_completed_year)

    if start_year > end_year:
        raise ValueError("start_year cannot exceed end_year")

    annual_cdc = annual_cdc[annual_cdc["year"].between(start_year, end_year)].copy()

    #construct all state-level BLS series IDs
    series_ids = {
        state: f"LAUST{fips}0000000000003"
        for state, fips in STATE_FIPS.items()
    }

    #fetch annual unemployment rates
    annual_bls = fetch_bls_unemployment(
        series_ids=series_ids,
        start_year=start_year,
        end_year=end_year
    )

    #merge the two datasets
    final_panel = merge_panel(annual_cdc, annual_bls)

    if output_path is not None:
        path = Path(output_path)
        
        path.parent.mkdir(parents=True, exist_ok=True)

        if path.suffix.lower() == ".csv":
            final_panel.to_csv(path, index=False)
        elif path.suffix.lower() == ".parquet":
            final_panel.to_parquet(path, index=False)
        else:
            raise ValueError("Output format must be .csv or .parquet")

    return final_panel