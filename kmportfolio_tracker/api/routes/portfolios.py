from flask import Blueprint, request

from kmportfolio_tracker.api.schemas import NewPortfolio, TradeOrder
from kmportfolio_tracker.services import portfolio_service, trading_service

bp = Blueprint("portfolios", __name__)


@bp.post("/portfolios")
def create_portfolio():
    new = NewPortfolio.model_validate_json(request.get_data())
    portfolio = portfolio_service.create_portfolio(new.name, new.strategy)
    return portfolio.to_dict(), 201


@bp.get("/portfolios")
def get_portfolios():
    portfolios = portfolio_service.list_portfolios()
    return {"portfolios": [portfolio.to_dict() for portfolio in portfolios]}, 200


@bp.delete("/portfolios/<name>")
def delete_portfolio(name):
    portfolio_service.delete_portfolio(name)
    return "", 204


@bp.get("/portfolios/<name>/summary")
def get_summary(name):
    report = portfolio_service.get_portfolio_report(name)
    return report.to_dict(), 200


@bp.post("/portfolios/<name>/buys")
def buy_asset(name):
    order = TradeOrder.model_validate_json(request.get_data())
    transaction = trading_service.buy_asset(name, order.ticker, order.quantity)
    return transaction.to_dict(), 201


@bp.post("/portfolios/<name>/sells")
def sell_asset(name):
    order = TradeOrder.model_validate_json(request.get_data())
    transaction = trading_service.sell_asset(name, order.ticker, order.quantity)
    return transaction.to_dict(), 201
