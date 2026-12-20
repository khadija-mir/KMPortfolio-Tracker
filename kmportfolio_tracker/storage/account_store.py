from decimal import Decimal

from sqlalchemy import select

from kmportfolio_tracker.models.account import Account


# Get acct, create if necessary = balance operations always have an account to work with this way
def get_account(session):
    account = session.scalars(select(Account)).first()
    if account is None:
        account = Account(cash_balance=Decimal(0))
        session.add(account)
    return account


# read without creating the account, so a GET request never changes data
def get_cash_balance(session):
    account = session.scalars(select(Account)).first()
    if account is None:
        return Decimal(0)
    return account.cash_balance


def set_cash_balance(session, amount):
    account = get_account(session)
    account.cash_balance = amount
