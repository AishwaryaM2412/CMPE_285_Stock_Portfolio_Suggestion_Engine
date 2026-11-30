import pytest

from portfolio_engine.allocator import MIN_INVESTMENT_USD, AllocationError, allocate, validate_input
from portfolio_engine.strategies import Strategy, instruments_for


def test_rejects_amount_below_minimum():
    with pytest.raises(AllocationError, match="Minimum investment"):
        validate_input(4999.99, [Strategy.INDEX])


def test_accepts_amount_exactly_at_minimum():
    validate_input(MIN_INVESTMENT_USD, [Strategy.INDEX])  # should not raise


def test_rejects_zero_strategies():
    with pytest.raises(AllocationError, match="at least one"):
        validate_input(10_000, [])


def test_rejects_more_than_two_strategies():
    with pytest.raises(AllocationError, match="at most 2"):
        validate_input(10_000, [Strategy.INDEX, Strategy.GROWTH, Strategy.VALUE])


def test_rejects_the_same_strategy_picked_twice():
    with pytest.raises(AllocationError, match="two different"):
        validate_input(10_000, [Strategy.INDEX, Strategy.INDEX])


def test_single_strategy_splits_money_equally_across_its_instruments():
    allocations = allocate(9_000, [Strategy.INDEX])
    instruments = instruments_for(Strategy.INDEX)
    assert len(allocations) == len(instruments)
    expected_each = 9_000 / len(instruments)
    for a in allocations:
        assert a.dollars == pytest.approx(expected_each)
    assert sum(a.dollars for a in allocations) == pytest.approx(9_000)


def test_two_strategies_split_fifty_fifty_before_splitting_within_each():
    allocations = allocate(10_000, [Strategy.INDEX, Strategy.VALUE])
    index_allocs = [a for a in allocations if a.strategy == Strategy.INDEX]
    value_allocs = [a for a in allocations if a.strategy == Strategy.VALUE]

    assert sum(a.dollars for a in index_allocs) == pytest.approx(5_000)
    assert sum(a.dollars for a in value_allocs) == pytest.approx(5_000)
    assert sum(a.dollars for a in allocations) == pytest.approx(10_000)


def test_a_ticker_suggested_by_two_chosen_strategies_appears_as_two_line_items():
    # MSFT is in both Ethical and Quality - allocate() intentionally keeps
    # strategy attribution separate; portfolio.build_portfolio is what merges them.
    allocations = allocate(10_000, [Strategy.ETHICAL, Strategy.QUALITY])
    msft_lines = [a for a in allocations if a.ticker == "MSFT"]
    assert len(msft_lines) == 2
    assert {a.strategy for a in msft_lines} == {Strategy.ETHICAL, Strategy.QUALITY}
