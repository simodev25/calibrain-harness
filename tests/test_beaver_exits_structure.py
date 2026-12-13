from array import array
from types import SimpleNamespace


def _pos(side, entry_price, edits):
    sign = 1 if side == 'buy' else -1
    return SimpleNamespace(sign=sign, edits=edits, entry=SimpleNamespace(fill=SimpleNamespace(price=entry_price, time='1970.01.01 00:00:00')),
                           signature=lambda: 'stop 3.00/10.00')


def test_implied_distance_is_signed_extreme_minus_stop():
    from research.ea_analysis.beaver.exits_structure import implied_distances
    times = array('q', [0, 60, 120, 180])
    highs = array('i', [100000, 100300, 100900, 100500])
    lows = array('i', [99800, 100050, 100700, 100200])
    # buy: extreme by 00:02 is 100900; stop 100800 -> +100
    buy = _pos('buy', 100000, [('1970.01.01 00:02:00', 1008.00, None)])
    # sell: extreme by 00:02 is 99800; stop 99900 -> sign*(99800-99900) = +100
    sell = _pos('sell', 100000, [('1970.01.01 00:02:00', 999.00, None)])
    assert implied_distances([buy], times, highs, lows)[0]['dist'] == 100
    assert implied_distances([sell], times, highs, lows)[0]['dist'] == 100


def test_atr_is_none_before_the_window_and_a_mean_after():
    from research.ea_analysis.beaver.exits_structure import atr, _prefix_range
    highs = array('i', [100, 100, 100, 100]); lows = array('i', [90, 80, 70, 60])
    pref = _prefix_range(highs, lows)
    assert atr(pref, 2, window=3) is None
    assert atr(pref, 3, window=3) == (10 + 20 + 30) / 3
