from opioid_data_project.mortality import fetch_cdc_mortality
from opioid_data_project.unemployment import (fetch_bls_unemployment,STATE_FIPS)
import pytest
import requests

#test if the pagination logic in fetch_cdc_mortality correctly retrieves all records across multiple API pages
def test_cdc_pagination(monkeypatch):
    """Fetch all CDC records across multiple API pages."""

    records = [
        {"state": "NY", "year": "2019"},
        {"state": "CA", "year": "2019"},
        {"state": "TX", "year": "2019"},
        {"state": "AK", "year": "2019"},
        {"state": "FL", "year": "2019"}
    ]

    requested_offsets = []
    class FakeResponse:
        """Simulate a successful HTTP response containing CDC records."""
        def __init__(self, data):
            self.data = data

        def raise_for_status(self):
            pass

        def json(self):
            return self.data

    def fake_get(url, params, timeout):
        """Simulate the CDC API pagination behavior."""
        offset = params["$offset"]
        limit = params["$limit"]

        requested_offsets.append(offset)
        #mock the API pagination
        page = records[offset:offset + limit]

        return FakeResponse(page)
    
    #replace the real API request with the simulated response
    monkeypatch.setattr("opioid_data_project.mortality.requests.get", fake_get)

    result = fetch_cdc_mortality(page_size=2)

    assert len(result) == 5
    assert requested_offsets == [0, 2, 4]
    assert result["state"].tolist() == ["NY", "CA", "TX", "AK", "FL"]

#test if the BLS API batching logic correctly splits 51 series into batches of 50 and 1
def test_bls_batching(monkeypatch):
    """Split 51 BLS series into batches of 50 and 1."""

    # Construct series IDs for 50 states and DC
    series_ids = {
        state: f"LAUST{fips}0000000000003"
        for state, fips in STATE_FIPS.items()
    }

    requested_batches = []

    class FakeResponse:
        """Simulate a successful BLS API response."""

        def __init__(self, data):
            self.data = data

        def raise_for_status(self):
            pass

        def json(self):
            return self.data

    def fake_post(url, json, timeout):
        """Return annual records for the requested series."""

        batch = json["seriesid"]
        requested_batches.append(batch)

        fake_series = [
            {"seriesID": series_id, "data": [{"year": "2019", "period": "M13", "value": "4.0"}]}
            for series_id in batch
        ]

        return FakeResponse({
            "status": "REQUEST_SUCCEEDED",
            "Results": {"series": fake_series}
        })
    #set up a simulated envrionment variable to replace the real API request with the simulated response
    monkeypatch.setenv("BLS_API_KEY", "test_key")
    monkeypatch.setattr("opioid_data_project.unemployment.requests.post", fake_post)

    result = fetch_bls_unemployment(
        series_ids=series_ids,
        start_year=2019,
        end_year=2019
    )

    assert len(requested_batches) == 2
    assert [len(batch) for batch in requested_batches] == [50, 1]
    assert len(result) == 51
    assert result["state"].nunique() == 51
    assert (result["unemployment_rate"] == 4.0).all()

#test if the CDC API request raises an HTTPError when the request fails
def test_cdc_http_error(monkeypatch):
    """Raise an HTTPError when the CDC API request fails."""

    class FakeResponse:
        def raise_for_status(self):
            raise requests.HTTPError("503 Service Unavailable")

    def fake_get(url, params, timeout):
        return FakeResponse()

    monkeypatch.setattr(
        "opioid_data_project.mortality.requests.get",
        fake_get
    )

    with pytest.raises(requests.HTTPError, match="503"):
        fetch_cdc_mortality(page_size=2)

#test if the CDC API request raises an HTTPError when the request fails
def test_bls_api_error(monkeypatch):
    """Raise a ValueError when the BLS API reports a failed request."""

    class FakeResponse:
        """Simulate a BLS response containing an API-level error."""
        #if the HTTP request fails
        def raise_for_status(self):
            pass
        #return a JSON response indicating a failed request
        def json(self):
            return {
                "status": "REQUEST_FAILED",
                "message": ["Invalid series ID"],
                "Results": {}
            }
    #simulate the BLS API request to return a failed response
    def fake_post(url, json, timeout):
        return FakeResponse()

    monkeypatch.setenv("BLS_API_KEY", "test_key")
    monkeypatch.setattr("opioid_data_project.unemployment.requests.post", fake_post)

    with pytest.raises(ValueError, match="BLS API error"):
        fetch_bls_unemployment(
            series_ids={"NY": "INVALID_SERIES"},
            start_year=2019,
            end_year=2020
        )