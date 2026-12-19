class PortfolioTrackerError(Exception):
    """Base class for every error raised by the portfolio tracker."""


class NotFoundError(PortfolioTrackerError):
    """Parent of errors where the requested item does not exist."""


class DuplicateError(PortfolioTrackerError):
    """Parent of errors where the item being added already exists."""
