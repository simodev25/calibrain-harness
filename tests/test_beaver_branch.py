from decimal import Decimal as D

from research.ea_analysis.beaver.branch import describe, lifecycle


def _order(oid, t, s, px, sl, tp):
    return dict(id=oid, t=t, s=s, px=px, sl=sl, tp=tp, vol=D('.12'))


def _pos(t, px, xt, xp, magic, edits=(), why='sl'):
    return dict(t=t, px=px, xt=xt, xp=xp, magic=magic, edits=list(edits), why=why, profit=D('1'), vol=D('.12'))


def test_lifecycle_pairs_a_filled_order_with_its_position_and_keeps_edits():
    orders = [_order(7, 1000, 1, 400000, 399810, 401500)]
    pos = {7: _pos(1060, 400000, 1120, 400120, 989, [(1080, 399920)])}
    rows = lifecycle(989, orders, pos)
    assert len(rows) == 1
    r = rows[0]
    assert (r['place_t'], r['fill_t'], r['exit_t'], r['side'], r['price']) == (1000, 1060, 1120, 1, 400000)
    assert r['edits'] == [(1080, 399920)]
    # an order without a matching position, or from another magic, is dropped
    assert lifecycle(988, orders, pos) == []


def test_describe_reports_bracket_grid_and_exit_mix():
    orders = []
    pos = {}
    rows = [(1, 1000, 1, 400000, 399700, 401000, 1060, 400000, 1120, 400120, 989),
            (2, 1300, -1, 400500, 400800, 399500, 1360, 400500, 1420, 400800, 989)]
    for i, (oid, t, s, px, sl, tp, ft, fp, xt, xp, m) in enumerate(rows):
        orders.append(_order(oid, t, s, px, sl, tp))
        pos[oid] = _pos(ft, fp, xt, xp, m)
    d = describe(lifecycle(989, orders, pos))
    assert d['n'] == 2 and d['sl_signature'][0] == ('300', 2)
    assert d['sides'][1] == 1 and d['sides'][-1] == 1
    assert dict(d['place_seconds'])[40] == 2
    assert set(dict(d['place_minute_mod15'])) == {1000 % 900, 1300 % 900}
