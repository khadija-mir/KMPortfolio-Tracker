import logging

from flask import request
from pydantic import ValidationError
from werkzeug.exceptions import HTTPException

from kmportfolio_tracker.errors import (
    DuplicateError,
    NotFoundError,
    PortfolioTrackerError,
    PriceUnavailableError,
)

logger = logging.getLogger(__name__)


# map parents errors to status code for specific errors type
def status_for(error):
    if isinstance(error, NotFoundError):
        return 404
    if isinstance(error, DuplicateError):
        return 409
    if isinstance(error, PriceUnavailableError):
        return 503
    return 400


# business rule broken so refused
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


# Return every validation problem so the client can fix them together.
def invalid_request(error):
    problems = [
        {
            "field": ".".join(str(part) for part in problem["loc"]),
            "problem": problem["msg"],
        }
        for problem in error.errors()
    ]

    logger.warning(
        "Invalid request %s %s: %s",
        request.method,
        request.path,
        problems,
    )

    return {"error": "Invalid request", "problems": problems}, 400


# return flask errors as JSON (same format as API errors)
def http_error(error):
    logger.warning(
        "Rejected %s %s (%s): %s",
        request.method,
        request.path,
        error.code,
        error.description,
    )
    return {"error": error.description}, error.code


# log full exception for debugging without exposing details to client
def unexpected_error(error):
    logger.exception("Unexpected error on %s %s", request.method, request.path)
    return {"error": "Something unexpected went wrong"}, 500


# register on the app so every url is covered
# apply the handlers to the whole app so errors from any route use the same format
def register_error_handlers(app):
    app.register_error_handler(PortfolioTrackerError, rule_broken)
    app.register_error_handler(ValidationError, invalid_request)
    app.register_error_handler(HTTPException, http_error)
    app.register_error_handler(Exception, unexpected_error)
