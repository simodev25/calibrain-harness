"""Tests en cents de prix par once ; aucun terminal ni fichier du courtier requis."""
import struct
import pytest


def engine(**opts):
    from research.ea_analysis.beaver.model import Engine
    return Engine(offset=100, sl=200, tp=500, trail=200, step=10,
                  spread_floor=0, slip=0, **opts)


def test_oco_side_depends_on_path_and_other_side_stays_cancelled():
    for low_first, side in [(True, -1), (False, 1)]:
        sim = engine(low_first=low_first)
        sim.minute(900, 10000, 10400, 9600, 10000, 20)
        assert [x.side for x in sim.trades] == [side]
        assert sim.trades[0].reason == 'trailing'
        assert sim.pending is None and sim.position is None


def test_ask_entry_bid_exit_and_gap_is_not_filled_at_stale_stop():
    sim = engine()
    sim.minute(900, 10000, 10105, 10000, 10102, 20)
    assert sim.position.entry == 10120  # buy stop = initial ask + offset
    sim.minute(1080, 9700, 9720, 9690, 9705, 20)
    trade, = sim.trades
    assert (trade.exit, trade.reason, trade.pnl, trade.gap) == (9700, 'stop', -4.20, True)


def test_sell_target_closes_at_ask_and_charges_entry_slippage():
    sim = engine()
    sim.slip = 5
    sim.minute(900, 10000, 10001, 9300, 9310, 20)
    t, = sim.trades
    assert (t.side, t.entry, t.exit, t.reason, t.pnl) == (-1, 9895, 9400, 'target', 4.95)


def test_new_quarter_replaces_expired_orders_before_gap():
    sim = engine()
    sim.minute(900, 10000, 10000, 10000, 10000, 20)
    sim.minute(1800, 20000, 20000, 20000, 20000, 20)
    assert not sim.trades and sim.position is None and sim.pending == (20120, 19900)


def test_cutoff_flattens_at_first_quote_and_does_not_reenter():
    sim = engine()
    start = 21*3600 + 45*60
    sim.minute(start, 10000, 10101, 10000, 10100, 20)
    sim.minute(22*3600, 10090, 10150, 10000, 10080, 20)
    t, = sim.trades
    assert t.reason == 'session' and t.exit == 10090 and sim.pending is None


def test_fit_uses_only_training_and_completed_native_run(tmp_path):
    from research.ea_analysis.beaver.data import fit_offset, START_LINE
    def run(prices, done):
        prefix = 'CS\t0\t12:00:00.000\t'
        lines = ['Tester\t' + START_LINE]
        for d,px in prices:
            lines.append(f'Trade\t{d} 12:00:00   buy stop 0.12 GOLD.pro at {px} sl: 100.0 tp: 120.0 (100.0 / 100.20 / 100.0)')
        if done: lines.append('Gold Beaver (GOLD.pro,M15)\t2025.12.30 23:59:45   GBSTATS net=2002296.15 PF=1.780 trades=10472')
        lines.append('Tester\ttest Experts\\Market\\Gold Beaver.ex5 on GOLD.pro,M15 thread finished')
        return '\n'.join(prefix + s for s in lines)+'\n'
    path=tmp_path/'log'
    path.write_text(run([('2018.01.01',111)], False) + run([('2018.01.02',101.20),('2025.01.02',199)], True), encoding='utf-16')
    result=fit_offset(path)
    assert result['offset_cents'] == 100 and result['training_placements'] == 1


def test_hcc_reader_rejects_invalid_prices_instead_of_skipping_them(tmp_path):
    from research.ea_analysis.beaver.data import minutes
    path=tmp_path/'2018.hcc'; buf=bytearray(15144+189+60)
    struct.pack_into('<I',buf,0,502)
    for i,s in [(132,'History'),(164,'GOLD.pro')]: buf[i:i+len(s)*2]=s.encode('utf-16le')
    struct.pack_into('<HHIHII',buf,228,123,1,0,0,249,15144)
    struct.pack_into('<H',buf,15144,129)
    struct.pack_into('<qddddqiq',buf,15333,1514851200,1300,1301,1400,1300,10,2,0)
    path.write_bytes(buf)
    with pytest.raises(ValueError, match='OHLC'):
        list(minutes(path))


def test_event_match_preserves_multiplicity_side_and_minute():
    from collections import Counter
    from research.ea_analysis.beaver.run import event_match
    ours = Counter({(1, 1): 1, (2, -1): 2})
    native = Counter({(1, 1): 3, (2, 1): 1})
    m = event_match(ours, native)
    assert (m['matches'], m['precision'], m['recall']) == (1, 1/3, .25)


def test_position_size_is_an_assumption_and_margin_blocks_excess():
    model = engine(compound=True)
    model.minute(900, 130000, 130150, 130000, 130100, 20)
    assert model.position.ounces == 12
    model = engine(compound=True)
    model.minute(900, 3000000, 3000150, 3000000, 3000100, 20)
    assert model.margin_skips == 1 and not model.trades and model.position is None


def test_gap_through_entry_pays_gap_at_open_and_uses_original_bracket():
    sim = engine()
    sim.minute(900, 10000, 10020, 9980, 10000, 20)
    sim.minute(960, 10400, 10420, 10300, 10400, 20)
    assert (sim.position.entry, sim.position.target) == (10420, 10620)


def test_spread_jump_spans_both_stops_without_a_known_first_side():
    sim = engine()
    sim.minute(900, 10000, 10000, 10000, 10000, 20)
    sim.minute(960, 9880, 9900, 9800, 9890, 260)
    assert sim.position is None and not sim.trades and sim.pending is None
    assert sim.ambiguous_pairs == 1


def test_occupied_at_decision_does_not_reenter_on_same_opening_quote():
    sim = engine()
    sim.minute(900, 10000, 10101, 10000, 10100, 20)
    sim.minute(1800, 9700, 10000, 9600, 9750, 20)
    assert len(sim.trades) == 1 and sim.pairs == 1 and sim.pending is None
