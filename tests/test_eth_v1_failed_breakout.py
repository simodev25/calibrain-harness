import pytest

from ctb.eth_pilot_signal import Quote


@pytest.mark.parametrize(("side", "level", "one_side", "both"), [
    (1, 100.1, (99.97, 100.02), (99.96, 99.99)),
    (-1, 99.9, (99.98, 100.02), (100.01, 100.04)),
])
def test_reentry_checks_unbuffered_boundary_both_sides_and_requote(side, level, one_side, both):
    from research.ea_analysis.scraper_gold.eth_v1_failed_breakout import ReentryWatch

    watch = ReentryWatch(1000, side, level, 1)
    assert watch.update(Quote(1100, *one_side)) is None
    assert watch.update(Quote(1700, *both)) is None
    assert watch.update(Quote(2199, *both)) is None
    assert watch.update(Quote(2200, *both)) == "ready"


def test_returning_too_late_or_losing_confirmation_does_not_create_an_entry():
    from research.ea_analysis.scraper_gold.eth_v1_failed_breakout import ReentryWatch

    assert ReentryWatch(1000, 1, 100.1, 1).update(Quote(61_001, 99.96, 99.99)) == "no_reentry"
    watch = ReentryWatch(1000, 1, 100.1, 1)
    assert watch.update(Quote(1100, 99.96, 99.99)) is None
    assert watch.update(Quote(1600, 99.97, 100.02)) == "requote_rejected"


def armed_and_filled():
    return [{"ref": "r", "kind": "armed", "level": 100.1, "risk": 1.0},
            {"ref": "r", "kind": "entry", "side": 1}]


def test_matched_both_sides_use_same_time_and_executable_prices():
    from research.ea_analysis.scraper_gold.eth_v1_failed_breakout import Study

    s = Study()
    s.observe(Quote(1000, 100.11, 100.15), armed_and_filled())
    s.observe(Quote(1100, 99.96, 99.99), [])
    s.observe(Quote(1600, 99.96, 99.99), [])
    for ms in range(21_600, 301_600, 20_000):
        s.observe(Quote(ms, 99.1, 99.2), [])
    s.observe(Quote(301_600, 99.1, 99.2), [])
    mark = s.report()["horizons"]["5"]
    assert mark["n"] == 1
    assert mark["fade_1bp_r"] == pytest.approx(99.96 - 99.2 - (99.96 + 99.2) / 20_000)
    assert mark["continue_1bp_r"] == pytest.approx(99.1 - 99.99 - (99.1 + 99.99) / 20_000)


def test_gap_drops_pending_watch_without_using_first_resume_quote():
    from research.ea_analysis.scraper_gold.eth_v1_failed_breakout import Study

    s = Study()
    s.observe(Quote(1000, 100.11, 100.15), armed_and_filled())
    s.observe(Quote(41_100, 99.96, 99.99), [])
    assert s.report()["counts"] == {"origin": 1, "unmeasured_reentry": 1}
