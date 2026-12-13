import pytest


def quote(t, bid=2100.0, flags=2):
    return {"time_msc": t, "raw_time_msc": t + 3_600_000, "bid": bid, "ask": 2100.06,
            "last": 0.0, "flags": flags, "volume": 0, "volume_real": 0.0}


def batch(start, end, rows, *, bracketed=True):
    return {"symbol": "GOLD.pro", "start_ms": start, "end_ms": end, "bracketed": bracketed, "ticks": rows}


def test_overlap_keeps_identical_ticks_and_never_ingests_the_overlap_twice():
    from ctb.scraper_gold_ticks import TickSampler

    sampler = TickSampler()
    common = [quote(104), quote(104), quote(104, 2100.01)]
    initial = sampler.accept(batch(100, 105, [quote(102), *common]))
    assert [row.time_msc for row in initial] == [102, 104, 104, 104]
    assert initial[1] == initial[2]
    second = sampler.accept(batch(103, 107, [*common, quote(105), quote(106)]))
    assert [row.time_msc for row in second] == [105, 106]
    assert sampler.end_ms == 107


@pytest.mark.parametrize("bad", [
    batch(105, 107, [quote(105)]),  # touching bounds are not evidence of continuity
    batch(103, 107, [quote(105)]),  # drops a prior tick
    batch(103, 107, [quote(104, flags=4), quote(105)]),
    batch(103, 107, [quote(104), quote(105)], bracketed=False),
    batch(103, 107, [quote(105), quote(104)]),
    batch(103, 107, [quote(104), quote(107)]),
])
def test_rejected_window_does_not_move_cursor_and_exact_overlap_can_recover(bad):
    from ctb.scraper_gold_ticks import TickSampleError, TickSampler

    sampler = TickSampler()
    sampler.accept(batch(100, 105, [quote(102), quote(104)]))
    with pytest.raises(TickSampleError):
        sampler.accept(bad)
    assert sampler.end_ms == 105
    assert [row.time_msc for row in sampler.accept(batch(103, 107, [quote(104), quote(105)]))] == [105]


def test_unwitnessed_quiet_overlap_cannot_validate_resume():
    from ctb.scraper_gold_ticks import TickSampleError, TickSampler

    sampler = TickSampler()
    sampler.accept(batch(100, 105, [quote(101)]))
    with pytest.raises(TickSampleError, match="witness"):
        sampler.accept(batch(103, 107, [quote(105)]))


def test_a_repeated_window_adds_nothing_and_does_not_move_the_cursor():
    from ctb.scraper_gold_ticks import TickSampler

    sampler = TickSampler()
    sampler.accept(batch(100, 105, [quote(102), quote(104)]))
    assert sampler.accept(batch(100, 105, [quote(102), quote(104)])) == ()
    assert sampler.end_ms == 105


def test_reset_clears_the_cursor_so_a_fresh_window_is_accepted():
    from ctb.scraper_gold_ticks import TickSampler

    sampler = TickSampler()
    sampler.accept(batch(100, 105, [quote(102), quote(104)]))
    sampler.reset()
    assert sampler.end_ms is None
    assert [row.time_msc for row in sampler.accept(batch(200, 205, [quote(201)]))] == [201]
