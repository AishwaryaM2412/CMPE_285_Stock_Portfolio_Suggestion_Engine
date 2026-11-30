"""A deterministic, offline stand-in for MarketDataProvider used by every test in this suite."""

from __future__ import annotations

from datetime import datetime, timedelta

from portfolio_engine.data_provider import MarketDataError, PricePoint


class FakeMarketDataProvider:
    """
    Duck-types MarketDataProvider's interface. Configured with a fixed
    current price and a fixed 5-day history per ticker, so every test using
    it is fully deterministic and runs with no network access at all.
    """

    def __init__(self, prices: dict[str, float], histories: dict[str, list[tuple[str, float]]] | None = None):
        self._prices = prices
        # histories: ticker -> list of (ISO date string, close) tuples, oldest first
        self._histories = histories or {}

    def get_current_price(self, ticker: str) -> float:
        if ticker not in self._prices:
            raise MarketDataError(f"No fake price configured for '{ticker}'.")
        return self._prices[ticker]

    def get_recent_history(self, ticker: str, trading_days: int = 5) -> list[PricePoint]:
        if ticker not in self._histories:
            raise MarketDataError(f"No fake history configured for '{ticker}'.")
        rows = self._histories[ticker][-trading_days:]
        return [PricePoint(date=datetime.fromisoformat(d), close=c) for d, c in rows]


def five_sequential_trading_days(start: str = "2026-11-16") -> list[str]:
    """Helper: 5 consecutive calendar-day ISO date strings, for building fake histories in tests."""
    base = datetime.fromisoformat(start)
    return [(base + timedelta(days=i)).date().isoformat() for i in range(5)]
