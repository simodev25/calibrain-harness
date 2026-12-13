import hashlib

import pytest

from research.ea_analysis.beaver.short_audit import _ts


def test_replay_962_buy_envelope_and_trailing_come_from_bid():
    from research.ea_analysis.beaver.replay_962 import replay

    t = _ts('2026.11.09 00:00:00')
    ticks = [(t-60, 10000, 10005), (t-20, 10400, 10405),
             (t, 10200, 10204), (t+20, 10295, 10301),
             (t+40, 10401, 10404), (t+59, 10320, 10324)]
    trade, = replay(ticks, t, t+60)
    assert trade.entry == (t+20, 1, 10301, 9895, 15395)
    assert trade.edits == ((t+40, 10321),)
    assert trade.exit == (t+59, 10321, 'sl')


def test_replay_962_sell_envelope_uses_ask_and_exit_after_cutoff_is_not_read():
    from research.ea_analysis.beaver.replay_962 import replay

    t = _ts('2026.11.09 00:00:00')
    ticks = [(t-60, 10000, 10005), (t-20, 10400, 10405),
             (t, 10200, 10204), (t+20, 10099, 10109),
             (t+40, 9994, 9999), (t+60, 10085, 10090)]
    trade, = replay(ticks, t, t+60)
    assert trade.entry == (t+20, -1, 10099, 10509, 5009)
    assert trade.edits == ((t+40, 10079),)
    assert trade.exit is None


def test_replay_962_calendar_is_explicit_and_does_not_remove_history():
    from research.ea_analysis.beaver.replay_962 import replay

    t = _ts('2026.11.09 00:00:00')
    ticks = [(t-60, 10000, 10005), (t-20, 10400, 10405),
             (t, 10300, 10305), (t+60, 10100, 10105),
             (t+86400, 10205, 10207)]
    silent, = replay(ticks, t, t+2*86400, excluded_dates=('2026.11.09',))
    assert silent.entry == (t+86400, 1, 10207, 9805, 15305)


def test_replay_962_rejects_duplicate_ticks():
    from research.ea_analysis.beaver.replay_962 import replay

    with pytest.raises(ValueError, match='strictly increasing'):
        replay([(10, 999, 1000), (10, 1000, 1001)], 10, 20)


def test_replay_962_score_retains_extra_trade_and_its_stop():
    from research.ea_analysis.beaver.replay_962 import compare, replay, Trade962

    t = _ts('2026.11.09 00:00:00')
    ticks = [(t-60, 10000, 10005), (t-20, 10400, 10405),
             (t, 10295, 10301), (t+20, 10401, 10404),
             (t+40, 10099, 10109), (t+59, 10510, 10520)]
    observed = Trade962((t, 1, 10301, 9895, 15395), ((t+20, 10321),), (t+40, 10321, 'sl'))
    result = compare(replay(ticks, t, t+60), [observed])
    assert (result['full_traces_exact'], result['predicted'], result['native']) == (1, 2, 1)
    assert result['extra'] == [{
        'entry': ['2026.11.09 00:00:40', -1, 10099, 10509, 5009],
        'edits': [], 'exit': ('2026.11.09 00:00:59', 10509, 'sl'),
    }]


@pytest.mark.parametrize(('fault', 'message'), (
    ('orphan', 'Unpaired'), ('wrong_order', 'order'), ('changed_tp', 'take profit'),
))
def test_replay_962_native_join_rejects_inconsistent_reference(tmp_path, monkeypatch, fault, message):
    from research.ea_analysis.beaver import replay_962 as model

    folder = tmp_path/'data'/'fixture'
    folder.mkdir(parents=True)
    reference = folder/'Bober_GOLD.pro_Mode36_r01_Trades.csv'
    reference.write_text('PosID;Magic;Side;OpenTime;OpenPrice;CloseTime;ClosePrice;ReasonClose\n'
                         '2;962;BUY;2026.11.09 09:00:00;100.01;2026.11.09 09:01:00;96.00;4\n')
    closing_order = 99 if fault == 'wrong_order' else 10
    rows = [
        ('Trade', '09:00:00', 'market buy 0.01 GOLD.pro sl: 96.00 tp: 151.00 (100.00 / 100.01 / 100.00)'),
        ('Trades', '09:00:00', 'deal #1 buy 0.01 GOLD.pro at 100.01 done (based on order #2)'),
        ('Trade', '09:01:00', 'stop loss triggered #2 buy 0.01 GOLD.pro 100.01 sl: 96.00 tp: 151.00 [#10 sell 0.01 GOLD.pro at 96.00]'),
        ('Trades', '09:01:00', f'deal #2 sell 0.01 GOLD.pro at 96.00 done (based on order #{closing_order})'),
    ]
    if fault == 'orphan':
        rows.insert(0, rows[0])
    if fault == 'changed_tp':
        rows.insert(2, ('Trade', '09:00:20', 'position modified [#2 buy 0.01 GOLD.pro 100.01 sl: 96.00 tp: 150.00]'))
    payload = ''.join(f'a\tb\tc\t{source}\t2026.11.09 {at}   {event}\n' for source, at, event in rows)
    log = tmp_path/'fixture.log'
    log.write_text(payload, encoding='utf-16')
    period = ('test', 'fixture', '2026.11.09', '2026.11.10', (1, len(rows)),
              hashlib.sha256(payload.encode()).hexdigest(), hashlib.sha256(reference.read_bytes()).hexdigest())
    monkeypatch.setattr(model, 'HERE', tmp_path)
    with pytest.raises(ValueError, match=message):
        model.native_trades(log, period)


def test_replay_962_does_not_consume_ticks_past_exclusive_end():
    from research.ea_analysis.beaver.replay_962 import replay

    def ticks():
        yield 10, 999, 1000
        yield 20, 1000, 1001
        raise AssertionError('read past the exclusive end')

    assert replay(ticks(), 10, 20) == ()


def test_native_join_can_read_963_without_mixing_962(tmp_path, monkeypatch):
    from research.ea_analysis.beaver import replay_962 as r

    folder = tmp_path/'data'/'fixture'
    folder.mkdir(parents=True)
    ref = folder/'Bober_GOLD.pro_Mode36_r01_Trades.csv'
    ref.write_text('PosID;Magic;Side;OpenTime;OpenPrice;CloseTime;ClosePrice;ReasonClose\n'
                   '2;963;BUY;2026.11.09 09:00:00;100.01;2026.11.09 09:01:00;99.00;3\n')
    rows = [('Trade', '09:00:00', 'market buy 0.01 GOLD.pro sl: 85.00 (100.00 / 100.01 / 100.00)'),
            ('Trades', '09:00:00', 'deal #1 buy 0.01 GOLD.pro at 100.01 done (based on order #2)'),
            ('Trade', '09:01:00', 'market sell 0.01 GOLD.pro, close #2 (99.00 / 99.01 / 99.00)'),
            ('Trades', '09:01:00', 'deal #2 sell 0.01 GOLD.pro at 99.00 done (based on order #3)')]
    content = ''.join(f'a\tb\tc\t{src}\t2026.11.09 {t}   {event}\n' for src, t, event in rows)
    log = tmp_path/'fixture.log'
    log.write_text(content, encoding='utf-16')
    period = ('test', 'fixture', '2026.11.09', '2026.11.10', (1, 4),
              hashlib.sha256(content.encode()).hexdigest(), hashlib.sha256(ref.read_bytes()).hexdigest())
    monkeypatch.setattr(r, 'HERE', tmp_path)
    assert r.native_trades(log, period) == ()
    q, = r.native_trades(log, period, magic=963)
    assert q.entry[1:] == (1, 10001, 8500, 0)
    assert q.exit[1:] == (9900, 'market')
