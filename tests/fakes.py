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

    def scale_prices(self, factor: float) -> None:
        """Simulate the market moving: every current price is multiplied by `factor`."""
        self._prices = {t: p * factor for t, p in self._prices.items()}

    def go_offline(self) -> None:
        """Simulate losing the connection: every lookup from now on raises MarketDataError."""
        self._prices = {}
        self._histories = {}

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


def full_fake_provider(price_multiplier: float = 1.0):
    """
    A fake provider that knows EVERY ticker in strategies.py: current price
    = $100 x price_multiplier, history = 5 weekdays (Mon 2026-11-16 ..
    Fri 2026-11-20) closing at 96, 97, 98, 99, 100. Used by the UI-level
    acceptance tests, which drive the real app.py with this injected.
    """
    from portfolio_engine.strategies import STRATEGY_INSTRUMENTS

    tickers = {i.ticker for instruments in STRATEGY_INSTRUMENTS.values() for i in instruments}
    dates = five_sequential_trading_days("2026-11-16")
    return FakeMarketDataProvider(
        prices={t: 100.0 * price_multiplier for t in tickers},
        histories={t: list(zip(dates, [96.0, 97.0, 98.0, 99.0, 100.0])) for t in tickers},
    )


class CountingProvider:
    """Wraps another provider and counts get_current_price calls per ticker."""

    def __init__(self, inner):
        self.inner = inner
        self.calls: dict[str, int] = {}

    def get_current_price(self, ticker):
        self.calls[ticker] = self.calls.get(ticker, 0) + 1
        return self.inner.get_current_price(ticker)

    def get_recent_history(self, ticker, trading_days=5):
        return self.inner.get_recent_history(ticker, trading_days)
