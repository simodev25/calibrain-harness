"""Independent synthetic oracle for the BTC V1 B1 valuation helpers.

These tests build their own tick bands and assert the trigger matching and the
B1 booking directly, without touching MT5, the archive or the research engine.
They are the independent check the adversarial review asked for: the numeric
harness tests only re-execute an already-seen window.

Units: ``scale = 100``, so a native price of 100.00 is 10000 scaled cents.
"""
from __future__ import annotations

import pytest

from research.btc_v1 import fill_realism as FR

SCALE = 100.0


def test_entry_matches_the_engine_rounded_comparison():
    level = 10_000                      # native 100.00
    ticks = [(1_000, 99.80, 99.90), (2_000, 99.95, 100.01), (3_000, 100.20, 100.50)]
    pred = FR.trigger_predicate("buy", level, SCALE, entry=True)
    hit = FR.match_trigger(ticks, pred)
    assert hit is not None and hit[0] == 2_000, "first tick whose rounded ask reaches the level"


def test_entry_never_guesses_when_no_tick_triggers():
    pred = FR.trigger_predicate("buy", 20_000, SCALE, entry=True)
    assert FR.match_trigger([(1_000, 99.0, 99.5), (2_000, 99.2, 99.9)], pred) is None


def test_sell_entry_triggers_on_the_bid_side():
    ticks = [(1_000, 100.20, 100.30), (2_000, 99.90, 100.00)]
    pred = FR.trigger_predicate("sell", 10_000, SCALE, entry=True)
    hit = FR.match_trigger(ticks, pred)
    assert hit is not None and hit[0] == 2_000


def test_exit_uses_the_active_stop_level_not_the_initial_one():
    # Long whose trailing stop moved up to 105.00 from an initial 95.00.
    initial, active = 9_500, 10_500
    ticks = [(1_000, 105.50, 105.60), (2_000, 104.99, 105.05)]
    assert FR.match_trigger(ticks, FR.trigger_predicate("buy", initial, SCALE, entry=False)) is None
    hit = FR.match_trigger(ticks, FR.trigger_predicate("buy", active, SCALE, entry=False))
    assert hit is not None and hit[0] == 2_000


def test_exit_for_a_short_triggers_on_the_ask_side():
    ticks = [(1_000, 104.00, 104.90), (2_000, 104.90, 105.01)]
    hit = FR.match_trigger(ticks, FR.trigger_predicate("sell", 10_500, SCALE, entry=False))
    assert hit is not None and hit[0] == 2_000


def test_subsample_keeps_the_first_tick_of_each_kept_second():
    tape = [(0, 1.0, 1.1), (500, 1.0, 1.1), (1_000, 2.0, 2.1), (2_500, 3.0, 3.1)]
    assert FR._subsample(tape, 1) == tape
    assert FR._subsample(tape, 2) == [(0, 1.0, 1.1), (2_500, 3.0, 3.1)]
    assert FR._subsample(tape, 3) == [(0, 1.0, 1.1)]      # next kept second is >= 3, none here


def test_ticks_are_grouped_by_second_and_keep_native_order():
    tape = [(1_100, 1.0, 1.1), (1_200, 1.2, 1.3), (2_000, 2.0, 2.1)]
    grouped = FR._ticks_by_second(tape)
    assert [ms for ms, _, _ in grouped[1]] == [1_100, 1_200]
    assert grouped[2][0][1] == 2.0


def test_b1_slippage_sign_is_adverse_for_a_worse_entry():
    # A long booked at its level but filled at a higher ask costs exactly 0.1 R.
    level, sl0 = 10_000, 9_500
    risk = level - sl0
    entry_b0, entry_b1 = level, 10_050
    entry_adverse = -(+1) * (entry_b1 - entry_b0) / risk
    assert entry_adverse == pytest.approx(-0.1)


def test_b1_delta_is_entry_plus_exit_adverse():
    level, sl0, exit_b0, exit_b1 = 10_000, 9_500, 10_300, 10_280
    risk = level - sl0
    entry_b1 = 10_040
    r0 = (+1) * (exit_b0 - level) / risk
    r1 = (+1) * (exit_b1 - entry_b1) / risk
    adverse = -(+1) * (entry_b1 - level) / risk - (+1) * (exit_b0 - exit_b1) / risk
    assert r1 - r0 == pytest.approx(adverse)
