import logging
import time

from kmportfolio_tracker.market_data import alpha_vantage

logger = logging.getLogger(__name__)

# prices might be up to 5 mins old, but caching conserves limited API calls
CACHE_SECONDS = 300
_cache = {}  # ticker -> (price, when we fetched it)


# use cached price within acceptable time / get new
# raises PriceUnavailableError if no price available at the time.
def get_price(ticker):
    # ask for prices here, not vendor directly. could switch vendors here if needed.
    cached = _cache.get(ticker)
    if cached is not None:
        price, fetched_at = cached
        if time.monotonic() - fetched_at < CACHE_SECONDS:
            logger.info("Price for %s from cache", ticker)
            return price
    # fetch_price raises on failure so no failure gets stored.
    price = alpha_vantage.fetch_price(ticker)
    _cache[ticker] = (price, time.monotonic())
    return price
