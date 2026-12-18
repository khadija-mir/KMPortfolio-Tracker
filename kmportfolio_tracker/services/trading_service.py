import logging
from datetime import date

from kmportfolio_tracker import database
from kmportfolio_tracker.errors import (
    InsufficientSharesError,
    InvalidQuantityError,
    PositionNotFoundError,
)
from kmportfolio_tracker.models.transaction import Transaction
from kmportfolio_tracker.services import (
    asset_service,
    cash_service,
    portfolio_service,
    pricing_service,
)
from kmportfolio_tracker.services.validation import (
    round_to_cents,
    round_to_four_places,
    to_decimal,
)
from kmportfolio_tracker.storage import transaction_store

logger = logging.getLogger(__name__)

# Buy shares and record the transaction in the database
def buy_asset(portfolio_name, ticker, quantity):
    quantity = to_decimal(quantity, "Purchase quantity")
    quantity = round_to_four_places(quantity)
    if quantity <= 0:
        raise InvalidQuantityError(
            "Purchase quantity must be greater than zero."
        )
    with database.transaction() as session:
        asset = asset_service.get_asset(session, ticker)
        portfolio = portfolio_service.get_portfolio(session, portfolio_name)
        #get price
        price = pricing_service.get_price(asset.ticker)
        price = round_to_four_places(price)
        #round total cost
        total_cost = round_to_cents(quantity * price)
        #cash service handles the insufficient-funds rule.
        cash_service.spend(session, total_cost)
        transaction = Transaction(
            portfolio=portfolio,
            asset=asset,
            side="buy",
            quantity=quantity,
            price_per_share=price,
            trade_date=date.today(),
        )
        transaction_store.add_transaction(session, transaction)

    logger.info(
        "Bought %s shares of %s at %s in %s",
        quantity, asset.ticker, price, portfolio.name,
    )

    return transaction


# Sell shares at the market price and record the transaction in the database
def sell_asset(portfolio_name, ticker, quantity):
    quantity = to_decimal(quantity, "Sale quantity")
    quantity = round_to_four_places(quantity)
    if quantity <= 0:
        raise InvalidQuantityError(
            "Sale quantity must be greater than zero."
        )
    with database.transaction() as session:
        asset = asset_service.get_asset(session, ticker)
        portfolio = portfolio_service.get_portfolio(session, portfolio_name)
        # Rebuild the current position from its saved transactions
        positions = portfolio_service.get_positions(session, portfolio)
        position = positions.get(asset.ticker)
        if position is None or position.quantity <= 0:
            raise PositionNotFoundError(
                f"No shares of '{asset.ticker}' are held in "
                f"'{portfolio.name}'."
            )
        if quantity > position.quantity:
            raise InsufficientSharesError(
                f"You hold {position.quantity} shares, "
                f"so you cannot sell {quantity}."
            )
        #fetch prices after above checks pass.
        price = pricing_service.get_price(asset.ticker)
        price = round_to_four_places(price)
        #round before adding to balance
        proceeds = round_to_cents(quantity * price)
        # Calculate realized gain before recording the sale
        realized_gain = position.sell(quantity, price)
        cash_service.receive(session, proceeds)
        transaction = Transaction(
            portfolio=portfolio,
            asset=asset,
            side="sell",
            quantity=quantity,
            price_per_share=price,
            trade_date=date.today(),
        )
        transaction_store.add_transaction(session, transaction)
        logger.info(
            "Sold %s shares of %s at %s in %s; realized gain %s",
            quantity,
            asset.ticker,
            price,
            portfolio.name,
            realized_gain,
        )
    return transaction