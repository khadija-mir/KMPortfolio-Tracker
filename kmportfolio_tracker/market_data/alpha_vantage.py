import logging
import os
from decimal import Decimal, InvalidOperation

import requests
from dotenv import load_dotenv

from kmportfolio_tracker.errors import PriceUnavailableError

logger = logging.getLogger(__name__)

BASE_URL = "https://www.alphavantage.co/query"
# Don't want app to wait forever, so set a timeout.
TIMEOUT_SECONDS = 10


def fetch_price(ticker):
    """Ask Alpha Vantage for the latest price of one ticker."""
    # Reads ALPHAVANTAGE_API_KEY from the .env file.
    load_dotenv()
    params = {
        "function": "GLOBAL_QUOTE",
        "symbol": ticker,
        "apikey": os.environ["ALPHAVANTAGE_API_KEY"],
    }

    try:
        response = requests.get(
            BASE_URL, params=params, timeout=TIMEOUT_SECONDS
        )
        response.raise_for_status()
    except requests.RequestException as error:
        # Handle connection issues, timeouts, and HTTP errors.
        # Only log the error type so our API key isn't exposed.
        logger.warning(
            "Price request for %s failed: %s", ticker, type(error).__name__
        )
        raise PriceUnavailableError(
            f"Could not get a price for {ticker} right now"
        ) from error

    try:
        data = response.json()
    except ValueError as error:
        logger.warning(
            "Price response for %s was not JSON: %s",
            ticker,
            type(error).__name__,
        )
        raise PriceUnavailableError(
            f"No price available for {ticker}"
        ) from error

    quote = data.get("Global Quote") if isinstance(data, dict) else None
    if not quote:
        # A 200 can still carry bad news: over the request limit,
        # a bad key, or an unknown ticker.
        logger.warning("No quote for %s: %s", ticker, data)
        raise PriceUnavailableError(f"No price available for {ticker}")

    try:
        price = Decimal(quote["05. price"])
    except (KeyError, TypeError, InvalidOperation) as error:
        logger.warning(
            "Quote for %s has no usable price: %s",
            ticker,
            type(error).__name__,
        )
        raise PriceUnavailableError(
            f"No price available for {ticker}"
        ) from error

    if not price.is_finite() or price < 0:
        logger.warning("Quote for %s has an invalid price: %s", ticker, price)
        raise PriceUnavailableError(f"No price available for {ticker}")

    return price