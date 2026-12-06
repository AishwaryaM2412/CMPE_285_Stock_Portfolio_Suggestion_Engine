# Stock Portfolio Suggestion Engine – Test Cases

**CMPE 285 term project. Team:** Aishwarya Madhave, Vineet Kumar, Nikhil Hiro Ghind

Ten end-to-end test cases that show everything the app does. Each one has:

- the **steps** to perform in the running app,
- the **expected result**,
- the **automated test** that checks the same thing.

The automated tests are in `tests/test_acceptance.py`. Each one is named after its test case (`test_tc01_…` through `test_tc10_…`).

---

## Setup instructions (do once)

1. Install **Python 3.10 or newer** (we tested on 3.12; very new releases may not have every package yet). Check with `python --version`.
2. Open a terminal in the `CMPE_285_Stock_Portfolio_Suggestion_Engine` folder (the one containing `app.py`).
3. *(Recommended)* Create a virtual environment:
   ```bash
   python -m venv .venv
   source .venv/bin/activate        # Windows: .venv\Scripts\activate
   ```
4. Install the dependencies:
   ```bash
   pip install -r requirements.txt
   ```
5. **Run the automated tests.** No internet is needed, because real prices are replaced with fixed fake prices.
   ```bash
   pytest -v
   ```
   Expected: **36 passed**. To run only the 10 test cases: `pytest -v tests/test_acceptance.py`.
6. **Start the app.** Internet access is needed for live Yahoo Finance prices.
   ```bash
   streamlit run app.py
   ```
   A browser opens at `http://localhost:8501`. If it doesn't, open that address yourself.
7. Prices only move while the U.S. market is open (9:30 am–4:00 pm ET, Mon–Fri). Run TC-07 during those hours to see live movement. At other times the app shows the last closing price.
8. *(Backup only, if Yahoo Finance is unreachable)* Start the app with simulated prices:
   `PORTFOLIO_DEMO_MODE=1 streamlit run app.py`. On Windows PowerShell, run `$env:PORTFOLIO_DEMO_MODE=1` first. A yellow **DEMO MODE** banner appears at the top, and the prices are not real.

**Exact numbers in the manual steps.** Live share counts and dollar values depend on the day's prices. The manual steps therefore check the dollar *allocations*, which never change. The automated tests use a fixed price of $100 for every ticker, so they also check exact share counts and values.

---

## TC-01 – Minimum investment of $5,000 is enforced

| | |
|---|---|
| **Requirement** | Input: dollar amount to invest, minimum $5,000 |
| **Steps** | 1. Enter **4999.99**, select **Index Investing**, click **Generate Portfolio**.<br>2. Change the amount to **5000**, click **Generate Portfolio** again. |
| **Expected** | Step 1: a red error, *"Minimum investment is $5,000 USD."*, and no portfolio is shown.<br>Step 2: the portfolio is generated, and **Total invested = $5,000.00**. |
| **Automated** | `test_tc01_minimum_investment_is_enforced` |

## TC-02 – One or two strategies must be chosen

| | |
|---|---|
| **Requirement** | Input: pick one or two investment strategies |
| **Steps** | 1. Enter **10000**, select **no** strategy, click **Generate Portfolio**.<br>2. Select **Index**, **Growth** and **Value** (3 styles), click **Generate Portfolio**. |
| **Expected** | Step 1: the error *"Select at least one investment strategy."*<br>Step 2: the error *"Select at most 2 investment strategies."*, and no portfolio is shown. The engine also rejects the same strategy picked twice. |
| **Automated** | `test_tc02_strategy_count_is_enforced` |

## TC-03 – Single strategy: Index Investing, $9,000

| | |
|---|---|
| **Requirement** | Index Investing maps to VTI, IXUS, ILTB. Output: selected stocks and how the money is divided. |
| **Steps** | Enter **9000**, select **Index Investing**, click **Generate Portfolio**. |
| **Expected** | The **Your picks** tab shows a row for each of **VTI, IXUS, ILTB**, with a "why it fits" reason.<br>Each gets **$3,000.00 (33.3% of your money)**.<br>The **How your money is split** tab shows 3 holdings. Shares = $3,000 ÷ that ticker's purchase price. |
| **Automated** | `test_tc03_single_strategy_index_9000`. At a $100 price, it expects 30 shares each. |

## TC-04 – Two strategies split 50/50: Growth + Value, $10,000

| | |
|---|---|
| **Requirement** | Two strategies; how the money is divided |
| **Steps** | Enter **10000**, select **Growth Investing** and **Value Investing**, click **Generate Portfolio**. |
| **Expected** | The **How your money is split** tab shows **Growth Investing $5,000.00 (50%)** and **Value Investing $5,000.00 (50%)**.<br>NVDA, AMZN, VUG and TSLA get **$1,250.00** each.<br>BRK-B, JPM and VTV get **$1,666.67** each.<br>The dollars add up to $10,000 (within 1–2 cents of rounding). |
| **Automated** | `test_tc04_two_strategies_split_50_50` |

## TC-05 – A ticker shared by both strategies becomes one holding: Ethical + Quality, $10,000

| | |
|---|---|
| **Requirement** | How the money is divided (team decision: merge duplicate tickers) |
| **Steps** | Enter **10000**, select **Ethical Investing** and **Quality Investing**, click **Generate Portfolio**. |
| **Expected** | The **Your picks** tab lists MSFT under **both** styles, at $1,250 each.<br>The **How your money is split** tab shows a note that MSFT was picked by both styles, and its table has **7** holdings, not 8.<br>MSFT shows **$2,500.00 (25%)**, and "Suggested by" reads *Ethical Investing, Quality Investing*.<br>MSFT is bought at one price, because its price is fetched only once. |
| **Automated** | `test_tc05_overlapping_ticker_is_consolidated` |

## TC-06 – Every strategy maps to at least 3 stocks/ETFs

| | |
|---|---|
| **Requirement** | Each strategy maps to at least 3 stocks or ETFs |
| **Steps** | For each of the 5 strategies in turn, enter **6000**, select only that strategy, and click **Generate Portfolio**. |
| **Expected** | Each produces a portfolio with at least 3 picks, each with a "why it fits" reason:<br>• Ethical: AAPL, ADBE, NSRGY, MSFT<br>• Growth: NVDA, AMZN, VUG, TSLA<br>• Index: VTI, IXUS, ILTB<br>• Quality: QUAL, MSFT, JNJ, PG<br>• Value: BRK-B, JPM, VTV |
| **Automated** | `test_tc06_every_strategy_produces_at_least_three_picks` (runs once per strategy) |

## TC-07 – Current portfolio value is live and updates on its own

| | |
|---|---|
| **Requirement** | Output: current values of the portfolio, kept up to date (live from the internet) |
| **Steps** | 1. Generate any portfolio, for example **10000** with **Index Investing**. Do this during market hours.<br>2. Look at the big **Current value** at the top of the portfolio and note the **"Prices as of"** time under it.<br>3. Wait about 10 seconds without clicking anything.<br>4. Click **Refresh now**.<br>5. In the **Refresh live value** menu (top right of the portfolio), choose *Every 5 seconds*, then *Off*. |
| **Expected** | The portfolio shows the big **Current value** with the change since purchase, the 5-day chart, then Amount invested, Change since purchase and a one-line summary. The **Holdings** list on the right shows each live price (expand *Live price of each holding* for the full table).<br>Step 3: the "Prices as of" time moves forward by itself (default every 10 s), and the values follow the market.<br>Step 4: an immediate refresh. Amount invested and share counts stay the same; only the prices change.<br>Step 5: the refresh rate changes, and with *Off* the time stops moving. |
| **Automated** | `test_tc07_current_value_reflects_live_prices`. The fake price moves +5%, and the test expects $10,000 → $10,500 (change +$500.00) after **Refresh now**. |

## TC-08 – 5-day history of the overall portfolio value

| | |
|---|---|
| **Requirement** | Output: keep a 5-day history of the overall portfolio value; the team chooses how to display it |
| **Steps** | Generate **10000** with **Index Investing**, then open the **Last 5 trading days** tab. |
| **Expected** | A one-line summary of the 5-day move, a line chart and a table with exactly **5 trading dates**, oldest first, with no weekends or market holidays.<br>Each value = this portfolio's share counts × that day's closing prices.<br>The table also shows the daily $ and % change.<br>**Download 5-day history as CSV** saves the same table.<br>If one ticker has no price on some date, that date is skipped rather than shown as a fake drop. |
| **Automated** | `test_tc08_five_day_history`. It uses closes of 96→100, so it expects values $9,600 → $10,000, and it also checks that a date with a missing price is skipped. |

## TC-09 – Live-data failure is handled gracefully

| | |
|---|---|
| **Requirement** | Robustness (extra feature) |
| **Steps** | 1. Turn off Wi-Fi (or block internet), then generate any portfolio.<br>2. Turn internet back on, generate a portfolio, then turn Wi-Fi off again and wait for an auto-refresh. |
| **Expected** | Step 1: a red error, *"Couldn't fetch live market data…"*. There is no stack trace and no half-drawn portfolio.<br>Step 2: a yellow warning, *"Live refresh failed… Showing the last successful prices."* The last good values stay on screen, and the app keeps working once the connection is back. |
| **Automated** | `test_tc09_live_data_failure_is_handled_gracefully` |

## TC-10 – Large amount, rounding and CSV export

| | |
|---|---|
| **Requirement** | Correct money division at any size; export (extra feature) |
| **Steps** | 1. Enter **1234567.89**, select **Growth Investing** and **Quality Investing**, click **Generate Portfolio**.<br>2. Click **Download holdings as CSV** and open the file. |
| **Expected** | **Total invested = $1,234,567.89**. The "Dollars invested" column adds up to that amount (within a few cents of display rounding), and "% of portfolio" adds up to 100%.<br>MSFT is not duplicated: Growth and Quality don't overlap, so there are 8 holdings.<br>The CSV has the same columns and rows as the table on the **How your money is split** tab. |
| **Automated** | `test_tc10_large_amount_precision_and_csv_export` |

---

## Results log

| TC | Automated (`pytest`) | Manual run – date / tester | Pass? |
|---|---|---|---|
| 01 | PASS (Dec 5, 2026) | Dec 5, 2026 / Vineet Kumar | PASS |
| 02 | PASS (Dec 5, 2026) | Dec 5, 2026 / Vineet Kumar | PASS |
| 03 | PASS (Dec 5, 2026) | Dec 5, 2026 / Vineet Kumar | PASS |
| 04 | PASS (Dec 5, 2026) | Dec 5, 2026 / Vineet Kumar | PASS |
| 05 | PASS (Dec 5, 2026) | Dec 5, 2026 / Vineet Kumar | PASS |
| 06 | PASS (Dec 5, 2026) | Dec 5, 2026 / Vineet Kumar | PASS |
| 07 | PASS (Dec 5, 2026) | Dec 5, 2026 / Vineet Kumar ¹ | PASS |
| 08 | PASS (Dec 5, 2026) | Dec 5, 2026 / Vineet Kumar | PASS |
| 09 | PASS (Dec 5, 2026) | Dec 5, 2026 / Vineet Kumar ² | PASS |
| 10 | PASS (Dec 5, 2026) | Dec 5, 2026 / Vineet Kumar | PASS |

Manual runs were done in Google Chrome against live Yahoo Finance data, following the steps above exactly.

¹ TC-07 was run on a Saturday, when the market is closed. The "Prices as of" time moved forward by itself every 10 seconds, moved every 5 seconds after switching the interval, and stopped with *Off*. **Refresh now** refreshed immediately and left the amount invested unchanged. The prices themselves stayed at Friday's close, as expected outside market hours.

² TC-09 cut the app's internet access by routing it through a local proxy that could be switched off, which has the same effect as turning Wi-Fi off. Offline, generating showed the red "Couldn't fetch live market data" error. Going offline mid-session showed the yellow "Live refresh failed" warning with the last values kept. Coming back online cleared the warning on the next refresh.
