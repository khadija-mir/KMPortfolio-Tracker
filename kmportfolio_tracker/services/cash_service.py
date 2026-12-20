import logging

from kmportfolio_tracker import database
from kmportfolio_tracker.errors import (
    InsufficientFundsError,
    InvalidAmountError,
)
from kmportfolio_tracker.services.validation import (
    round_to_cents,
    to_decimal,
)
from kmportfolio_tracker.storage import account_store

logger = logging.getLogger(__name__)


# Deposit money into the account not portfolio
def deposit(amount):
    amount = to_decimal(amount, "Deposit amount")
    amount = round_to_cents(amount)
    if amount <= 0:
        raise InvalidAmountError("Deposit amount must be greater than zero.")
    # acct bal shared across portfolios
    with database.transaction() as session:
        balance = account_store.get_cash_balance(session)
        account_store.set_cash_balance(session, balance + amount)

    logger.info("Deposited %s; balance is %s", amount, balance + amount)


# Return the current account cash balance so we can see that portfolios draw from one balance
def get_balance():
    with database.transaction() as session:
        return account_store.get_cash_balance(session)


# ensure enough cash before recording a purchase/spending from acct
def spend(session, amount):
    balance = account_store.get_cash_balance(session)
    if amount > balance:
        raise InsufficientFundsError(
            f"Insufficient funds. Available cash: ${balance}; amount needed: ${amount}."
        )
    account_store.set_cash_balance(session, balance - amount)


# receive money for account so to add to account balance
def receive(session, amount):
    balance = account_store.get_cash_balance(session)
    account_store.set_cash_balance(session, balance + amount)
