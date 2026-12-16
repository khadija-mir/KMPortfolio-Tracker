from decimal import Decimal

import pytest

from kmportfolio_tracker.errors import PriceUnavailableError
from kmportfolio_tracker.market_data import alpha_vantage
from kmportfolio_tracker.services import pricing_service

#save real before fixture subs it.
real_get_price = pricing_service.get_price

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