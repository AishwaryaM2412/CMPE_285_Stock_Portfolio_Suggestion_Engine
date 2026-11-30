from portfolio_engine.strategies import STRATEGY_INSTRUMENTS, Strategy, all_strategies, instruments_for


def test_all_five_required_strategies_are_present():
    expected = {
        Strategy.ETHICAL,
        Strategy.GROWTH,
        Strategy.INDEX,
        Strategy.QUALITY,
        Strategy.VALUE,
    }
    assert set(all_strategies()) == expected


def test_every_strategy_has_at_least_three_instruments():
    for strategy in all_strategies():
        instruments = instruments_for(strategy)
        assert len(instruments) >= 3, f"{strategy} only has {len(instruments)} instruments"


def test_every_instrument_has_a_ticker_name_and_rationale():
    for strategy, instruments in STRATEGY_INSTRUMENTS.items():
        for instrument in instruments:
            assert instrument.ticker, f"missing ticker in {strategy}"
            assert instrument.name, f"missing name for {instrument.ticker}"
            assert instrument.rationale, f"missing rationale for {instrument.ticker}"


def test_instruments_for_returns_the_same_list_strategy_instruments_has():
    assert instruments_for(Strategy.INDEX) == STRATEGY_INSTRUMENTS[Strategy.INDEX]
