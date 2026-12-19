from flask import Blueprint, request

from kmportfolio_tracker.api.schemas import NewAsset
from kmportfolio_tracker.services import asset_service

bp = Blueprint("assets", __name__)


# validate new asset, add it and return
@bp.post("/assets")
def create_asset():
    new = NewAsset.model_validate_json(request.get_data())
    asset = asset_service.add_asset(new.ticker, new.name)
    return asset.to_dict(), 201


# list every asset
@bp.get("/assets")
def get_assets():
    assets = asset_service.list_assets()
    return {"assets": [asset.to_dict() for asset in assets]}, 200
