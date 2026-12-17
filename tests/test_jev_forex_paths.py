from datetime import timedelta

import pytest

from research import jev_forex_paths as path
from test_jev_residual_shadow import START, snapshot


def _quotes():
    # One quote per 30 s from the pre-entry witness through the 240-min horizon.
    origin = int(START.timestamp() * 1000)
    return [(origin + 30_000 * i, 1.002 if i == 480 else 1.0, 1.003 if i == 480 else 1.001)
            for i in range(481)]


def _out(quotes, *, covered=True, row=None, received=None):
    row = row or snapshot(sl_bp=100, tp_bp=200)
    row.state["last_price"] = 1.0
    return path.quote_outcome(row, quotes, covered=covered, received_at=received or START + timedelta(hours=5))


def test_quote_outcome_uses_executable_exit_sides_without_double_charging_spread():
    r = _out(_quotes())
    assert r.direction == 1
    assert r.long_r == pytest.approx((1.002 - 1.001) / 0.01001)
    assert r.short_r == pytest.approx(-0.3)


def test_quote_outcome_treats_touch_only_as_unfilled_limit():
    ticks = _quotes()
    ticks[2] = (ticks[2][0], 1.02102, 1.02112)  # exact long TP, no trade-through
    assert _out(ticks).long_r == pytest.approx((1.002 - 1.001) / 0.01001)


def test_quote_outcome_penalizes_stop_gap_and_unordered_equal_time_stop_target():
    ticks = _quotes()
    ts = ticks[2][0]
    ticks[2:3] = [(ts, 1.04, 1.041), (ts, 0.98, 0.981)]
    assert _out(ticks).long_r == pytest.approx(-0.021 / 0.01001)


@pytest.mark.parametrize(("target_first", "expected"), [(True, 2.0), (False, -0.021 / 0.01001)])
def test_quote_outcome_uses_proven_broker_order_for_equal_time_ticks(target_first, expected):
    ticks = _quotes()
    ts = ticks[2][0]
    sequence = [(ts, 1.04, 1.041), (ts, 0.98, 0.981)]
    ticks[2:3] = sequence if target_first else sequence[::-1]
    row = snapshot(sl_bp=100, tp_bp=200)
    row.state["last_price"] = 1.0
    r = path.quote_outcome(row, ticks, covered=True, received_at=START + timedelta(hours=5), ordered_ties=True)
    assert r.long_r == pytest.approx(expected)


def test_quote_outcome_requires_one_entry_quote_not_sides_from_different_ticks():
    ticks = _quotes()
    ticks.insert(2, (ticks[1][0], 1.005, 1.006))
    assert _out(ticks) is None
    row = snapshot(sl_bp=100, tp_bp=200)
    row.state["last_price"] = 1.0
    result = path.quote_outcome(row, ticks, covered=True, received_at=START + timedelta(hours=5), ordered_ties=True)
    assert result.long_r == pytest.approx((1.002 - 1.001) / 0.01001)
    assert result.short_r == pytest.approx(-0.3)


@pytest.mark.parametrize("kind", ["coverage", "hole", "bad_quote", "unordered", "early_receipt", "rollover", "no_exit"])
def test_quote_outcome_declines_unproven_or_unusable_paths(kind):
    ticks = _quotes()
    if kind == "coverage":
        assert _out(ticks, covered=False) is None
    elif kind == "hole":
        del ticks[50:52]  # 90 s between adjacent quotes
        assert _out(ticks) is None
    elif kind == "bad_quote":
        ticks[3] = (ticks[3][0], 1.02, 1.01)
        assert _out(ticks) is None
    elif kind == "unordered":
        ticks[2:4] = reversed(ticks[2:4])
        assert _out(ticks) is None
    elif kind == "early_receipt":
        assert _out(ticks, received=START + timedelta(hours=3)) is None
    elif kind == "rollover":
        row = snapshot(minutes=600)
        shifted = [(t + 36_000_000, bid, ask) for t, bid, ask in ticks]
        assert _out(shifted, row=row, received=START + timedelta(hours=15)) is None
    else:
        assert _out(ticks[:-1]) is None


def test_quote_chunks_require_contiguous_proof_and_keep_distinct_same_time_ticks():
    a = (60_000, 1.0, 1.001)
    b = (60_000, 1.001, 1.002)
    chunks = [(0, 60_000, {"covered": True, "ticks": [a, b]}),
              (60_000, 120_000, {"covered": True, "ticks": [a, b, (70_000, 1.0, 1.001)]})]
    assert path.join_quote_chunks(chunks, start=0, end=120_000) == [a, b, (70_000, 1.0, 1.001)]
    assert path.join_quote_chunks(chunks[1:], start=0, end=120_000) is None
    broken = [chunks[0], (60_000, 120_000, {"covered": False, "ticks": [a, b]})]
    assert path.join_quote_chunks(broken, start=0, end=120_000) is None
    changed = [chunks[0], (60_000, 120_000, {"covered": True, "ticks": [b, a]})]
    assert path.join_quote_chunks(changed, start=0, end=120_000) is None


@pytest.mark.parametrize(("extra_ms", "accepted"), [(0, True), (1, False)])
def test_quote_outcome_entry_and_exit_deadlines_include_exact_boundary(extra_ms, accepted):
    ticks = _quotes()
    entry_boundary = [ticks[0], (ticks[2][0] + extra_ms, 1.0, 1.001), *ticks[3:]]
    exit_boundary = [*ticks[:-2], (ticks[-1][0], 1.0, 1.001)]
    # Exact maturity quote is admissible. To test its deadline separately,
    # keep a quote just before maturity and one at maturity +30 s.
    exit_boundary[-1:] = [(ticks[-1][0] - 1, 1.0, 1.001),
                          (ticks[-1][0] + 30_000 + extra_ms, 1.002, 1.003)]
    assert (_out(entry_boundary) is not None) is accepted
    assert (_out(exit_boundary) is not None) is accepted


def test_quote_outcome_accepts_the_last_frozen_intraday_bar_at_1730():
    shift = timedelta(hours=9, minutes=30)
    row = snapshot(minutes=570)
    ticks = [(ts + int(shift.total_seconds() * 1000), bid, ask) for ts, bid, ask in _quotes()]
    assert _out(ticks, row=row, received=START + shift + timedelta(hours=5)) is not None
