from flask import Blueprint, request

from kmportfolio_tracker.api.schemas import Deposit
from kmportfolio_tracker.services import cash_service

bp = Blueprint("account", __name__)


# show current cash balance
@bp.get("/account")
def get_account():
    balance = cash_service.get_balance()
    return {"cash_balance": f"{balance:.2f}"}


# validate deposit, add, and return new bal
@bp.post("/account/deposits")
def deposit_cash():
    deposit = Deposit.model_validate_json(request.get_data())
    cash_service.deposit(deposit.amount)

    balance = cash_service.get_balance()
    return {"cash_balance": f"{balance:.2f}"}, 200
