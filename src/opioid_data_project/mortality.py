import requests
import pandas as pd

#fetch synthetic opioid mortality records from the CDC API
CDC_URL = "https://data.cdc.gov/resource/xkb8-kh2a.json"
SYNTHETIC_OPIOIDS = "Synthetic opioids, excl. methadone (T40.4)"

#function1: access data from CDC API and return a pandas dataframe
def fetch_cdc_mortality(page_size=1000):
    
    """
    Fetch synthetic opioid mortality records from the CDC API.

    Retrieve provisional mortality records for synthetic opioids
    excluding methadone (ICD-10 code T40.4). Use offset-based
    pagination to collect records across multiple API requests.

    Parameters
    ----------
    page_size : int, optional
        Maximum number of records requested per API call.
        Default is 1000.

    Returns
    -------
    pandas.DataFrame
        Raw CDC mortality records containing state identifiers,
        reporting periods, mortality counts, and CDC footnotes.
        Numeric values and missingness are not yet standardized.

    Raises
    ------
    requests.HTTPError
        If the CDC API returns an unsuccessful HTTP status.

    Notes
    -----
    The CDC API uses offset-based pagination. Each request specifies
    a limit and an offset, and retrieval continues until a page
    contains fewer records than the requested page size.

    The returned mortality data are provisional 12-month-ending
    counts, not finalized annual mortality rates.

    This function retrieves raw records. Use clean_cdc_mortality()
    and to_annual_panel() for subsequent data processing.

    Examples
    --------
    >>> raw = fetch_cdc_mortality(page_size=500)
    >>> raw[["state", "year", "month", "data_value"]].head()
    """


    if page_size < 1:
        raise ValueError("page_size must be positive")

    all_records = []
    offset = 0

    while True:
        params = {
            "$where": f"indicator = '{SYNTHETIC_OPIOIDS}'",
            "$limit": page_size,
            "$offset": offset,
            "$order": ":id"
        }

        response = requests.get(
            CDC_URL,
            params=params,
            timeout=30
        )

        response.raise_for_status()
        records = response.json()

        all_records.extend(records)

        if len(records) < page_size:
            break

        offset += page_size

    return pd.DataFrame(all_records)

#function2: clean CDC synthetic opioid mortality data
def clean_cdc_mortality(df):
    
    """
    Clean and standardize raw CDC synthetic opioid mortality records.

    Convert numeric fields, construct month-end dates, and classify
    missing reported mortality counts using the original CDC footnotes.
    Missing values are preserved rather than replaced with zeros.

    Parameters
    ----------
    df : pandas.DataFrame
        Raw CDC synthetic opioid mortality records, typically returned
        by fetch_cdc_mortality(). Expected columns include state,
        year, month, data_value, predicted_value, footnote,
        percent_complete, and percent_pending_investigation.

    Returns
    -------
    pandas.DataFrame
        A cleaned copy of the input data with numeric columns,
        a standardized period_end date, and a missing_reason column.
        Original CDC footnotes and missing values are retained.

    Raises
    ------
    ValueError
        If duplicate state-year-month observations are detected.

    Examples
    --------
    >>> raw = fetch_cdc_mortality()
    >>> cleaned = clean_cdc_mortality(raw)
    >>> cleaned[["state", "period_end", "data_value", "missing_reason"]].head()
    """


    df = df.copy()

    #convert numeric columns
    numeric_cols = [
        "year",
        "data_value",
        "predicted_value",
        "percent_complete",
        "percent_pending_investigation"
    ]

    for col in numeric_cols:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    #create a standardized period-end date
    df["period_end"] = pd.to_datetime(
        df["month"] + " " + df["year"].astype("string"),
        format="%B %Y",
        errors="coerce"
    ) + pd.offsets.MonthEnd(0)

    #classify reasons for missing reported counts
    def classify_missing(row):
        if pd.notna(row["data_value"]):
            return "available"

        note = str(row["footnote"]).lower()

        if "underreported" in note:
            return "underreported_low_quality"
        elif "suppressed" in note:
            return "suppressed"
        elif "low data quality" in note:
            return "low_data_quality"
        else:
            return "unknown"

    df["missing_reason"] = df.apply(classify_missing, axis=1)

    #validate unique geographic-period observations
    if df.duplicated(
        subset=["state", "year", "month"]
    ).any():
        raise ValueError("Duplicate state-year-month records found")

    return df

#function3: convert CDC synthetic opioid mortality data to annual panel
def to_annual_panel(df):
    
    """
    Convert cleaned CDC mortality records into an annual state-year panel.

    Select December-ending observations, which represent calendar-year
    mortality counts within the CDC rolling 12-month reporting system.
    Combine New York State (excluding NYC) and New York City into a
    single New York State observation. Exclude the national-level
    statistics and Puerto Rico statistics.

    Parameters
    ----------
    df : pandas.DataFrame
        Cleaned CDC mortality records, typically returned by
        clean_cdc_mortality(). Required columns are state, year,
        period_end, data_value, predicted_value, and missing_reason.

    Returns
    -------
    pandas.DataFrame
        Annual state-year mortality observations containing state,
        year, data_value, predicted_value, and missing_reason.
        If either NY or NYC has a missing mortality count, the
        combined count remains missing rather than treating it as zero.

    Notes
    -----
    December-ending rolling counts cover January through December
    of the corresponding year. Monthly rolling counts must not
    be summed to produce annual counts.

    New York State and NYC are separate geographic units in the
    source data. Their reported and predicted counts are summed
    separately, with missing combined reported counts labeled
    as missing_component.

    Examples
    --------
    >>> cleaned = clean_cdc_mortality(fetch_cdc_mortality())
    >>> annual = to_annual_panel(cleaned)
    >>> annual[["state", "year", "data_value"]].head()
    """


    annual = df[df["period_end"].dt.month == 12].copy()

    annual = annual[
        [
            "state",
            "year",
            "data_value",
            "predicted_value",
            "missing_reason"
        ]
    ]

    #separate New York State (excluding NYC) and NYC
    ny = annual[annual["state"] == "NY"].set_index("year")
    yc = annual[annual["state"] == "YC"].set_index("year")

    #combine reported and predicted counts
    ny_combined = pd.DataFrame({
        "state": "NY",
        "year": ny.index,
        "data_value": ny["data_value"] + yc["data_value"],
        "predicted_value": ny["predicted_value"] + yc["predicted_value"]
    }).reset_index(drop=True)

    #identify missing values after combining
    ny_combined["missing_reason"] = "available"
    ny_combined.loc[ny_combined["data_value"].isna(),"missing_reason"] = "missing_component"

    #remove the original NY and YC rows
    annual = annual[~annual["state"].isin(["NY", "YC"])]

    #add the combined NY rows
    annual = pd.concat([annual, ny_combined],ignore_index=True)

    #exclude national aggregate and Puerto Rico
    annual = annual[~annual["state"].isin(["US", "PR"])]
    annual = annual.sort_values(["state", "year"]).reset_index(drop=True)

    return annual