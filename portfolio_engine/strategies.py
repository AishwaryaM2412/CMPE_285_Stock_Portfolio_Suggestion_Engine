"""
Strategy -> instrument mapping.

This is the one place that decides which actual stocks/ETFs back each of
the five investment strategies the assignment requires. Keeping it as a
single, explicit, well-commented dictionary (rather than scattering ticker
lists through the UI or the allocator) means a group member can review or
change a strategy's holdings without touching any other module - the
allocator, the data provider, and the UI only ever ask this module "what
tickers back this strategy?" and don't care how that answer was decided.

Every strategy maps to at least 3 instruments, per the assignment's
requirement. Tickers were chosen to be realistic examples of each style of
investing, not a recommendation - see the "Important disclaimer" in the
README. Adjust freely; nothing elsewhere in the codebase assumes a
particular ticker list or count (only that each strategy has >= 1).
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class Strategy(str, Enum):
    """The five strategies the assignment requires the user to be able to pick."""

    ETHICAL = "Ethical Investing"
    GROWTH = "Growth Investing"
    INDEX = "Index Investing"
    QUALITY = "Quality Investing"
    VALUE = "Value Investing"


@dataclass(frozen=True)
class Instrument:
    """One stock or ETF a strategy can allocate money into."""

    ticker: str
    name: str
    rationale: str


STRATEGY_INSTRUMENTS: dict[Strategy, list[Instrument]] = {
    Strategy.ETHICAL: [
        Instrument("AAPL", "Apple Inc.", "Strong labor and environmental standards; carbon-neutral supply chain goal."),
        Instrument("ADBE", "Adobe Inc.", "Consistently high ESG ratings; no major environmental controversies."),
        Instrument("NSRGY", "Nestle S.A.", "Large-cap consumer staple with established sustainability reporting."),
        Instrument("MSFT", "Microsoft Corp.", "Committed to being carbon negative by 2030; strong governance scores."),
    ],
    Strategy.GROWTH: [
        Instrument("NVDA", "NVIDIA Corp.", "High revenue growth driven by AI/data-center demand."),
        Instrument("AMZN", "Amazon.com Inc.", "Diversified high-growth revenue streams (retail, cloud, advertising)."),
        Instrument("VUG", "Vanguard Growth ETF", "Broad, low-cost exposure to U.S. large-cap growth stocks."),
        Instrument("TSLA", "Tesla Inc.", "High historical revenue growth in EVs and energy storage."),
    ],
    Strategy.INDEX: [
        Instrument("VTI", "Vanguard Total Stock Market ETF", "Broad exposure to the entire U.S. equity market."),
        Instrument("IXUS", "iShares Core MSCI Total International Stock ETF", "Broad exposure to developed + emerging international equities."),
        Instrument("ILTB", "iShares Core 10+ Year USD Bond ETF", "Long-duration investment-grade bond exposure for diversification."),
    ],
    Strategy.QUALITY: [
        Instrument("QUAL", "iShares MSCI USA Quality Factor ETF", "Targets companies with high ROE, stable earnings growth, low leverage."),
        Instrument("MSFT", "Microsoft Corp.", "Strong balance sheet, consistent earnings, durable competitive moat."),
        Instrument("JNJ", "Johnson & Johnson", "Decades of stable earnings and dividend growth; low debt load."),
        Instrument("PG", "Procter & Gamble", "Highly consistent cash flows and best-in-class margins."),
    ],
    Strategy.VALUE: [
        Instrument("BRK-B", "Berkshire Hathaway Inc. (Class B)", "Diversified holding company historically trading below intrinsic value."),
        Instrument("JPM", "JPMorgan Chase & Co.", "Low P/E relative to earnings power among large banks."),
        Instrument("VTV", "Vanguard Value ETF", "Broad, low-cost exposure to U.S. large-cap value stocks."),
    ],
}


STRATEGY_DESCRIPTIONS: dict[Strategy, str] = {
    Strategy.ETHICAL: "Invest in companies with strong environmental, social and governance (ESG) practices.",
    Strategy.GROWTH: "Invest in companies whose revenue and earnings are growing faster than the market.",
    Strategy.INDEX: "Passively track broad markets (U.S. stocks, international stocks, bonds) at low cost.",
    Strategy.QUALITY: "Invest in profitable companies with stable earnings, strong balance sheets and low debt.",
    Strategy.VALUE: "Invest in companies that look cheap relative to their earnings or assets.",
}


def describe(strategy: Strategy) -> str:
    """One-sentence plain-English description of a strategy, shown in the UI."""
    return STRATEGY_DESCRIPTIONS[strategy]


def instruments_for(strategy: Strategy) -> list[Instrument]:
    """Returns the instrument list for a strategy, in the order defined above."""
    return STRATEGY_INSTRUMENTS[strategy]


def all_strategies() -> list[Strategy]:
    return list(Strategy)
