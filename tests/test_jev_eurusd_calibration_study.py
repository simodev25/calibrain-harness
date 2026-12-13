import pytest

from scripts.jev_eurusd_calibration_study import Candidate, Window, compare


def build_window(at, end, *, jev_good, current=0.25):
    base = {"target_first": .5, "stop_first": .5, "neither": 0.}
    jev = {"target_first": 1. if jev_good else 0., "stop_first": 0. if jev_good else 1., "neither": 0.}
    bracket = Candidate(base, jev, "target_first", current)
    return Window(at, end, (bracket, bracket))


def test_fit_purges_crossing_and_overlapping_windows_and_never_uses_holdout():
    rows = [build_window(10, 20, jev_good=True),
            build_window(11, 25, jev_good=False),
            build_window(30, 40, jev_good=False),  # matures precisely at the cutoff: purge
            build_window(40, 50, jev_good=False),
            build_window(41, 52, jev_good=True),
            build_window(50, 60, jev_good=False)]
    result = compare(rows, cutoff=40)
    assert result["fit"]["windows"] == 1
    assert result["fit"]["purged_at_cutoff"] == 1
    assert result["fit"]["weight"] == 1.
    assert result["holdout"]["windows"] == 2
    assert result["holdout"]["score"]["historical"] == .5
    assert result["holdout"]["score"]["eurusd_fit"] == 2.
    assert result["holdout"]["score"]["recorded_policy"] == pytest.approx(.78125)
    assert not result["enough_windows"]


def test_empty_fit_uses_no_experimental_weight():
    result = compare([build_window(40, 50, jev_good=True)], cutoff=40)
    assert result["fit"]["weight"] is None
    assert result["holdout"]["score"]["eurusd_fit"] is None
