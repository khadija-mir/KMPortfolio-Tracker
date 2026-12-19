from decimal import Decimal

import pytest
from sqlalchemy import create_engine, event
from sqlalchemy.pool import StaticPool

from kmportfolio_tracker import database
from kmportfolio_tracker.api import create_app
from kmportfolio_tracker.errors import PriceUnavailableError
from kmportfolio_tracker.models import account, asset, portfolio, transaction  # noqa: F401
from kmportfolio_tracker.services import (
    asset_service,
    cash_service,
    portfolio_service,
    pricing_service,
)


# every test starts @ ground 0 - price unavailable unless it sets own price
@pytest.fixture(autouse=True)
def unavailable_price(monkeypatch):
    def no_price(ticker):
        raise PriceUnavailableError(f"No price available for {ticker}")

    monkeypatch.setattr(pricing_service, "get_price", no_price)


# lets a test pick the market price, e.g. set_market_price("100")
@pytest.fixture
def set_market_price(monkeypatch):
    def set_price(value):
        def price_for_ticker(ticker):
            if value is None:
                raise PriceUnavailableError(f"No price available for {ticker}")
            return Decimal(value)

        monkeypatch.setattr(pricing_service, "get_price", price_for_ticker)

    return set_price


# class inspo
# staticpool = every session shared connection to same in-memory db
@pytest.fixture
def empty_db(monkeypatch):
    engine = create_engine(
        "sqlite://",
        poolclass=StaticPool,
    )

    # SQLite supposedly ignores foreign key constraints by default, so we need to turn them on
    @event.listens_for(engine, "connect")
    def enable_foreign_keys(connection, record):
        connection.execute("PRAGMA foreign_keys=ON")

    database.Base.metadata.create_all(engine)
    # mock db
    monkeypatch.setattr(database, "get_engine", lambda: engine)
    yield engine
    engine.dispose()


# Create a portfolio w/ cash and asset for tests
@pytest.fixture
def funded_portfolio(empty_db):
    cash_service.deposit(Decimal(1000))
    asset_service.add_asset("AAPL", "Apple Inc.")
    portfolio_service.create_portfolio(
        "Growth",
        "Long-term growth",
    )


# these tests need exactly $100 to check the rounding
@pytest.fixture
def portfolio_with_100_cash(empty_db):
    cash_service.deposit("100")
    asset_service.add_asset("AAPL", "Apple Inc.")
    portfolio_service.create_portfolio("Growth", "Long-term growth")


# let tests send requests without starting a server
@pytest.fixture
def client(empty_db):
    return create_app().test_client()


# fund account and create starting asset and portfolio through the API
@pytest.fixture
def funded_client(client):
    response = client.post("/account/deposits", json={"amount": "1000.00"})
    assert response.status_code == 200
    response = client.post("/assets", json={"ticker": "AAPL", "name": "Apple Inc."})
    assert response.status_code == 201
    response = client.post(
        "/portfolios",
        json={"name": "Growth", "strategy": "Long-term growth"},
    )
    assert response.status_code == 201
    return client
