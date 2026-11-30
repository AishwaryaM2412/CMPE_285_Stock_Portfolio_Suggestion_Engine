# Video Script (~20 minutes)

## Part A – Slides (5 min or less)

Five slides, about 1 minute each.

1. **Team members.** Group name, each member, and what each person owned.
2. **Architecture.** `app.py` (Streamlit UI) → `allocator` → `portfolio` → `data_provider` (yfinance / Yahoo Finance). `strategies.py` is the single place that maps each strategy to its stocks. Only `data_provider` touches the internet, which is why all tests run offline.
3. **Features.** The required inputs and outputs: the amount ($5,000 minimum), 1–2 of the 5 strategies, the selected stocks, how the money is divided, the live current value, and the 5-day history.
4. **Extra features.** Live auto-refresh with a timestamp; a per-ticker gain/loss table; the "why it fits" reason for each pick; an allocation chart; duplicate tickers merged; CSV export; graceful error handling; demo mode; 36 automated tests, including the 10 graded test cases against the real UI.
5. **Challenges.** Defining a "5-day history" for a portfolio bought today; overlapping tickers (MSFT appears in two strategies); keeping the value "up to the second" without re-buying; making tests independent of the network and market hours; date gaps between tickers.

## Part B – Demo (15 min or less, about 1–1.5 min per test case)

**Record on a weekday between 9:30 am and 4:00 pm ET**, so the live value visibly changes.

| Time | Show | Say |
|---|---|---|
| 0:00 | Terminal: `pytest -v tests/test_acceptance.py`, all green | "All 10 test cases are automated as well. Now we'll run each one live." |
| 0:45 | Run `streamlit run app.py` and show the sidebar | Strategy descriptions and the refresh setting. |
| 1:15 | **TC-01** | Enter $4,999.99 to show the error, then $5,000 to show it works. |
| 2:15 | **TC-02** | No strategy selected gives an error; a third strategy can't be selected. |
| 3:15 | **TC-03** | Index Investing with $9,000 gives VTI, IXUS and ILTB at $3,000 each. Point out the "Why it fits" column. |
| 4:30 | **TC-04** | Growth + Value with $10,000: a 50/50 split, $1,250 × 4 and $1,666.67 × 3. |
| 5:45 | **TC-05** | Ethical + Quality: MSFT is listed under both strategies but merged into one holding of $2,500 (25%). |
| 7:00 | **TC-06** | Quickly click through all 5 strategies; each has 3 or more picks. |
| 8:30 | **TC-07** | Watch "Prices as of" tick forward; click Refresh now; switch the interval to 5 s, then Off. |
| 10:00 | **TC-08** | The 5-day chart and table, with weekends excluded and the daily change; download the history CSV. |
| 11:15 | **TC-09** | Turn Wi-Fi off and generate to get the clear error; let an auto-refresh fail to show the warning while the last values stay. |
| 12:30 | **TC-10** | $1,234,567.89 with Growth + Quality; totals match; download the holdings CSV and open it. |
| 13:45 | Wrap-up | Recap: every requirement is met, plus the extra features. |
