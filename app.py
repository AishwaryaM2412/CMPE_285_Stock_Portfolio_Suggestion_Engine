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

Look and feel: a dark, brokerage-style layout. A big live portfolio value
with its 5-day line on the left, a holdings list with sparklines and live
price pills on the right. Green (#00C805) means up, orange (#FF5000) down.
"""

from __future__ import annotations

import base64
import html
import os

import altair as alt
import pandas as pd
import streamlit as st

from portfolio_engine.allocator import MIN_INVESTMENT_USD, AllocationError, allocate
from portfolio_engine.data_provider import DemoMarketDataProvider, MarketDataError, MarketDataProvider
from portfolio_engine.portfolio import build_portfolio, five_day_trend, recent_closes, value_portfolio
from portfolio_engine.strategies import Strategy, all_strategies, describe, instruments_for

DEMO_MODE = os.environ.get("PORTFOLIO_DEMO_MODE") == "1"
REFRESH_OPTIONS = {"Every 5 seconds": 5, "Every 10 seconds": 10, "Every 30 seconds": 30, "Every 60 seconds": 60, "Off": None}

GAIN = "#00C805"
LOSS = "#FF5000"
MUTED = "#8A9197"
LINE = "#2B2F33"
FONT = "Instrument Sans"
# Distinct, evenly-bright slice colours for the allocation donut on a black background.
PALETTE = ["#00C805", "#5AC8FA", "#FFB800", "#FF5000", "#B57BFF", "#2DD4BF", "#F472B6", "#A3E635"]


def get_provider():
    return DemoMarketDataProvider() if DEMO_MODE else MarketDataProvider()


def short(strategy: Strategy) -> str:
    return strategy.value.replace(" Investing", "")


def money(x: float) -> str:
    return f"${x:,.2f}"


def signed_money(x: float) -> str:
    return f"{'+' if x >= 0 else '-'}${abs(x):,.2f}"


def tone(x: float) -> str:
    return GAIN if x >= 0 else LOSS


def svg_img(svg: str, width: int, height: int, alt_text: str = "") -> str:
    """st.html strips inline <svg>, so SVGs are embedded as data-URI images instead."""
    data = base64.b64encode(svg.encode("utf-8")).decode("ascii")
    return f"<img src='data:image/svg+xml;base64,{data}' width='{width}' height='{height}' alt='{alt_text}'>"


def sparkline(values: list[float], width: int = 64, height: int = 28) -> str:
    """A tiny inline SVG line for one holding's recent closes, coloured by its direction."""
    if len(values) < 2:
        return f"<span style='display:inline-block;width:{width}px'></span>"
    lo, hi = min(values), max(values)
    span = (hi - lo) or 1.0
    step = width / (len(values) - 1)
    pts = " ".join(f"{i * step:.1f},{height - 3 - (v - lo) / span * (height - 6):.1f}" for i, v in enumerate(values))
    return svg_img(
        f"<svg xmlns='http://www.w3.org/2000/svg' width='{width}' height='{height}' viewBox='0 0 {width} {height}'>"
        f"<polyline points='{pts}' fill='none' stroke='{tone(values[-1] - values[0])}' stroke-width='1.8' "
        "stroke-linejoin='round' stroke-linecap='round'/></svg>",
        width,
        height,
        "5-day price trend",
    )


st.set_page_config(page_title="Stock Portfolio Suggestion Engine", page_icon="\U0001F4C8", layout="wide")
st.html(
    f"""
    <style>
      .block-container {{ padding-top: 3.4rem; padding-bottom: 4rem; max-width: 1180px; }}
      [data-stale="true"], [data-testid="stExpander"] summary {{ opacity: 1 !important; transition: none !important; }}
      [data-testid="stMetricValue"], .num {{ font-variant-numeric: tabular-nums; }}

      .brand {{ display: flex; align-items: baseline; justify-content: space-between; gap: 1rem;
                flex-wrap: wrap; padding-bottom: 1.1rem; margin-bottom: 1.4rem; border-bottom: 1px solid {LINE}; }}
      .brand-name {{ font-size: 1.35rem; font-weight: 700; letter-spacing: -0.01em; }}
      .brand-name img {{ vertical-align: -3px; margin-right: 0.5rem; }}
      .brand-note {{ color: {MUTED}; font-size: 0.9rem; }}

      .lede {{ font-size: 2.1rem; font-weight: 600; letter-spacing: -0.02em; line-height: 1.15; margin: 1.2rem 0 0.35rem; }}
      .sub {{ color: {MUTED}; font-size: 1rem; margin: 0 0 1rem; max-width: 62ch; }}
      .muted {{ color: {MUTED}; }}

      /* the hero number */
      .st-key-hero [data-testid="stMetricLabel"] p {{ color: {MUTED}; font-size: 1rem; }}
      .st-key-hero [data-testid="stMetricValue"] {{ font-size: 3.4rem; font-weight: 600; letter-spacing: -0.03em; line-height: 1.05; }}
      .st-key-hero [data-testid="stMetricDelta"] {{ font-size: 1.05rem; font-weight: 600; }}
      .st-key-stats [data-testid="stMetricValue"] {{ font-size: 1.3rem; font-weight: 600; }}
      .st-key-stats [data-testid="stMetricLabel"] p {{ color: {MUTED}; }}
      .st-key-stats {{ border-top: 1px solid {LINE}; padding-top: 0.9rem; }}

      /* holdings list */
      .holdings-head {{ display: flex; justify-content: space-between; align-items: baseline; margin-bottom: 0.35rem; }}
      .holdings-head b {{ font-size: 1.1rem; }}
      .hrow {{ display: grid; grid-template-columns: minmax(0, 1fr) 64px auto; align-items: center; gap: 0.75rem;
               padding: 0.7rem 0; border-top: 1px solid {LINE}; }}
      .hrow:first-of-type {{ border-top: none; }}
      .hrow .t {{ font-weight: 700; font-size: 1rem; }}
      .hrow .s {{ color: {MUTED}; font-size: 0.8rem; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }}
      .pill {{ justify-self: end; min-width: 5.4rem; text-align: center; border-radius: 0.5rem; padding: 0.38rem 0.55rem;
               font-weight: 600; font-size: 0.92rem; color: #000; font-variant-numeric: tabular-nums; }}

      /* picks list */
      .pick {{ display: grid; grid-template-columns: 5.2rem 1fr 8.5rem; gap: 1rem; align-items: start;
               padding: 0.9rem 0; border-top: 1px solid {LINE}; }}
      .pick .t {{ font-weight: 700; font-size: 1.05rem; }}
      .pick .n {{ font-weight: 600; }}
      .pick .why {{ color: {MUTED}; font-size: 0.93rem; margin-top: 0.15rem; }}
      .pick .amt {{ text-align: right; font-weight: 600; font-variant-numeric: tabular-nums; }}
      .pick .pct {{ text-align: right; color: {MUTED}; font-size: 0.85rem; }}

      .style-card {{ border: 1px solid {LINE}; border-radius: 0.75rem; padding: 0.9rem 1rem; height: 100%; }}
      .style-card b {{ font-size: 1.02rem; }}
      .style-card p {{ color: {MUTED}; font-size: 0.88rem; margin: 0.3rem 0 0.55rem; }}
      .chip {{ display: inline-block; border: 1px solid {LINE}; border-radius: 999px; padding: 0.1rem 0.55rem;
               margin: 0 0.25rem 0.3rem 0; font-size: 0.8rem; font-weight: 600; }}

      .stTabs [data-baseweb="tab"] {{ font-weight: 600; font-size: 1rem; }}
      .stFormSubmitButton button, .stFormSubmitButton button p {{ color: #000 !important; font-weight: 700; }}
      .stFormSubmitButton button:focus:not(:hover):not(:active) {{ background-color: {GAIN} !important; border-color: {GAIN} !important; }}
      .footnote {{ color: {MUTED}; font-size: 0.82rem; margin-top: 2.5rem; border-top: 1px solid {LINE}; padding-top: 1rem; }}

      @media (max-width: 640px) {{
        .st-key-hero [data-testid="stMetricValue"] {{ font-size: 2.5rem; }}
        .pick {{ grid-template-columns: 4.2rem 1fr; }}
        .pick > div:last-child {{ grid-column: 2; }}
        .pick .amt, .pick .pct {{ text-align: left; }}
      }}
    </style>
    """
)

# ---------------------------------------------------------------- header
LOGO = svg_img(
    "<svg xmlns='http://www.w3.org/2000/svg' width='22' height='22' viewBox='0 0 22 22'>"
    f"<polyline points='2,16 8,10 12,13 20,4' fill='none' stroke='{GAIN}' stroke-width='2.6' "
    "stroke-linecap='round' stroke-linejoin='round'/></svg>",
    22,
    22,
)
st.html(
    f"""
    <div class="brand">
      <div class="brand-name">{LOGO}Stock Portfolio Suggestion Engine</div>
      <div class="brand-note">CMPE 285 class project. Simulated purchases, real prices, not financial advice.</div>
    </div>
    """
)
if DEMO_MODE:
    st.warning("DEMO MODE: prices are SIMULATED, not real market data (PORTFOLIO_DEMO_MODE=1).")

# ---------------------------------------------------------------- input
with st.form("portfolio_form", border=True):
    c_amount, c_styles, c_go = st.columns([1.15, 2.7, 0.95], vertical_alignment="bottom", gap="medium")
    amount = c_amount.number_input(
        "Amount to invest (USD)",
        min_value=0.0,
        value=float(MIN_INVESTMENT_USD),
        step=1000.0,
        format="%.2f",
        help=f"Minimum investment is ${MIN_INVESTMENT_USD:,.0f}.",
    )
    chosen_labels = c_styles.pills(
        "Investing styles (pick one or two)",
        options=[s.value for s in all_strategies()],
        selection_mode="multi",
        format_func=lambda v: short(Strategy(v)),
    )
    submitted = c_go.form_submit_button("Generate Portfolio", type="primary", width="stretch")
    with st.expander("What each investing style means"):
        style_cols = st.columns(len(all_strategies()))
        for col, s in zip(style_cols, all_strategies()):
            col.markdown(f"**{short(s)}**  \n<span class='muted'>{describe(s)}</span>", unsafe_allow_html=True)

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
            closes = recent_closes(portfolio, provider, trading_days=5)
            trend = five_day_trend(portfolio, provider, trading_days=5, closes=closes)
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
        "closes": closes,
        "trend": trend,
    }

result = st.session_state.get("result")
if not result:
    # Empty state: show what each style would buy, so the first screen already explains the product.
    st.html(
        f"<p class='lede'>Pick a style. See every dollar.</p>"
        f"<p class='sub'>Enter at least ${MIN_INVESTMENT_USD:,.0f}, choose one or two investing styles above and click "
        "Generate Portfolio. You'll get the stocks and ETFs for each style, how your money is split, the live value "
        "of the portfolio and its last 5 trading days.</p>"
    )
    cards = st.columns(len(all_strategies()))
    for col, s in zip(cards, all_strategies()):
        chips = "".join(f"<span class='chip'>{i.ticker}</span>" for i in instruments_for(s))
        col.html(f"<div class='style-card'><b>{short(s)}</b><p>{describe(s)}</p>{chips}</div>")
    st.stop()

allocations = result["allocations"]
portfolio = result["portfolio"]
strategies = result["strategies"]
closes = result["closes"]
trend = result["trend"]
total = portfolio.total_invested
color_of = {h.ticker: PALETTE[i % len(PALETTE)] for i, h in enumerate(portfolio.holdings)}

# ---------------------------------------------------------------- summary row
title_col, refresh_col = st.columns([3, 1], vertical_alignment="bottom")
with title_col:
    style_names = " and ".join(short(s) for s in strategies)
    split_rule = (
        "Split 50/50 between the two styles, then evenly within each."
        if len(strategies) == 2
        else "Split evenly across every pick."
    )
    st.html(
        f"<p class='lede'>Your {money(total)} portfolio</p>"
        f"<p class='sub'>{style_names}, {len(portfolio.holdings)} holdings. {split_rule}</p>"
    )
with refresh_col:
    refresh_label = st.selectbox("Refresh live value", list(REFRESH_OPTIONS), index=1)
refresh_seconds = REFRESH_OPTIONS[refresh_label]


def trend_chart(points, invested: float) -> alt.LayerChart:
    df = pd.DataFrame({"Date": pd.to_datetime([p.trading_date for p in points]), "Value": [p.total_value for p in points]})
    color = tone(df["Value"].iloc[-1] - df["Value"].iloc[0])
    base = alt.Chart(df).encode(
        x=alt.X("Date:T", title=None, axis=alt.Axis(format="%a %b %d", tickCount=len(df), labelPadding=8)),
        y=alt.Y("Value:Q", title=None, scale=alt.Scale(zero=False, nice=False, padding=18),
                axis=alt.Axis(format="$,.0f", orient="right", tickCount=4, labelPadding=6)),
        tooltip=[alt.Tooltip("Date:T", format="%a %b %d, %Y"), alt.Tooltip("Value:Q", title="Portfolio value", format="$,.2f")],
    )
    paid = (
        alt.Chart(pd.DataFrame({"Value": [invested]}))
        .mark_rule(strokeDash=[2, 5], color="#5B6166", strokeWidth=1.5)
        .encode(y="Value:Q", tooltip=[alt.Tooltip("Value:Q", title="Amount invested", format="$,.2f")])
    )
    line = base.mark_line(color=color, strokeWidth=2.6, interpolate="monotone")
    dots = base.mark_circle(color=color, size=46, opacity=1)
    return (
        alt.layer(paid, line, dots)
        .properties(height=250)
        .configure(background="transparent", font=FONT)
        .configure_view(stroke=None)
        .configure_axis(grid=False, domain=False, ticks=False, labelColor=MUTED, labelFontSize=12)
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
    left, right = st.columns([1.75, 1], gap="large")

    with left:
        with st.container(key="hero"):
            st.metric("Current value", money(valuation.total_value), f"{signed_money(gain)} ({pct:+.2f}%) since purchase")
        meta, button = st.columns([3, 1], vertical_alignment="center")
        meta.caption(
            f"Prices as of **{valuation.as_of:%Y-%m-%d %H:%M:%S}**"
            + (f" - auto-refreshing {refresh_label.lower()}." if refresh_seconds and not stale else ".")
        )
        button.button("Refresh now", icon=":material/refresh:", width="stretch")
        if trend:
            st.altair_chart(trend_chart(trend, total), width="stretch", theme=None)
            st.caption("Last 5 trading days. The dotted line is what you paid.")
        with st.container(key="stats"):
            s1, s2, s3 = st.columns(3)
            s1.metric("Amount invested", money(total))
            s2.metric("Change since purchase", signed_money(gain), f"{pct:+.2f}%")
            s3.metric("Holdings", f"{len(portfolio.holdings)}")
        mood = "up" if gain > 0 else "down" if gain < 0 else "exactly even"
        st.markdown(
            f"You put in **{money(total)}**. Right now it's worth **{money(valuation.total_value)}**, "
            f"{mood}{'' if gain == 0 else ' ' + money(abs(gain))} since you \"bought\" it."
        )

    with right:
        with st.container(border=True):
            rows = []
            for hv in valuation.holdings:
                h = hv.holding
                series = closes.series(h.ticker) if closes.dates else []
                rows.append(
                    f"<div class='hrow'><div><div class='t'>{html.escape(h.ticker)}</div>"
                    f"<div class='s num'>{h.shares:,.4f} shares</div></div>{sparkline(series)}"
                    f"<div class='pill' style='background:{tone(hv.gain)}'>{money(hv.current_price)}</div></div>"
                )
            st.html(
                f"<div class='holdings-head'><b>Holdings</b><span class='muted'>live price</span></div>{''.join(rows)}"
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

st.write("")
tab_picks, tab_split, tab_history = st.tabs(["Your picks", "How your money is split", "Last 5 trading days"])

# ---------------------------------------------------------------- tab 1: selections
with tab_picks:
    st.subheader("Stocks and ETFs selected for your styles")
    for strategy in strategies:
        strat_allocs = [a for a in allocations if a.strategy == strategy]
        rationale = {i.ticker: i.rationale for i in instruments_for(strategy)}
        rows = "".join(
            f"<div class='pick'><div class='t'>{a.ticker}</div>"
            f"<div><div class='n'>{html.escape(a.name)}</div><div class='why'>{html.escape(rationale[a.ticker])}</div></div>"
            f"<div><div class='amt'>{money(a.dollars)}</div><div class='pct'>{a.dollars / total * 100:.1f}% of your money</div></div></div>"
            for a in strat_allocs
        )
        st.html(f"<h4 style='margin:1.2rem 0 0.1rem'>{strategy.value}</h4><p class='muted' style='margin:0 0 .4rem'>{describe(strategy)}</p>{rows}")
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
    donut_col, side_col = st.columns([2, 3], vertical_alignment="center", gap="large")
    with side_col:
        st.metric("Total invested", money(total))
        split_cols = st.columns(len(strategies))
        for col, strategy in zip(split_cols, strategies):
            strat_total = sum(a.dollars for a in allocations if a.strategy == strategy)
            col.metric(strategy.value, money(strat_total), f"{strat_total / total * 100:.0f}% of total", delta_color="off", delta_arrow="off")
        for h in [h for h in portfolio.holdings if len(h.strategies) > 1]:
            st.info(
                f"**{h.ticker}** was picked by both styles, so its two slices are combined "
                f"into one holding of {money(h.dollars_invested)}.",
                icon=":material/merge:",
            )
    with donut_col:
        donut = (
            alt.Chart(holdings_df)
            .mark_arc(innerRadius=78, cornerRadius=4, padAngle=0.012)
            .encode(
                theta=alt.Theta("Dollars invested:Q"),
                color=alt.Color(
                    "Ticker:N",
                    scale=alt.Scale(domain=list(color_of), range=list(color_of.values())),
                    legend=alt.Legend(orient="bottom", columns=4, title=None, labelColor="#F5F7F8", symbolType="circle"),
                ),
                tooltip=[
                    "Ticker",
                    "Name",
                    alt.Tooltip("Dollars invested:Q", format="$,.2f"),
                    alt.Tooltip("% of portfolio:Q", format=".1f"),
                ],
            )
            .properties(height=320)
            .configure(background="transparent", font=FONT)
            .configure_view(stroke=None)
        )
        st.altair_chart(donut, width="stretch", theme=None)
    st.dataframe(
        holdings_df,
        width="stretch",
        hide_index=True,
        column_config={
            "Dollars invested": st.column_config.NumberColumn(format="dollar"),
            "% of portfolio": st.column_config.ProgressColumn(format="%.1f%%", min_value=0, max_value=100, color=GAIN),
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
        st.html(
            f"<p style='font-size:1.1rem'>Over these {len(trend_df)} trading days this portfolio went from "
            f"<b>{money(first)}</b> to <b>{money(last)}</b>: "
            f"<b style='color:{tone(move)}'>{signed_money(move)} ({move / first * 100:+.2f}%)</b>.</p>"
        )
        st.altair_chart(trend_chart(trend, total), width="stretch", theme=None)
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
        "last 5 trading days, weekends and holidays skipped. During market hours the newest "
        "point is today's live price."
    )

# ---------------------------------------------------------------- downloads
st.write("")
d1, d2, _ = st.columns([1, 1, 1])
d1.download_button(
    "Download holdings as CSV",
    data=holdings_df.to_csv(index=False).encode("utf-8"),
    file_name="portfolio_holdings.csv",
    mime="text/csv",
    icon=":material/download:",
    width="stretch",
)
d2.download_button(
    "Download 5-day history as CSV",
    data=trend_df.to_csv(index=False).encode("utf-8"),
    file_name="portfolio_5day_history.csv",
    mime="text/csv",
    icon=":material/download:",
    width="stretch",
)
st.html(
    "<p class='footnote'>Educational demo for CMPE 285. Picks are examples of each investing style, not a "
    "recommendation. Prices come from Yahoo Finance and only move while the U.S. market is open "
    "(9:30am to 4pm ET, Monday to Friday); at other times you see the last close. No real trades are made.</p>"
)
