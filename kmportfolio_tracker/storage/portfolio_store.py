from sqlalchemy import func, select

from kmportfolio_tracker.models.portfolio import Portfolio


def add_portfolio(session, portfolio):
    session.add(portfolio)


# get portfolio by name, case insensitive so treated as same name
def get_portfolio(session, name):
    return session.scalars(
        select(Portfolio).where(func.lower(Portfolio.name) == name.lower())
    ).first()


def list_portfolios(session):
    return session.scalars(select(Portfolio).order_by(Portfolio.name)).all()


def delete_portfolio(session, portfolio):
    session.delete(portfolio)
