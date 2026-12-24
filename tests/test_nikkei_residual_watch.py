from datetime import datetime
import math
from zoneinfo import ZoneInfo

import pytest

from scripts.nikkei_residual_watch import Times, aligned, arm_day, commit_decision, last_pre, residual, server_ms, try_observe


def test_last_pre_never_selects_the_anchor_or_a_future_quote():
    assert last_pre([(4_999, 150., 150.01), (10_000, 151., 151.01)], 10_000) is None
    assert last_pre([(5_000, 150., 150.01), (10_000, 151., 151.01)], 10_000).ms == 5_000
    assert last_pre([(9_999, 151., 150.)], 10_000) is None


def test_alignment_is_inclusive_at_two_seconds():
    a = last_pre([(8_000, 1.1, 1.1001)], 10_001)
    b = last_pre([(10_000, 1.3, 1.3001)], 10_001)
    c = last_pre([(10_001, 1.3, 1.3001)], 10_002)
    assert aligned(a, b) and not aligned(a, c)


def test_residual_does_not_reverse_the_base_trade():
    assert residual((150, 151), (1.1, 1.09), (1.3, 1.29)) < 0
    assert residual((150, 151), (1.1, 1.1), (1.3, 1.3)) == math.log(151/150)


def test_clock_guard_and_warsaw_dst():
    jst = ZoneInfo('Asia/Tokyo')
    d = datetime(2026, 12, 24, 9, 30, tzinfo=jst)
    assert server_ms(d) == int(datetime.fromisoformat('2026-12-24T01:30:00+00:00').timestamp()*1000)
    assert server_ms(d.replace(year=2027, month=7, day=1, hour=9, minute=15)) == int(
        datetime.fromisoformat('2027-07-01T02:15:00+00:00').timestamp()*1000)
    with pytest.raises(ValueError):
        arm_day(d.replace(day=23), set())
    with pytest.raises(ValueError):
        arm_day(d.replace(second=1), set())
    assert arm_day(d, set()) == d.date()


def test_complete_decision_uses_observed_quote_and_rejects_residual_disagreement():
    t = Times(open=100_000, signal=1_000_000)
    q = {
        'USDJPY.pro': [(100_000, 149.99, 150.01), (999_500, 150.99, 151.01),
                       (1_001_000, 151.02, 151.04)],
        'EURUSD.pro': [(99_000, 1.1, 1.1), (999_000, 1.09, 1.09)],
        'GBPUSD.pro': [(98_000, 1.3, 1.3), (998_000, 1.29, 1.29)],
    }
    bars = [(100_000+i*60_000, 40000., 40001. if i == 14 else 40000., 10) for i in range(15)]
    tick_calls = []

    def fetch(symbol, lo, hi):
        tick_calls.append((symbol, lo, hi))
        return (r for r in q[symbol] if lo <= r[0] <= hi)

    result = try_observe(t, fetch, lambda lo, hi:bars)
    assert result['status'] == 'reject_residual' and result['base_side'] == 1
    assert result['entry']['ms'] == 1_001_000 and result['residual'] < 0
    assert len(tick_calls) == 7
    assert try_observe(t, fetch, lambda lo, hi:bars[:-1])['status'] == 'missing_nikkei_bars'


def test_entry_data_not_before_live_window():
    t = Times(open=100_000, signal=1_000_000)
    q = [(100_000, 149.99, 150.01), (999_500, 150.99, 151.01), (1_000_999,151.02,151.04)]
    bars = [(100_000+i*60_000, 40000., 40001. if i == 14 else 40000., 10) for i in range(15)]
    assert try_observe(t, lambda s,lo,hi:q, lambda lo,hi:bars)['status'] == 'missing_entry_quote'


def test_slow_disk_write_does_not_publish_a_late_decision(tmp_path):
    t = datetime(2026, 12, 24, 9, 30, 5, tzinfo=ZoneInfo('Asia/Tokyo'))
    moments = iter([t.timestamp()-.02, t.timestamp()+.02])
    out = tmp_path/'signal.json'
    saved = commit_decision(out, {'status':'keep', 'base_side':1}, t.timestamp(), lambda:next(moments))
    assert saved == {'status':'missed_decision_deadline', 'last_status':'keep'}
    assert 'base_side' not in out.read_text() and not list(tmp_path.glob('.signal-*'))


def test_observation_cannot_replace_a_prior_record(tmp_path):
    out = tmp_path/'signal.json'
    out.write_text('original')
    with pytest.raises(FileExistsError):
        commit_decision(out, {'status':'keep'}, 100, lambda:90)
    assert out.read_text() == 'original' and not list(tmp_path.glob('.signal-*'))
