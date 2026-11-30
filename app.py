"""
Streamlit UI for the Stock Portfolio Suggestion Engine.

Run with:  streamlit run app.py

This file is intentionally thin: it collects input, calls into
portfolio_engine (allocator -> portfolio -> data_provider), and renders the
result. All of the actual logic - strategy mapping, money division, price
lookups, trend calculation - lives in the portfolio_engine package, where
it's unit-testable without a browser or a live network connection.
"""

from __future__ import annotations

import pandas as pd
import streamlit as st

from portfolio_engine.allocator import MAX_STRATEGIES, MIN_INVESTMENT_USD, AllocationError, allocate
from portfolio_engine.data_provider import MarketDataError, MarketDataProvider
from portfolio_engine.portfolio import build_portfolio, current_value, five_day_trend
from portfolio_engine.strategies import Strategy, all_strategies

st.set_page_config(page_title="Stock Portfolio Suggestion Engine", page_icon="\U0001F4C8")

st.title("Stock Portfolio Suggestion Engine")
st.caption(
    "Educational demo only - not financial advice. Stock/ETF picks are illustrative "
    "examples of each investing style, not a recommendation to buy."
)

with st.form("portfolio_form"):
    amount = st.number_input(
        "How much do you want to invest (USD)?",
        min_value=0.0,
        value=float(MIN_INVESTMENT_USD),
        step=500.0,
        help=f"Minimum investment is ${MIN_INVESTMENT_USD:,.0f}.",
    )

    strategy_labels = [s.value for s in all_strategies()]
    chosen_labels = st.multiselect(
        "Pick one or two investment strategies",
        options=strategy_labels,
        max_selections=MAX_STRATEGIES,
        help="Choose 1 or 2 strategies. Picking 2 splits your money 50/50 between them.",
    )

    submitted = st.form_submit_button("Generate Portfolio")

if submitted:
    chosen_strategies = [Strategy(label) for label in chosen_labels]

    try:
        allocations = allocate(amount, chosen_strategies)
    except AllocationError as exc:
        st.error(str(exc))
        st.stop()

    provider = MarketDataProvider()

    with st.spinner("Fetching live prices..."):
        try:
            portfolio = build_portfolio(allocations, provider)
            total_value = current_value(portfolio, provider)
            trend = five_day_trend(portfolio, provider, trading_days=5)
        except MarketDataError as exc:
            st.error(
                f"Couldn't fetch live market data: {exc}\n\n"
                "This can happen if a ticker is temporarily unavailable or the "
                "network/API is rate-limited. Try again in a moment."
            )
            st.stop()

    st.subheader("1. Stocks selected for your strategy")
    allocation_rows = [
        {
            "Strategy": a.strategy.value,
            "Ticker": a.ticker,
            "Name": a.name,
            "Dollars allocated": round(a.dollars, 2),
        }
        for a in allocations
    ]
    st.dataframe(pd.DataFrame(allocation_rows), use_container_width=True, hide_index=True)

    st.subheader("2. How your money is divided (consolidated by ticker)")
    st.caption(
        "If the same ticker was suggested by more than one chosen strategy, its "
        "shares are combined into a single holding here."
    )
    holding_rows = [
        {
            "Ticker": h.ticker,
            "Name": h.name,
            "Dollars invested": round(h.dollars_invested, 2),
            "Purchase price": round(h.purchase_price, 2),
            "Shares": round(h.shares, 4),
        }
        for h in portfolio.holdings
    ]
    st.dataframe(pd.DataFrame(holding_rows), use_container_width=True, hide_index=True)

    st.subheader("3. Current portfolio value")
    col1, col2, col3 = st.columns(3)
    col1.metric("Amount invested", f"${portfolio.total_invested:,.2f}")
    col2.metric("Current value", f"${total_value:,.2f}")
    gain = total_value - portfolio.total_invested
    gain_pct = (gain / portfolio.total_invested * 100) if portfolio.total_invested else 0.0
    col3.metric("Change since purchase", f"${gain:,.2f}", f"{gain_pct:+.2f}%")

    st.subheader("4. 5-day portfolio value trend")
    st.caption(
        "Shows what this exact portfolio (today's share counts) would have been "
        "worth on each of the last 5 trading days."
    )
    trend_df = pd.DataFrame(
        {"Trading date": [t.trading_date for t in trend], "Portfolio value": [t.total_value for t in trend]}
    ).set_index("Trading date")
    st.line_chart(trend_df)

    csv = pd.DataFrame(holding_rows).to_csv(index=False).encode("utf-8")
    st.download_button("Download holdings as CSV", data=csv, file_name="portfolio_holdings.csv", mime="text/csv")
