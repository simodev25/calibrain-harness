from decimal import Decimal as D

from research.ea_analysis.beaver.short_audit import fills, nodes, quote_check
from research.ea_analysis.beaver.short_phases import sizing, staged


def test_price_path_discriminated_by_simultaneous_bid_ask_not_pnl():
    t = 600
    rows = [(t, 100, 145, 90, 135, 4, 20), (t+60, 135, 150, 88, 98, 3, 30)]
    prints = {(620, 90, 94), (640, 145, 149), (680, 150, 153), (700, 88, 91)}
    matches = {}
    for path in ('OHLC', 'OLHC', 'bull_low_first', 'bull_high_first'):
        tape = [node for row in rows for node in nodes(row, path)]
        matches[path] = quote_check(prints, [tick[0] for tick in tape], tape)['extreme_bid_exact']
    assert matches == {'OHLC': 2, 'OLHC': 2, 'bull_low_first': 4, 'bull_high_first': 0}


def test_conditional_trigger_no_preplacement_or_postcancel_fills_and_twin_multiplicity():
    tape = [(0, 100, 105), (20, 98, 100), (40, 100, 104), (59, 106, 108)]
    twin = dict(t=0, s=1, px=104, done=40, state='filled')
    cancelled = dict(t=0, s=1, px=107, done=45, state='canceled')
    result = fills([twin, twin, cancelled], [n[0] for n in tape], tape)
    assert result == {'same_second': 2, 'native_filled': 2, 'correct_withdrawal': 1}


def test_two_stage_stop_uses_postfill_peak_and_can_amend_below_current_quote():
    q = dict(t=20, s=1, magic=989, px=10000, sl=9700, tp=11000)
    ticks = [(0, 10900,10901),(20,10500,10501),(40,10450,10451),(59,10300,10301)]
    result, edits = staged(q, [t for t,*_ in ticks], ticks, ({}, {}))
    assert edits == [(20,10200), (40,10420)]
    assert result == (59,10420,'sl')


def test_sizing_uses_only_previous_realized_closes_not_end_balance():
    pos = {1:dict(xt=11, profit=D(1000),swap=D(0))}
    orders = [dict(t=11,vol=D('.12')),dict(t=12,vol=D('.13'))]
    assert sizing(orders,pos)['formula'] == 2


def test_autonomous_budget_reserves_per_side_and_fills_next_tick_only():
    from research.ea_analysis.beaver.short_clone import replay

    # Each 0.12 lot here requires about $2,400. Four buys fit; a fifth does
    # not. Three sells still fit because the budget is directional.
    batch = [(m,1,400000,300,1000) for m in (945,946,947,948,949)]
    batch += [(m,-1,398000,300,1000) for m in (950,951,952)]
    placed,filled,r = replay([(0,399999,400000,batch),(20,399999,400000,[])], ({},{}), True)
    assert placed.total() == 7 and filled == {(20,1,400000):4}
    assert r['margin_block'] == 1 and r['pending_at_end'] == 3
