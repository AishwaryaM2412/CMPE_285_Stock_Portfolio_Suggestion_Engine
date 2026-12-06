# Part 1 submission email (draft)

Send one email per group to the instructor's address from the Canvas instructions, with the
project zip attached. Replace `[Group name]` before sending.

**Subject:**
`CMPE 285 Term Project – [Group name] – Aishwarya Madhave, Vineet Kumar, Nikhil Hiro Ghind`

**Attachment:** `CMPE_285_Stock_Portfolio_Suggestion_Engine.zip`

---

Hello Professor,

Attached is our term project, the **Stock Portfolio Suggestion Engine** (Python, Streamlit,
live prices from Yahoo Finance).

Group: [Group name]
Members: Aishwarya Madhave, Vineet Kumar, Nikhil Hiro Ghind

## Setup

1. Install Python 3.10 or newer (we tested on 3.12).
2. Unzip the attachment and open a terminal in the `CMPE_285_Stock_Portfolio_Suggestion_Engine` folder.
3. Optional: `python -m venv .venv`, then `source .venv/bin/activate` (Windows: `.venv\Scripts\activate`).
4. `pip install -r requirements.txt`
5. Optional automated check: `pytest -v`. Expect **36 passed**. No internet is needed.
6. `streamlit run app.py`. The app opens at http://localhost:8501. Internet is needed for live prices.
7. Backup only, if Yahoo Finance is unreachable: `PORTFOLIO_DEMO_MODE=1 streamlit run app.py`
   gives simulated prices, under a yellow DEMO MODE banner.

Live prices only move while the U.S. market is open (9:30 am to 4 pm ET, Monday to Friday).
Share counts depend on that day's prices, but the dollar amounts below never change.

## Ten test cases

**TC-01: Minimum investment.** Enter 4999.99, select Index, click Generate Portfolio.
*Expected:* red error "Minimum investment is $5,000 USD." and no portfolio. Change it to
5000 and generate again. *Expected:* the portfolio appears with Total invested $5,000.00.

**TC-02: One or two styles only.** Enter 10000, select no style, click Generate.
*Expected:* "Select at least one investment strategy." Then select Index, Growth and Value
and click Generate. *Expected:* "Select at most 2 investment strategies." and no portfolio.

**TC-03: Index Investing, $9,000.** Enter 9000, select Index, click Generate.
*Expected:* Your picks lists VTI, IXUS and ILTB with a "why it fits" reason, $3,000.00 each
(33.3%). How your money is split shows 3 holdings; shares = $3,000 ÷ purchase price.

**TC-04: Growth + Value, $10,000 (50/50).** *Expected:* Growth $5,000 (50%) and Value $5,000
(50%). NVDA, AMZN, VUG and TSLA get $1,250.00 each; BRK-B, JPM and VTV get $1,666.67 each.
The total is $10,000 (within 1–2 cents of rounding).

**TC-05: Ethical + Quality, $10,000 (shared ticker merged).** *Expected:* MSFT is listed under
both styles at $1,250 each, but How your money is split has **7** holdings, not 8: MSFT is
one holding of $2,500.00 (25%), "Suggested by: Ethical Investing, Quality Investing", with a
note explaining the merge.

**TC-06: Every style has at least 3 picks.** For each style in turn, enter 6000 and generate.
*Expected:* Ethical gives AAPL, ADBE, NSRGY, MSFT. Growth gives NVDA, AMZN, VUG, TSLA. Index
gives VTI, IXUS, ILTB. Quality gives QUAL, MSFT, JNJ, PG. Value gives BRK-B, JPM, VTV. Every
pick has a reason.

**TC-07: Live current value.** Generate 10000 with Index, ideally during market hours. Note the
"Prices as of" time under the big Current value, then wait about 10 seconds. *Expected:* the
time moves forward on its own and the values follow the market. Click Refresh now.
*Expected:* an immediate refresh; the amount invested and share counts stay the same.
Set Refresh live value to Every 5 seconds, then Off. *Expected:* the refresh rate changes;
with Off, the time stops.

**TC-08: 5-day history.** Generate 10000 with Index and open Last 5 trading days.
*Expected:* a summary of the move, a line chart and a table with exactly 5 trading dates
(oldest first, no weekends or holidays), with daily $ and % change. Download 5-day history
as CSV saves the same table.

**TC-09: Live-data failure.** Turn off Wi-Fi and generate a portfolio. *Expected:* a red
"Couldn't fetch live market data…" message, no crash and no half-drawn page. With Wi-Fi on,
generate, then turn Wi-Fi off and wait for a refresh. *Expected:* a yellow "Live refresh
failed… Showing the last successful prices." and the last values stay on screen.

**TC-10: Large amount and CSV.** Enter 1234567.89, select Growth and Quality, generate.
*Expected:* Total invested $1,234,567.89; 8 holdings whose dollars add up to that amount
(within a few cents of rounding) and whose percentages add up to 100%. Download holdings as
CSV contains the same rows and columns.

The full steps, plus the automated test behind each case, are in `TEST_CASES.md` inside the
zip. The `README.md` documents our design decisions and each member's contributions.

Thank you,
Aishwarya Madhave, Vineet Kumar, Nikhil Hiro Ghind
