import logging
from decimal import Decimal

import pytest

from kmportfolio_tracker.errors import PriceUnavailableError
from kmportfolio_tracker.market_data import alpha_vantage
from kmportfolio_tracker.services import pricing_service

#save real before fixture subs it.
real_get_price = pricing_service.get_price


# clear the cache before every test
@pytest.fixture(autouse=True)
def empty_cache():
    pricing_service._cache.clear()


# Check that get_price returns the price from Alpha Vantage
def test_get_price_returns_price(monkeypatch):
    monkeypatch.setattr(
        alpha_vantage,
        "fetch_price",
        lambda ticker: Decimal("123.45"),
    )

    assert real_get_price("AAPL") == Decimal("123.45")


# Check that get_price passes through PriceUnavailableError
def test_get_price_passes_through_price_unavailable_error(monkeypatch):
    def unavailable_price(ticker):
        raise PriceUnavailableError(f"No price available for {ticker}")

    monkeypatch.setattr(alpha_vantage, "fetch_price", unavailable_price)

    with pytest.raises(PriceUnavailableError):
        real_get_price("AAPL")


# check that a second request within the cache time uses the cached price
def test_second_request_within_cache_time_uses_the_cache(monkeypatch):
    now = [1000.0]
    calls = []

    monkeypatch.setattr(
        pricing_service.time, "monotonic", lambda: now[0]
    )

    def fake_fetch_price(ticker):
        calls.append(ticker)
        return Decimal(100)

    monkeypatch.setattr(alpha_vantage, "fetch_price", fake_fetch_price)

    first = real_get_price("AAPL")
    now[0] += pricing_service.CACHE_SECONDS - 1
    second = real_get_price("AAPL")

    assert first == Decimal(100)
    assert second == Decimal(100)
    assert calls == ["AAPL"]


# check that a request after the cache expires fetches a new price
def test_request_after_cache_time_fetches_again(monkeypatch):
    now = [1000.0]
    calls = []
    prices = [Decimal(100), Decimal(110)]

    monkeypatch.setattr(
        pricing_service.time, "monotonic", lambda: now[0]
    )

    def fake_fetch_price(ticker):
        calls.append(ticker)
        return prices[len(calls) - 1]

    monkeypatch.setattr(alpha_vantage, "fetch_price", fake_fetch_price)

    first = real_get_price("AAPL")
    now[0] += pricing_service.CACHE_SECONDS
    second = real_get_price("AAPL")

    assert first == Decimal(100)
    assert second == Decimal(110)
    assert calls == ["AAPL", "AAPL"]


# check that a failed request is not cached
def test_failure_is_not_cached(monkeypatch):
    calls = []

    def fake_fetch_price(ticker):
        calls.append(ticker)
        if len(calls) == 1:
            raise PriceUnavailableError(
                f"No price available for {ticker}"
            )
        return Decimal(100)

    monkeypatch.setattr(alpha_vantage, "fetch_price", fake_fetch_price)

    with pytest.raises(PriceUnavailableError):
        real_get_price("AAPL")

    second = real_get_price("AAPL")

    assert second == Decimal(100)
    assert calls == ["AAPL", "AAPL"]


# check that each ticker has its own cached price
def test_each_ticker_is_cached_separately(monkeypatch):
    calls = []
    prices = {
        "AAPL": Decimal(100),
        "MSFT": Decimal(200),
    }

    def fake_fetch_price(ticker):
        calls.append(ticker)
        return prices[ticker]

    monkeypatch.setattr(alpha_vantage, "fetch_price", fake_fetch_price)

    apple = real_get_price("AAPL")
    microsoft = real_get_price("MSFT")

    assert apple == Decimal(100)
    assert microsoft == Decimal(200)
    assert calls == ["AAPL", "MSFT"]


# check that using a cached price is logged
def test_cached_price_is_logged(monkeypatch, caplog):
    monkeypatch.setattr(
        alpha_vantage,
        "fetch_price",
        lambda ticker: Decimal(100),
    )

    with caplog.at_level(logging.INFO):
        real_get_price("AAPL")
        real_get_price("AAPL")

    assert "Price for AAPL from cache" in caplog.text