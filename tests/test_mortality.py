import pandas as pd
from opioid_data_project.mortality import (to_annual_panel, clean_cdc_mortality)

#test if NY and NYC counts are combined correctly in the annual panel
def test_ny_nyc_combination():
    """Combine NY and NYC counts without duplicating New York records."""

    mortality = pd.DataFrame({
        "state": ["NY", "YC", "CA"],
        "year": [2019, 2019, 2019],
        "period_end": pd.to_datetime([
            "2019-12-31",
            "2019-12-31",
            "2019-12-31"
        ]),
        "data_value": [1344, 1004, 2000],
        "predicted_value": [1441, 1005, 2100],
        "missing_reason": ["available", "available", "available"]
    })

    result = to_annual_panel(mortality)

    ny = result[result["state"] == "NY"].iloc[0]

    assert ny["data_value"] == 2348
    assert ny["predicted_value"] == 2446
    assert (result["state"] == "NY").sum() == 1
    assert "YC" not in result["state"].values
    assert len(result) == 2

#test if NY and NYC counts are preserved as missing when either component is unavailable
def test_ny_missing_component():
    """Preserve missing counts when either NY or NYC is unavailable."""

    mortality = pd.DataFrame({
        "state": ["NY", "YC"],
        "year": [2019, 2019],
        "period_end": pd.to_datetime([
            "2019-12-31",
            "2019-12-31"
        ]),
        "data_value": [1344, float("nan")],
        "predicted_value": [1441, float("nan")],
        "missing_reason": ["available", "suppressed"]
    })

    result = to_annual_panel(mortality)

    ny = result[result["state"] == "NY"].iloc[0]

    assert pd.isna(ny["data_value"])
    assert pd.isna(ny["predicted_value"])
    assert ny["missing_reason"] == "missing_component"
    assert len(result) == 1

#test if missingness is classified correctly based on CDC footnotes
def test_clean_cdc_missingness():
    """Classify missing mortality counts using CDC footnotes."""

    raw = pd.DataFrame({
        "state": ["AK", "ND", "PA", "NY"],
        "year": ["2019"] * 4,
        "month": ["December"] * 4,
        "data_value": [None, None, None, "100"],
        "predicted_value": [None, None, None, "105"],
        "percent_complete": ["90"] * 4,
        "percent_pending_investigation": ["2"] * 4,
        "footnote": [
            "Data not shown due to low data quality.",
            "Data suppressed (<10).",
            "Underreported due to incomplete data. Data not shown due to low data quality.",
            "Numbers may differ from published reports."
        ]
    })

    result = clean_cdc_mortality(raw)

    reasons = result.set_index("state")["missing_reason"]

    assert reasons["AK"] == "low_data_quality"
    assert reasons["ND"] == "suppressed"
    assert reasons["PA"] == "underreported_low_quality"
    assert reasons["NY"] == "available"
    assert pd.isna(result.loc[0, "data_value"])
    assert result.loc[3, "data_value"] == 100
    assert result.loc[3, "period_end"] == pd.Timestamp("2019-12-31")