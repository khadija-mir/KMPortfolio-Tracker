import pytest


def test_adding_an_asset_returns_it(client):
    # normalization so to accept any type of capitalization
    response = client.post(
        "/assets",
        json={"ticker": "ibm", "name": "IBM"},
    )

    assert response.status_code == 201
    assert response.get_json() == {"ticker": "IBM", "name": "IBM"}

    # check the asset was saved, not just returned in the response
    assets = client.get("/assets")
    assert assets.status_code == 200
    assert assets.get_json() == {"assets": [{"ticker": "IBM", "name": "IBM"}]}


def test_listing_assets_shows_added_assets_in_ticker_order(client):
    # add two assets in reverse alphabetical order to ensure API sorts results
    response = client.post("/assets", json={"ticker": "MSFT", "name": "Microsoft"})
    assert response.status_code == 201

    response = client.post("/assets", json={"ticker": "AAPL", "name": "Apple Inc."})
    assert response.status_code == 201

    response = client.get("/assets")

    assert response.status_code == 200
    assert response.get_json() == {
        "assets": [
            {"ticker": "AAPL", "name": "Apple Inc."},
            {"ticker": "MSFT", "name": "Microsoft"},
        ]
    }


@pytest.mark.parametrize("ticker", ["AAPL", "aapl"], ids=["same case", "lowercase"])
def test_duplicate_asset_is_refused(funded_client, ticker):
    # try adding AAPL again, including a lowercase version
    # capitalization shouldn't allow dupe to slip through
    response = funded_client.post(
        "/assets",
        json={"ticker": ticker, "name": "Apple Inc."},
    )

    assert response.status_code == 409
    assert response.get_json() == {"error": "Asset 'AAPL' already exists."}

    # check that the original asset is still the only one (original untouched)
    assets = funded_client.get("/assets")
    assert assets.status_code == 200
    assert assets.get_json() == {"assets": [{"ticker": "AAPL", "name": "Apple Inc."}]}


@pytest.mark.parametrize(
    "body",
    [
        {"ticker": "AAPL"},
        {"ticker": "", "name": "Apple Inc."},
        {"ticker": "ABCDEFGHIJK", "name": "Long Ticker"},
    ],
    ids=["missing name", "empty ticker", "ticker too long"],
)
def test_invalid_asset_is_refused(client, body):
    # missing/invalid fields should be rejected before asset saved
    response = client.post("/assets", json=body)

    assert response.status_code == 400

    # check that the API identifies the invalid request (response = validation error)
    error = response.get_json()
    assert error["error"] == "Invalid request"

    # check that the refused asset was not added = invalid input shouldn't cause partial
    assets = client.get("/assets")
    assert assets.status_code == 200
    assert assets.get_json() == {"assets": []}


def test_blank_ticker_is_refused_by_the_service(client):
    # whitespace shouldn't count as valid ticker
    response = client.post("/assets", json={"ticker": "   ", "name": "Apple Inc."})

    assert response.status_code == 400
    assert response.get_json() == {"error": "Ticker and asset name are required."}

    # invalid asset should not be saved. rejected request should leave asset list empty
    assets = client.get("/assets")
    assert assets.status_code == 200
    assert assets.get_json() == {"assets": []}
