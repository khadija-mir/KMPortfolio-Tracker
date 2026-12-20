# format a number as text with fixed decimal places
# none stays none (null in json)
def as_text(value, places):
    if value is None:
        return None
    return f"{value:.{places}f}"


class HoldingRow:
    def __init__(self, position, price):
        self.ticker = position.asset.ticker
        self.name = position.asset.name
        self.quantity = position.quantity
        self.average_cost = position.average_cost
        self.current_price = price
        # A missing price means we cannot calculate the market value or gain
        if price is None:
            self.market_value = None
            self.unrealized_gain = None
        else:
            self.market_value = position.market_value(price)
            self.unrealized_gain = position.unrealized_gain(price)

    # convert holding's values as json-ready text
    def to_dict(self):
        return {
            "ticker": self.ticker,
            "name": self.name,
            "quantity": as_text(self.quantity, 4),
            "average_cost": as_text(self.average_cost, 4),
            "current_price": as_text(self.current_price, 4),
            "market_value": as_text(self.market_value, 2),
            "unrealized_gain": as_text(self.unrealized_gain, 2),
        }


class PortfolioReport:
    def __init__(
        self,
        name,
        strategy,
        holdings,
        market_value_total,
        unrealized_gain_total,
        realized_gain_total,
        missing_prices,
    ):
        self.name = name
        self.strategy = strategy
        self.holdings = holdings
        self.market_value_total = market_value_total
        self.unrealized_gain_total = unrealized_gain_total
        self.realized_gain_total = realized_gain_total
        self.missing_prices = missing_prices

    # convert the full portfolio report into a json-ready dictionary
    def to_dict(self):
        return {
            "name": self.name,
            "strategy": self.strategy,
            "holdings": [holding.to_dict() for holding in self.holdings],
            "market_value_total": as_text(self.market_value_total, 2),
            "unrealized_gain_total": as_text(self.unrealized_gain_total, 2),
            "realized_gain_total": as_text(self.realized_gain_total, 2),
            "missing_prices": self.missing_prices,
        }
