import pytest

from kmportfolio_tracker.errors import (
    DuplicateAssetError,
    MissingReqInputError,
)
from kmportfolio_tracker.services import asset_service


# want consistent ticker format
def test_ticker_is_stored_in_uppercase(empty_db):
    asset_service.add_asset("aapl", "Apple Inc.")
    assets = asset_service.list_assets()
    assert assets[0].ticker == "AAPL"


# duplicate tickers would make asset lookups ambiguous
def test_duplicate_ticker_in_any_case_is_refused(empty_db):
    asset_service.add_asset("AAPL", "Apple Inc.")
    with pytest.raises(DuplicateAssetError):
        asset_service.add_asset("aapl", "Apple again")
    assert len(asset_service.list_assets()) == 1


# an asset needs a ticker so it's identifiable
def test_blank_ticker_is_refused(empty_db):
    with pytest.raises(MissingReqInputError):
        asset_service.add_asset("   ", "Apple Inc.")
    assert asset_service.list_assets() == []


def test_blank_asset_name_is_refused(empty_db):
    with pytest.raises(MissingReqInputError):
        asset_service.add_asset("AAPL", "   ")
    assert asset_service.list_assets() == []
