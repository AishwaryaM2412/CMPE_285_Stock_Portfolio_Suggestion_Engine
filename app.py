"""
Streamlit UI for the Stock Portfolio Suggestion Engine.

Run with:  streamlit run app.py

This file is intentionally thin: it collects input, calls into
portfolio_engine (allocator -> portfolio -> data_provider), and renders the
result. All of the actual logic - strategy mapping, money division, price
lookups, trend calculation - lives in the portfolio_engine package, where
it's unit-testable without a browser or a live network connection.

The generated portfolio is kept in st.session_state, so it survives
Streamlit re-runs (the live auto-refresh, clicking a download button, or
changing the refresh interval) instead of disappearing.
"""

from __future__ import annotations

import os

import pandas as pd
import streamlit as st

from portfolio_engine.allocator import MAX_STRATEGIES, MIN_INVESTMENT_USD, AllocationError, allocate
from portfolio_engine.data_provider import DemoMarketDataProvider, MarketDataError, MarketDataProvider
from portfolio_engine.portfolio import build_portfolio, five_day_trend, value_portfolio
from portfolio_engine.strategies import Strategy, all_strategies, describe, instruments_for

DEMO_MODE = os.environ.get("PORTFOLIO_DEMO_MODE") == "1"
REFRESH_OPTIONS = {"Every 5 seconds": 5, "Every 10 seconds": 10, "Every 30 seconds": 30, "Every 60 seconds": 60, "Off": None}


def get_provider():
    return DemoMarketDataProvider() if DEMO_MODE else MarketDataProvider()


st.set_page_config(page_title="Stock Portfolio Suggestion Engine", page_icon="\U0001F4C8", layout="wide")

st.title("Stock Portfolio Suggestion Engine")
st.caption(
    "Educational demo only - not financial advice. Stock/ETF picks are illustrative "
    "examples of each investing style, not a recommendation to buy."
)
if DEMO_MODE:
    st.warning("DEMO MODE: prices are SIMULATED, not real market data (PORTFOLIO_DEMO_MODE=1).")

# ---------------------------------------------------------------- sidebar
with st.sidebar:
    st.header("Live updates")
    refresh_label = st.selectbox("Refresh current value", list(REFRESH_OPTIONS), index=1)
    refresh_seconds = REFRESH_OPTIONS[refresh_label]
    st.caption(
        "Current prices are re-fetched from Yahoo Finance on this interval. Outside U.S. "
        "market hours (9:30am-4pm ET, Mon-Fri) prices won't move - you'll see the last close."
    )
    st.header("Strategies")
    for s in all_strategies():
        st.markdown(f"**{s.value}** - {describe(s)}")

# ---------------------------------------------------------------- input
with st.form("portfolio_form"):
    amount = st.number_input(
        "How much do you want to invest (USD)?",
        min_value=0.0,
        value=float(MIN_INVESTMENT_USD),
        step=500.0,
        help=f"Minimum investment is ${MIN_INVESTMENT_USD:,.0f}.",
    )
    chosen_labels = st.multiselect(
        "Pick one or two investment strategies",
        options=[s.value for s in all_strategies()],
        max_selections=MAX_STRATEGIES,
        help="Choose 1 or 2 strategies. Picking 2 splits your money 50/50 between them.",
    )
    submitted = st.form_submit_button("Generate Portfolio", type="primary")

if submitted:
    st.session_state.pop("result", None)
    chosen_strategies = [Strategy(label) for label in chosen_labels]
    try:
        allocations = allocate(amount, chosen_strategies)
    except AllocationError as exc:
        st.error(str(exc))
        st.stop()

    provider = get_provider()
    with st.spinner("Fetching live prices..."):
        try:
            portfolio = build_portfolio(allocations, provider)
            valuation = value_portfolio(portfolio, provider)
            trend = five_day_trend(portfolio, provider, trading_days=5)
        except (MarketDataError, ValueError) as exc:
            st.error(
                f"Couldn't fetch live market data: {exc}\n\n"
                "This can happen if a ticker is temporarily unavailable or the "
                "network/API is rate-limited. Try again in a moment."
            )
            st.stop()

    st.session_state["result"] = {
        "amount": amount,
        "strategies": chosen_strategies,
        "allocations": allocations,
        "portfolio": portfolio,
        "valuation": valuation,
        "trend": trend,
    }

result = st.session_state.get("result")
if not result:
    st.info(f"Enter an amount (minimum ${MIN_INVESTMENT_USD:,.0f}), pick 1 or 2 strategies, then click Generate Portfolio.")
    st.stop()

allocations = result["allocations"]
portfolio = result["portfolio"]
total = portfolio.total_invested

# ---------------------------------------------------------------- 1. selections
st.subheader("1. Stocks / ETFs selected for your strategy")
for strategy in result["strategies"]:
    strat_allocs = [a for a in allocations if a.strategy == strategy]
    rationale = {i.ticker: i.rationale for i in instruments_for(strategy)}
    st.markdown(f"**{strategy.value}** - {describe(strategy)}")
    st.dataframe(
        pd.DataFrame(
            [
                {
                    "Ticker": a.ticker,
                    "Name": a.name,
                    "Why it fits": rationale[a.ticker],
                    "Dollars allocated": round(a.dollars, 2),
                    "% of total": round(a.dollars / total * 100, 2),
                }
                for a in strat_allocs
            ]
        ),
        width="stretch",
        hide_index=True,
    )

# ---------------------------------------------------------------- 2. division
st.subheader("2. How your money is divided")
split_cols = st.columns(len(result["strategies"]) + 1)
split_cols[0].metric("Total invested", f"${total:,.2f}")
for col, strategy in zip(split_cols[1:], result["strategies"]):
    strat_total = sum(a.dollars for a in allocations if a.strategy == strategy)
    col.metric(strategy.value, f"${strat_total:,.2f}", f"{strat_total / total * 100:.0f}% of total", delta_color="off")

st.caption(
    "Equal-weight rule: 50/50 across two strategies, then equal across the stocks in each strategy. "
    "If both strategies suggest the same ticker, its shares are combined into one holding below."
)
holding_rows = [
    {
        "Ticker": h.ticker,
        "Name": h.name,
        "Suggested by": ", ".join(h.strategies),
        "Dollars invested": round(h.dollars_invested, 2),
        "% of portfolio": round(h.dollars_invested / total * 100, 2),
        "Purchase price": round(h.purchase_price, 2),
        "Shares": round(h.shares, 4),
    }
    for h in portfolio.holdings
]
holdings_df = pd.DataFrame(holding_rows)
left, right = st.columns([3, 2])
left.dataframe(holdings_df, width="stretch", hide_index=True)
right.bar_chart(holdings_df.set_index("Ticker")["% of portfolio"], horizontal=True, y_label="% of portfolio")


# ---------------------------------------------------------------- 3. live value
def render_live_value():
    try:
        valuation = value_portfolio(portfolio, get_provider())
        st.session_state["result"]["valuation"] = valuation
        stale = False
    except (MarketDataError, ValueError) as exc:
        valuation = st.session_state["result"]["valuation"]
        stale = True
        st.warning(f"Live refresh failed ({exc}). Showing the last successful prices.")

    st.subheader("3. Current portfolio value (live)")
    st.caption(
        f"Prices as of **{valuation.as_of:%Y-%m-%d %H:%M:%S}**"
        + (f" - auto-refreshing {refresh_label.lower()}." if refresh_seconds and not stale else ".")
    )
    gain = valuation.total_value - total
    c1, c2, c3 = st.columns(3)
    c1.metric("Amount invested", f"${total:,.2f}")
    c2.metric("Current value", f"${valuation.total_value:,.2f}")
    c3.metric("Change since purchase", f"${gain:,.2f}", f"{gain / total * 100:+.3f}%")
    st.dataframe(
        pd.DataFrame(
            [
                {
                    "Ticker": hv.holding.ticker,
                    "Shares": round(hv.holding.shares, 4),
                    "Purchase price": round(hv.holding.purchase_price, 2),
                    "Current price": round(hv.current_price, 2),
                    "Current value": round(hv.current_value, 2),
                    "Gain / loss ($)": round(hv.gain, 2),
                }
                for hv in valuation.holdings
            ]
        ),
        width="stretch",
        hide_index=True,
    )
    # Clicking a button inside a fragment re-runs just this fragment, which re-fetches prices.
    st.button("Refresh now")


st.fragment(run_every=refresh_seconds)(render_live_value)()

# ---------------------------------------------------------------- 4. 5-day trend
st.subheader("4. 5-day portfolio value history")
st.caption(
    "What this exact portfolio (today's share counts) was worth at the close of each of the "
    "last 5 trading days. During market hours the newest point is today's live price."
)
trend = result["trend"]
if not trend:
    st.warning("No price history was available to build the 5-day trend.")
    trend_df = pd.DataFrame(columns=["Trading date", "Portfolio value"])
else:
    trend_df = pd.DataFrame(
        {"Trading date": [t.trading_date for t in trend], "Portfolio value": [round(t.total_value, 2) for t in trend]}
    )
    trend_df["Daily change ($)"] = trend_df["Portfolio value"].diff().round(2)
    trend_df["Daily change (%)"] = (trend_df["Portfolio value"].pct_change() * 100).round(2)
    chart_col, table_col = st.columns([3, 2])
    chart_col.line_chart(trend_df.set_index("Trading date")["Portfolio value"], y_label="Portfolio value (USD)")
    table_col.dataframe(trend_df, width="stretch", hide_index=True)

# ---------------------------------------------------------------- downloads
d1, d2 = st.columns(2)
d1.download_button(
    "Download holdings as CSV",
    data=holdings_df.to_csv(index=False).encode("utf-8"),
    file_name="portfolio_holdings.csv",
    mime="text/csv",
)
d2.download_button(
    "Download 5-day history as CSV",
    data=trend_df.to_csv(index=False).encode("utf-8"),
    file_name="portfolio_5day_history.csv",
    mime="text/csv",
)
