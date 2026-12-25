from decimal import Decimal

import pytest

from kmportfolio_tracker.errors import (
    AssetNotFoundError,
    InsufficientFundsError,
    InsufficientSharesError,
    InvalidQuantityError,
    PortfolioNotFoundError,
    PositionNotFoundError,
    PriceUnavailableError,
)
from kmportfolio_tracker.services import (
    cash_service,
    portfolio_service,
    trading_service,
)


def test_buying_reduces_cash_by_the_cost(funded_portfolio, set_market_price):
    set_market_price("100")
    trading_service.buy_asset("Growth", "AAPL", Decimal(5))
    # $1,000 - (5 x $100) = $500
    assert cash_service.get_balance() == Decimal("500.00")


# need to round so that purchase can fit the cash balance
def test_buy_cost_is_rounded_to_the_nearest_cent(
    portfolio_with_100_cash, set_market_price
):
    set_market_price("33.3333")
    trading_service.buy_asset("Growth", "AAPL", Decimal(3))
    # 3 x $33.3333 = $99.9999, rounded to $100.00
    assert cash_service.get_balance() == Decimal("0.00")


# purchases shouldn't exceed cash balance so fails should leave cash + holdings unchanged
def test_buy_costing_more_than_cash_is_refused_and_nothing_changes(
    funded_portfolio, set_market_price
):
    set_market_price("100")
    with pytest.raises(InsufficientFundsError):
        trading_service.buy_asset("Growth", "AAPL", Decimal(11))
    # $1,000 - $1,100 would be negative, so the purchase is rejected
    assert cash_service.get_balance() == Decimal("1000.00")
    assert portfolio_service.get_portfolio_report("Growth").holdings == []


@pytest.mark.parametrize("quantity", [Decimal(0), Decimal(-1)])
def test_buying_zero_or_negative_shares_is_refused(funded_portfolio, quantity):
    with pytest.raises(InvalidQuantityError):
        trading_service.buy_asset("Growth", "AAPL", quantity)
    # Rejected purchase leaves the $1,000 balance unchanged
    assert cash_service.get_balance() == Decimal("1000.00")


def test_buying_without_a_market_price_is_refused(funded_portfolio):
    with pytest.raises(PriceUnavailableError):
        trading_service.buy_asset("Growth", "AAPL", Decimal(1))
    # Rejected purchase leaves the $1,000 balance unchanged
    assert cash_service.get_balance() == Decimal("1000.00")


def test_buying_in_an_unknown_portfolio_is_refused(funded_portfolio):
    with pytest.raises(PortfolioNotFoundError):
        trading_service.buy_asset("Income", "AAPL", Decimal(1))
    # Rejected purchase leaves the $1,000 balance unchanged
    assert cash_service.get_balance() == Decimal("1000.00")


def test_buying_an_unknown_asset_is_refused(funded_portfolio):
    with pytest.raises(AssetNotFoundError):
        trading_service.buy_asset("Growth", "ZZZ", Decimal(1))
    # Rejected purchase leaves the $1,000 balance unchanged
    assert cash_service.get_balance() == Decimal("1000.00")


def test_buy_is_allowed_when_rounded_cost_equals_cash(
    portfolio_with_100_cash, set_market_price
):
    set_market_price("33.3334")
    trading_service.buy_asset("Growth", "AAPL", Decimal(3))
    # 3 x $33.3334 = $100.0002, rounded to $100.00
    assert cash_service.get_balance() == Decimal("0.00")


### SELLING ###


def test_selling_adds_proceeds_to_cash(funded_portfolio, set_market_price):
    set_market_price("100")
    trading_service.buy_asset("Growth", "AAPL", Decimal(10))
    set_market_price("130")
    trading_service.sell_asset("Growth", "AAPL", Decimal(4))
    # $0 + (4 x $130) = $520
    assert cash_service.get_balance() == Decimal("520.00")


def test_selling_at_zero_price_is_allowed(funded_portfolio, set_market_price):
    set_market_price("100")
    trading_service.buy_asset("Growth", "AAPL", Decimal(10))
    set_market_price("0")
    trading_service.sell_asset("Growth", "AAPL", Decimal(10))
    report = portfolio_service.get_portfolio_report("Growth")
    # (10 x $100) purchase cost, with $0 sale proceeds
    assert cash_service.get_balance() == Decimal("0.00")
    # ($0 sale price - $100 average cost) x 10 shares = -$1,000
    assert report.realized_gain_total == Decimal(-1000)


def test_selling_more_than_held_is_refused_and_nothing_changes(
    funded_portfolio, set_market_price
):
    set_market_price("100")
    # buy shares first so sale tested without price
    trading_service.buy_asset("Growth", "AAPL", Decimal(5))
    set_market_price(None)
    # remove price so test can check the insufficient-shares error takes priority
    with pytest.raises(InsufficientSharesError):
        trading_service.sell_asset("Growth", "AAPL", Decimal(6))
    assert cash_service.get_balance() == Decimal("500.00")
    holdings = portfolio_service.get_portfolio_report("Growth").holdings
    assert holdings[0].quantity == Decimal(5)


def test_selling_an_unheld_asset_is_refused(funded_portfolio):
    with pytest.raises(PositionNotFoundError):
        trading_service.sell_asset("Growth", "AAPL", Decimal(1))
    # Rejected sale leaves the $1,000 balance unchanged
    assert cash_service.get_balance() == Decimal("1000.00")


def test_selling_zero_shares_is_refused(funded_portfolio):
    with pytest.raises(InvalidQuantityError):
        trading_service.sell_asset("Growth", "AAPL", Decimal(0))
    # Rejected sale leaves the $1000 balance unchanged
    assert cash_service.get_balance() == Decimal("1000.00")


def test_selling_without_a_market_price_is_refused(funded_portfolio, set_market_price):
    set_market_price("100")
    trading_service.buy_asset("Growth", "AAPL", Decimal(5))
    set_market_price(None)
    with pytest.raises(PriceUnavailableError):
        trading_service.sell_asset("Growth", "AAPL", Decimal(1))
    # Rejected sale leaves the $500 balance unchanged
    assert cash_service.get_balance() == Decimal("500.00")


def test_selling_from_an_unknown_portfolio_is_refused(funded_portfolio):
    with pytest.raises(PortfolioNotFoundError):
        trading_service.sell_asset("Income", "AAPL", Decimal(1))
    assert cash_service.get_balance() == Decimal("1000.00")


def test_selling_an_unknown_asset_is_refused(funded_portfolio):
    with pytest.raises(AssetNotFoundError):
        trading_service.sell_asset("Growth", "ZZZ", Decimal(1))
    assert cash_service.get_balance() == Decimal("1000.00")


def test_sale_proceeds_are_rounded_before_reaching_cash(
    funded_portfolio, set_market_price, monkeypatch
):
    set_market_price("100")
    trading_service.buy_asset("Growth", "AAPL", Decimal(3))

    # record the amount sell_asset hands to cash, then let the real deposit happen
    received = []
    real_receive = cash_service.receive

    def recording_receive(session, amount):
        received.append(amount)
        real_receive(session, amount)

    monkeypatch.setattr(cash_service, "receive", recording_receive)

    set_market_price("33.3333")
    trading_service.sell_asset("Growth", "AAPL", Decimal(3))
    # 3 x $33.3333 = $99.9999, rounded in Python to $100.00 before reaching cash
    assert received == [Decimal("100.00")]
