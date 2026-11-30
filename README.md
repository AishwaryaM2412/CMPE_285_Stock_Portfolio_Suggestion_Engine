# Stock Portfolio Suggestion Engine

A Streamlit app that takes a dollar amount and one or two investing
strategies, suggests a basket of stocks/ETFs for each strategy, shows how
the money would be divided, and displays the live current value
(auto-refreshing every few seconds) and a 5-trading-day value history for
the resulting portfolio.

**Graders: the 10 test cases and setup instructions are in
[`TEST_CASES.md`](TEST_CASES.md).**

> **Educational demo only.** This is a class project, not financial advice.
> The stock/ETF picks are illustrative examples of each investing style,
> not a recommendation to actually buy anything. See "Important
> disclaimer" at the bottom.

## Prerequisites

- Python 3.10+
- Internet access (for live price lookups via Yahoo Finance)

## Step 1 - Install dependencies

```bash
pip install -r requirements.txt
```

## Step 2 - Run the tests

```bash
pytest
```

You should see 36 tests pass. `tests/test_acceptance.py` contains the 10
graded test cases from `TEST_CASES.md` (TC-01..TC-10), and drives the real
`app.py` through Streamlit's `AppTest` harness. The test suite runs **fully
offline** - all network-dependent code (`portfolio_engine/data_provider.py`)
is tested against a fake/mocked data source, never against the real internet. This
was deliberate: it means the test suite's pass/fail result never depends on
Yahoo Finance being up, rate limits, or market hours.

## Step 3 - Run the app

```bash
streamlit run app.py
```

This opens a browser tab (usually `http://localhost:8501`). In the form:

1. Enter a dollar amount to invest (minimum **$5,000**).
2. Click 1 or 2 investing styles (Ethical, Growth, Index, Quality, Value).
3. Click **Generate Portfolio**.

If Yahoo Finance is unreachable (e.g. for a recorded demo backup), start
with simulated prices: `PORTFOLIO_DEMO_MODE=1 streamlit run app.py`. A
yellow DEMO MODE banner makes clear the prices are not real.

## Step 4 - Where to see the results

After you click **Generate Portfolio**, the page shows:

- **Your $X portfolio** - a one-line summary (styles chosen, number of holdings, split rule).
- **Live value** box - amount invested, current value and gain/loss, in plain
  English too. Re-fetched from Yahoo Finance automatically (every 10 s by
  default; 5/10/30/60 s or Off in the sidebar), with an "as of HH:MM:SS"
  timestamp, a **Refresh now** button, and a per-ticker live price table.
- Three tabs:
  1. **Your picks** - a card per stock/ETF for each chosen style: ticker,
     name, why it fits, dollars and % of your money (table view in an expander).
  2. **How your money is split** - donut chart, the per-style split (50/50
     for two styles), a note when one stock is picked by both styles (merged
     - see Decision #3), and the full holdings table with shares and purchase price.
  3. **Last 5 trading days** - a summary of the 5-day move, a line chart and
     a table with daily $/% change (see Decision #5).

Download buttons at the bottom export the holdings table and the 5-day
history as CSV. Results stay on screen across refreshes and downloads.

## Project layout

```
app.py                          - Streamlit UI (thin: wires input -> engine -> display)
.streamlit/config.toml          - theme colour and server settings
portfolio_engine/
  strategies.py                 - the 5 strategies -> stock/ETF mapping (Decision #2)
  allocator.py                  - money-division logic (Decision #3)
  data_provider.py              - live price/history lookups via yfinance, isolated behind an interface
                                  (+ DemoMarketDataProvider, simulated prices for PORTFOLIO_DEMO_MODE=1 only)
  portfolio.py                  - consolidates allocations into holdings; live valuation + 5-day trend (Decision #5)
TEST_CASES.md                   - the 10 graded test cases with setup instructions
tests/
  fakes.py                      - offline fake market-data providers used by every test
  test_acceptance.py            - TC-01..TC-10 from TEST_CASES.md, run against the real app.py UI
  test_strategies.py            - every strategy has >=3 instruments, etc.
  test_allocator.py             - money-division math, input validation
  test_portfolio.py             - consolidation, current value, 5-day trend math
  test_data_provider.py         - the REAL data provider's logic, with yfinance itself mocked out
```

## Decisions (as required by the assignment)

The assignment explicitly leaves several choices up to the group. Here's
what was decided and why, so the whole group can review/challenge these
before submission.

**1. UI:** Streamlit. Chosen over a plain CLI or a Tkinter desktop app
because it gives a clean, demoable web form (number input + multiselect +
button) and built-in charting (`st.line_chart`) with very little code,
which matters given the ~1-week timeline. A plain CLI was the next
candidate but would need hand-rolled chart rendering (e.g., printing ASCII
bars) for the 5-day trend requirement.

**2. Strategy -> stock/ETF mapping:** see `portfolio_engine/strategies.py`.
Each of the 5 required strategies maps to 3-4 real tickers with a one-line
rationale each (e.g., Quality Investing -> QUAL, MSFT, JNJ, PG - chosen for
strong balance sheets and stable earnings). Two tickers (MSFT) deliberately
appear under two different strategies (Ethical and Quality) to exercise and
demonstrate the consolidation logic described in Decision #3.

**3. How the money is divided:** equal-weight at two levels - 50/50 across
the two strategies if two are chosen, then split equally across every
ticker within each chosen strategy. If the same ticker is suggested by both
chosen strategies, its two dollar amounts are **merged into one holding**
(added together, more shares of the same stock) rather than treated as two
separate positions - see `portfolio_engine/portfolio.py::build_portfolio`.
This was chosen as the simplest rule that treats every chosen strategy, and
every stock within it, as equally important, since the assignment gives no
mechanism for the user to express finer-grained weighting.

**4. How to present the weekly/5-day history:** a line chart
(`st.line_chart`), x-axis = trading date, y-axis = total portfolio value in
USD, shown next to a table with the exact values and the daily $/% change.
The chart makes the trend direction immediately visible; the table gives
the exact numbers.

**5. What "5-day portfolio value" actually means:** since this engine only
ever simulates "buy this portfolio right now" (there's no real brokerage
account or multi-day transaction history), the 5-day trend is computed as:
take the share counts this portfolio holds **today**, and for each of the
last 5 trading days, multiply those same share counts by that day's actual
historical closing price per ticker, summed across all tickers. In other
words: "what would this exact portfolio have been worth on each of the last
5 trading days, holding today's share counts." Only dates on which every
holding has a closing price are used, so a data gap in one ticker never
shows up as a fake drop. This is implemented in
`portfolio_engine/portfolio.py::five_day_trend`.

**5b. "Updated up to the second":** the current-value section is a
Streamlit fragment that re-fetches live prices on a timer (default 10 s,
user-adjustable) without re-running the purchase, and stamps each refresh
with the time. Prices are fetched in parallel, one request per unique
ticker. Yahoo Finance quotes for U.S. stocks are near-real-time during
market hours; outside them the last close is shown.

**6. Extra features implemented beyond the minimum:**
   - Live auto-refresh of the current value with a user-selectable
     interval, timestamp, and manual "Refresh now".
   - Per-holding live table: current price, value and gain/loss per ticker.
   - "Why it fits" rationale for every suggested stock/ETF, and a
     one-line description of each strategy in the sidebar.
   - Allocation bar chart and % of portfolio per holding.
   - CSV export of the holdings table and of the 5-day history.
   - Dollar-and-percentage gain/loss display (invested vs. current value),
     not just the raw current value.
   - Input validation with clear error messages (amount below $5,000,
     zero strategies selected, more than 2 selected, the same strategy
     picked twice).
   - Graceful error handling for live-data failures (bad ticker, network
     issue) - the app shows a clear message rather than crashing; if a
     later auto-refresh fails, the last good prices stay on screen.
   - Offline demo mode (`PORTFOLIO_DEMO_MODE=1`) as a backup for the video.

## A note on how this was verified

The 36-test suite was actually run with `pytest` and genuinely passes (not
just hand-verified) - PyPI and `pip install` work fine wherever this was
built. The one thing that could **not** be verified end-to-end in that
environment is a live call to Yahoo Finance itself (the network there
blocks outbound calls to finance data APIs). `data_provider.py`'s logic was
instead verified by mocking `yfinance.Ticker` directly (see
`tests/test_data_provider.py`), which tests the real parsing/fallback/error
-wrapping code paths without needing the real network. **Before you submit,
actually run `streamlit run app.py` yourself with a live internet
connection and confirm real prices load** - that's the one piece that
genuinely needs a human to watch it work once.

## Submission checklist (due Dec 6, 2026 - no late submissions)

**Part 1 - email (one per group)**
- [ ] Put team member names in `TEST_CASES.md` / slides.
- [ ] `pytest -v` shows 36 passed; run the 10 manual steps in `TEST_CASES.md` live and fill in its results log.
- [ ] Zip the project folder (without `.venv/`, `__pycache__/`, `.pytest_cache/`).
- [ ] Email the zip to the instructor; subject line = group name + member names.

**Part 2 - video (~20 min)**
- [ ] Part A (<= 5 min): 5 slides - team members, architecture, features, extra features, challenges.
- [ ] Part B (<= 15 min): demo walking through the 10 test cases (see `DEMO_SCRIPT.md`).
- [ ] Record on a weekday during U.S. market hours so the live value visibly updates.

## Important disclaimer

This tool is a class project for demonstrating software design concepts
(not an investment product). It does not provide financial advice. Stock
and ETF selections are illustrative examples of each investing style only.
Past and current prices shown are real (via Yahoo Finance) but the
portfolio itself is simulated - no real trades are made.
