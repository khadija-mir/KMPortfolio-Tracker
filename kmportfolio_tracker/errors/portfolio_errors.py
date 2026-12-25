from kmportfolio_tracker.errors.base_error import (
    DuplicateError,
    NotFoundError,
    PortfolioTrackerError,
)


class DuplicatePortfolioError(DuplicateError):
    """Raised when creating a portfolio whose name already exists."""


class PortfolioNotFoundError(NotFoundError):
    """Raised when no portfolio matches the given name."""


class PortfolioNotEmptyError(PortfolioTrackerError):
    """Raised when deleting a portfolio that still holds shares."""
