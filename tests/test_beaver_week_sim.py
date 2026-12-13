from array import array


def _bars(times, opens, highs, lows, closes):
    return array('q', times), array('i', opens), array('i', highs), array('i', lows), array('i', closes)


def test_buy_stop_triggers_then_trails_into_profit():
    from research.ea_analysis.beaver.week_sim import simulate
    bars = _bars([0, 60, 120, 180],
                 [100000, 100000, 100300, 100500],
                 [100000, 100400, 100900, 100500],
                 [99900, 100100, 100400, 100050],
                 [99950, 100300, 100500, 100100])
    entry, reason, exit_ = simulate(1, 100200, 300, 1500, 0, 180, bars)
    assert entry == 100200 and reason == 'sl' and exit_ == 100820


def test_sell_stop_triggers_and_targets():
    from research.ea_analysis.beaver.week_sim import simulate
    bars = _bars([0, 60, 120],
                 [100000, 100000, 99000],
                 [100000, 100000, 99000],
                 [99900, 99500, 98000],
                 [99900, 99700, 98000])
    entry, reason, exit_ = simulate(-1, 99800, 300, 1500, 0, 120, bars)
    assert entry == 99800 and reason == 'tp' and exit_ == 98300


def test_no_trigger_returns_none_entry():
    from research.ea_analysis.beaver.week_sim import simulate
    bars = _bars([0, 60], [100000, 100000], [100000, 100000], [99900, 99900], [100000, 100000])
    entry, reason, exit_ = simulate(1, 105000, 300, 1500, 0, 60, bars)
    assert entry is None and reason is None and exit_ is None
