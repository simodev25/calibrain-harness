from dataclasses import replace
from datetime import datetime

import pytest

from ctb.market.economic_calendar import parse_weekly
from ctb.portfolio_observer.ledger import ClosedTrade, HistoryCoverage, Issue, Ledger, parse_registry
from ctb.portfolio_observer.policy import evaluate
from test_portfolio_observer_ledger import config


def ms(date):
    return int(datetime.fromisoformat(date).timestamp() * 1000)


NOW = ms('2027-01-11T12:00:00+01:00')
MONDAY = ms('2027-01-11T00:00:00+01:00')
PREVIOUS = MONDAY - 7*86400*1000


def trades(name, n, net, when=PREVIOUS, initial=100):
    return tuple(ClosedTrade(name, i+1, when-n+i, net, initial) for i in range(n))


def book(closed=(), **kw):
    coverage = HistoryCoverage(ms(config()['since']), MONDAY-1, True)
    return replace(Ledger(10000, 'EUR', closed, (), (), (), {}, coverage), **kw)


def test_common_cap_both_scenarios_and_no_current_week_leakage():
    registry = parse_registry(config())
    history = trades('Gold', 20, -50) + trades('EUR', 20, 50) + trades('GBP', 19, 50)
    future = (ClosedTrade('GBP', 100, MONDAY, 9999, 100), ClosedTrade('Gold', 100, MONDAY+1, 9999, 100))
    result = evaluate(registry, book(history + future), None, NOW)
    gold, eur, gbp = (result['recommendations'][name] for name in ('Gold', 'EUR', 'GBP'))
    assert gold['score_R'] == -0.5 and gold['action'] == 'reduce'
    assert eur['action'] == 'increase'
    assert gbp['score_R'] is None
    assert [r['budgets']['2.00']['target_pct'] for r in (gold, eur, gbp)] == pytest.approx([0.4666667, 0.8666667, 0.6666667])
    assert gold['budgets']['1.50']['target_pct'] == pytest.approx(0.35)
    assert gold['budgets']['1.50']['risk_amount'] == pytest.approx(35)


def test_unknown_r_within_last_twenty_disables_score_but_does_not_spend_freed_budget():
    history = trades('Gold', 20, -50) + trades('EUR', 25, 50)
    last = replace(history[-1], initial_risk=None)
    result = evaluate(parse_registry(config()), book(history[:-1] + (last,)), None, NOW)
    assert result['recommendations']['EUR']['action'] == 'insufficient_data'
    assert result['budgets']['2.00']['unallocated_pct'] == pytest.approx(0.2)


def test_late_ambiguous_closure_does_not_get_silently_excluded():
    ledger = book(trades('Gold', 20, -50), issues=(Issue('Gold', PREVIOUS+1, 'ambigu'),))
    report = evaluate(parse_registry(config()), ledger, None, NOW)
    assert report['recommendations']['Gold']['score_R'] is None


def test_pause_requires_persistent_loss_and_three_new_closes():
    reg = parse_registry(config())
    old = trades('Gold', 20, -50)
    new = tuple(replace(t, position_id=t.position_id+50) for t in trades('Gold', 3, -50, MONDAY))
    for n, action in [(2, 'reduce'), (3, 'suggest_pause')]:
        ledger = book(old + new[:n], positions=({'robot_id': 'Gold', 'risk_amount': 50},))
        report = evaluate(reg, ledger, None, NOW)
        assert report['recommendations']['Gold']['action'] == action
        assert report['known_exposure']['positions']['amount'] == 50
        assert report['observation_only'] is True


def test_large_roster_has_no_negative_weight():
    raw = config()
    raw['robots'] += [dict(name=f'EA{i}', magic=i, symbols=['GOLD.pro'], currencies=['USD']) for i in range(4, 12)]
    registry = parse_registry(raw)
    report = evaluate(registry, book(trades('Gold', 20, -50)), None, NOW)
    targets = [row['budgets']['2.00']['target_pct'] for row in report['recommendations'].values()]
    assert len(targets) == 11 and min(targets) == pytest.approx(0.7 * 2/11) and sum(targets) <= 2


def event(title, currency, date='2027-01-11T11:05:00+00:00'):
    return dict(title=title, country=currency, date=date, impact='High', forecast='', previous='')


def test_calendar_attribution_and_risk_unknown_remain_separate():
    snapshot = parse_weekly([event('USD news', 'USD'), event('GBP news', 'GBP')], fetched_at=NOW/1000)
    ledger = book(positions=({'robot_id': 'Gold', 'risk_amount': 50}, {'robot_id': 'EUR', 'risk_amount': None}),
                  pending=({'robot_id': 'GBP', 'risk_amount': 20},))
    report = evaluate(parse_registry(config()), ledger, snapshot, NOW)
    assert [e['title'] for e in report['calendar']['Gold']['active_events']] == ['USD news']
    assert {e['title'] for e in report['calendar']['GBP']['active_events']} == {'USD news', 'GBP news'}
    assert report['calendar']['Gold']['open_position'] is True
    assert report['calendar']['GBP']['pending_entry'] is True
    assert report['calendar']['GBP']['open_position'] is False
    assert report['unknown_exposure']['positions'] == 1
    assert report['known_exposure']['pending']['amount'] == 20
    assert report['known_exposure']['positions']['complete_pct'] is None


def test_stale_and_uncovered_calendar_are_not_clear():
    snapshot = parse_weekly([event('USD news', 'USD')], fetched_at=NOW/1000-7201)
    good = parse_registry(config())
    assert evaluate(good, book(), snapshot, NOW)['calendar']['Gold']['status'] == 'stale'
    raw = config()
    raw['robots'][0]['currencies'] = ['XYZ']
    fresh = parse_weekly([event('USD news', 'USD')], fetched_at=NOW/1000)
    assert evaluate(parse_registry(raw), book(), fresh, NOW)['calendar']['Gold']['status'] == 'uncovered_currency'


def test_calendar_publication_clock_cannot_advance_weekly_score():
    history = trades('Gold', 20, -50, MONDAY)
    report = evaluate(parse_registry(config()), book(history), None, MONDAY-1, calendar_now_ms=MONDAY+1000)
    assert report['review_utc_ms'] == PREVIOUS
    assert report['recommendations']['Gold']['score_R'] is None


def test_unattributed_exposure_withholds_complete_percentage():
    report = evaluate(parse_registry(config()), book(unattributed={'open_positions': 1}), None, NOW)
    assert report['known_exposure']['positions']['complete_pct'] is None
