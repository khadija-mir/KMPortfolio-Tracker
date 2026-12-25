from kmportfolio_tracker.errors.base_error import PortfolioTrackerError


class PriceUnavailableError(PortfolioTrackerError):
    """Raised when a current market price can't be fetched."""
