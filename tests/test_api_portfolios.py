import pytest


def test_creating_a_portfolio_returns_it(funded_client):
    response = funded_client.post(
        "/portfolios",
        json={"name": "Income", "strategy": "Dividends"},
    )

    assert response.status_code == 201
    assert response.get_json() == {
        "name": "Income",
        "strategy": "Dividends",
    }

    portfolios = funded_client.get("/portfolios")
    assert portfolios.status_code == 200
    assert portfolios.get_json() == {
        "portfolios": [
            {"name": "Growth", "strategy": "Long-term growth"},
            {"name": "Income", "strategy": "Dividends"},
        ]
    }


def test_listing_portfolios_shows_them_in_name_order(funded_client):
    # add a name that sorts before Growth, so order of creation and name order differ
    response = funded_client.post(
        "/portfolios",
        json={"name": "Aggressive", "strategy": "High risk"},
    )
    assert response.status_code == 201

    response = funded_client.get("/portfolios")

    assert response.status_code == 200
    assert response.get_json() == {
        "portfolios": [
            {"name": "Aggressive", "strategy": "High risk"},
            {"name": "Growth", "strategy": "Long-term growth"},
        ]
    }


@pytest.mark.parametrize(
    "name",
    ["Growth", "growth"],
    ids=["same case", "lowercase"],
)
def test_duplicate_portfolio_is_refused_whatever_the_case(funded_client, name):
    response = funded_client.post(
        "/portfolios",
        json={"name": name, "strategy": "Dividends"},
    )

    assert response.status_code == 409
    assert response.get_json() == {
        "error": "A portfolio named 'Growth' already exists."
    }

    # check that the original portfolio is still the only one
    portfolios = funded_client.get("/portfolios")
    assert portfolios.status_code == 200
    assert portfolios.get_json() == {
        "portfolios": [{"name": "Growth", "strategy": "Long-term growth"}]
    }


@pytest.mark.parametrize(
    "body",
    [
        {"name": "Income"},
        {"name": "", "strategy": "Dividends"},
        {"name": "x" * 101, "strategy": "Dividends"},
    ],
    ids=["missing strategy", "empty name", "name too long"],
)
def test_invalid_portfolio_is_refused(funded_client, body):
    response = funded_client.post("/portfolios", json=body)

    assert response.status_code == 400
    assert response.get_json()["error"] == "Invalid request"

    # check that the refused portfolio was not added
    portfolios = funded_client.get("/portfolios")
    assert portfolios.status_code == 200
    assert portfolios.get_json() == {
        "portfolios": [{"name": "Growth", "strategy": "Long-term growth"}]
    }


def test_blank_portfolio_name_is_refused_by_the_service(funded_client):
    response = funded_client.post(
        "/portfolios",
        json={"name": "   ", "strategy": "Dividends"},
    )

    assert response.status_code == 400
    assert response.get_json() == {
        "error": "Portfolio name and strategy description are required."
    }

    portfolios = funded_client.get("/portfolios")
    assert portfolios.status_code == 200
    assert portfolios.get_json() == {
        "portfolios": [{"name": "Growth", "strategy": "Long-term growth"}]
    }


def test_deleting_an_empty_portfolio_works(funded_client):
    response = funded_client.delete("/portfolios/Growth")

    assert response.status_code == 204
    assert response.data == b""

    portfolios = funded_client.get("/portfolios")
    assert portfolios.status_code == 200
    assert portfolios.get_json() == {"portfolios": []}


def test_deleting_an_unknown_portfolio_is_refused(funded_client):
    response = funded_client.delete("/portfolios/Income")

    assert response.status_code == 404
    assert response.get_json() == {"error": "No portfolio named 'Income' exists."}

    # check that Growth was not affected
    portfolios = funded_client.get("/portfolios")
    assert portfolios.status_code == 200
    assert portfolios.get_json() == {
        "portfolios": [{"name": "Growth", "strategy": "Long-term growth"}]
    }


def test_deleting_a_portfolio_holding_shares_is_refused(
    funded_client, set_market_price
):
    set_market_price("100")
    purchase = funded_client.post(
        "/portfolios/Growth/buys",
        json={"ticker": "AAPL", "quantity": "1.0000"},
    )
    assert purchase.status_code == 201

    response = funded_client.delete("/portfolios/Growth")

    assert response.status_code == 400
    assert response.get_json() == {
        "error": "You should sell all shares before deleting this portfolio."
    }

    # check that Growth still exists after the refused deletion
    portfolios = funded_client.get("/portfolios")
    assert portfolios.status_code == 200
    assert portfolios.get_json() == {
        "portfolios": [{"name": "Growth", "strategy": "Long-term growth"}]
    }


def test_summary_values_holdings_at_the_current_price(funded_client, set_market_price):
    set_market_price("100")
    first_buy = funded_client.post(
        "/portfolios/Growth/buys",
        json={"ticker": "AAPL", "quantity": "2.0000"},
    )
    assert first_buy.status_code == 201

    set_market_price("120")
    second_buy = funded_client.post(
        "/portfolios/Growth/buys",
        json={"ticker": "AAPL", "quantity": "2.0000"},
    )
    assert second_buy.status_code == 201

    set_market_price("130")
    response = funded_client.get("/portfolios/Growth/summary")

    assert response.status_code == 200
    assert response.get_json() == {
        "name": "Growth",
        "strategy": "Long-term growth",
        "holdings": [
            {
                "ticker": "AAPL",
                "name": "Apple Inc.",
                "quantity": "4.0000",
                "average_cost": "110.0000",
                "current_price": "130.0000",
                "market_value": "520.00",
                "unrealized_gain": "80.00",
            }
        ],
        "market_value_total": "520.00",
        "unrealized_gain_total": "80.00",
        "realized_gain_total": "0.00",
        "missing_prices": [],
    }


def test_summary_without_a_price_shows_nulls(funded_client, set_market_price):
    set_market_price("100")
    purchase = funded_client.post(
        "/portfolios/Growth/buys",
        json={"ticker": "AAPL", "quantity": "1.0000"},
    )
    assert purchase.status_code == 201

    set_market_price(None)
    response = funded_client.get("/portfolios/Growth/summary")

    assert response.status_code == 200
    assert response.get_json() == {
        "name": "Growth",
        "strategy": "Long-term growth",
        "holdings": [
            {
                "ticker": "AAPL",
                "name": "Apple Inc.",
                "quantity": "1.0000",
                "average_cost": "100.0000",
                "current_price": None,
                "market_value": None,
                "unrealized_gain": None,
            }
        ],
        "market_value_total": None,
        "unrealized_gain_total": None,
        "realized_gain_total": "0.00",
        "missing_prices": ["AAPL"],
    }


def test_summary_of_an_unknown_portfolio_is_refused(funded_client):
    response = funded_client.get("/portfolios/Income/summary")

    assert response.status_code == 404
    assert response.get_json() == {"error": "No portfolio named 'Income' exists."}


def test_summary_includes_realized_gain_from_sales(funded_client, set_market_price):
    set_market_price("100")
    purchase = funded_client.post(
        "/portfolios/Growth/buys",
        json={"ticker": "AAPL", "quantity": "4.0000"},
    )
    assert purchase.status_code == 201

    set_market_price("130")
    sale = funded_client.post(
        "/portfolios/Growth/sells",
        json={"ticker": "AAPL", "quantity": "1.0000"},
    )
    assert sale.status_code == 201

    response = funded_client.get("/portfolios/Growth/summary")

    assert response.status_code == 200
    assert response.get_json() == {
        "name": "Growth",
        "strategy": "Long-term growth",
        "holdings": [
            {
                "ticker": "AAPL",
                "name": "Apple Inc.",
                "quantity": "3.0000",
                "average_cost": "100.0000",
                "current_price": "130.0000",
                "market_value": "390.00",
                "unrealized_gain": "90.00",
            }
        ],
        "market_value_total": "390.00",
        "unrealized_gain_total": "90.00",
        "realized_gain_total": "30.00",
        "missing_prices": [],
    }


def test_deleting_a_fully_sold_portfolio_keeps_the_cash(
    funded_client, set_market_price
):
    # buy and then sell every share, so the portfolio has trade history but no holdings
    set_market_price("100")
    purchase = funded_client.post(
        "/portfolios/Growth/buys",
        json={"ticker": "AAPL", "quantity": "5.0000"},
    )
    assert purchase.status_code == 201

    set_market_price("130")
    sale = funded_client.post(
        "/portfolios/Growth/sells",
        json={"ticker": "AAPL", "quantity": "5.0000"},
    )
    assert sale.status_code == 201

    response = funded_client.delete("/portfolios/Growth")

    assert response.status_code == 204
    assert response.data == b""

    # deleting the portfolio doesn't undo its trades: the sale proceeds stay in cash
    # $1,000 - 5 x $100 + 5 x $130 = $1,150
    account = funded_client.get("/account")
    assert account.status_code == 200
    assert account.get_json() == {"cash_balance": "1150.00"}

    portfolios = funded_client.get("/portfolios")
    assert portfolios.status_code == 200
    assert portfolios.get_json() == {"portfolios": []}
