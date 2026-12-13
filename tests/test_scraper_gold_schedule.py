"""E78 regression tests: the placement/cancel decision grid (archives only).

Pins the facts established by `schedule_audit.py`: every native placement lands
on the M15 grid or on 00:05 (the weekly open); cancels do too, with two known
non-`:00`-second anomalies; stop modifications follow a separate per-minute
tick clock. No MT5 process, no account access.
"""
from pathlib import Path

from research.ea_analysis.scraper_gold import native_trace, rank_audit, schedule_audit as sched

REF = Path("research/ea_analysis/scraper_gold/reference/native_2y_trace.txt")

# Off-grid cancels observed in SG-REF-4 (raw trace): a holiday early close and a
# single late-second cancel. Everything else is exactly on the decision grid.
OFF_GRID_CANCELS = {"2025.05.29 22:45:20", "2025.11.06 18:07:59"}


def _load():
    return native_trace.load(str(REF), extended=True)["events"]


def _epoch(stamp):
    return rank_audit.ts(stamp)


def test_every_placement_lands_on_the_decision_grid():
    off = sorted({e.time for e in _load()
                  if e.kind == "place_stop" and not sched.is_decision_instant(_epoch(e.time))})
    assert off == []


def test_cancels_land_on_the_grid_except_the_known_anomalies():
    off = sorted({e.time for e in _load()
                  if e.kind == "cancel" and not sched.is_decision_instant(_epoch(e.time))})
    assert set(off) == OFF_GRID_CANCELS


def test_cancel_eot_is_only_the_end_of_test():
    times = {e.time for e in _load() if e.kind == "cancel_eot"}
    assert times == {"2026.11.30 22:58:59"}


def test_modifications_follow_a_separate_tick_clock():
    # Stop modifications are NOT on the decision grid: they land on the per-minute
    # `:40`-style tick clock, so the grid predicate must reject them.
    mods = [e for e in _load() if e.kind == "modify"]
    assert mods
    assert sum(1 for e in mods if not sched.is_decision_instant(_epoch(e.time))) > len(mods) // 2


def test_grid_predicate_accepts_m15_and_0005_only():
    assert sched.is_decision_instant(_epoch("2025.01.13 00:05:00"))
    assert sched.is_decision_instant(_epoch("2025.01.13 08:00:00"))
    assert sched.is_decision_instant(_epoch("2025.01.13 15:45:00"))
    for bad in ("2025.01.13 08:05:00", "2025.01.13 08:30:59", "2025.01.13 22:58:59"):
        assert not sched.is_decision_instant(_epoch(bad))
