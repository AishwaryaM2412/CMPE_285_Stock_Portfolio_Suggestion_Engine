"""
Live market data access, isolated behind one small interface.

Everything else in this project (the allocator, the portfolio valuator, the
UI) depends only on MarketDataProvider's two methods - never on yfinance
directly. That's deliberate: it's what lets the whole test suite run fully
offline and deterministically (tests/fakes.py supplies a fake
provider), and it's the one place you'd touch if you ever swapped data
sources (e.g. to Alpha Vantage or Finnhub) instead of yfinance.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import datetime

# yfinance warns every time its optional cookie request to fc.yahoo.com
# fails. Prices still load without it, so hide those warnings.
logging.getLogger("yfinance").setLevel(logging.ERROR)


class MarketDataError(Exception):
    """Raised when a price or history lookup fails (bad ticker, network issue, etc.)."""


@dataclass(frozen=True)
class PricePoint:
    date: datetime
    close: float


class MarketDataProvider:
    """Default implementation, backed by yfinance (Yahoo Finance)."""

    def get_current_price(self, ticker: str) -> float:
        """Returns the most recent available price for a ticker, in USD."""
        import yfinance as yf

        try:
            yf_ticker = yf.Ticker(ticker)
            fast = yf_ticker.fast_info
            price = fast.get("lastPrice") if fast else None
            if price is None:
                # fast_info can come back empty for some tickers; fall back
                # to the most recent close from a short history window.
                history = yf_ticker.history(period="5d")
                if history.empty:
                    raise MarketDataError(f"No price data returned for ticker '{ticker}'.")
                price = float(history["Close"].iloc[-1])
            return float(price)
        except MarketDataError:
            raise
        except Exception as exc:  # yfinance raises a variety of exception types
            raise MarketDataError(f"Failed to fetch current price for '{ticker}': {exc}") from exc

    def get_recent_history(self, ticker: str, trading_days: int = 5) -> list[PricePoint]:
        """
        Returns the last `trading_days` closing prices for a ticker, oldest
        first. Only actual trading days are counted (weekends/holidays are
        never included, since yfinance's history only contains sessions the
        market was open).
        """
        import yfinance as yf

        try:
            yf_ticker = yf.Ticker(ticker)
            # Ask for a wider window than needed - yfinance's "5d" period
            # sometimes returns fewer rows around holidays - then take the
            # last N rows actually returned.
            history = yf_ticker.history(period="1mo")
            if history.empty:
                raise MarketDataError(f"No historical data returned for ticker '{ticker}'.")
            history = history.tail(trading_days)
            return [
                PricePoint(date=index.to_pydatetime(), close=float(row["Close"]))
                for index, row in history.iterrows()
            ]
        except MarketDataError:
            raise
        except Exception as exc:
            raise MarketDataError(f"Failed to fetch history for '{ticker}': {exc}") from exc


class DemoMarketDataProvider:
    """
    OFFLINE DEMO ONLY - simulated prices, never real market data.

    Used only when the app is started with PORTFOLIO_DEMO_MODE=1 (e.g. as a
    backup for a recorded demo if Yahoo Finance is unreachable). Prices are
    a deterministic base per ticker plus a small time-based wiggle, so the
    live-refresh behaviour is still visible. The UI shows a prominent
    warning banner whenever this provider is active.
    """

    def _base(self, ticker: str) -> float:
        return 50.0 + (sum(ord(c) * (i + 1) for i, c in enumerate(ticker)) % 400)

    def get_current_price(self, ticker: str) -> float:
        import math
        import time

        t = time.time()
        return round(self._base(ticker) * (1 + 0.004 * math.sin(t / 7 + len(ticker))), 4)

    def get_recent_history(self, ticker: str, trading_days: int = 5) -> list[PricePoint]:
        import pandas as pd

        days = pd.bdate_range(end=pd.Timestamp.today().normalize(), periods=trading_days)
        base = self._base(ticker)
        return [
            PricePoint(date=d.to_pydatetime(), close=round(base * (1 + 0.01 * ((i * 7 + len(ticker)) % 5 - 2)), 4))
            for i, d in enumerate(days)
        ]
