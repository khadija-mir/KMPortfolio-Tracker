from kmportfolio_tracker.market_data import alpha_vantage


# Return the latest market price for a ticker.
# Raises PriceUnavailableError if no price available at the moment.
def get_price(ticker):
    # ask for prices here, not vendor directly. could switch vendors here if needed. 
    return alpha_vantage.fetch_price(ticker)