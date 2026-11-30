"""
Money-division logic: how a dollar amount gets split across the instruments
backing the user's chosen strategy (or strategies).

DECISION (documented here because the assignment explicitly calls out
"how the money is divided among buying" as a group decision point):

  1. If the user picks ONE strategy, 100% of the money goes to that
     strategy's instrument list.
  2. If the user picks TWO strategies, the money is split 50/50 between the
     two strategies first.
  3. Within a single strategy, the money is split EQUALLY across every
     instrument in that strategy's list.

This is an equal-weight scheme at both levels. It was chosen over a
market-cap-weighted or risk-weighted scheme because the assignment gives
the user no way to express per-strategy or per-stock preference beyond
picking strategies - an equal-weight split is the simplest rule that still
treats every chosen strategy, and every instrument within it, as equally
important, with no hidden bias toward whichever instrument happens to be
listed first.

If the SAME ticker appears under two chosen strategies (e.g. MSFT appears
in both Quality and Ethical), it intentionally gets two separate allocation
line items here - one per strategy - so the "which strategy suggested this
stock, and why" story stays visible. `portfolio.py` is what consolidates
duplicate tickers into a single holding for valuation purposes.
"""

from __future__ import annotations

from dataclasses import dataclass

from .strategies import Instrument, Strategy, instruments_for

MIN_INVESTMENT_USD = 5000.0
MAX_STRATEGIES = 2


class AllocationError(Exception):
    """Raised when the user's input can't be turned into a valid allocation."""


@dataclass(frozen=True)
class Allocation:
    """One (strategy, instrument) line item: this much money into this stock, because of this strategy."""

    ticker: str
    name: str
    strategy: Strategy
    dollars: float


def validate_input(total_usd: float, strategies: list[Strategy]) -> None:
    if total_usd < MIN_INVESTMENT_USD:
        raise AllocationError(f"Minimum investment is ${MIN_INVESTMENT_USD:,.0f} USD.")
    if not strategies:
        raise AllocationError("Select at least one investment strategy.")
    if len(strategies) > MAX_STRATEGIES:
        raise AllocationError(f"Select at most {MAX_STRATEGIES} investment strategies.")
    if len(set(strategies)) != len(strategies):
        raise AllocationError("Select two different strategies, not the same one twice.")


def allocate(total_usd: float, strategies: list[Strategy]) -> list[Allocation]:
    """
    Splits `total_usd` across the chosen strategies' instruments per the
    equal-weight rule documented above. Raises AllocationError on invalid
    input (see validate_input). Dollar amounts are returned at full
    precision - rounding for display happens in the UI/report layer, not
    here, so downstream share-quantity math isn't compounding rounding
    error from an earlier rounding step.
    """
    validate_input(total_usd, strategies)

    per_strategy_usd = total_usd / len(strategies)

    allocations: list[Allocation] = []
    for strategy in strategies:
        instruments: list[Instrument] = instruments_for(strategy)
        per_instrument_usd = per_strategy_usd / len(instruments)
        for instrument in instruments:
            allocations.append(
                Allocation(
                    ticker=instrument.ticker,
                    name=instrument.name,
                    strategy=strategy,
                    dollars=per_instrument_usd,
                )
            )
    return allocations
