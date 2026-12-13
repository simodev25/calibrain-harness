from array import array
from types import SimpleNamespace


def _position(side, entry, tp, locks):
    """Minimal stand-in exposing lock()/edits/entry like attribution.Position."""
    sign = 1 if side == 'buy' else -1
    edits = [(f'2020.01.01 00:0{i}:00', entry + sign * lock, tp) for i, lock in enumerate(locks)]
    return SimpleNamespace(sign=sign, edits=edits, entry=SimpleNamespace(tp=tp), lock=lambda sl, s=sign, e=entry: s * (sl - e))


def test_tightening_stop_is_accepted_and_loosening_is_rejected():
    from research.ea_analysis.beaver.exits import invariants
    assert invariants(_position('buy', 1000, 1100, [-300, -250, -100])) == (True, True)
    assert invariants(_position('buy', 1000, 1100, [-100, -250]))[0] is False
    # A sell-stop sits above entry (negative lock) and tightens downward, so lock rises.
    assert invariants(_position('sell', 1000, 900, [-300, -100, 50])) == (True, True)
    assert invariants(_position('sell', 1000, 900, [-100, -300]))[0] is False


def test_changed_take_profit_is_flagged():
    from research.ea_analysis.beaver.exits import invariants
    p = _position('buy', 1000, 1100, [-300])
    p.edits[0] = (p.edits[0][0], p.edits[0][1], 9999)
    assert invariants(p) == (True, False)


def test_extreme_uses_high_for_buy_and_low_for_sell_and_null_outside():
    from research.ea_analysis.beaver.exits import extreme
    times = array('q', [60, 120, 180])
    highs = array('i', [130000, 130500, 130200])
    lows = array('i', [129800, 130100, 129900])
    assert extreme(times, highs, lows, 60, 180, 1) == 130500
    assert extreme(times, highs, lows, 60, 180, -1) == 129800
    assert extreme(times, highs, lows, 300, 400, 1) is None


def test_facts_rejects_a_native_stop_that_loosens():
    from research.ea_analysis.beaver.exits import facts_for
    p = _position('buy', 1000, 1100, [-300, -350])  # stop moved further away (looser)
    p.entry.fill = SimpleNamespace(time='2020.01.01 00:00:00')
    p.exit = SimpleNamespace(fill=SimpleNamespace(time='2020.01.02 00:00:00'), net=0.0)
    p.exit_type = 'sl_below_cost'
    try:
        facts_for(p, array('q'), array('i'), array('i'))
    except ValueError:
        return
    raise AssertionError('a loosened native stop must be rejected')
