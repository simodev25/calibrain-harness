import pytest

from research.ea_analysis.scraper_gold import analyze_levels5 as legacy
from research.ea_analysis.scraper_gold import compare_trace, native_trace, rank_audit as audit


def test_unconfirmed_pivot_cannot_change_with_a_future_bar():
    prefix = [(10100, 9900, 0), (11000, 10000, 3600)]
    low_future = prefix + [(10600, 10000, 7200)]
    high_future = prefix + [(12000, 10000, 7200)]
    assert legacy.H1Book(low_future, 1).nearest_level(
        '1970.01.01 02:00:00', 'buy', 1, 100) == 109
    assert legacy.H1Book(high_future, 1).nearest_level(
        '1970.01.01 02:00:00', 'buy', 1, 100) is None
    assert audit.PivotBook(low_future, 1).ranked(7200, 1, 100, 10000) == []
    assert audit.PivotBook(high_future, 1).ranked(7200, 1, 100, 10000) == []
    assert audit.PivotBook(low_future, 1).ranked(10800, 1, 100, 10000) == [10900]


def test_projected_touch_after_confirmation_does_not_invalidate_raw_anchor():
    bars = [(10100, 9800, 0), (10400, 9300, 3600),
            (10100, 9500, 7200), (10000, 9370, 10800)]
    book = audit.PivotBook(bars, 1)
    assert book.ranked(14400, -1, 100, 10000) == [9400]
    assert book.ranked(14400, -1, 100, 10000, touch=True) == []


def test_level_ranks_do_not_count_identical_prices_twice():
    bars = [(10100, 9900, 0), (11000, 10000, 3600), (10600, 10000, 7200),
            (11000, 10000, 10800), (10600, 10000, 14400)]
    assert audit.PivotBook(bars, 1).ranked(18000, 1, 100, 10000) == [10900]


def test_current_hour_prefix_does_not_use_the_current_minutes_range():
    rows = [(3600, 10000, 10100, 9900, 10050), (3660, 10000, 10500, 9100, 10000),
            (3720, 10000, 10010, 9990, 10010), (7200, 10000, 10050, 9900, 10010)]
    assert audit.open_hour_prefixes(rows) == {
        3600: (None, None), 3660: (10100, 9900), 3720: (10500, 9100),
        7200: (None, None),
    }


@pytest.mark.parametrize(('side', 'quote', 'past', 'expected'), [
    (1, 100, (108, 91), [108]),
    (1, 100, (111, 91), []),
    (-1, 100, (108, 92), [92]),
    (-1, 100, (108, 89), []),
])
def test_closed_minutes_invalidate_anchor_not_its_projected_level(side, quote, past, expected):
    bars = [(101, 99, 0), (110, 90, 3600), (105, 95, 7200)]
    assert audit.PivotBook(bars, 1).ranked(
        10800, side, 2, quote, current_hour=past,
    ) == expected


def test_native_join_refuses_ambiguous_signatures():
    event = {'kind': 'place_stop', 'time': '2026.06.01 00:05:00',
             'data': {'side': 'buy', 'px': 4591.38, 'sl': 4581.88, 'tp': 4616.38}}
    order = {'open': event['time'], 'type': 'buy stop', 'price': '4591.38',
             'sl': '4581.88', 'tp': '4616.38', 'ticket': '3'}
    with pytest.raises(ValueError, match='ambigu'):
        audit.reconcile([event, event], [order, dict(order, ticket='4')])


def test_native_join_checks_end_by_ticket_and_time():
    event = {'kind': 'place_stop', 'time': '2026.06.01 00:05:00',
             'data': {'side': 'buy', 'px': 4591.38, 'sl': 4581.88, 'tp': 4616.38}}
    order = {'open': event['time'], 'type': 'buy stop', 'price': '4591.38',
             'sl': '4581.88', 'tp': '4616.38', 'ticket': '3',
             'close': '2026.06.01 15:15:00', 'state': 'canceled'}
    terminal = {'kind': 'cancel', 'time': order['close'],
                'data': {'ticket': 3, 'px': 4591.38, 'side': 'buy'}}
    assert audit.reconcile([event, terminal], [order]) == [(event, order)]
    with pytest.raises(ValueError, match='ticket'):
        audit.reconcile([event, dict(terminal, time=event['time'])], [order])

    earlier = '2026.06.01 00:00:00'
    with pytest.raises(ValueError, match='avant'):
        audit.reconcile([event, dict(terminal, time=earlier)], [dict(order, close=earlier)])


def test_clock_variants_disagree_after_a_gap_in_price_data():
    opens = {300: 100, 900: 100, 3600: 100, 4500: 100}
    clock = audit.ReviewClock(opens)
    assert clock.deadlines(300, minutes=30) == (3600, 3600)
    assert clock.deadlines(900, minutes=30) == (3600, 4500)
    assert clock.deadlines(3600, minutes=30) == (None, None)


def test_hourly_reviews_do_not_use_unobserved_market_minutes():
    clock = audit.ReviewClock({300: 100, 900: 100, 3900: 100, 7200: 100})
    assert list(clock.hourly_reviews(300, 7199)) == [3900]
    assert list(clock.hourly_reviews(300, 7200)) == [3900, 7200]
    assert list(clock.hourly_reviews(300, 3899)) == []


def test_aligned_hourly_review_uses_next_m15_without_crossing_hour():
    clock = audit.ReviewClock({300: 100, 3900: 100, 4500: 100, 10500: 100, 10800: 100})
    assert list(clock.hourly_reviews(300, 10800, align_m15=True)) == [4500, 10800]


def _cancel(time='2026.06.01 01:00:00', price=4500):
    return {'kind': 'cancel', 'time': time, 'data': {'side': 'buy', 'px': price, 'lot': '.1'}}


def test_trace_comparison_detects_clock_shift():
    code, report = compare_trace.compare([_cancel()], [_cancel('2026.06.01 01:00:01')])
    assert code == 1 and report['first_divergence']['index'] == 0


def test_trace_comparison_checks_order_even_when_multiset_is_equal():
    a, b = _cancel(price=4500), _cancel(price=4600)
    code, report = compare_trace.compare([a, b], [b, a])
    assert code == 1 and report['first_divergence']['index'] == 0


def test_trace_comparison_refuses_missing_contract_field_even_on_both_sides():
    broken = _cancel()
    del broken['data']['lot']
    assert compare_trace.compare([broken], [broken])[0] == 2


def test_trace_comparison_rejects_two_identically_inverted_traces():
    trace = [_cancel('2026.06.01 01:00:01'), _cancel()]
    assert compare_trace.compare(trace, trace)[0] == 2


def test_trace_comparison_checks_seq_at_same_market_second():
    trace = [dict(_cancel(), seq=2), dict(_cancel(), seq=1)]
    assert compare_trace.compare(trace, trace)[0] == 2


def test_extended_capture_keeps_market_close_request_separate_from_its_deal():
    text = ('Core 01\t2026.11.25 12:58:59   market buy 0.201 GOLD.pro, close #1053 '
            '(3493.81 / 3493.82 / 3493.81)\n'
            'Core 01\t2026.11.25 12:58:59   deal #520 buy 0.201 GOLD.pro at 3493.82 '
            'done (based on order #1056)\n')
    events = native_trace.parse_report(text, extended=True)['events']
    assert [e.kind for e in events] == ['market_close', 'deal']
    assert events[0].data['ticket'] == 1053 and events[0].data['lot'] == .201
    assert events[1].data['order'] == 1056


def test_extended_margin_refusal_does_not_invent_order_price():
    text = ('Core 01\t2026.06.01 01:15:00   EdgeLab Scraper Gold MT5 v3.9 | Scrap B BuyStop '
            '| insufficient free margin to cover this and existing pending orders '
            '| retcode=10019 error=0 freeMargin=10000.00\n')
    event, = native_trace.parse_report(text, extended=True)['events']
    assert event.kind == 'margin_refused'
    assert event.data == {'engine': 'B', 'side': 'buy', 'retcode': 10019,
                          'error': 0, 'free_margin': 10000.0}


def test_extended_margin_refusal_keeps_journal_suppression_without_inventing_events():
    text = ('Core 01\t2026.06.01 01:15:00   EdgeLab Scraper Gold MT5 v3.9 | Scrap B SellStop '
            '| insufficient free margin to cover this and existing pending orders '
            '| retcode=10019 error=0 freeMargin=10000.00 | 42 similar messages suppressed\n')
    report = native_trace.parse_report(text, extended=True)
    event, = report['events']
    assert report['counts'] == {'margin_refused': 1}
    assert event.data == {'engine': 'B', 'side': 'sell', 'retcode': 10019, 'error': 0,
                          'free_margin': 10000.0, 'similar_messages_suppressed': 42}


def test_strict_comparison_detects_a_changed_suppression_count():
    from research.ea_analysis.scraper_gold.compare_trace import compare

    data = {'engine': 'B', 'side': 'sell', 'retcode': 10019, 'error': 0, 'free_margin': 10000.0}
    message = {'time': '2026.06.01 01:15:00', 'kind': 'margin_refused'}
    reference = {**message, 'data': {**data, 'similar_messages_suppressed': 42}}
    candidate = {**message, 'data': {**data, 'similar_messages_suppressed': 41}}
    code, detail = compare([reference], [candidate])
    assert code == 1 and detail['first_divergence']['index'] == 0
