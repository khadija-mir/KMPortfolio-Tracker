from kmportfolio_tracker.errors.base_error import DuplicateError, NotFoundError


class DuplicateAssetError(DuplicateError):
    """Raised when adding an asset whose ticker already exists."""


class AssetNotFoundError(NotFoundError):
    """Raised when no asset matches the given ticker."""
