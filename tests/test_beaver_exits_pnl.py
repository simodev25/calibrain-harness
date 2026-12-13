from array import array

# A large activation disables trailing, isolating the stop/target touch logic.
NO_TRAIL = dict(initial=240, distance=80, act=1_000_000, step=0)


def test_simulate_hits_the_stop_and_the_target():
    from research.ea_analysis.beaver.exits_pnl import simulate
    times = array('q', [0, 60, 120])
    lows = array('i', [99900, 99900, 99900])
    highs = array('i', [100000, 100100, 100200])
    # buy, stop 99900 -> first bar low touches it
    assert simulate(1, 100000, 99900, None, 0, 120, times, highs, lows, NO_TRAIL) == 99900
    # buy, stop 99000 far away, target 100060 -> first bar high reaches it
    assert simulate(1, 100000, 99000, 100060, 0, 120, times, highs, lows, NO_TRAIL) == 100060


def test_simulate_returns_none_when_nothing_is_touched():
    from research.ea_analysis.beaver.exits_pnl import simulate
    times = array('q', [0, 60])
    highs = array('i', [100050, 100040])
    lows = array('i', [99950, 99960])
    assert simulate(1, 100000, 98000, 101000, 0, 60, times, highs, lows, NO_TRAIL) is None


def test_pf_is_gross_gain_over_gross_loss():
    from research.ea_analysis.beaver.exits_pnl import _pf
    assert _pf([2.0, -1.0, 3.0, -1.0]) == 2.5
    assert _pf([1.0, 1.0]) is None
