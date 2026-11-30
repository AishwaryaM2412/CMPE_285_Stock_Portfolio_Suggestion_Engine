import pytest

from portfolio_engine.allocator import Allocation
from portfolio_engine.portfolio import build_portfolio, current_value, five_day_trend
from portfolio_engine.strategies import Strategy
from tests.fakes import FakeMarketDataProvider, five_sequential_trading_days


def test_build_portfolio_consolidates_a_ticker_suggested_by_two_strategies():
    allocations = [
        Allocation(ticker="MSFT", name="Microsoft Corp.", strategy=Strategy.ETHICAL, dollars=500.0),
        Allocation(ticker="MSFT", name="Microsoft Corp.", strategy=Strategy.QUALITY, dollars=300.0),
    ]
    provider = FakeMarketDataProvider(prices={"MSFT": 100.0})

    portfolio = build_portfolio(allocations, provider)

    assert len(portfolio.holdings) == 1
    holding = portfolio.holdings[0]
    assert holding.ticker == "MSFT"
    assert holding.dollars_invested == pytest.approx(800.0)
    assert holding.shares == pytest.approx(8.0)  # (500/100) + (300/100)
    assert portfolio.total_invested == pytest.approx(800.0)


def test_build_portfolio_keeps_different_tickers_as_separate_holdings():
    allocations = [
        Allocation(ticker="VTI", name="Vanguard Total Stock Market ETF", strategy=Strategy.INDEX, dollars=1000.0),
        Allocation(ticker="IXUS", name="iShares Core MSCI Total Intl Stk", strategy=Strategy.INDEX, dollars=1000.0),
    ]
    provider = FakeMarketDataProvider(prices={"VTI": 250.0, "IXUS": 60.0})

    portfolio = build_portfolio(allocations, provider)

    tickers = {h.ticker for h in portfolio.holdings}
    assert tickers == {"VTI", "IXUS"}


def test_current_value_reflects_live_price_not_the_purchase_price():
    allocations = [Allocation(ticker="VTI", name="Vanguard Total Stock Market ETF", strategy=Strategy.INDEX, dollars=1000.0)]

    purchase_time_provider = FakeMarketDataProvider(prices={"VTI": 100.0})
    portfolio = build_portfolio(allocations, purchase_time_provider)
    assert portfolio.holdings[0].shares == pytest.approx(10.0)

    later_provider = FakeMarketDataProvider(prices={"VTI": 110.0})
    value_now = current_value(portfolio, later_provider)
    assert value_now == pytest.approx(1100.0)  # 10 shares * $110


def test_five_day_trend_sums_value_across_holdings_per_date():
    dates = five_sequential_trading_days()
    allocations = [
        Allocation(ticker="AAA", name="Stock A", strategy=Strategy.GROWTH, dollars=1000.0),
        Allocation(ticker="BBB", name="Stock B", strategy=Strategy.GROWTH, dollars=1000.0),
    ]
    provider = FakeMarketDataProvider(
        prices={"AAA": 100.0, "BBB": 50.0},  # purchase prices -> 10 shares AAA, 20 shares BBB
        histories={
            "AAA": list(zip(dates, [95.0, 96.0, 97.0, 98.0, 100.0])),
            "BBB": list(zip(dates, [48.0, 49.0, 49.5, 50.0, 50.0])),
        },
    )

    portfolio = build_portfolio(allocations, provider)
    trend = five_day_trend(portfolio, provider, trading_days=5)

    assert len(trend) == 5
    # Day 1: 10 shares * 95 + 20 shares * 48 = 950 + 960 = 1910
    assert trend[0].total_value == pytest.approx(1910.0)
    # Last day: 10 * 100 + 20 * 50 = 1000 + 1000 = 2000
    assert trend[-1].total_value == pytest.approx(2000.0)
    # Sorted oldest -> newest
    assert [t.trading_date for t in trend] == sorted(t.trading_date for t in trend)
