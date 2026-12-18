import logging

from flask import request
from werkzeug.exceptions import HTTPException

from kmportfolio_tracker.errors import (
    DuplicateError,
    NotFoundError,
    PortfolioTrackerError,
    PriceUnavailableError,
)

logger = logging.getLogger(__name__)


#match parents errors to specific child errors.
def status_for(error):
    if isinstance(error, NotFoundError):
        return 404
    if isinstance(error, DuplicateError):
        return 409
    if isinstance(error, PriceUnavailableError):
        return 503
    return 400


#business rule broken so refused
def rule_broken(error):
    status = status_for(error)
    logger.warning(
        "Rejected %s %s (%s): %s",
        request.method,
        request.path,
        status,
        error,
    )
    return {"error": str(error)}, status


#return flask errors as JSON
def http_error(error):
    logger.warning(
        "Rejected %s %s (%s): %s",
        request.method,
        request.path,
        error.code,
        error.description,
    )
    return {"error": error.description}, error.code


#log full error for debugging without exposing
def unexpected_error(error):
    logger.exception("Unexpected error on %s %s", request.method, request.path)
    return {"error": "Something unexpected went wrong"}, 500


# register on the app so every url is covered
def register_error_handlers(app):
    app.register_error_handler(PortfolioTrackerError, rule_broken)
    app.register_error_handler(HTTPException, http_error)
    app.register_error_handler(Exception, unexpected_error)