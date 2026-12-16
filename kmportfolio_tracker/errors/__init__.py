# Collects every error here so other modules can import from one place
from kmportfolio_tracker.errors.asset_errors import (
    AssetNotFoundError,
    DuplicateAssetError,
)
from kmportfolio_tracker.errors.base_error import (
    PortfolioTrackerError,
    NotFoundError,
    DuplicateError,
)

from kmportfolio_tracker.errors.cash_errors import InsufficientFundsError
from kmportfolio_tracker.errors.portfolio_errors import (
    DuplicatePortfolioError,
    NoPortfolioSelectedError,
    PortfolioNotEmptyError,
    PortfolioNotFoundError,
)
from kmportfolio_tracker.errors.pricing_errors import PriceUnavailableError
from kmportfolio_tracker.errors.trading_errors import (
    InsufficientSharesError,
    InvalidQuantityError,
    PositionNotFoundError,
)
from kmportfolio_tracker.errors.validation_errors import (
    InvalidAmountError,
    MissingReqInputError,
)

__all__ = [
    "AssetNotFoundError",
    "DuplicateAssetError",
    "DuplicateError",
    "DuplicatePortfolioError",
    "InsufficientFundsError",
    "InsufficientSharesError",
    "InvalidAmountError",
    "InvalidQuantityError",
    "MissingReqInputError",
    "NoPortfolioSelectedError",
    "NotFoundError",
    "PortfolioNotEmptyError",
    "PortfolioNotFoundError",
    "PortfolioTrackerError",
    "PositionNotFoundError",
    "PriceUnavailableError",
]