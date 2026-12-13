from collections import Counter

from research.ea_analysis.beaver.passages import Market
from research.ea_analysis.beaver.short_audit import _ts


def fixture():
    # A strict H4 high at 4,200.00, with at least six fully closed bars to its right.
    origin = _ts('2026.10.01 00:00:00')
    h4 = 4*3600
    bars = [(origin+i*h4, 415000, 420000 if i==8 else 417000, 410000, 416000, 10, 4)
            for i in range(15)]
    now = origin+15*h4+60
    bars += [(now-60, 419700, 419900, 419100, 419830, 10, 4),
             (now, 419820, 419830, 419800, 419810, 10, 4),
             (now+60, 419700, 419710, 419600, 419610, 10, 4)]
    return now, Market(bars)


def test_replay_963_opens_after_projected_h4_cross_and_closes_losing_trade():
    from research.ea_analysis.beaver.replay_963 import replay

    t, m = fixture()
    q, = replay(m, t, t+120)
    assert q.entry == (t, 1, 419830, 418301, 0)  # 420000 × (1 − 0.000475) = 419800.5
    assert q.edits == ((t+60, 418325),)
    assert q.exit == (t+60, 419700, 'market')


def test_replay_963_exclusive_cutoff_preserves_open_trade():
    from research.ea_analysis.beaver.replay_963 import replay

    t, m = fixture()
    q, = replay(m, t, t+60)
    assert q.exit is None and q.edits == ()


def test_replay_963_score_does_not_collapse_repeated_requests_at_same_level():
    from research.ea_analysis.beaver.replay_963 import request_score

    t = _ts('2026.10.09 06:21:00')
    pred = Counter({(t, 1, 416740):1})
    native = Counter({(t, 1, 416740):1, (t+60, 1, 416740):2})
    r = request_score(pred, native)
    assert (r['matched'], r['predicted'], r['native']) == (1, 1, 3)
    assert r['missing'] == [('2026.10.09 06:22:00', 1, 416740, 2)]
