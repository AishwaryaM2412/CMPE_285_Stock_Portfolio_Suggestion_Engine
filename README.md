# Stock Portfolio Suggestion Engine

**CMPE 285 term project, San José State University**

| Team member | Area | Key technical work |
|---|---|---|
| **Aishwarya Madhave** | Portfolio engine | Strategy → ticker model, two-level equal-weight allocator, duplicate-ticker consolidation, parallel price fetching, 5-day trend over common trading dates |
| **Vineet Kumar** | User interface and live data | yfinance data provider with fallbacks and error wrapping, offline demo provider, Streamlit fragment live refresh, dark brokerage UI, Altair charts, SVG sparklines, CSV export |
| **Nikhil Hiro Ghind** | Testing, documentation and presentation | 36-test pytest suite with offline fakes, UI-level `AppTest` acceptance tests, mocked-yfinance tests, live end-to-end runs, test cases, README and presentation |

Full breakdown: [Team and contributions](#team-and-contributions).

![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-3776AB?logo=python&logoColor=white)
![Streamlit](https://img.shields.io/badge/UI-Streamlit-FF4B4B?logo=streamlit&logoColor=white)
![Live data: Yahoo Finance](https://img.shields.io/badge/live%20data-Yahoo%20Finance-6001D2)
![Tests: 36 passing](https://img.shields.io/badge/tests-36%20passing-00C805)

Enter an amount (at least $5,000), pick one or two investing styles, and the engine
suggests real stocks and ETFs for each style, shows exactly how every dollar is split,
"buys" them at live market prices, keeps the portfolio's value updating on its own,
and charts what the same portfolio was worth over the last 5 trading days.

![The portfolio view: live value, 5-day line and holdings](docs/screenshots/03-portfolio.jpg)

| Quick links | Where |
|---|---|
| The 10 test cases, with setup steps | [`TEST_CASES.md`](TEST_CASES.md) |
| Run everything in 3 commands | [Quick start](#quick-start) |
| Every assignment requirement and where it is met | [Requirements coverage](#requirements-coverage) |
| Who did what | [Team and contributions](#team-and-contributions) |

> **Educational project, not financial advice.** The picks are examples of each investing
> style. Prices are real (Yahoo Finance); the purchases are simulated and no trades are made.

---

## Quick start

You need Python 3.10 or newer (tested on 3.12) and an internet connection for live prices.

```bash
pip install -r requirements.txt   # 1. install (a virtual environment is recommended, see TEST_CASES.md)
pytest                            # 2. run the 36 automated tests, fully offline: expect "36 passed"
streamlit run app.py              # 3. start the app at http://localhost:8501
```

Then enter an amount, click one or two styles and click **Generate Portfolio**.

No internet, or Yahoo Finance is down? Start with simulated prices instead:
`PORTFOLIO_DEMO_MODE=1 streamlit run app.py`. A yellow **DEMO MODE** banner makes it clear
the prices are not real.

---

## What you see

**1. Pick an amount and one or two styles.** Before you generate anything, the page shows what each style would buy.

![Home screen](docs/screenshots/01-home.jpg)

**2. Get the portfolio** (top of this page). The big number is the live value of the whole
portfolio. It re-fetches prices every 10 seconds by default (5/10/30/60 s or Off), stamps
each refresh to the second, and has a **Refresh now** button. The line shows the last 5
trading days, and the dotted line is what you paid. On the right, each holding has its share
count, a 5-day sparkline and a live price, green when it is above the purchase price and
orange when below.

**3. See why each pick was made.** Every stock or ETF comes with a one-line reason and the dollars it receives.

![Your picks tab](docs/screenshots/04-picks.jpg)

**4. See how the money is divided.** The donut, the 50/50 split between two styles, and the full holdings table with share counts and purchase prices. MSFT is suggested by both Ethical and Quality here, so its two slices merge into one $2,500 holding.

![How your money is split tab](docs/screenshots/05-split.jpg)

**5. See the 5-day history.** A one-line summary of the move, the chart and a table of daily values with $ and % change. Both tables download as CSV.

![Last 5 trading days tab](docs/screenshots/06-history.jpg)

<table>
<tr>
<td width="62%"><b>Clear errors.</b> Bad input never produces a half-drawn portfolio.<br><br><img src="docs/screenshots/02-validation.jpg" alt="Validation error for an amount below $5,000"></td>
<td width="38%"><b>Works on a phone.</b> The layout collapses to one column.<br><br><img src="docs/screenshots/07-mobile.jpg" alt="Mobile layout" width="260"></td>
</tr>
</table>

---

## Requirements coverage

Every item in the assignment, how it is met, and the test case that proves it.

| Assignment requirement | How the app meets it | Code | Test case |
|---|---|---|---|
| Use Python | Python 3.10+, Streamlit UI, `yfinance` for market data | whole project | all |
| Input: dollar amount, minimum $5,000 | Number input; anything below $5,000 shows *"Minimum investment is $5,000 USD."* | `allocator.validate_input` | TC-01 |
| Input: pick one or two of the 5 strategies | Style buttons; zero or three styles are rejected with a clear message | `allocator.validate_input` | TC-02 |
| Each strategy maps to at least 3 stocks/ETFs | 3 or 4 tickers per style, each with a reason (table below) | `strategies.py` | TC-06 |
| Output: which stocks are selected | **Your picks** tab: ticker, name, why it fits, dollars | `app.py` | TC-03, TC-06 |
| Output: how the money is divided | **How your money is split** tab: donut, per-style split, holdings table with shares | `allocator.allocate`, `portfolio.build_portfolio` | TC-03, TC-04, TC-05, TC-10 |
| Output: current value, up to the second, via the internet | Live Yahoo Finance prices, auto-refresh every 5 to 60 s, timestamp to the second, Refresh now | `portfolio.value_portfolio`, `data_provider.py` | TC-07 |
| Output: weekly trend, 5 days of portfolio value history | Line chart, summary and table over the last 5 trading days | `portfolio.five_day_trend` | TC-08 |
| Decisions: UI, mapping, money split, history display, extras | Documented below, with the reasoning | [Design decisions](#design-decisions) | - |
| Ten detailed test cases with setup instructions | 10 test cases with steps and expected results, each also automated | `TEST_CASES.md`, `tests/test_acceptance.py` | TC-01 to TC-10 |

---

## How it works

```mermaid
flowchart LR
    U([You, in the browser]) --> A["app.py<br/>Streamlit UI"]
    A --> AL["allocator.py<br/>check input, split the money"]
    AL --> S["strategies.py<br/>style → stocks/ETFs + reasons"]
    A --> P["portfolio.py<br/>buy, merge duplicates,<br/>live value, 5-day trend"]
    P --> D["data_provider.py<br/>the only code that touches the internet"]
    D -->|yfinance| Y[(Yahoo Finance)]
    D -.->|PORTFOLIO_DEMO_MODE=1| DM[Simulated prices]
    T["tests/fakes.py"] -.->|fixed fake prices| P
```

1. **`allocator.allocate(amount, styles)`** checks the input, then splits the money:
   50/50 across two styles, then equally across the tickers in each style.
2. **`portfolio.build_portfolio`** fetches each ticker's live price once (in parallel), turns
   dollars into share counts, and merges a ticker that both styles picked into one holding.
3. **`portfolio.value_portfolio`** re-prices the same share counts. The UI re-runs only this
   part on a timer (a Streamlit *fragment*), so the value updates without re-buying.
4. **`portfolio.recent_closes` and `five_day_trend`** fetch each holding's recent closes and
   value today's share counts on each of the last 5 trading days.

Only `data_provider.py` talks to the network. Everything else works against a small
two-method interface, so the whole test suite runs offline against fixed fake prices.

### Strategy mapping

| Style | Stocks / ETFs | Why |
|---|---|---|
| **Ethical** | AAPL, ADBE, NSRGY, MSFT | Strong environmental, social and governance records (the assignment's own examples plus MSFT) |
| **Growth** | NVDA, AMZN, VUG, TSLA | Revenue and earnings growing faster than the market, plus a broad growth ETF |
| **Index** | VTI, IXUS, ILTB | Whole U.S. market, international stocks and long-term bonds (the assignment's example) |
| **Quality** | QUAL, MSFT, JNJ, PG | High return on equity, stable earnings, low debt |
| **Value** | BRK-B, JPM, VTV | Priced low relative to earnings or assets, plus a broad value ETF |

The one-line reason for every ticker is in [`strategies.py`](portfolio_engine/strategies.py)
and is shown in the app.

---

## Design decisions

The assignment leaves these choices to each group. Here is what we chose and why.

**1. UI: Streamlit, styled like a brokerage app.** A web form, charts and live refresh with
little code, and it runs on any machine with `streamlit run`. We went with a dark,
brokerage-style layout: one big live number, a performance-coloured line, and a holdings list
with live price pills. Green (#00C805) means up and orange (#FF5000) means down. A plain CLI
was the runner-up, but it would have needed hand-drawn charts for the 5-day trend.

**2. Mapping styles to stocks.** Each of the 5 styles maps to 3 or 4 real tickers, mixing
well-known individual companies with a low-cost ETF for that style. Each has a one-line
rationale. MSFT appears under both Ethical and Quality on purpose, to exercise decision 3.

**3. Dividing the money: equal weight at two levels.** 50/50 across two styles, then equal
across every ticker in each style. If both styles pick the same ticker, the two amounts are
**merged into one holding** (more shares of the same stock), bought at a single price. Equal
weight is the simplest rule that treats every chosen style and every pick as equally
important. The assignment gives the user no way to express finer preferences.

**4. Showing the weekly history.** A line chart (x = trading day, y = portfolio value) for
the shape of the week, next to a table with exact values and the daily $ and % change. A
dotted line marks what you paid, so you can see at a glance whether the portfolio would have
been above or below cost.

**5. What "5-day portfolio value" means.** The engine simulates buying the portfolio *now*,
so there is no real purchase history. We define the 5-day history as *today's share counts ×
each day's actual closing price*, summed over all holdings, for each of the last 5 trading
days. Only dates on which every holding has a price are used, so a data gap in one ticker
never shows up as a fake drop.

**5b. "Up to the second."** The live-value section re-fetches prices on a timer (default
10 s, adjustable to 5, 30 or 60 s, or Off) and shows the fetch time to the second. Prices for
all tickers are fetched in parallel, one request per unique ticker. U.S. quotes are
near-real-time during market hours (9:30 am to 4 pm ET, Monday to Friday); at other times you
see the last close.

**6. Extra features**, beyond the required ones:

- Live auto-refresh with a selectable interval, a to-the-second timestamp and **Refresh now**
- Per-holding live prices, 5-day sparklines and gain/loss
- A "why it fits" reason for every pick, and a plain-English description of every style
- Allocation donut chart and % of portfolio per holding
- Duplicate tickers merged into one holding, with a note explaining it
- Dollar and percentage change since purchase, not just the raw value
- CSV export of the holdings and of the 5-day history
- Clear input validation: below $5,000, no style, more than two styles, the same style twice
- Graceful failure: if live data can't be fetched the app says so plainly, and if a later
  auto-refresh fails, the last good prices stay on screen with a warning
- Offline demo mode (`PORTFOLIO_DEMO_MODE=1`) as a backup for presentations
- Responsive layout that works on a phone
- 36 automated tests, including the 10 end-to-end test cases run against the real UI

---

## Testing

```bash
pytest -v                          # all 36 tests (about 5 seconds, no internet needed)
pytest -v tests/test_acceptance.py # only the 10 end-to-end test cases
```

| File | What it checks | Tests |
|---|---|---|
| `tests/test_acceptance.py` | TC-01 to TC-10 from `TEST_CASES.md`, driving the **real `app.py`** through Streamlit's `AppTest` | 14 |
| `tests/test_allocator.py` | Minimum amount, 1–2 styles, equal split, 50/50 split | 8 |
| `tests/test_data_provider.py` | The real Yahoo Finance code (fallbacks, error wrapping), with `yfinance` mocked | 6 |
| `tests/test_portfolio.py` | Merging duplicates, live value vs purchase price, 5-day trend math | 4 |
| `tests/test_strategies.py` | All 5 styles exist; each has at least 3 tickers with a name and reason | 4 |

The tests replace live prices with fixed fake ones (`tests/fakes.py`), so results never depend
on Yahoo Finance, rate limits or market hours.

We also verified the app against live data on Dec 5, 2026:

- All 17 tickers return a live price and history.
- All 15 possible style combinations produce a full 5-day history.
- In the browser, validation errors, the 50/50 split, the MSFT merge, auto-refresh, Refresh now, interval Off, the large-amount case and both CSV exports behave as `TEST_CASES.md` describes.

---

## Team and contributions

We split the work by area, about a third each. Each member owned one layer end to end and
reviewed the others' changes.

### Aishwarya Madhave: portfolio engine (`portfolio_engine/strategies.py`, `allocator.py`, `portfolio.py`)

- **Investing research and the strategy model.** Researched the five investing styles and chose
  3–4 real tickers for each, 17 unique in all, with a one-line rationale per pick. Modelled them
  as a `Strategy` string `Enum` and a frozen `Instrument` dataclass in a single
  `STRATEGY_INSTRUMENTS` mapping, so changing a style's holdings touches one file only.
- **Input validation.** `validate_input` enforces the $5,000 minimum, one or two styles, and no
  repeated style. Each failure raises an `AllocationError` whose message the UI shows as is.
- **Money-division algorithm.** `allocate` applies equal weight at two levels:
  `amount / number of styles / number of tickers in that style`. It keeps full floating-point
  precision and rounds only for display, so rounding errors don't build up in the share counts.
  A ticker picked by two styles stays as two line items here, so each style's reasoning is kept.
- **Buying and consolidation.** `build_portfolio` collects the unique tickers
  (`dict.fromkeys`) and fetches each price exactly once, in parallel, with a `ThreadPoolExecutor`
  of up to 8 workers (`fetch_prices`). It merges duplicate tickers into one `Holding`
  (shares = Σ dollars ÷ price, one purchase price), records which styles suggested it, and
  rejects non-positive prices.
- **Live valuation.** `value_portfolio` re-prices the same share counts into a timestamped
  `Valuation`. Current value and gain/loss are computed properties of immutable dataclasses.
- **5-day trend.** `recent_closes` fetches each holding's history in parallel with 5 extra days
  of lookback, intersects the trading dates across all holdings so a gap in one ticker can't
  show up as a fake drop, and keeps the last 5. `five_day_trend` sums shares × close for each of
  those dates. `RecentCloses.series()` reuses the same prices for the per-holding sparklines,
  with no second network call.

### Vineet Kumar: user interface and live data (`app.py`, `.streamlit/config.toml`, `portfolio_engine/data_provider.py`)

- **Yahoo Finance provider.** `MarketDataProvider` wraps `yfinance`:
  - It reads `fast_info["lastPrice"]` and falls back to the last close of a 5-day history when
    that is empty.
  - Daily history comes from a 1-month window trimmed with `.tail(n)`, so holidays never leave
    fewer than 5 days.
  - Any library or network exception is wrapped in a single `MarketDataError`, and yfinance's
    noisy cookie warnings are silenced.
- **Offline demo provider.** `DemoMarketDataProvider` gives each ticker a deterministic base
  price plus a small time-based sine wave, so live updates are visible, and builds weekday-only
  history with `pd.bdate_range`. It is switched on by `PORTFOLIO_DEMO_MODE=1` and always shows a
  warning banner.
- **Live refresh without buying again.** The valuation is a Streamlit fragment
  (`st.fragment(run_every=...)`) that re-runs only that section every 5, 10, 30 or 60 seconds,
  or never. The generated portfolio lives in `st.session_state`, so refreshes, downloads and
  setting changes never lose it. If a refresh fails, the last good `Valuation` stays on screen
  with a warning instead of an error.
- **Brokerage-style interface.**
  - Dark theme set up in `config.toml`: palette, Instrument Sans loaded from Google Fonts, and
    radii.
  - Targeted CSS injected with `st.html` and keyed containers (`st.container(key="hero")`).
  - A layered Altair chart: line, points and a dashed cost-basis rule at the amount invested.
  - An allocation donut.
  - Per-holding sparklines drawn as SVG and embedded as base64 data URIs, because `st.html`
    strips raw `<svg>`.
  - Price pills that turn green or orange with gain or loss, a mobile breakpoint, and CSV export
    through Streamlit download buttons.

### Nikhil Hiro Ghind: testing, documentation and presentation (`tests/`, `TEST_CASES.md`, `README.md`, `scripts/`)

- **Offline test design.** `tests/fakes.py` provides `FakeMarketDataProvider`, which has the same
  two methods as the real provider, with fixed prices and histories. `CountingProvider` counts
  calls, to prove a shared ticker's price is fetched only once. `scale_prices` and `go_offline`
  simulate market moves and outages, so all 36 tests run in about 5 seconds with no network.
- **UI-level acceptance tests.** `tests/test_acceptance.py` drives the real `app.py` through
  Streamlit's `AppTest` harness, with the provider swapped in by `monkeypatch`. It covers all 10
  test cases, including a parametrized test over every style. The live-refresh tests change
  prices on the provider the app already holds, because **Refresh now** re-runs only the fragment.
- **Testing the real provider.** `tests/test_data_provider.py` replaces `yfinance.Ticker` with a
  stub, so the real provider's fast-info fallback, empty-history and error-wrapping paths are
  tested without the internet. Unit tests cover the allocator, the portfolio maths and the
  strategy rules.
- **Live end-to-end verification.** Ran all 10 test cases by hand against live Yahoo Finance
  data in Chrome, including cutting the app's internet mid-session for the failure case. Live-
  checked all 17 tickers and all 15 possible style combinations.
  `scripts/take_screenshots.py` (Playwright with the installed Chrome) regenerates the README
  screenshots.
- **Documentation and presentation.** `TEST_CASES.md` (setup steps, the 10 test cases with
  expected results, the results log), this README (requirements coverage, Mermaid architecture
  diagram, design decisions), and the project slides with speaker notes.

---

## Project layout

```
app.py                         Streamlit UI: input, then the engine, then the display (no business logic)
.streamlit/config.toml         Dark theme, colours, font
portfolio_engine/
  strategies.py                The 5 styles → stocks/ETFs, with a reason for each (decision 2)
  allocator.py                 Input validation and the money-division rule (decision 3)
  portfolio.py                 Buying, merging duplicates, live value, 5-day trend (decision 5)
  data_provider.py             Yahoo Finance via yfinance, plus simulated prices for demo mode
tests/
  fakes.py                     Offline fake price sources used by every test
  test_acceptance.py           TC-01 … TC-10 against the real UI
  test_allocator.py, test_portfolio.py, test_strategies.py, test_data_provider.py
docs/
  screenshots/                 Images used in this README
scripts/take_screenshots.py    Regenerates the screenshots (dev tool)
TEST_CASES.md                  The 10 end-to-end test cases with setup instructions
```

---

## Disclaimer

A class project that demonstrates software design, not an investment product, and not
financial advice. The stock and ETF selections are examples of each investing style only.
Prices are real (via Yahoo Finance), but the portfolio is simulated and no trades are made.
