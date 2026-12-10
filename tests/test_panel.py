import pandas as pd
import pytest
from opioid_data_project.panel import merge_panel

#test 1: testing the merge_panel function with valid inputs
def test_merge_panel():
    """Test that mortality and unemployment records merge by state and year."""

    mortality = pd.DataFrame({
        "state": ["NY", "CA"],
        "year": [2019, 2019],
        "data_value": [2348, 1000]
    })

    unemployment = pd.DataFrame({
        "state": ["CA", "NY"],
        "year": [2019, 2019],
        "unemployment_rate": [4.1, 3.9]
    })

    result = merge_panel(mortality, unemployment)

    assert len(result) == 2
    assert result.loc[result["state"] == "NY", "unemployment_rate"].iloc[0] == 3.9
    assert result.loc[result["state"] == "CA", "unemployment_rate"].iloc[0] == 4.1

#test 2: testing the merge_panel function with duplicate state-year keys in mortality data
def test_duplicate_state_year():
    """Test and Reject duplicate state-year keys during merging."""

    mortality = pd.DataFrame({
        "state": ["NY", "NY"],
        "year": [2019, 2019],
        "data_value": [2348, 2500]
    })

    unemployment = pd.DataFrame({
        "state": ["NY"],
        "year": [2019],
        "unemployment_rate": [3.9]
    })

    #negative test: expect a MergeError due to duplicate state-year keys in mortality data
    with pytest.raises(pd.errors.MergeError):
        merge_panel(mortality, unemployment)

#test 3: testing the merge_panel function with unmatched observations
def test_unmatched_observations():
    """Raise an error when mortality records have no matching BLS data."""

    mortality = pd.DataFrame({
        "state": ["NY", "CA"],
        "year": [2019, 2019],
        "data_value": [2348, 1000]
    })

    unemployment = pd.DataFrame({
        "state": ["NY"],
        "year": [2019],
        "unemployment_rate": [3.9]
    })

    with pytest.raises(ValueError, match="no matching BLS record"):
        merge_panel(mortality, unemployment)