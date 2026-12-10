import pandas as pd
from pathlib import Path
from opioid_data_project.unemployment import STATE_FIPS

#load the latest exported panel
project_root = Path(__file__).resolve().parent.parent
panel_path = project_root / "data" / "opioid_panel.csv"

df = pd.read_csv(panel_path)

#validate panel structure
assert not df.empty
assert not df.duplicated(["state", "year"]).any()
assert df["unemployment_rate"].between(0, 100).all()
assert df["year"].notna().all()
assert df["state"].notna().all()

print("Structural validation passed!")
print("Observations:", len(df))
print("Geographic units:", df["state"].nunique())
print("Year range:", df["year"].min(), "-", df["year"].max())
print("Missing mortality counts:", df["data_value"].isna().sum())
print("Missing unemployment rates:", df["unemployment_rate"].isna().sum())


#compare actual geographic coverage with 50 states + DC
expected_states = set(STATE_FIPS.keys())
actual_states = set(df["state"].unique())

missing_states = expected_states - actual_states
unexpected_states = actual_states - expected_states

print("\nGeographic coverage validation:")
print("Missing states:", sorted(missing_states))
print("Unexpected regions:", sorted(unexpected_states))

#check that all observed regions are valid state-level units
assert not unexpected_states
#verify that NYC is not retained as a separate observation
assert "YC" not in actual_states
#verify that US as a national level jurisdiction and Puerto Rico are excluded
assert "US" not in actual_states
assert "PR" not in actual_states

print("Geographic validation passed!")

#reconcile New York's 2019 counts with source observations
ny_2019 = df.loc[(df["state"] == "NY") & (df["year"] == 2019)]

assert len(ny_2019) == 1
#calculate expected reported and predicted counts by summing NY and NYC values from the source data
expected_reported = 1344 + 1004
expected_predicted = 1441 + 1005

assert ny_2019["data_value"].iloc[0] == expected_reported
assert ny_2019["predicted_value"].iloc[0] == expected_predicted

print("\nNumerical reconciliation passed!")
print("NY 2019 reported deaths:", expected_reported)
print("NY 2019 predicted deaths:", expected_predicted)