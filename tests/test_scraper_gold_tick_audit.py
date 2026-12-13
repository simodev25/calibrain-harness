from research.ea_analysis.scraper_gold import native_trace, tick_audit as a


def test_ohlc_tape_orders_extremes_and_keeps_the_spread_on_ask_only():
    assert a.nodes((60, 1000, 1020, 980, 1010, 3, 9)) == (
        (60, 1000, 1003), (80, 980, 983), (100, 1020, 1023), (119, 1010, 1013),
    )
    assert a.nodes((60, 1000, 1020, 980, 990, 3, 9))[1:3] == ((80, 1020, 1023), (100, 980, 983))


def test_non_observed_ohlc_timestamps_are_not_interpolated():
    rates = {60: (60, 1000, 1020, 980, 1010, 3, 9)}
    assert a.quote_at(rates, 101) is None
    assert a.quote_at(rates, 100) == (1020, 1023)
    assert a.quote_at(rates, 120) is None


def test_equal_open_and_close_deliver_high_before_low():
    doji = (60, 1000, 1020, 980, 1000, 3, 9)
    assert a.nodes(doji, previous_rising=True)[1:3] == ((80, 1020, 1023), (100, 980, 983))
    assert a.nodes(doji, previous_rising=False)[1:3] == ((80, 980, 983), (100, 1020, 1023))


def test_stop_distance_respects_executable_side():
    assert a.stop_distance('buy', 900, (1000, 1004)) == 100
    assert a.stop_distance('sell', 1100, (1000, 1004)) == 96


def test_candidate_waits_for_profit_and_minimum_improvement():
    assert a.trailing_candidate('buy', 1000, 960, (1030, 1033), 50, 110, 15) is None
    assert a.trailing_candidate('buy', 1000, 960, (1050, 1053), 50, 110, 15) is None
    assert a.trailing_candidate('buy', 1000, 960, (1085, 1088), 50, 110, 15) == 975
    assert a.trailing_candidate('sell', 1000, 1040, (910, 913), 50, 110, 15) == 1023


def test_not_modifying_at_dominating_thresholds_refutes_monotone_rule():
    points = [(50, 30, True), (49, 75, False), (60, 30, False), (100, 29, False)]
    assert a.threshold_evidence(points) == {
        'min_gain': 50, 'min_step': 30, 'observed_edits': 1, 'forced_unobserved_edits': 1,
    }


def test_capture_keeps_failed_cancel_distinct_from_an_actual_release():
    text = ('Core 01\t2025.03.09 23:05:00   failed cancel order #355 sell stop 0.097 '
            'GOLD.pro at 2899.20 sl: 2904.45 tp: 2886.20 [Market closed]\n')
    events = native_trace.parse_report(text, extended=True)['events']
    assert len(events) == 1 and events[0].kind == 'cancel_failed'
    assert events[0].data['ticket'] == 355 and events[0].data['reason'] == 'Market closed'


def test_threshold_ranges_separate_equal_features_and_pick_no_arbitrary_threshold():
    pts = [(3, 5, True), (0, 9, False), (2, 4, False), (4, 2, False)]
    assert a.threshold_ranges(pts) == [(1, 5, 5), (2, 5, 5), (3, 3, 5)]
    assert a.threshold_ranges(pts + [(3, 5, False)]) == []


def test_priority_compares_only_contests_with_distinct_source_orders():
    result = a.priority_scores([(9, 'C', [(7, 'B')]), (65, 'B', [(64, 'C')]), (8, 'A', [])])
    assert result == {'contests': 2, 'oldest': 0, 'newest': 2, 'engine_order': 1, 'reverse_engine_order': 1}


def test_crossing_is_directional_and_excludes_order_placement_tick():
    ticks = [(0, 1000, 1005), (20, 1001, 1006), (40, 990, 995)]
    assert a.first_crossing(ticks, 0, 3, 1005, 'buy') == 20
    assert a.first_crossing(ticks, 0, 3, 995, 'sell') == 40
    assert a.first_crossing(ticks, 0, 2, 995, 'sell') is None


def test_exit_tests_existing_stop_before_applying_the_edit_of_the_same_tick():
    ticks = [(0, 1000, 1002), (20, 1003, 1005), (40, 995, 997)]
    assert a.bracket_exit(ticks, 'buy', 0, 980, 1040, [(20, 996)]) == (40, 'sl_trigger', 996)
    assert a.bracket_exit(ticks, 'sell', 0, 1001, 996, []) == (20, 'sl_trigger', 1001)


def test_virtual_arms_only_when_fill_tick_already_touches_tp():
    ticks = [(0, 1050, 1052), (20, 1030, 1032), (40, 1010, 1012)]
    assert a.virtual_return(ticks, 'buy', 0, 950, 1040, 15) == (20, 1030)
    assert a.virtual_return(ticks, 'buy', 0, 950, 1060, 15) is None
    assert a.virtual_return(ticks, 'buy', 0, 1035, 1040, 15) is None  # native SL first
