"""E114 regression tests: the autonomous C-sell scheduler micro-rules.

Each test names the break it catches. They use synthetic books, clocks and
spread maps, so no MT5 process, no account access and no native archive is
needed. The native trace is comparison data only and never feeds ``plan``.

The synthetic book is 40 hourly bars starting at ``BASE`` (a normal Monday), so
the annual pause and the Friday sweep never fire by accident. A pivot needs 7
bars on its left and 5 on its right before ``PivotBook.ranked`` exposes it, so a
pivot at hour ``k`` is visible once ``now - 1 h`` reaches hour ``k + 5``.
"""
from research.ea_analysis.scraper_gold import scheduler as s
from research.ea_analysis.scraper_gold.rank_audit import ReviewClock, PivotBook, ts

H = 3600
BASE = ts('2026.06.01 00:00:00')   # Monday 2026-06-01


def _book(pivots):
    """An H1 book; ``pivots`` maps an hour offset from BASE to that bar's low.
    Every other bar gets a higher low, so each mapped bar is a strict swing."""
    return PivotBook([(5000, pivots.get(i, 5000), BASE + i * H) for i in range(40)], 7, 5)


def _clock(hours):
    """A review clock over quoted M15 boundaries given as hour offsets."""
    return ReviewClock({BASE + h * H: BASE + h * H for h in hours})


# --- E111: raw pivot first, offset after, no fallback ---------------------

def test_candidate_is_the_nearest_raw_pivot_plus_the_offset():
    book = _book({8: 4000})              # pivot visible once now >= BASE + 14 h
    assert s.nearest_raw(book, {}, BASE + 16 * H, 4300) == 4000
    assert s.candidate_price(book, {}, BASE + 16 * H, 4300) == 4000 + s.OFFSET


def test_candidate_has_no_fallback_when_the_offset_stop_is_not_below_the_quote():
    # Two unbroken lows: 4000 (nearer the quote) and 3000 (farther). The nearer
    # one offsets to 4250, above the 4200 quote, so it is invalid; the scheduler
    # must NOT fall back to the farther 3000.
    book = _book({8: 3000, 20: 4000})
    assert s.nearest_raw(book, {}, BASE + 30 * H, 4200) == 4000
    assert 3000 in book.ranked(BASE + 30 * H, -1, 0, 4200, current_hour=(None, None))
    assert s.candidate_price(book, {}, BASE + 30 * H, 4200) is None


# --- E106: the 80/81 spread boundary and the intra-hour deferral ----------

def test_spread_at_the_limit_is_allowed_at_the_review():
    clock = _clock([8])
    assert s.deferred_spread({BASE + 8 * H: 80}, clock, BASE + 8 * H, 10 ** 12) == BASE + 8 * H


def test_spread_one_cent_over_defers_to_the_next_quoted_m15():
    clock = ReviewClock({BASE + 8 * H + 900 * k: BASE + 8 * H + 900 * k for k in range(3)})
    spreads = {BASE + 8 * H: 81, BASE + 8 * H + 900: 80, BASE + 8 * H + 1800: 79}
    assert s.deferred_spread(spreads, clock, BASE + 8 * H, 10 ** 12) == BASE + 8 * H + 900


def test_deferral_retries_each_m15_and_gives_up_at_the_hour_boundary():
    bars = [BASE + 8 * H + 900 * k for k in range(4)]
    clock = ReviewClock({t: t for t in bars})
    spreads = {t: 81 for t in bars}
    assert s.deferred_spread(spreads, clock, BASE + 8 * H, 10 ** 12) is None
    spreads[BASE + 8 * H + 2700] = 80
    assert s.deferred_spread(spreads, clock, BASE + 8 * H, 10 ** 12) == BASE + 8 * H + 2700


# --- E28: expiry is the first grid slot at or after place + 15 h ----------

def test_expiry_is_the_first_grid_slot_at_or_after_fifteen_hours():
    bars = [BASE, BASE + 900, BASE + 15 * H + 300, BASE + 15 * H + 900]
    clock = ReviewClock({t: t for t in bars})
    assert s.expiry_grid(clock, BASE) == BASE + 15 * H + 300


# --- E112: cancellation does not depend on the placement gate -------------

def test_expiry_cancel_is_emitted_even_when_the_spread_veto_blocks_replacement():
    book = _book({8: 4000})
    grid = [BASE + 16 * H, BASE + 31 * H + 900]
    clock = ReviewClock({t: t for t in grid})
    openings = {t: 4600 for t in grid}
    spreads = {BASE + 16 * H: 10, BASE + 31 * H + 900: 500}   # spread blows out at expiry
    actions = s.plan(book, clock, grid, openings, {}, spreads, 0, 10 ** 12)
    assert actions[0] == (BASE + 16 * H, 'place', 4000 + s.OFFSET)
    assert actions[1] == (BASE + 31 * H + 900, 'cancel', 4000 + s.OFFSET)
    assert all(kind != 'place' for t, kind, _ in actions if t == BASE + 31 * H + 900)


# --- the reopen gate: no same-level reopen right after an expiry cancel ---

def test_no_same_level_reopen_immediately_after_an_expiry_cancel():
    book = _book({8: 4000})
    grid = [BASE + 16 * H, BASE + 31 * H + 900, BASE + 31 * H + 1800]
    clock = ReviewClock({t: t for t in grid})
    openings = {t: 4600 for t in grid}
    spreads = {t: 10 for t in grid}
    actions = s.plan(book, clock, grid, openings, {}, spreads, 0, 10 ** 12)
    assert actions == [(BASE + 16 * H, 'place', 4000 + s.OFFSET),
                       (BASE + 31 * H + 900, 'cancel', 4000 + s.OFFSET)]


def test_a_closer_level_renews_the_pending_order_at_the_same_review():
    # Pivot A (4000) is armed first; pivot B (4200) becomes visible later and is
    # closer to the quote -> the pending stop is replaced in place.
    book = _book({8: 4000, 20: 4200})
    grid = [BASE + 16 * H, BASE + 27 * H]
    clock = ReviewClock({t: t for t in grid})
    openings = {t: 4600 for t in grid}
    spreads = {t: 10 for t in grid}
    actions = s.plan(book, clock, grid, openings, {}, spreads, 0, 10 ** 12)
    assert actions == [(BASE + 16 * H, 'place', 4000 + s.OFFSET),
                       (BASE + 27 * H, 'cancel', 4000 + s.OFFSET),
                       (BASE + 27 * H, 'place', 4200 + s.OFFSET)]


# --- E69: the year-end pause and the Friday sweep block new placements -----

def test_year_end_pause_blocks_placement():
    book = _book({8: 4000})
    # 2025-12-30/31 are inside the annual pause (18 Dec -> 4 Jan); the book has
    # a valid candidate, so only the pause can suppress the placement.
    grid = [ts('2025.12.30 00:05:00'), ts('2025.12.31 00:05:00')]
    clock = ReviewClock({t: t for t in grid})
    openings = {t: 4600 for t in grid}
    spreads = {t: 10 for t in grid}
    actions = s.plan(book, clock, grid, openings, {}, spreads, 0, 10 ** 12)
    assert actions == []


def test_friday_late_session_blocks_placement():
    book = _book({8: 4000})
    grid = [ts('2026.06.05 22:00:00')]        # a Friday at 22:00
    clock = ReviewClock({t: t for t in grid})
    openings = {t: 4600 for t in grid}
    spreads = {t: 10 for t in grid}
    assert s.plan(book, clock, grid, openings, {}, spreads, 0, 10 ** 12) == []
