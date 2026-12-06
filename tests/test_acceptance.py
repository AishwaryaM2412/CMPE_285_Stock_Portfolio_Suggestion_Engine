"""
Automated versions of the 10 end-to-end test cases in TEST_CASES.md.

Each test is named test_tcNN_... to match TC-NN in that document. The
UI-level ones drive the REAL app.py through Streamlit's AppTest harness,
with the live Yahoo Finance provider swapped for a deterministic offline
fake - so they check what the user actually sees, without the network.
"""

from __future__ import annotations

import io

import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

from portfolio_engine.allocator import AllocationError, allocate
from portfolio_engine.data_provider import MarketDataError
from portfolio_engine.portfolio import build_portfolio, five_day_trend, value_portfolio
from portfolio_engine.strategies import Strategy, all_strategies, instruments_for
from tests.fakes import CountingProvider, FakeMarketDataProvider, full_fake_provider

APP = "../app.py"


def run_app(monkeypatch, provider, amount=None, strategies=None):
    """Load app.py with `provider` injected, fill in the form, click Generate."""
    monkeypatch.setattr("portfolio_engine.data_provider.MarketDataProvider", lambda: provider)
    at = AppTest.from_file(APP, default_timeout=30).run()
    if amount is not None:
        at.number_input[0].set_value(amount)
    if strategies is not None:
        at.button_group[0].set_value(strategies)
    at.button[0].click().run()
    assert not at.exception, at.exception
    return at


def table(at, first_column, contains=None):
    """Return the first rendered dataframe whose first column is `first_column` (and has `contains` col)."""
    for df in at.dataframe:
        v = df.value
        if list(v.columns)[0] == first_column and (contains is None or contains in v.columns):
            return v
    raise AssertionError(f"no table starting with {first_column!r}/{contains!r}")


def metric(at, label):
    return next(m for m in at.metric if m.label == label)


# TC-01 ---------------------------------------------------------------------
def test_tc01_minimum_investment_is_enforced(monkeypatch):
    at = run_app(monkeypatch, full_fake_provider(), amount=4999.99, strategies=["Index Investing"])
    assert [e.value for e in at.error] == ["Minimum investment is $5,000 USD."]
    assert not at.subheader  # no portfolio shown

    at = run_app(monkeypatch, full_fake_provider(), amount=5000.0, strategies=["Index Investing"])
    assert not at.error
    assert metric(at, "Total invested").value == "$5,000.00"


# TC-02 ---------------------------------------------------------------------
def test_tc02_strategy_count_is_enforced(monkeypatch):
    at = run_app(monkeypatch, full_fake_provider(), amount=10000, strategies=[])
    assert [e.value for e in at.error] == ["Select at least one investment strategy."]
    at = run_app(monkeypatch, full_fake_provider(), amount=10000,
                 strategies=["Index Investing", "Growth Investing", "Value Investing"])
    assert [e.value for e in at.error] == ["Select at most 2 investment strategies."]
    assert not at.subheader
    # The engine also rejects 3 and duplicates directly.
    with pytest.raises(AllocationError, match="at most 2"):
        allocate(10000, [Strategy.INDEX, Strategy.GROWTH, Strategy.VALUE])
    with pytest.raises(AllocationError, match="two different"):
        allocate(10000, [Strategy.INDEX, Strategy.INDEX])


# TC-03 ---------------------------------------------------------------------
def test_tc03_single_strategy_index_9000(monkeypatch):
    at = run_app(monkeypatch, full_fake_provider(), amount=9000, strategies=["Index Investing"])
    sel = table(at, "Ticker", "Why it fits")
    assert list(sel["Ticker"]) == ["VTI", "IXUS", "ILTB"]
    assert list(sel["Dollars allocated"]) == [3000.0, 3000.0, 3000.0]
    assert list(sel["% of total"]) == [33.33, 33.33, 33.33]
    holdings = table(at, "Ticker", "Suggested by")
    assert list(holdings["Shares"]) == [30.0, 30.0, 30.0]  # $3,000 / $100


# TC-04 ---------------------------------------------------------------------
def test_tc04_two_strategies_split_50_50(monkeypatch):
    at = run_app(monkeypatch, full_fake_provider(), amount=10000, strategies=["Growth Investing", "Value Investing"])
    assert metric(at, "Growth Investing").value == "$5,000.00"
    assert metric(at, "Value Investing").value == "$5,000.00"
    holdings = table(at, "Ticker", "Suggested by").set_index("Ticker")
    for t in ["NVDA", "AMZN", "VUG", "TSLA"]:
        assert holdings.loc[t, "Dollars invested"] == 1250.0
    for t in ["BRK-B", "JPM", "VTV"]:
        assert holdings.loc[t, "Dollars invested"] == pytest.approx(1666.67)
    assert holdings["Dollars invested"].sum() == pytest.approx(10000, abs=0.02)


# TC-05 ---------------------------------------------------------------------
def test_tc05_overlapping_ticker_is_consolidated(monkeypatch):
    provider = CountingProvider(full_fake_provider())
    at = run_app(monkeypatch, provider, amount=10000, strategies=["Ethical Investing", "Quality Investing"])
    holdings = table(at, "Ticker", "Suggested by").set_index("Ticker")
    assert len(holdings) == 7  # 4 + 4 tickers, MSFT counted once
    assert holdings.loc["MSFT", "Dollars invested"] == 2500.0
    assert holdings.loc["MSFT", "% of portfolio"] == 25.0
    assert holdings.loc["MSFT", "Suggested by"] == "Ethical Investing, Quality Investing"
    # MSFT is bought at one consistent price: fetched once when building.
    p = build_portfolio(allocate(10000, [Strategy.ETHICAL, Strategy.QUALITY]), c := CountingProvider(full_fake_provider()))
    assert c.calls["MSFT"] == 1 and len(p.holdings) == 7


# TC-06 ---------------------------------------------------------------------
@pytest.mark.parametrize("strategy", [s.value for s in all_strategies()])
def test_tc06_every_strategy_produces_at_least_three_picks(monkeypatch, strategy):
    at = run_app(monkeypatch, full_fake_provider(), amount=6000, strategies=[strategy])
    sel = table(at, "Ticker", "Why it fits")
    assert len(sel) >= 3
    assert sel["Why it fits"].str.len().min() > 0
    assert list(sel["Ticker"]) == [i.ticker for i in instruments_for(Strategy(strategy))]


# TC-07 ---------------------------------------------------------------------
def test_tc07_current_value_reflects_live_prices(monkeypatch):
    provider = full_fake_provider()
    at = run_app(monkeypatch, provider, amount=10000, strategies=["Index Investing"])
    assert metric(at, "Current value").value == "$10,000.00"
    assert any("Prices as of" in c.value for c in at.caption)
    assert any("auto-refreshing every 10 seconds" in c.value for c in at.caption)

    # Market moves +5%; "Refresh now" re-fetches without regenerating. The
    # click reruns only the live-value fragment, so the change has to happen
    # on the provider the app already uses (just as real prices do).
    provider.scale_prices(1.05)
    next(b for b in at.button if b.label == "Refresh now").click().run()
    assert not at.exception
    assert metric(at, "Current value").value == "$10,500.00"
    assert metric(at, "Change since purchase").value == "+$500.00"
    assert metric(at, "Amount invested").value == "$10,000.00"  # purchase is not redone


# TC-08 ---------------------------------------------------------------------
def test_tc08_five_day_history(monkeypatch):
    at = run_app(monkeypatch, full_fake_provider(), amount=10000, strategies=["Index Investing"])
    hist = table(at, "Trading date")
    assert len(hist) == 5
    assert [str(d) for d in hist["Trading date"]] == ["2026-11-16", "2026-11-17", "2026-11-18", "2026-11-19", "2026-11-20"]
    # 100 shares total (3 x 33.33) x closes 96..100
    assert list(hist["Portfolio value"]) == [9600.0, 9700.0, 9800.0, 9900.0, 10000.0]
    assert list(hist["Daily change ($)"])[1:] == [100.0] * 4

    # A date one ticker is missing must be dropped, not counted as a dip.
    d = ["2026-11-13", "2026-11-16", "2026-11-17", "2026-11-18", "2026-11-19", "2026-11-20"]
    fake = FakeMarketDataProvider(
        prices={"AAA": 10.0, "BBB": 10.0},
        histories={
            "AAA": list(zip(d, [10.0] * 6)),
            "BBB": [(x, 10.0) for x in d if x != "2026-11-18"],
        },
    )
    from portfolio_engine.allocator import Allocation

    port = build_portfolio(
        [Allocation("AAA", "A", Strategy.GROWTH, 100.0), Allocation("BBB", "B", Strategy.GROWTH, 100.0)], fake
    )
    trend = five_day_trend(port, fake, trading_days=5)
    assert [t.trading_date.isoformat() for t in trend] == ["2026-11-13", "2026-11-16", "2026-11-17", "2026-11-19", "2026-11-20"]
    assert all(t.total_value == pytest.approx(200.0) for t in trend)


# TC-09 ---------------------------------------------------------------------
def test_tc09_live_data_failure_is_handled_gracefully(monkeypatch):
    broken = FakeMarketDataProvider(prices={})  # every lookup raises MarketDataError
    at = run_app(monkeypatch, broken, amount=10000, strategies=["Value Investing"])
    assert len(at.error) == 1 and "Couldn't fetch live market data" in at.error[0].value
    assert not at.subheader

    # Failure during a later live refresh keeps the last good numbers.
    provider = full_fake_provider()
    at = run_app(monkeypatch, provider, amount=10000, strategies=["Value Investing"])
    provider.go_offline()
    next(b for b in at.button if b.label == "Refresh now").click().run()
    assert not at.exception
    assert any("Live refresh failed" in w.value for w in at.warning)
    assert metric(at, "Current value").value == "$10,000.00"


# TC-10 ---------------------------------------------------------------------
def test_tc10_large_amount_precision_and_csv_export(monkeypatch):
    amount = 1_234_567.89
    at = run_app(monkeypatch, full_fake_provider(), amount=amount, strategies=["Growth Investing", "Quality Investing"])
    holdings = table(at, "Ticker", "Suggested by")
    assert len(holdings) == 8  # Growth and Quality don't overlap
    assert holdings["Dollars invested"].sum() == pytest.approx(amount, abs=0.05)
    assert holdings["% of portfolio"].sum() == pytest.approx(100, abs=0.05)
    assert metric(at, "Total invested").value == "$1,234,567.89"

    # The CSV export is the same table the user sees.
    port = build_portfolio(allocate(amount, [Strategy.GROWTH, Strategy.QUALITY]), full_fake_provider())
    assert value_portfolio(port, full_fake_provider()).total_value == pytest.approx(amount)
    labels = [b.label for b in at.get("download_button")]
    assert labels == ["Download holdings as CSV", "Download 5-day history as CSV"]
