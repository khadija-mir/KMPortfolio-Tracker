import pytest


# check that adding an asset returns it with an uppercase ticker
def test_adding_an_asset_returns_it(client):
    # send a lowercase ticker to check that the API normalizes it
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


# check that listing assets shows every asset, sorted by ticker
def test_listing_assets_shows_added_assets_in_ticker_order(client):
    # add two assets in reverse alphabetical order
    response = client.post("/assets", json={"ticker": "MSFT", "name": "Microsoft"})
    assert response.status_code == 201

    response = client.post("/assets", json={"ticker": "AAPL", "name": "Apple Inc."})
    assert response.status_code == 201

    # get the full asset list
    response = client.get("/assets")

    assert response.status_code == 200
    assert response.get_json() == {
        "assets": [
            {"ticker": "AAPL", "name": "Apple Inc."},
            {"ticker": "MSFT", "name": "Microsoft"},
        ]
    }


# check that adding a duplicate asset is refused, whatever the case
@pytest.mark.parametrize("ticker", ["AAPL", "aapl"], ids=["same case", "lowercase"])
def test_duplicate_asset_is_refused(funded_client, ticker):
    # try adding AAPL again, including a lowercase version
    response = funded_client.post(
        "/assets",
        json={"ticker": ticker, "name": "Apple Inc."},
    )

    assert response.status_code == 409
    assert response.get_json() == {"error": "Asset 'AAPL' already exists."}

    # check that the original asset is still the only one
    assets = funded_client.get("/assets")
    assert assets.status_code == 200
    assert assets.get_json() == {"assets": [{"ticker": "AAPL", "name": "Apple Inc."}]}


# check that invalid assets are refused without adding anything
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
    # try adding an asset with invalid information
    response = client.post("/assets", json=body)

    assert response.status_code == 400

    # check that the API identifies the invalid request
    error = response.get_json()
    assert error["error"] == "Invalid request"

    # check that the refused asset was not added
    assets = client.get("/assets")
    assert assets.status_code == 200
    assert assets.get_json() == {"assets": []}


# check that the service still refuses a blank ticker the form lets through
def test_blank_ticker_is_refused_by_the_service(client):
    # send whitespace instead of an actual ticker
    response = client.post("/assets", json={"ticker": "   ", "name": "Apple Inc."})

    assert response.status_code == 400
    assert response.get_json() == {"error": "Ticker and asset name are required."}

    # check that the invalid asset was not saved
    assets = client.get("/assets")
    assert assets.status_code == 200
    assert assets.get_json() == {"assets": []}
