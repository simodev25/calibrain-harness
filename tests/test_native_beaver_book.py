from datetime import datetime as dt

import pytest


def order(ticket, price, opened, ended, state='canceled', side='buy'):
    sign = 1 if side == 'buy' else -1
    return ('Orders', [opened, str(ticket), 'GOLD.pro', side + ' stop',
                       '0.2 / 0.2' if state == 'filled' else '0.2 / 0',
                       str(price), str(price - 3 * sign), str(price + 10 * sign), ended, state, ''])


T = '2021.12.31 12:00:00'
U = '2021.12.31 12:05:00'
V = '2021.12.31 12:10:00'
W = '2022.01.01 12:00:00'


def test_ticket_join_respects_signature_and_reports_only_observed_reasons():
    from research.ea_analysis.beaver.native_book import from_records, reconcile

    rows = [order(i, 100, T, U, state) for i, state in
            [(2, 'canceled'), (3, 'canceled'), (4, 'filled'), (5, 'canceled'), (6, 'canceled')]]
    other = order(7, 100, T, U)
    other[1][6] = '98.00'  # different signature; same placement time, side and price
    rows += [other, ('Deals', [U, '14', 'GOLD.pro', 'buy', 'in', '.2', '100.01', '4', '0', '0', '0', '0', ''])]
    ea = 'Gold Beaver (GOLD.pro,M15)'
    events = [('Tester', '  Mode=38')] + [('Trade', T + '   buy stop 0.2 GOLD.pro at 100 sl: 97 tp: 110 (90 / 91 / 90)')] * 5
    events += [('Trades', T + '   failed buy stop 0.2 GOLD.pro at 100 sl: 97 tp: 110 [Volume limit reached]'),
               ('Trade', U + '   order canceled [#2 buy stop 0.2 GOLD.pro at 100]'),
               (ea, U + "   [Margin] pending #2 removed - free margin 10910.95 cannot carry this chart's buy orders (10527.12)"),
               ('Trade', U + '   order canceled [#3 buy stop 0.2 GOLD.pro at 100]'),
               ('Trade', U + '   order [#4 buy stop 0.2 GOLD.pro at 100] triggered'),
               ('Trade', U + '   order expired [#5 buy stop 0.2 GOLD.pro at 100]'),
               ('Trade', U + '   order canceled due end of test [#6 buy stop 0.2 GOLD.pro at 100]')]

    def joined(events):
        tickets = from_records(rows)
        reconcile(tickets, ((i, *event) for i, event in enumerate(events, 1)))
        return tickets

    tickets = joined(events)
    assert sorted(tickets) == [2, 3, 4, 5, 6]
    assert [(t.status, t.reason) for t in tickets.values()] == [
        ('canceled', 'free_margin'), ('canceled', 'unspecified'), ('filled', 'stop_trigger'),
        ('expired', 'explicit_expiry'), ('canceled', 'end_of_test')]
    assert tickets[4].deal == 14
    with pytest.raises(ValueError):
        joined(events[:2] + events[3:])  # one missing anonymous accepted request
    with pytest.raises(ValueError):
        joined(events[:-1])  # no terminal for ticket 6
    with pytest.raises(ValueError):
        joined(events + [(ea, V + "   [Margin] pending #3 removed - free margin 300 cannot carry this chart's buy orders (400)")])


def test_book_counts_positive_overlap_not_touching_and_separates_price_from_ticket_slots():
    from research.ea_analysis.beaver.native_book import from_records, window

    rows = [order(8, 100, T, U), order(9, 100, T, V), order(10, 100, U, V),
            order(11, 101, U, V), order(12, 100, U, V, side='sell')]
    tickets = from_records(rows)
    for t in tickets.values():
        t.status, t.reason = 'canceled', 'unspecified'
    s, links = window(tickets, dt(2021, 12, 31), dt(2022, 1, 1))
    assert links[9]['overlaps'] == [8]
    assert links[10]['overlaps'] == [9]  # #8 ends exactly when #10 begins
    assert links[12]['overlaps'] == []
    book = s['book']['buy']
    assert book['placement_seconds']['distinct_prices']['median'] == 1.5
    assert book['placement_seconds']['distinct_prices']['max'] == 2
    assert book['placement_seconds']['tickets']['max'] == 3
    assert book['max_tickets_at_one_price'] == 2
    assert book['wall_clock_distinct_prices']['median'] == 0  # includes idle wall time
    assert (book['same_open_second_pairs'], book['older_live_pairs']) == (1, 1)


def test_cutoff_censors_outcome_and_future_repost_but_retains_next_window_carry_in():
    from research.ea_analysis.beaver.native_book import from_records, window

    rows = [order(1, 100, T, U), order(2, 101, U, W), order(3, 100, W, '2022.01.01 12:05:00')]
    tickets = from_records(rows)
    for i, t in tickets.items():
        t.status, t.reason = 'canceled', 'unspecified'
        t.placement_lines, t.terminal_line = [i * 2], i * 2 + 1
    train, links = window(tickets, dt(2018, 1, 1), dt(2022, 1, 1))
    assert train['placed'] == 2 and train['still_pending_at_cutoff'] == [2]
    assert train['outcomes']['canceled'] == 1
    assert links[1]['next_side'] == [0, [2], 'all_after_terminal']
    assert links[1]['next_price'] is None
    after, _ = window(tickets, dt(2022, 1, 1), dt(2025, 12, 31))
    assert after['carry_in'] == [2]
    assert after['book']['buy']['wall_clock_distinct_prices']['histogram']['1'] == 12 * 3600 + 300
