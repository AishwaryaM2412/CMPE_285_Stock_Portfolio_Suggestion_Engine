"""
Tests the REAL MarketDataProvider (not the fake), but with yfinance itself
mocked out via monkeypatch - so these run fully offline while still
exercising the actual price-extraction and error-wrapping logic in
portfolio_engine/data_provider.py.
"""

import pandas as pd
import pytest

from portfolio_engine.data_provider import MarketDataError, MarketDataProvider


class _FakeYfTicker:
    def __init__(self, fast_info=None, history_df=None, raise_on_history=None):
        self.fast_info = fast_info
        self._history_df = history_df
        self._raise_on_history = raise_on_history

    def history(self, period=None):
        if self._raise_on_history:
            raise self._raise_on_history
        return self._history_df


def test_get_current_price_uses_fast_info_when_available(monkeypatch):
    fake_ticker = _FakeYfTicker(fast_info={"lastPrice": 123.45})
    monkeypatch.setattr("yfinance.Ticker", lambda symbol: fake_ticker)

    price = MarketDataProvider().get_current_price("ANY")
    assert price == pytest.approx(123.45)


def test_get_current_price_falls_back_to_history_when_fast_info_missing(monkeypatch):
    history_df = pd.DataFrame({"Close": [10.0, 11.0, 12.5]})
    fake_ticker = _FakeYfTicker(fast_info={}, history_df=history_df)
    monkeypatch.setattr("yfinance.Ticker", lambda symbol: fake_ticker)

    price = MarketDataProvider().get_current_price("ANY")
    assert price == pytest.approx(12.5)  # last row of Close


def test_get_current_price_raises_market_data_error_on_empty_history(monkeypatch):
    fake_ticker = _FakeYfTicker(fast_info={}, history_df=pd.DataFrame({"Close": []}))
    monkeypatch.setattr("yfinance.Ticker", lambda symbol: fake_ticker)

    with pytest.raises(MarketDataError, match="No price data"):
        MarketDataProvider().get_current_price("BADTICKER")


def test_get_current_price_wraps_unexpected_exceptions(monkeypatch):
    fake_ticker = _FakeYfTicker(fast_info={}, raise_on_history=RuntimeError("network down"))
    monkeypatch.setattr("yfinance.Ticker", lambda symbol: fake_ticker)

    with pytest.raises(MarketDataError, match="Failed to fetch current price"):
        MarketDataProvider().get_current_price("ANY")


def test_get_recent_history_returns_last_n_rows_as_price_points(monkeypatch):
    dates = pd.date_range("2026-11-10", periods=10, freq="D")
    history_df = pd.DataFrame({"Close": list(range(10))}, index=dates)
    fake_ticker = _FakeYfTicker(history_df=history_df)
    monkeypatch.setattr("yfinance.Ticker", lambda symbol: fake_ticker)

    points = MarketDataProvider().get_recent_history("ANY", trading_days=5)

    assert len(points) == 5
    assert [p.close for p in points] == [5, 6, 7, 8, 9]
    assert points[0].date < points[-1].date


def test_get_recent_history_raises_on_empty_history(monkeypatch):
    fake_ticker = _FakeYfTicker(history_df=pd.DataFrame({"Close": []}))
    monkeypatch.setattr("yfinance.Ticker", lambda symbol: fake_ticker)

    with pytest.raises(MarketDataError, match="No historical data"):
        MarketDataProvider().get_recent_history("BADTICKER")
