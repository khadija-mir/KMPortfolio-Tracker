import logging
from decimal import Decimal

import pytest
import requests

from kmportfolio_tracker.errors import PriceUnavailableError
from kmportfolio_tracker.market_data import alpha_vantage


class FakeResponse:
    def __init__(self, body, status_error=False, not_json=False):
        self.body = body
        self.status_error = status_error
        self.not_json = not_json

    def raise_for_status(self):
        if self.status_error:
            raise requests.HTTPError("500 Server Error")

    def json(self):
        if self.not_json:
            raise ValueError("not JSON")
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

# check that an HTTP error raises PriceUnavailableError
def test_fetch_price_raises_error_on_http_error_status(monkeypatch):
    monkeypatch.setenv("ALPHAVANTAGE_API_KEY", "test-key")

    monkeypatch.setattr(
        alpha_vantage.requests,
        "get",
        lambda *args, **kwargs: FakeResponse({}, status_error=True),
    )

    with pytest.raises(PriceUnavailableError):
        alpha_vantage.fetch_price("AAPL")


# check that a response that is not JSON raises PriceUnavailableError
def test_fetch_price_raises_error_when_body_is_not_json(monkeypatch):
    monkeypatch.setenv("ALPHAVANTAGE_API_KEY", "test-key")

    monkeypatch.setattr(
        alpha_vantage.requests,
        "get",
        lambda *args, **kwargs: FakeResponse(None, not_json=True),
    )

    with pytest.raises(PriceUnavailableError):
        alpha_vantage.fetch_price("AAPL")


# check that an empty quote raises PriceUnavailableError
def test_fetch_price_raises_error_when_quote_is_empty(monkeypatch):
    monkeypatch.setenv("ALPHAVANTAGE_API_KEY", "test-key")

    monkeypatch.setattr(
        alpha_vantage.requests,
        "get",
        lambda *args, **kwargs: FakeResponse({"Global Quote": {}}),
    )

    with pytest.raises(PriceUnavailableError):
        alpha_vantage.fetch_price("AAPL")


# check that a missing price raises PriceUnavailableError
def test_fetch_price_raises_error_when_price_is_missing(monkeypatch):
    monkeypatch.setenv("ALPHAVANTAGE_API_KEY", "test-key")

    monkeypatch.setattr(
        alpha_vantage.requests,
        "get",
        lambda *args, **kwargs: FakeResponse(
            {"Global Quote": {"01. symbol": "AAPL"}}
        ),
    )

    with pytest.raises(PriceUnavailableError):
        alpha_vantage.fetch_price("AAPL")


# check that a nonnumeric price raises PriceUnavailableError
def test_fetch_price_raises_error_when_price_is_not_a_number(monkeypatch):
    monkeypatch.setenv("ALPHAVANTAGE_API_KEY", "test-key")

    monkeypatch.setattr(
        alpha_vantage.requests,
        "get",
        lambda *args, **kwargs: FakeResponse(
            {"Global Quote": {"05. price": "abc"}}
        ),
    )

    with pytest.raises(PriceUnavailableError):
        alpha_vantage.fetch_price("AAPL")


# check that a negative price raises PriceUnavailableError
def test_fetch_price_raises_error_when_price_is_negative(monkeypatch):
    monkeypatch.setenv("ALPHAVANTAGE_API_KEY", "test-key")

    monkeypatch.setattr(
        alpha_vantage.requests,
        "get",
        lambda *args, **kwargs: FakeResponse(
            {"Global Quote": {"05. price": "-1.00"}}
        ),
    )

    with pytest.raises(PriceUnavailableError):
        alpha_vantage.fetch_price("AAPL")

# check that fetch_price passes the configured timeout to the request
def test_fetch_price_uses_a_timeout(monkeypatch):
    monkeypatch.setenv("ALPHAVANTAGE_API_KEY", "test-key")
    request_kwargs = []

    def fake_get(*args, **kwargs):
        request_kwargs.append(kwargs)
        return FakeResponse({"Global Quote": {"05. price": "244.5300"}})

    monkeypatch.setattr(alpha_vantage.requests, "get", fake_get)

    alpha_vantage.fetch_price("AAPL")

    assert request_kwargs[0]["timeout"] == alpha_vantage.TIMEOUT_SECONDS

# check that the API key is not logged when a request fails
def test_api_key_is_not_logged_when_the_request_fails(
    monkeypatch, caplog
):
    monkeypatch.setenv("ALPHAVANTAGE_API_KEY", "test-key")

    def failed_request(*args, **kwargs):
        raise requests.ConnectionError(
            "failed for url https://example.com/?apikey=test-key"
        )

    monkeypatch.setattr(
        alpha_vantage.requests, "get", failed_request
    )

    with caplog.at_level(logging.WARNING), pytest.raises(PriceUnavailableError):
        alpha_vantage.fetch_price("AAPL")

    assert "test-key" not in caplog.text