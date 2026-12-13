from decimal import Decimal as D

import pytest

from research.ea_analysis.scraper_gold import admission_audit as a


def _event(i, kind, **data):
    return dict(seq=i, time='2026.06.01 01:00:00', kind=kind, data={'sym': 'GOLD.pro', **data})


def _deal(i, ticket, order, side, lot, px):
    return _event(i, 'deal', deal=ticket, order=order, side=side, lot=lot, px=px)


def _html(deal, direction, profit='0.00'):
    d = deal['data']
    return {'Time': deal['time'], 'Deal': str(d['deal']), 'Order': str(d['order']), 'Type': d['side'],
            'Symbol': 'GOLD.pro', 'Direction': direction, 'Price': str(d['px']),
            'Volume': str(d['lot']), 'Profit': profit, 'Swap': '0.00', 'Commission': '0.00'}


def test_release_occurs_at_confirmed_exit_not_market_close_request():
    pose = _event(1, 'place_stop', side='sell', lot='.1', px=4000, sl=4009, tp=3987)
    order = {'ticket': '2', 'engine': 'Scrap C'}
    entry = _deal(3, 2, 2, 'sell', '.1', 4000)
    exit_ = _deal(5, 3, 3, 'buy', '.1', 3990)
    events = [pose, _event(2, 'trigger', ticket=2), entry,
              _event(4, 'market_close', ticket=2, side='buy', lot='.1'), exit_]
    deals = [dict(Type='balance', Balance='10000'), _html(entry, 'in'), _html(exit_, 'out', '100.00')]
    states, final = a.replay_book(events, [(pose, order)], deals)
    assert not states[3].positions and not states[3].pending  # snapshot before entry deal
    assert list(states[4].positions) == [2] and not states[4].pending
    assert list(states[5].positions) == [2] and states[5].balance == D('10000')
    assert not final.positions and final.balance == D('10100')


def test_unmatched_exit_is_not_attributed_by_price_or_volume():
    exit_ = _deal(1, 2, 3, 'buy', '.1', 3990)
    with pytest.raises(ValueError, match='sortie'):
        a.replay_book([exit_], [], [dict(Type='balance', Balance='10000'), _html(exit_, 'out')])


def test_total_and_directional_budget_disagree_in_hedged_book():
    pending = {1: a.Pending('B', 'buy', 440000, D('.3')),
               2: a.Pending('C', 'sell', 420000, D('.1'))}
    s = a.State(D('10000'), pending, {})
    assert a.requirements(s, 'sell', 410000, D('.1')) == (D('10750'), D('6600'))


def test_scope_of_refusal_interval_is_explicit():
    s = a.State(D('10000'), {1: a.Pending('B', 'buy', 400000, D('.4'))}, {})
    assert a.refusal_bounds(s, 'sell', D('.1'), D('10000')) == (D('4000'), D('20000'))


@pytest.mark.parametrize(('stamp', 'reason'), [
    ('2025.12.17 23:59:59', None), ('2025.12.18 00:00:00', 'year_end'),
    ('2026.01.04 23:59:59', 'year_end'), ('2026.01.05 00:00:00', None),
    ('2026.06.05 22:00:00', 'friday_22'), ('2026.06.05 21:59:59', None),
    ('2026.06.08 22:00:00', None),
])
def test_calendar_masks_use_broker_calendar_without_native_output(stamp, reason):
    assert a.calendar_mask(a.ts(stamp)) == reason


def test_cross_run_diagnosis_does_not_choose_a_same_second_ordering():
    s = a.State(D('10000'), {1: a.Pending('C', 'sell', 420000, D('.1'))}, {})
    empty = a.State(D('10000'), {}, {})
    assert a.compare_admission_states(s, empty, 410000) == 'intra_second'
    assert a.compare_admission_states(s, s, 410000) == 'occupied'
    assert a.compare_admission_states(empty, empty, 410000) == 'free'


@pytest.mark.parametrize(('engine', 'side', 'left', 'right'), [('B', 1, 13, 0), ('D', -1, 26, 20)])
def test_conditional_price_uses_causal_branch_window_at_its_boundary(engine, side, left, right):
    from research.ea_analysis.scraper_gold import rank_audit as r

    # A more extreme bar lies exactly one bar outside the left window. If the
    # implementation wrongly includes that bar, the expected pivot is missing.
    signed = [12000] + [10000] * left + [11000] + [10800] * right
    bars = [(value if side == 1 else 14000, 9000 if side == 1 else 24000 - value, i * 3600)
            for i, value in enumerate(signed)]
    now = len(bars) * 3600
    price = r.conditional_prices(bars)[engine, 'buy' if side == 1 else 'sell']
    assert price.ranked(now, side, 100, 10500 if side == 1 else 13500)[0] == (10900 if side == 1 else 13100)
