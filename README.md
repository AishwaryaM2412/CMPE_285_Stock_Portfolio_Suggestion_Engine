# Stock Portfolio Suggestion Engine

A Streamlit app that takes a dollar amount and one or two investing
strategies, suggests a basket of stocks/ETFs for each strategy, shows how
the money would be divided, and displays the live current value and a
5-trading-day value trend for the resulting portfolio.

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

You should see 22 tests pass. The test suite runs **fully offline** - all
network-dependent code (`portfolio_engine/data_provider.py`) is tested
against a fake/mocked data source, never against the real internet. This
was deliberate: it means the test suite's pass/fail result never depends on
Yahoo Finance being up, rate limits, or market hours.

## Step 3 - Run the app

```bash
streamlit run app.py
```

This opens a browser tab (usually `http://localhost:8501`). In the form:

1. Enter a dollar amount to invest (minimum **$5,000**).
2. Pick 1 or 2 investment strategies from the dropdown.
3. Click **Generate Portfolio**.

## Step 4 - Where to see the results

Everything renders on the same page, in this order:

1. **Stocks selected for your strategy** - every (strategy, ticker) line
   item and how many dollars went to it.
2. **How your money is divided (consolidated by ticker)** - the same
   information collapsed into one row per ticker (relevant when two chosen
   strategies both suggest the same stock - see Decision #3 below), with
   share counts and the purchase price used.
3. **Current portfolio value** - amount invested vs. current live value
   (fetched from Yahoo Finance at the moment you click the button), with
   the dollar and percentage change.
4. **5-day portfolio value trend** - a line chart of what this exact
   portfolio would have been worth on each of the last 5 trading days (see
   Decision #5 below for exactly what this means).

A **Download holdings as CSV** button at the bottom exports the
consolidated holdings table.

## Project layout

```
app.py                          - Streamlit UI (thin: wires input -> engine -> display)
portfolio_engine/
  strategies.py                 - the 5 strategies -> stock/ETF mapping (Decision #2)
  allocator.py                  - money-division logic (Decision #3)
  data_provider.py               - live price/history lookups via yfinance, isolated behind an interface
  portfolio.py                  - consolidates allocations into holdings; computes value + 5-day trend (Decision #5)
tests/
  fakes.py                      - offline fake market-data provider used by every test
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
USD. A table was considered but a chart makes the trend direction
immediately visible, which is the point of showing it at all.

**5. What "5-day portfolio value" actually means:** since this engine only
ever simulates "buy this portfolio right now" (there's no real brokerage
account or multi-day transaction history), the 5-day trend is computed as:
take the share counts this portfolio holds **today**, and for each of the
last 5 trading days, multiply those same share counts by that day's actual
historical closing price per ticker, summed across all tickers. In other
words: "what would this exact portfolio have been worth on each of the last
5 trading days, holding today's share counts." This is implemented in
`portfolio_engine/portfolio.py::five_day_trend`.

**6. Extra features implemented beyond the minimum:**
   - CSV export of the consolidated holdings table.
   - Dollar-and-percentage gain/loss display (invested vs. current value),
     not just the raw current value.
   - Input validation with clear error messages (amount below $5,000,
     zero strategies selected, more than 2 selected, the same strategy
     picked twice).
   - Graceful error handling for live-data failures (bad ticker, network
     issue) - the app shows a clear message and stops, rather than
     crashing with a stack trace.

## A note on how this was verified

The 22-test suite was actually run with `pytest` and genuinely passes (not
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

## Important disclaimer

This tool is a class project for demonstrating software design concepts
(not an investment product). It does not provide financial advice. Stock
and ETF selections are illustrative examples of each investing style only.
Past and current prices shown are real (via Yahoo Finance) but the
portfolio itself is simulated - no real trades are made.
