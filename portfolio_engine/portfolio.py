"""
Turns allocation line items into an actual portfolio, and answers the
"live" questions the assignment's Output section asks for:

  - the current value of every holding and of the whole portfolio
    (fetched live via MarketDataProvider - the UI re-runs this on a timer so
    the numbers stay current "up to the second")
  - a 5-trading-day history of the overall portfolio value

DECISION (documented here, same reason as allocator.py): this suggestion
engine only ever simulates "buy this portfolio right now" - there's no real
brokerage account and no actual purchase date in the past. So "keep 5 days
history of the overall portfolio value" is implemented as: take the share
quantities this portfolio holds *today*, and for each of the last 5 trading
days, multiply those same share quantities by that day's actual closing
price per ticker, summed across tickers. In other words: "what would this
exact portfolio have been worth on each of the last 5 trading days, if you
had already been holding today's share counts."

Only trading dates for which EVERY holding has a closing price are used, so
a day where one ticker's data is missing (e.g. an OTC listing with a gap)
never shows up as an artificial drop in portfolio value.
"""

from __future__ import annotations

from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from datetime import date, datetime

from .allocator import Allocation
from .data_provider import MarketDataProvider


@dataclass(frozen=True)
class Holding:
    """One consolidated position: total shares of one ticker, across however many strategies suggested it."""

    ticker: str
    name: str
    shares: float
    purchase_price: float
    dollars_invested: float
    strategies: tuple[str, ...] = ()


@dataclass(frozen=True)
class TrendPoint:
    trading_date: date
    total_value: float


@dataclass(frozen=True)
class HoldingValuation:
    holding: Holding
    current_price: float

    @property
    def current_value(self) -> float:
        return self.current_price * self.holding.shares

    @property
    def gain(self) -> float:
        return self.current_value - self.holding.dollars_invested


@dataclass(frozen=True)
class Valuation:
    """A point-in-time snapshot of the whole portfolio's live value."""

    as_of: datetime
    holdings: list[HoldingValuation]

    @property
    def total_value(self) -> float:
        return sum(h.current_value for h in self.holdings)


@dataclass(frozen=True)
class Portfolio:
    holdings: list[Holding]

    @property
    def total_invested(self) -> float:
        return sum(h.dollars_invested for h in self.holdings)


def fetch_prices(provider: MarketDataProvider, tickers: list[str]) -> dict[str, float]:
    """
    Fetches the current price of each UNIQUE ticker exactly once, in
    parallel (a two-strategy portfolio can hold ~8 tickers; fetching them
    one after another would make every live refresh noticeably slow).
    Any MarketDataError from the provider propagates to the caller.
    """
    unique = list(dict.fromkeys(tickers))
    if not unique:
        return {}
    with ThreadPoolExecutor(max_workers=min(8, len(unique))) as pool:
        prices = list(pool.map(provider.get_current_price, unique))
    for ticker, price in zip(unique, prices):
        if price is None or price <= 0:
            raise ValueError(f"Got a non-positive price for '{ticker}': {price}")
    return dict(zip(unique, prices))


def build_portfolio(allocations: list[Allocation], provider: MarketDataProvider) -> Portfolio:
    """
    Consolidates allocation line items - which may list the same ticker
    more than once if two chosen strategies both suggested it - into one
    Holding per ticker, converting each dollar amount into a share count
    using that ticker's current price (i.e. simulating "buy right now").
    Each ticker's price is fetched once, so a duplicated ticker is "bought"
    at one consistent price.
    """
    prices = fetch_prices(provider, [a.ticker for a in allocations])

    merged: dict[str, dict] = {}
    for alloc in allocations:
        price = prices[alloc.ticker]
        bucket = merged.setdefault(
            alloc.ticker,
            {"name": alloc.name, "shares": 0.0, "price": price, "dollars": 0.0, "strategies": []},
        )
        bucket["shares"] += alloc.dollars / price
        bucket["dollars"] += alloc.dollars
        if alloc.strategy.value not in bucket["strategies"]:
            bucket["strategies"].append(alloc.strategy.value)

    return Portfolio(
        holdings=[
            Holding(
                ticker=ticker,
                name=bucket["name"],
                shares=bucket["shares"],
                purchase_price=bucket["price"],
                dollars_invested=bucket["dollars"],
                strategies=tuple(bucket["strategies"]),
            )
            for ticker, bucket in merged.items()
        ]
    )


def value_portfolio(portfolio: Portfolio, provider: MarketDataProvider) -> Valuation:
    """Live per-holding and total valuation, stamped with the time the prices were fetched."""
    prices = fetch_prices(provider, [h.ticker for h in portfolio.holdings])
    return Valuation(
        as_of=datetime.now(),
        holdings=[HoldingValuation(holding=h, current_price=prices[h.ticker]) for h in portfolio.holdings],
    )


def current_value(portfolio: Portfolio, provider: MarketDataProvider) -> float:
    """Total current market value of every holding, using fresh (live) prices."""
    return value_portfolio(portfolio, provider).total_value


def five_day_trend(
    portfolio: Portfolio, provider: MarketDataProvider, trading_days: int = 5
) -> list[TrendPoint]:
    """
    See the module-level DECISION note above for exactly what this
    represents. Returns up to `trading_days` TrendPoints, oldest first,
    using only dates on which every holding has a closing price.
    """
    if not portfolio.holdings:
        return []

    # Ask for a few extra days per ticker so that, after dropping dates some
    # ticker is missing, there are still `trading_days` common dates left.
    lookback = trading_days + 5
    closes_by_ticker: dict[str, dict[date, float]] = {}
    for holding in portfolio.holdings:
        history = provider.get_recent_history(holding.ticker, trading_days=lookback)
        closes_by_ticker[holding.ticker] = {p.date.date(): p.close for p in history}

    common_dates = set.intersection(*(set(c) for c in closes_by_ticker.values()))
    selected = sorted(common_dates)[-trading_days:]

    value_by_date: dict[date, float] = defaultdict(float)
    for holding in portfolio.holdings:
        closes = closes_by_ticker[holding.ticker]
        for d in selected:
            value_by_date[d] += closes[d] * holding.shares

    return [TrendPoint(trading_date=d, total_value=value_by_date[d]) for d in selected]
