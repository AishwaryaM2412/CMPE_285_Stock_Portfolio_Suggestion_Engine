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

import altair as alt
import pandas as pd
import streamlit as st

from portfolio_engine.allocator import MAX_STRATEGIES, MIN_INVESTMENT_USD, AllocationError, allocate
from portfolio_engine.data_provider import DemoMarketDataProvider, MarketDataError, MarketDataProvider
from portfolio_engine.portfolio import build_portfolio, five_day_trend, value_portfolio
from portfolio_engine.strategies import Strategy, all_strategies, describe, instruments_for

DEMO_MODE = os.environ.get("PORTFOLIO_DEMO_MODE") == "1"
REFRESH_OPTIONS = {"Every 5 seconds": 5, "Every 10 seconds": 10, "Every 30 seconds": 30, "Every 60 seconds": 60, "Off": None}
ICONS = {
    Strategy.ETHICAL: "\U0001F331",  # seedling
    Strategy.GROWTH: "\U0001F680",  # rocket
    Strategy.INDEX: "\U0001F4CA",  # bar chart
    Strategy.QUALITY: "\U0001F48E",  # gem
    Strategy.VALUE: "\U0001F3F7️",  # label
}
PALETTE = ["#2563EB", "#F59E0B", "#10B981", "#EC4899", "#8B5CF6", "#06B6D4", "#EF4444", "#84CC16"]


def get_provider():
    return DemoMarketDataProvider() if DEMO_MODE else MarketDataProvider()


def short(strategy: Strategy) -> str:
    return f"{ICONS[strategy]} {strategy.value.replace(' Investing', '')}"


def money(x: float) -> str:
    return f"${x:,.2f}"


def signed_money(x: float) -> str:
    return f"{'+' if x >= 0 else '-'}${abs(x):,.2f}"


st.set_page_config(page_title="Stock Portfolio Suggestion Engine", page_icon="\U0001F4C8", layout="wide")
st.markdown(
    """
    <style>
      .block-container { padding-top: 2.5rem; max-width: 1200px; }
      [data-stale="true"], [data-testid="stExpander"] summary {
        opacity: 1 !important; transition: none !important; }
      .hero-sub { font-size: 1.15rem; opacity: 0.85; margin-top: -0.6rem; }
      .ticker { font-size: 1.6rem; font-weight: 700; line-height: 1.1; }
      .muted { opacity: 0.7; font-size: 0.9rem; }
      .why { font-size: 0.95rem; min-height: 6.4em; }
      .amount { font-size: 1.25rem; font-weight: 600; }
      .step-num { display:inline-block; width:1.8rem; height:1.8rem; border-radius:50%;
                  background: rgba(34,197,94,0.18); color:#22C55E; text-align:center;
                  line-height:1.8rem; font-weight:700; margin-right:0.5rem; }
    </style>
    """,
    unsafe_allow_html=True,
)

# ---------------------------------------------------------------- sidebar
with st.sidebar:
    st.header("⚙️ Settings")
    refresh_label = st.selectbox("Refresh live value", list(REFRESH_OPTIONS), index=1)
    refresh_seconds = REFRESH_OPTIONS[refresh_label]
    st.caption(
        "Prices come from Yahoo Finance. They only move while the U.S. market is open "
        "(9:30am-4pm ET, Mon-Fri); at other times you'll see the last closing price."
    )
    st.divider()
    st.caption(
        "Educational demo only - not financial advice. The picks are examples of each "
        "investing style, not a recommendation to buy."
    )

# ---------------------------------------------------------------- header
st.title("\U0001F4C8 Stock Portfolio Suggestion Engine")
st.markdown(
    '<p class="hero-sub">Tell us how much you\'d like to invest and how you like to invest. '
    "We'll suggest a portfolio, show where every dollar goes, and track its value live.</p>",
    unsafe_allow_html=True,
)
if DEMO_MODE:
    st.warning("DEMO MODE: prices are SIMULATED, not real market data (PORTFOLIO_DEMO_MODE=1).")

# ---------------------------------------------------------------- input
with st.form("portfolio_form", border=True):
    st.markdown('<span class="step-num">1</span>**How much would you like to invest?**', unsafe_allow_html=True)
    amount = st.number_input(
        "Amount to invest (USD)",
        min_value=0.0,
        value=float(MIN_INVESTMENT_USD),
        step=1000.0,
        format="%.2f",
        help=f"Minimum investment is ${MIN_INVESTMENT_USD:,.0f}.",
        label_visibility="collapsed",
    )
    st.caption(f"Minimum ${MIN_INVESTMENT_USD:,.0f}.")

    st.markdown('<span class="step-num">2</span>**Pick one or two investing styles**', unsafe_allow_html=True)
    chosen_labels = st.pills(
        "Investing styles",
        options=[s.value for s in all_strategies()],
        selection_mode="multi",
        format_func=lambda v: short(Strategy(v)),
        label_visibility="collapsed",
    )
    style_cols = st.columns(len(all_strategies()))
    for col, s in zip(style_cols, all_strategies()):
        col.markdown(f"**{short(s)}**  \n<span class='muted'>{describe(s)}</span>", unsafe_allow_html=True)

    st.markdown('<span class="step-num">3</span>**See your portfolio**', unsafe_allow_html=True)
    submitted = st.form_submit_button("Generate Portfolio", type="primary", icon="✨")

if submitted:
    st.session_state.pop("result", None)
    chosen_strategies = [Strategy(label) for label in (chosen_labels or [])]
    try:
        allocations = allocate(amount, chosen_strategies)
    except AllocationError as exc:
        st.error(str(exc), icon="⚠️")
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
                "network/API is rate-limited. Try again in a moment.",
                icon="\U0001F50C",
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
    st.info(
        f"\U0001F44B Start above: enter an amount (at least ${MIN_INVESTMENT_USD:,.0f}), "
        "pick one or two styles, and click **Generate Portfolio**."
    )
    st.stop()

allocations = result["allocations"]
portfolio = result["portfolio"]
strategies = result["strategies"]
total = portfolio.total_invested
color_of = {h.ticker: PALETTE[i % len(PALETTE)] for i, h in enumerate(portfolio.holdings)}

# ---------------------------------------------------------------- summary + live value
st.divider()
st.header(f"Your {money(total)} portfolio")
st.markdown(
    " + ".join(f"**{short(s)}**" for s in strategies)
    + f" · {len(portfolio.holdings)} holdings · "
    + ("50/50 between the two styles, then split evenly." if len(strategies) == 2 else "split evenly across each pick.")
)


def render_live_value():
    try:
        valuation = value_portfolio(portfolio, get_provider())
        st.session_state["result"]["valuation"] = valuation
        stale = False
    except (MarketDataError, ValueError) as exc:
        valuation = st.session_state["result"]["valuation"]
        stale = True
        st.warning(f"Live refresh failed ({exc}). Showing the last successful prices.")

    gain = valuation.total_value - total
    pct = gain / total * 100
    with st.container(border=True):
        top_left, top_right = st.columns([3, 1], vertical_alignment="center")
        top_left.subheader("\U0001F7E2 Live value" if not stale else "\U0001F7E1 Live value")
        with top_right:
            st.button("Refresh now", icon="\U0001F504", width="stretch")
        c1, c2, c3 = st.columns(3)
        c1.metric("Amount invested", money(total))
        c2.metric("Current value", money(valuation.total_value))
        c3.metric("Change since purchase", signed_money(gain), f"{pct:+.2f}%")
        mood = "up" if gain > 0 else "down" if gain < 0 else "exactly even"
        st.markdown(
            f"You put in **{money(total)}**. Right now it's worth **{money(valuation.total_value)}** - "
            f"{mood}{'' if gain == 0 else ' ' + money(abs(gain))} since you \"bought\" it."
        )
        st.caption(
            f"Prices as of **{valuation.as_of:%Y-%m-%d %H:%M:%S}**"
            + (f" - auto-refreshing {refresh_label.lower()}." if refresh_seconds and not stale else ".")
        )
        with st.expander("Live price of each holding"):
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
                column_config={
                    "Purchase price": st.column_config.NumberColumn(format="dollar"),
                    "Current price": st.column_config.NumberColumn(format="dollar"),
                    "Current value": st.column_config.NumberColumn(format="dollar"),
                    "Gain / loss ($)": st.column_config.NumberColumn(format="dollar"),
                },
            )


st.fragment(run_every=refresh_seconds)(render_live_value)()

tab_picks, tab_split, tab_history = st.tabs(
    ["\U0001F9FA Your picks", "\U0001F4B0 How your money is split", "\U0001F4C8 Last 5 trading days"]
)

# ---------------------------------------------------------------- tab 1: selections
with tab_picks:
    st.subheader("Stocks / ETFs selected for your strategy")
    for strategy in strategies:
        strat_allocs = [a for a in allocations if a.strategy == strategy]
        rationale = {i.ticker: i.rationale for i in instruments_for(strategy)}
        st.markdown(f"#### {short(strategy)} Investing")
        st.caption(describe(strategy))
        cols = st.columns(4)
        for i, a in enumerate(strat_allocs):
            with cols[i % 4].container(border=True):
                st.markdown(
                    f"<div class='ticker' style='color:{color_of[a.ticker]}'>{a.ticker}</div>"
                    f"<div class='muted'>{a.name}</div>",
                    unsafe_allow_html=True,
                )
                st.markdown(f"<div class='why'>{rationale[a.ticker]}</div>", unsafe_allow_html=True)
                st.markdown(f"<span class='amount'>{money(a.dollars)}</span>", unsafe_allow_html=True)
                st.progress(min(a.dollars / total, 1.0), text=f"{a.dollars / total * 100:.1f}% of your money")
        with st.expander(f"See {strategy.value} picks as a table"):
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
                column_config={
                    "Dollars allocated": st.column_config.NumberColumn(format="dollar"),
                    "% of total": st.column_config.NumberColumn(format="%.2f%%"),
                },
            )

# ---------------------------------------------------------------- tab 2: division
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

with tab_split:
    st.subheader("How your money is divided")
    donut_col, side_col = st.columns([2, 3], vertical_alignment="center")
    with side_col:
        st.metric("Total invested", money(total))
        split_cols = st.columns(len(strategies))
        for col, strategy in zip(split_cols, strategies):
            strat_total = sum(a.dollars for a in allocations if a.strategy == strategy)
            col.metric(strategy.value, money(strat_total), f"{strat_total / total * 100:.0f}% of total", delta_color="off")
        for h in [h for h in portfolio.holdings if len(h.strategies) > 1]:
            st.info(
                f"\U0001F517 **{h.ticker}** was picked by both styles, so its two slices are combined "
                f"into one holding of {money(h.dollars_invested)}."
            )
    with donut_col:
        donut = (
            alt.Chart(holdings_df)
            .mark_arc(innerRadius=70, cornerRadius=3, padAngle=0.01)
            .encode(
                theta=alt.Theta("Dollars invested:Q"),
                color=alt.Color(
                    "Ticker:N",
                    scale=alt.Scale(domain=list(color_of), range=list(color_of.values())),
                    legend=alt.Legend(orient="bottom", columns=4, title=None),
                ),
                tooltip=[
                    "Ticker",
                    "Name",
                    alt.Tooltip("Dollars invested:Q", format="$,.2f"),
                    alt.Tooltip("% of portfolio:Q", format=".1f"),
                ],
            )
            .properties(height=320)
        )
        st.altair_chart(donut, width="stretch")
    st.dataframe(
        holdings_df,
        width="stretch",
        hide_index=True,
        column_config={
            "Dollars invested": st.column_config.NumberColumn(format="dollar"),
            "% of portfolio": st.column_config.ProgressColumn(format="%.1f%%", min_value=0, max_value=100),
            "Purchase price": st.column_config.NumberColumn(format="dollar"),
        },
    )
    st.caption(
        "Rule: 50/50 across two styles, then split evenly across the picks in each style. "
        "Shares = dollars ÷ the price at the moment you clicked Generate."
    )

# ---------------------------------------------------------------- tab 3: 5-day history
with tab_history:
    st.subheader("5-day portfolio value history")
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
        trend_df = trend_df.fillna(0.0)  # first day has no previous day to compare with

        first, last = trend_df["Portfolio value"].iloc[0], trend_df["Portfolio value"].iloc[-1]
        move = last - first
        arrow = "\U0001F4C8" if move >= 0 else "\U0001F4C9"
        st.markdown(
            f"{arrow} Over these {len(trend_df)} trading days, this portfolio went from **{money(first)}** "
            f"to **{money(last)}**: **{signed_money(move)} ({move / first * 100:+.2f}%)**."
        )
        line_color = "#22C55E" if move >= 0 else "#EF4444"
        chart_data = trend_df.assign(Date=pd.to_datetime(trend_df["Trading date"]))
        base = alt.Chart(chart_data).encode(
            x=alt.X("Date:T", title=None, axis=alt.Axis(format="%a %b %d", tickCount=len(trend_df))),
            y=alt.Y("Portfolio value:Q", title="Portfolio value (USD)", scale=alt.Scale(zero=False), axis=alt.Axis(format="$,.0f")),
            tooltip=[
                alt.Tooltip("Date:T", format="%a %b %d, %Y"),
                alt.Tooltip("Portfolio value:Q", format="$,.2f"),
                alt.Tooltip("Daily change ($):Q", format="$,.2f"),
            ],
        )
        line = base.mark_line(color=line_color, strokeWidth=3)
        points = base.mark_circle(size=110, color=line_color)
        st.altair_chart((line + points).properties(height=340), width="stretch")
        st.dataframe(
            trend_df,
            width="stretch",
            hide_index=True,
            column_config={
                "Trading date": st.column_config.DateColumn(format="ddd, MMM D YYYY"),
                "Portfolio value": st.column_config.NumberColumn(format="dollar"),
                "Daily change ($)": st.column_config.NumberColumn(format="%+.2f"),
                "Daily change (%)": st.column_config.NumberColumn(format="%+.2f%%"),
            },
        )
    st.caption(
        "What this exact portfolio (today's share counts) was worth at the close of each of the "
        "last 5 trading days - weekends and holidays skipped. During market hours the newest "
        "point is today's live price."
    )

# ---------------------------------------------------------------- downloads
st.divider()
d1, d2, _ = st.columns([1, 1, 1])
d1.download_button(
    "Download holdings as CSV",
    data=holdings_df.to_csv(index=False).encode("utf-8"),
    file_name="portfolio_holdings.csv",
    mime="text/csv",
    icon="⬇️",
)
d2.download_button(
    "Download 5-day history as CSV",
    data=trend_df.to_csv(index=False).encode("utf-8"),
    file_name="portfolio_5day_history.csv",
    mime="text/csv",
    icon="⬇️",
)
