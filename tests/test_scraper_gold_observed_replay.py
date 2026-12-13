import pytest

from research.ea_analysis.scraper_gold import engine
from research.ea_analysis.scraper_gold.position_replay import LIMITS
from research.ea_analysis.scraper_gold.rank_audit import ts
from test_scraper_gold_engine import _around


def test_observed_replay_uses_first_tick_of_slot_and_keeps_millisecond_order():
    t = ts("2026.10.20 10:00:00")
    ticks = [(t * 1000 + 2301, 4000, 4010), (t * 1000 + 2301, 5150, 5160),
             (t * 1000 + 2401, 4800, 4810)]
    trace, _ = engine.replay(_around(t), engines="A", start=t, end=t + 60,
                             details=True, observed_ticks=ticks)
    assert trace[0] == (t + 2, "place_stop", 1, 5230, 100, "A", "buy", 4930, 6330, 4000, 4010)
    assert sum(e[1] == "place_stop" for e in trace) == 1


def test_observed_replay_consumes_a_cross_within_the_same_millisecond():
    t = ts("2026.10.20 10:00:00")
    stamp = t * 1000 + 2375
    raw = [(stamp, 4000, 4010), (stamp, 5240, 5250), (stamp, 4700, 4710)]
    trace, _ = engine.replay(_around(t), engines="A", start=t, end=t + 60, observed_ticks=raw)
    assert [row[1] for row in trace] == ["place_stop", "trigger", "deal_in", "sl_trigger", "deal_out"]


def test_observed_replay_does_not_read_current_minute_for_a_late_opening_tick():
    t = ts("2026.10.20 10:00:00")
    quiet = _around(t)
    expensive = {**quiet, t: (t, 4000, 80_000, 100, 25_000, 11, 99)}
    settings = dict(engines="ABCD", start=t, end=t + 60,
                    observed_ticks=[(t * 1000 + 2301, 4000, 4010)])
    a = engine.replay(quiet, **settings)
    b = engine.replay(expensive, **settings)
    assert a == b and a[0]


def test_malformed_observed_tape_does_not_leak_trailing_state():
    t = ts("2026.10.20 10:00:00")
    previous = LIMITS.copy()
    tape = [(t * 1000 + 100, 4010, 4020), (t * 1000, 4010, 4020)]
    with pytest.raises(ValueError, match="order"):
        engine.replay(_around(t), start=t, end=t + 60, observed_ticks=tape, trailing={("A", "buy"): (1, 1)})
    assert LIMITS == previous
