from sqlalchemy import select

from kmportfolio_tracker.models.asset import Asset


def add_asset(session, asset):
    session.add(asset)


def get_asset(session, ticker):
    return session.scalars(select(Asset).filter_by(ticker=ticker)).first()


def list_assets(session):
    return session.scalars(select(Asset).order_by(Asset.ticker)).all()
