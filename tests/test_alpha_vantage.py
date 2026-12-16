from decimal import Decimal

import pytest
import requests

from kmportfolio_tracker.errors import PriceUnavailableError
from kmportfolio_tracker.market_data import alpha_vantage


class FakeResponse:
    def __init__(self, body):
        self.body = body

    def raise_for_status(self):
        pass  # Pretend the response status was fine.

    def json(self):
        return self.body


# Check that fetch_price returns the price from the response
def test_fetch_price_returns_decimal_price(monkeypatch):
    monkeypatch.setenv("ALPHAVANTAGE_API_KEY", "test-key")

    monkeypatch.setattr(
        alpha_vantage.requests,
        "get",
        lambda *args, **kwargs: FakeResponse(
            {"Global Quote": {"05. price": "244.5300"}}
        ),
    )

    assert alpha_vantage.fetch_price("AAPL") == Decimal("244.5300")


# Check that a response without a quote raises PriceUnavailableError
def test_fetch_price_raises_error_when_quote_is_missing(monkeypatch):
    monkeypatch.setenv("ALPHAVANTAGE_API_KEY", "test-key")

    monkeypatch.setattr(
        alpha_vantage.requests,
        "get",
        lambda *args, **kwargs: FakeResponse(
            {"Information": "limit reached"}
        ),
    )

    with pytest.raises(PriceUnavailableError):
        alpha_vantage.fetch_price("AAPL")


# Check that a timeout raises PriceUnavailableError
def test_fetch_price_raises_error_on_timeout(monkeypatch):
    monkeypatch.setenv("ALPHAVANTAGE_API_KEY", "test-key")

    def timeout(*args, **kwargs):
        raise requests.Timeout("Request timed out")

    monkeypatch.setattr(alpha_vantage.requests, "get", timeout)

    with pytest.raises(PriceUnavailableError):
        alpha_vantage.fetch_price("AAPL")