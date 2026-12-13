from research.ea_analysis.scraper_gold import position_replay as r


def test_simultaneous_protective_exits_use_order_creation_not_fill_sequence():
    x = r.Entry(1, 'C', 'buy', 2000, 1900, 2400)
    y = r.Entry(2, 'D', 'buy', 2000, 1890, 2400)
    result = r.simulate_positions([(1, 2000, 2001), (2, 2000, 2001), (3, 1850, 1851)],
                                  {1: [y], 2: [x]}, {}, order_policy='placement')
    assert list(result) == [(3, 'sl_trigger', 1, 1900), (3, 'sl_trigger', 2, 1890)]


def test_position_replay_recomputes_edits_before_later_exit():
    x = r.Entry(1, 'C', 'buy', 2000, 1900, 2400)
    ticks = [(1, 2000, 2002), (2, 2110, 2112), (3, 1900, 1902)]
    assert list(r.simulate_positions(ticks, {1: [x]}, {}, order_policy='placement')) == [
        (2, 'modify', 1, 1976), (3, 'sl_trigger', 1, 1976),
    ]


def test_session_reopening_treats_an_order_placed_yesterday_as_carried_over():
    x = r.Entry(1, 'B', 'sell', 2000, 2200, 1800, placed_at=100)
    y = r.Entry(2, 'B', 'sell', 2000, 2200, 1800, placed_at=86700)
    assert list(r.simulate_positions([(86700, 1997, 2000)], {86700: [x, y]}, {},
                                    order_policy='placement', session_policy='carry')) == [
        (86700, 'market_close', 1, 2000),
    ]


def test_intent_replay_does_not_fill_on_placement_tick_and_cancels_before_same_tick():
    x = r.Entry(1, 'C', 'buy', 2000, 1900, 2400)
    y = r.Entry(2, 'D', 'buy', 2000, 1890, 2400)
    ticks = [(1, 1999, 2001), (2, 1998, 2001), (3, 1850, 1851)]
    assert list(r.simulate_positions(ticks, {}, {}, order_policy='placement',
                                    placements={1: [x, y]}, cancellations={2: [2]})) == [
        (2, 'fill', 1, 2000), (3, 'sl_trigger', 1, 1900),
    ]


def test_predicted_cancel_does_not_release_an_already_filled_ticket():
    x = r.Entry(1, 'C', 'sell', 2000, 2100, 1900)
    ticks = [(1, 2002, 2004), (2, 1999, 2001), (3, 1997, 1999), (4, 2101, 2103)]
    assert list(r.simulate_positions(ticks, {}, {}, order_policy='placement', placements={1: [x]},
                                    predicted_cancels={3: [1]}, record_cancels=True)) == [
        (2, 'fill', 1, 2000), (4, 'sl_trigger', 1, 2100),
    ]


def test_session_close_is_reported_before_deferred_pending_cancellation():
    b = r.Entry(1, 'B', 'buy', 2000, 1900, 2400)
    c = r.Entry(2, 'C', 'sell', 1800, 1900, 1500)
    ticks = [(299, 2000, 2002), (300, 2000, 2002)]
    assert list(r.simulate_positions(ticks, {299: [b]}, {}, order_policy='placement',
                                    session_policy='simple', placements={299: [c]},
                                    predicted_cancels={300: [2]}, record_cancels=True,
                                    deferred_cancel_record=True)) == [
        (300, 'market_close', 1, 2000), (300, 'cancel', 2, 1800),
    ]
