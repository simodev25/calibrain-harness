from research.ea_analysis.scraper_gold import scheduler
from research.ea_analysis.scraper_gold.rank_audit import PivotBook, ts

HOUR = 3600
BASE = ts('2026.06.01 00:00:00')
OPEN = BASE + 16 * HOUR


def _book(start=BASE, *, closer=False):
    lows = {8: 4000, **({20: 4200} if closer else {})}
    return PivotBook([(5500, lows.get(i, 5500), start + i * HOUR) for i in range(40)], 7, 5)


def _run(ticks, *, book=None):
    return scheduler.replay_c_sell(book or _book(), {}, ticks, balance_cents=1_000_000)


def test_fill_keeps_branch_busy_until_exit_and_next_pose_uses_new_balance():
    result = _run([(OPEN, 4500, 4502), (OPEN + 20, 4240, 4242),
                   (OPEN + 900, 4500, 4502), (OPEN + 920, 5150, 5152),
                   (OPEN + 1800, 4500, 4502), (OPEN + 1859, 4500, 4502)])
    assert [e[:5] for e in result.events] == [
        (OPEN, 'place_stop', 1, 4250, 100),
        (OPEN + 20, 'trigger', 1, 4250, 100),
        (OPEN + 20, 'deal_in', 1, 4250, 100),
        (OPEN + 920, 'sl_trigger', 1, 5150, 100),
        (OPEN + 920, 'deal_out', 1, 5150, 100),
        (OPEN + 1800, 'place_stop', 2, 4250, 99),
        (OPEN + 1859, 'cancel_eot', 2, 4250, 99),
    ]
    assert result.balance_cents == 991000


def test_hourly_renewal_keeps_the_order_while_spread_is_too_wide():
    review = BASE + 26 * HOUR
    result = _run([(OPEN, 4600, 4602), (review, 4600, 4681), (review + 900, 4600, 4681),
                   (review + 1800, 4600, 4680)], book=_book(closer=True))
    assert [e[:5] for e in result.events] == [
        (OPEN, 'place_stop', 1, 4250, 100),
        (review + 1800, 'cancel', 1, 4250, 100),
        (review + 1800, 'place_stop', 2, 4450, 100),
        (review + 1800, 'cancel_eot', 2, 4450, 100),
    ]


def test_expiry_cancels_at_high_spread_and_same_price_can_be_placed_later():
    due = OPEN + 15 * HOUR
    result = _run([(OPEN, 4500, 4502), (due, 4500, 4755), (due + 900, 4500, 4580)])
    assert [e[:5] for e in result.events] == [
        (OPEN, 'place_stop', 1, 4250, 100),
        (due, 'cancel', 1, 4250, 100),
        (due + 900, 'place_stop', 2, 4250, 100),
        (due + 900, 'cancel_eot', 2, 4250, 100),
    ]


def test_future_tick_cannot_make_the_current_review_pass_its_spread_gate():
    retry = OPEN + 900
    prefix = [(OPEN, 4500, 4581)]
    risk_on = _run([*prefix, (retry, 4500, 4580)])
    risk_off = _run([*prefix, (retry, 4500, 4581)])
    assert [e for e in risk_on.events if e.time <= OPEN] == []
    assert [e for e in risk_off.events if e.time <= OPEN] == []
    assert risk_on.events[0][:5] == (retry, 'place_stop', 1, 4250, 100)
    assert risk_off.events == []


def test_fill_tick_can_update_stop_but_cannot_immediately_execute_that_stop():
    result = _run([(OPEN, 4500, 4502), (OPEN + 20, 4150, 4152),
                   (OPEN + 40, 4280, 4282)])
    assert [e[:5] for e in result.events] == [
        (OPEN, 'place_stop', 1, 4250, 100),
        (OPEN + 20, 'trigger', 1, 4250, 100),
        (OPEN + 20, 'deal_in', 1, 4250, 100),
        (OPEN + 20, 'modify', 1, 4250, 100),
        (OPEN + 40, 'sl_trigger', 1, 4272, 100),
        (OPEN + 40, 'deal_out', 1, 4272, 100),
    ]
    assert result.events[3].sl == 4272


def test_friday_cleanup_cannot_cancel_and_replace_at_same_tick():
    start = ts('2026.06.05 00:00:00')
    initial = start + 16 * HOUR
    sweep = start + 22 * HOUR
    result = _run([(initial, 4500, 4502), (sweep, 4500, 4502)], book=_book(start))
    assert [e[:5] for e in result.events] == [
        (initial, 'place_stop', 1, 4250, 100),
        (sweep, 'cancel', 1, 4250, 100),
    ]


def test_c_sell_skips_raw_pivot_at_40_c_then_offsets_next_eligible_pivot():
    lows = {8: 3000, 20: 4000}
    book = PivotBook([(5500, lows.get(i, 5500), BASE + i * HOUR) for i in range(40)], 7, 5)
    t = BASE + 30 * HOUR
    result = _run([(t, 4040, 4056)], book=book)
    assert [e[:5] for e in result.events] == [
        (t, 'place_stop', 1, 3250, 100), (t, 'cancel_eot', 1, 3250, 100),
    ]


def test_c_sell_keeps_raw_pivot_at_41_c_and_never_falls_back_after_offset():
    lows = {8: 3000, 20: 4000}
    book = PivotBook([(5500, lows.get(i, 5500), BASE + i * HOUR) for i in range(40)], 7, 5)
    t = BASE + 30 * HOUR
    assert _run([(t, 4041, 4057)], book=book).events == []


def test_c_buy_hourly_replacement_moves_the_stop_down_toward_ask():
    highs = {8: 5000, 20: 4800}
    book = PivotBook([(highs.get(i, 4200), 3000, BASE + i * HOUR) for i in range(40)], 7, 5)
    review = BASE + 26 * HOUR
    result = scheduler.replay_c_buy(book, {}, [(OPEN, 4350, 4352), (review, 4350, 4352)], balance_cents=1_000_000)
    assert [e[:7] for e in result.events] == [
        (OPEN, 'place_stop', 1, 4610, 100, 3660, 7110),
        (review, 'cancel', 1, 4610, 100, None, None),
        (review, 'place_stop', 2, 4410, 100, 3460, 6910),
        (review, 'cancel_eot', 2, 4410, 100, None, None),
    ]


def test_c_buy_fills_on_ask_and_closes_on_bid_before_resizing():
    book = PivotBook([(5000 if i == 8 else 4200, 3000, BASE + i * HOUR) for i in range(40)], 7, 5)
    result = scheduler.replay_c_buy(book, {}, [(OPEN, 4350, 4352), (OPEN + 20, 4609, 4611),
                                             (OPEN + 40, 3660, 3662), (OPEN + 900, 4350, 4352)],
                                    balance_cents=1_000_000)
    assert [(e.time,e.kind,e.price,e.lot_steps) for e in result.events[:6]] == [
        (OPEN, 'place_stop', 4610, 100),
        (OPEN + 20, 'trigger', 4610, 100), (OPEN + 20, 'deal_in', 4610, 100),
        (OPEN + 40, 'sl_trigger', 3660, 100), (OPEN + 40, 'deal_out', 3660, 100),
        (OPEN + 900, 'place_stop', 4610, 99),
    ]
    assert result.balance_cents == 990_500


def test_c_buy_age_uses_199_closed_bar_distance_not_200_or_wall_hours():
    # Synthetic quoted hours, with one missing hour between pivot and decision.
    pivot_at = BASE + 8 * HOUR
    starts = [BASE + i * HOUR for i in range(210) if i != 40]
    book = PivotBook([(5000 if t == pivot_at else 4200, 3000, t) for t in starts], 7, 5)
    decision_199 = BASE + 209 * HOUR
    decision_200 = BASE + 210 * HOUR
    included = scheduler.replay_c_buy(book, {}, [(decision_199, 4350, 4352)], balance_cents=1_000_000)
    excluded = scheduler.replay_c_buy(book, {}, [(decision_200, 4350, 4352)], balance_cents=1_000_000)
    assert [e[:5] for e in included.events] == [
        (decision_199, 'place_stop', 1, 4610, 100), (decision_199, 'cancel_eot', 1, 4610, 100),
    ]
    assert excluded.events == []


def test_c_sell_at_same_time_accepts_199_quoted_bars_but_not_200():
    pivot_at = BASE + 8 * HOUR
    decision = BASE + 209 * HOUR
    feed = [(5500, 4000 if t == pivot_at else 5500, t)
            for t in range(BASE, decision, HOUR)]
    # Restore a single quoted hour between the pivot and the unchanged tick.
    book_at_199 = PivotBook([row for row in feed if row[2] != BASE + 40 * HOUR], 7, 5)
    book_at_200 = PivotBook(feed, 7, 5)
    tick = [(decision, 4500, 4502)]
    assert [e[:5] for e in _run(tick, book=book_at_199).events] == [
        (decision, 'place_stop', 1, 4250, 100), (decision, 'cancel_eot', 1, 4250, 100),
    ]
    assert _run(tick, book=book_at_200).events == []


def test_c_book_uses_shared_cash_from_both_sides_to_size_the_next_orders():
    book = PivotBook([(5000 if i == 8 else 4300, 4000 if i == 8 else 4200, BASE + i * HOUR)
                      for i in range(40)], 7, 5)
    ticks = [(OPEN, 4500, 4502), (OPEN + 20, 4609, 4611), (OPEN + 40, 3005, 3007),
             (OPEN + 60, 3128, 3130), (OPEN + 900, 4500, 4502)]
    result = scheduler.replay_c_both(book, {}, ticks, balance_cents=1_000_000)
    assert [(e.kind,e.order_ref,e.price,e.lot_steps) for e in result.events if e.kind in ('place_stop','deal_out')] == [
        ('place_stop', 1, 4610, 100), ('place_stop', 2, 4250, 100),
        ('deal_out', 1, 3660, 100), ('deal_out', 2, 3127, 100),
        ('place_stop', 3, 4610, 100), ('place_stop', 4, 4250, 100),
    ]
    assert result.balance_cents == 1_001_730
    assert result.unclosed_positions == ()


def test_c_book_cancels_both_expiries_before_either_replacement():
    book = PivotBook([(5000 if i == 8 else 4300, 4000 if i == 8 else 4200, BASE + i * HOUR)
                      for i in range(40)], 7, 5)
    expiry = OPEN + 15 * HOUR
    result = scheduler.replay_c_both(book, {}, [(OPEN, 4500, 4502), (expiry, 4500, 4502)],
                                     balance_cents=1_000_000)
    assert [(e.kind,e.order_ref) for e in result.events if e.time == expiry] == [
        ('cancel', 1), ('cancel', 2), ('place_stop', 3), ('place_stop', 4),
        ('cancel_eot', 3), ('cancel_eot', 4),
    ]


def test_c_book_renewals_remain_inline_after_the_other_side_placement():
    highs = {8: 5200, 20: 5000}
    lows = {8: 4000, 20: 4200}
    book = PivotBook([(highs.get(i, 4700), lows.get(i, 4500), BASE + i * HOUR) for i in range(40)], 7, 5)
    review = BASE + 26 * HOUR
    result = scheduler.replay_c_both(book, {}, [(OPEN, 4350, 4352), (review, 4500, 4502)],
                                     balance_cents=1_000_000)
    assert [(e.kind,e.order_ref) for e in result.events if e.time == review and e.kind != 'cancel_eot'] == [
        ('cancel', 1), ('place_stop', 3), ('cancel', 2), ('place_stop', 4),
    ]
