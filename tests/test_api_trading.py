from datetime import date

import pytest


# build the expected trade response using today's date
def expected_trade(side, quantity, price):
    return {
        "portfolio": "Growth",
        "ticker": "AAPL",
        "side": side,
        "quantity": f"{quantity:.4f}",
        "price_per_share": f"{price:.4f}",
        "trade_date": date.today().isoformat(),
    }


# buys


def test_buying_takes_the_cost_from_cash(funded_client, set_market_price):
    set_market_price("100")

    response = funded_client.post(
        "/portfolios/Growth/buys",
        json={"ticker": "AAPL", "quantity": "3"},
    )

    assert response.status_code == 201
    assert response.get_json() == expected_trade("buy", 3, 100)
    assert funded_client.get("/account").get_json() == {"cash_balance": "700.00"}


def test_buying_with_exactly_enough_cash_is_allowed(funded_client, set_market_price):
    set_market_price("100")

    response = funded_client.post(
        "/portfolios/Growth/buys",
        json={"ticker": "AAPL", "quantity": "10"},
    )

    assert response.status_code == 201
    assert funded_client.get("/account").get_json() == {"cash_balance": "0.00"}


def test_buying_one_cent_more_than_cash_is_refused(funded_client, set_market_price):
    set_market_price("100")

    response = funded_client.post(
        "/portfolios/Growth/buys",
        json={"ticker": "AAPL", "quantity": "10.0001"},
    )

    assert response.status_code == 400
    assert response.get_json() == {
        "error": (
            "Insufficient funds. Available cash: $1000.00; amount needed: $1000.01."
        )
    }
    assert funded_client.get("/account").get_json() == {"cash_balance": "1000.00"}


def test_buying_more_than_cash_is_refused(funded_client, set_market_price):
    set_market_price("100")

    response = funded_client.post(
        "/portfolios/Growth/buys",
        json={"ticker": "AAPL", "quantity": "11"},
    )

    assert response.status_code == 400
    assert response.get_json() == {
        "error": (
            "Insufficient funds. Available cash: $1000.00; amount needed: $1100.00."
        )
    }
    assert funded_client.get("/account").get_json() == {"cash_balance": "1000.00"}


def test_buying_in_an_unknown_portfolio_is_refused(funded_client, set_market_price):
    set_market_price("100")

    response = funded_client.post(
        "/portfolios/Income/buys",
        json={"ticker": "AAPL", "quantity": "1"},
    )

    assert response.status_code == 404
    assert response.get_json() == {"error": "No portfolio named 'Income' exists."}
    assert funded_client.get("/account").get_json() == {"cash_balance": "1000.00"}


def test_buying_an_unknown_asset_is_refused(funded_client, set_market_price):
    set_market_price("100")

    response = funded_client.post(
        "/portfolios/Growth/buys",
        json={"ticker": "ZZZ", "quantity": "1"},
    )

    assert response.status_code == 404
    assert response.get_json() == {"error": "No asset exists with ticker 'ZZZ'."}
    assert funded_client.get("/account").get_json() == {"cash_balance": "1000.00"}


@pytest.mark.parametrize(
    "body",
    [
        {"ticker": "AAPL", "quantity": 1},
        {"ticker": "AAPL", "quantity": "0"},
        {"ticker": "AAPL", "quantity": "-1"},
        {"ticker": "AAPL", "quantity": "1.00001"},
        {"quantity": "1"},
    ],
    ids=[
        "quantity not text",
        "zero quantity",
        "negative quantity",
        "too many decimal places",
        "missing ticker",
    ],
)
def test_invalid_buy_is_refused(funded_client, set_market_price, body):
    set_market_price("100")

    response = funded_client.post("/portfolios/Growth/buys", json=body)

    assert response.status_code == 400
    assert response.get_json()["error"] == "Invalid request"
    assert funded_client.get("/account").get_json() == {"cash_balance": "1000.00"}


def test_buying_with_an_extra_field_is_refused(funded_client, set_market_price):
    set_market_price("100")

    # extra field refused so can't set any price independently
    response = funded_client.post(
        "/portfolios/Growth/buys",
        json={
            "ticker": "AAPL",
            "quantity": "1",
            "price": "1",
        },
    )

    assert response.status_code == 400

    error = response.get_json()
    assert error["error"] == "Invalid request"
    assert error["problems"][0]["field"] == "price"

    assert funded_client.get("/account").get_json() == {"cash_balance": "1000.00"}


def test_buying_with_a_quantity_that_is_too_large_is_refused(
    funded_client,
    set_market_price,
):
    set_market_price("100")

    response = funded_client.post(
        "/portfolios/Growth/buys",
        json={"ticker": "AAPL", "quantity": "1e30"},
    )

    assert response.status_code == 400
    assert response.get_json() == {"error": "Purchase quantity is too large."}
    assert funded_client.get("/account").get_json() == {"cash_balance": "1000.00"}


def test_buying_without_a_price_is_refused(funded_client, set_market_price):
    set_market_price(None)

    response = funded_client.post(
        "/portfolios/Growth/buys",
        json={"ticker": "AAPL", "quantity": "1"},
    )

    assert response.status_code == 503
    assert response.get_json() == {"error": "No price available for AAPL"}
    assert funded_client.get("/account").get_json() == {"cash_balance": "1000.00"}


def test_buying_with_a_lowercase_ticker_finds_the_asset(
    funded_client, set_market_price
):
    set_market_price("100")

    # tickers are stored uppercase, so a lowercase ticker should still find the asset
    response = funded_client.post(
        "/portfolios/Growth/buys",
        json={"ticker": "aapl", "quantity": "1"},
    )

    assert response.status_code == 201
    assert response.get_json() == expected_trade("buy", 1, 100)
    assert funded_client.get("/account").get_json() == {"cash_balance": "900.00"}


# sells


def test_selling_adds_proceeds_to_cash(funded_client, set_market_price):
    set_market_price("100")
    buy = funded_client.post(
        "/portfolios/Growth/buys",
        json={"ticker": "AAPL", "quantity": "5"},
    )
    assert buy.status_code == 201

    set_market_price("130")
    response = funded_client.post(
        "/portfolios/Growth/sells",
        json={"ticker": "AAPL", "quantity": "2"},
    )

    assert response.status_code == 201
    assert response.get_json() == expected_trade("sell", 2, 130)
    # $500 left after buying, + 2 x $130 = $760
    assert funded_client.get("/account").get_json() == {"cash_balance": "760.00"}


def test_selling_every_share_is_allowed(funded_client, set_market_price):
    set_market_price("100")
    buy = funded_client.post(
        "/portfolios/Growth/buys",
        json={"ticker": "AAPL", "quantity": "5"},
    )
    assert buy.status_code == 201

    set_market_price("130")
    response = funded_client.post(
        "/portfolios/Growth/sells",
        json={"ticker": "AAPL", "quantity": "5"},
    )

    assert response.status_code == 201
    # $500 left after buying, + 5 x $130 = $1,150
    assert funded_client.get("/account").get_json() == {"cash_balance": "1150.00"}
    summary = funded_client.get("/portfolios/Growth/summary")
    assert summary.status_code == 200
    assert summary.get_json()["holdings"] == []


def test_selling_after_selling_every_share_is_refused(funded_client, set_market_price):
    set_market_price("100")
    buy = funded_client.post(
        "/portfolios/Growth/buys",
        json={"ticker": "AAPL", "quantity": "5"},
    )
    assert buy.status_code == 201
    sell = funded_client.post(
        "/portfolios/Growth/sells",
        json={"ticker": "AAPL", "quantity": "5"},
    )
    assert sell.status_code == 201

    response = funded_client.post(
        "/portfolios/Growth/sells",
        json={"ticker": "AAPL", "quantity": "1"},
    )

    assert response.status_code == 404
    assert response.get_json() == {"error": "No shares of 'AAPL' are held in 'Growth'."}
    # $500 left after buying, + 5 x $100 back from the first sale
    assert funded_client.get("/account").get_json() == {"cash_balance": "1000.00"}


def test_selling_more_than_held_is_refused(funded_client, set_market_price):
    set_market_price("100")
    buy = funded_client.post(
        "/portfolios/Growth/buys",
        json={"ticker": "AAPL", "quantity": "5"},
    )
    assert buy.status_code == 201

    set_market_price("130")
    response = funded_client.post(
        "/portfolios/Growth/sells",
        json={"ticker": "AAPL", "quantity": "6"},
    )

    assert response.status_code == 400
    assert response.get_json() == {
        "error": "You hold 5.0000 shares, so you cannot sell 6.0000."
    }
    assert funded_client.get("/account").get_json() == {"cash_balance": "500.00"}

    summary = funded_client.get("/portfolios/Growth/summary")
    assert summary.status_code == 200
    assert summary.get_json()["holdings"][0]["quantity"] == "5.0000"


def test_selling_an_asset_not_held_is_refused(funded_client, set_market_price):
    set_market_price("100")
    added = funded_client.post(
        "/assets",
        json={"ticker": "MSFT", "name": "Microsoft"},
    )
    assert added.status_code == 201

    response = funded_client.post(
        "/portfolios/Growth/sells",
        json={"ticker": "MSFT", "quantity": "1"},
    )

    assert response.status_code == 404
    assert response.get_json() == {"error": "No shares of 'MSFT' are held in 'Growth'."}
    assert funded_client.get("/account").get_json() == {"cash_balance": "1000.00"}


def test_selling_from_an_unknown_portfolio_is_refused(funded_client, set_market_price):
    set_market_price("100")

    response = funded_client.post(
        "/portfolios/Income/sells",
        json={"ticker": "AAPL", "quantity": "1"},
    )

    assert response.status_code == 404
    assert response.get_json() == {"error": "No portfolio named 'Income' exists."}
    assert funded_client.get("/account").get_json() == {"cash_balance": "1000.00"}


@pytest.mark.parametrize(
    "body",
    [
        {"ticker": "AAPL", "quantity": 1},
        {"ticker": "AAPL", "quantity": "0"},
        {"ticker": "AAPL", "quantity": "-1"},
        {"ticker": "AAPL", "quantity": "1.00001"},
        {"quantity": "1"},
    ],
    ids=[
        "quantity not text",
        "zero quantity",
        "negative quantity",
        "too many decimal places",
        "missing ticker",
    ],
)
def test_invalid_sell_is_refused(funded_client, set_market_price, body):
    set_market_price("100")
    buy = funded_client.post(
        "/portfolios/Growth/buys",
        json={"ticker": "AAPL", "quantity": "5"},
    )
    assert buy.status_code == 201

    response = funded_client.post("/portfolios/Growth/sells", json=body)

    assert response.status_code == 400
    assert response.get_json()["error"] == "Invalid request"
    assert funded_client.get("/account").get_json() == {"cash_balance": "500.00"}


def test_selling_without_a_price_is_refused(funded_client, set_market_price):
    set_market_price("100")
    buy = funded_client.post(
        "/portfolios/Growth/buys",
        json={"ticker": "AAPL", "quantity": "5"},
    )
    assert buy.status_code == 201

    set_market_price(None)
    response = funded_client.post(
        "/portfolios/Growth/sells",
        json={"ticker": "AAPL", "quantity": "1"},
    )

    assert response.status_code == 503
    assert response.get_json() == {"error": "No price available for AAPL"}
    assert funded_client.get("/account").get_json() == {"cash_balance": "500.00"}
