"""
Turns allocation line items into an actual portfolio, and answers the three
"live" questions the assignment's Output section asks for:

  - current total value of the portfolio (via MarketDataProvider)
  - a 5-trading-day history of that total value

DECISION (documented here, same reason as allocator.py): this suggestion
engine only ever simulates "buy this portfolio right now" - there's no real
brokerage account and no actual purchase date in the past. So "keep 5 days
history of the overall portfolio value" is implemented as: take the share
quantities this portfolio holds *today*, and for each of the last 5 trading
days, multiply those same share quantities by that day's actual closing
price per ticker, summed across tickers. In other words: "what would this
exact portfolio have been worth on each of the last 5 trading days, if you
had already been holding today's share counts." That's the most meaningful
thing "portfolio value trend" can mean for a portfolio that doesn't have a
multi-day transaction history yet.
"""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from datetime import date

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


@dataclass(frozen=True)
class TrendPoint:
    trading_date: date
    total_value: float


@dataclass(frozen=True)
class Portfolio:
    holdings: list[Holding]

    @property
    def total_invested(self) -> float:
        return sum(h.dollars_invested for h in self.holdings)


def build_portfolio(allocations: list[Allocation], provider: MarketDataProvider) -> Portfolio:
    """
    Consolidates allocation line items - which may list the same ticker
    more than once if two chosen strategies both suggested it - into one
    Holding per ticker, converting each dollar amount into a share count
    using that ticker's current price (i.e. simulating "buy right now").
    """
    merged: dict[str, dict] = {}
    for alloc in allocations:
        price = provider.get_current_price(alloc.ticker)
        if price <= 0:
            raise ValueError(f"Got a non-positive price for '{alloc.ticker}': {price}")
        shares = alloc.dollars / price

        bucket = merged.setdefault(
            alloc.ticker, {"name": alloc.name, "shares": 0.0, "price": price, "dollars": 0.0}
        )
        bucket["shares"] += shares
        bucket["dollars"] += alloc.dollars

    return Portfolio(
        holdings=[
            Holding(
                ticker=ticker,
                name=bucket["name"],
                shares=bucket["shares"],
                purchase_price=bucket["price"],
                dollars_invested=bucket["dollars"],
            )
            for ticker, bucket in merged.items()
        ]
    )


def current_value(portfolio: Portfolio, provider: MarketDataProvider) -> float:
    """Total current market value of every holding, using fresh (live) prices."""
    return sum(provider.get_current_price(h.ticker) * h.shares for h in portfolio.holdings)


def five_day_trend(
    portfolio: Portfolio, provider: MarketDataProvider, trading_days: int = 5
) -> list[TrendPoint]:
    """
    See the module-level DECISION note above for exactly what this
    represents. Returns one TrendPoint per trading date, oldest first.
    """
    value_by_date: dict[date, float] = defaultdict(float)

    for holding in portfolio.holdings:
        history = provider.get_recent_history(holding.ticker, trading_days=trading_days)
        for point in history:
            value_by_date[point.date.date()] += point.close * holding.shares

    return [
        TrendPoint(trading_date=trading_date, total_value=value)
        for trading_date, value in sorted(value_by_date.items())
    ]
