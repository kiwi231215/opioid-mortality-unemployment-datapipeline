import os
import requests
import pandas as pd

BLS_URL = "https://api.bls.gov/publicAPI/v2/timeseries/data/"

STATE_FIPS = {
    "AL": "01", "AK": "02", "AZ": "04", "AR": "05",
    "CA": "06", "CO": "08", "CT": "09", "DE": "10",
    "DC": "11", "FL": "12", "GA": "13", "HI": "15",
    "ID": "16", "IL": "17", "IN": "18", "IA": "19",
    "KS": "20", "KY": "21", "LA": "22", "ME": "23",
    "MD": "24", "MA": "25", "MI": "26", "MN": "27",
    "MS": "28", "MO": "29", "MT": "30", "NE": "31",
    "NV": "32", "NH": "33", "NJ": "34", "NM": "35",
    "NY": "36", "NC": "37", "ND": "38", "OH": "39",
    "OK": "40", "OR": "41", "PA": "42", "RI": "44",
    "SC": "45", "SD": "46", "TN": "47", "TX": "48",
    "UT": "49", "VT": "50", "VA": "51", "WA": "53",
    "WV": "54", "WI": "55", "WY": "56"
}

#function 1: access data from BLS API for multiple states and return a pandas dataframe
def fetch_bls_unemployment(series_ids, start_year, end_year):
    
    """
    Fetch annual state-level unemployment rates from the BLS API.

    Retrieve multiple BLS time series using batches of up to 50
    series per request. Extract annual average unemployment rates
    (period M13) and map series IDs to state abbreviations.

    Parameters
    ----------
    series_ids : dict
        Mapping of state abbreviations to BLS series IDs.
        For example, {"NY": "LAUST360000000000003"}.
    start_year : int
        First year to retrieve, inclusive.
    end_year : int
        Last year to retrieve, inclusive.

    Returns
    -------
    pandas.DataFrame
        Annual unemployment observations with columns state,
        year, and unemployment_rate, sorted by state and year.

    Raises
    ------
    ValueError
        If no series IDs are provided, the BLS_API_KEY environment
        variable is missing, or the BLS API reports an error.
    requests.HTTPError
        If an HTTP request fails.

    Notes
    -----
    The API registration key is read from the BLS_API_KEY environment
    variable and must not be hardcoded.

    BLS period M13 represents the annual average unemployment rate,
    not the December unemployment rate (M12).

    Requests are divided into batches of at most 50 series.
    The requested year range must also respect BLS API limits.

    Examples
    --------
    >>> series_ids = {"NY": "LAUST360000000000003"}
    >>> unemployment = fetch_bls_unemployment(
    ...     series_ids, start_year=2019, end_year=2020
    ... )
    >>> unemployment[["state", "year", "unemployment_rate"]].head()
    """


    api_key = os.getenv("BLS_API_KEY")

    if not api_key:
        raise ValueError("BLS_API_KEY environment variable is missing")

    if len(series_ids) <1:
        raise ValueError("Provide between 1 and 50 series")
    
    #reverse the mapping: series ID -> state abbreviation
    id_to_state = {
        series_id: state
        for state, series_id in series_ids.items()
    }

    annual_records = []
    series_list = list(series_ids.values())
    #interate through each series and its records to filter for annual records (period M13)
    for i in range(0, len(series_list), 50):
        #batch the series IDs to avoid exceeding the BLS API limit of 50 series per request
        batch = series_list[i:i + 50]

        payload = {
            "seriesid": batch,
            "startyear": str(start_year),
            "endyear": str(end_year),
            "annualaverage": True,
            "registrationkey": api_key
        }
        response = requests.post(BLS_URL, json=payload, timeout=30)
        response.raise_for_status()
        result = response.json()

        if result["status"] != "REQUEST_SUCCEEDED": 
            raise ValueError(f"BLS API error: {result.get('message')}")

        for series in result["Results"]["series"]: 
            state = id_to_state[series["seriesID"]]

            for record in series["data"]:
                if record["period"] == "M13":
                    annual_records.append({
                        "state": state,
                        "year": int(record["year"]),
                        "unemployment_rate": float(record["value"])
                    })

    df = pd.DataFrame(annual_records, columns=["state", "year", "unemployment_rate"])
    return df.sort_values(["state", "year"]).reset_index(drop=True)