"""Deterministic recommendations; this module has no broker or order interface."""
from collections import defaultdict
from dataclasses import asdict
from datetime import datetime, timedelta
import math
from statistics import mean

from ..market.economic_calendar import EconomicCalendar, FIAT, MAX_AGE_S, WINDOW_S
from ..broker.mt5_clock import resolve_zone
from .ledger import Ledger, Registry, positive

REFERENCE_BUDGET = 4.00  # percentage points — principal decision 24/12 (was 2.00)
BUDGETS = (1.50, 2.00, REFERENCE_BUDGET)  # 2.00 reste publié pour le format legacy SBG2 ; 1.50 est une comparaison
THRESHOLD, WINDOW = 0.10, 10


def _week_boundaries(now_ms, zone_name):
    zone, shift = resolve_zone(zone_name)
    wall = datetime.fromtimestamp(now_ms/1000, zone).replace(tzinfo=None) + timedelta(seconds=shift)
    monday = wall.replace(hour=0, minute=0, second=0, microsecond=0) - timedelta(days=wall.weekday())

    def epoch(moment):
        return int((moment - timedelta(seconds=shift)).replace(tzinfo=zone).timestamp()*1000)

    return epoch(monday), epoch(monday-timedelta(days=7))


def _coverage_status(coverage, since, cutoff, as_of):
    if coverage is None:
        return 'not_declared'
    if coverage.complete is not True:
        return 'incomplete'
    if not (coverage.from_utc_ms <= since < cutoff <= coverage.through_utc_ms + 1 <= as_of + 1):
        return 'outside_review'
    return 'covered'


def _score(rows, issues, cutoff, covered):
    window = [row for row in rows if row.closed_utc_ms < cutoff][-WINDOW:]
    valid = [row for row in window if positive(row.initial_risk)]
    if (not covered or len(window) != WINDOW or len(valid) != WINDOW or
            any(window[0].closed_utc_ms <= e.utc_ms < cutoff for e in issues)):
        return None, len(window), len(valid)
    return mean(row.net / row.initial_risk for row in valid), len(window), len(valid)


def _calendar(snapshot, now, robots, ledger):
    service = EconomicCalendar()
    status = 'unavailable'
    events = ()
    if isinstance(snapshot, dict):
        fetched = snapshot.get('fetched_at')
        if type(fetched) in (int, float) and math.isfinite(fetched):
            if now - fetched > MAX_AGE_S:
                status = 'stale'
            else:
                try:
                    service.install(snapshot, now=now)
                    detail = service.status(now=now)
                    status = detail['status']
                    if status == 'healthy':
                        events = service.snapshot['events']
                except (ValueError, KeyError, TypeError, OverflowError):
                    status = 'invalid_or_uncovered'
    out = {}
    for r in robots:
        available = status if set(r.currencies) <= FIAT else 'uncovered_currency'
        relevant = [e for e in events if e['impact'] == 'High' and e['country'] in (*r.currencies, 'ALL')
                    and e['time']-WINDOW_S <= now < e['time']+WINDOW_S] if available == 'healthy' else []
        out[r.name] = {
            'status': available, 'fetched_at_utc': snapshot.get('fetched_at') if available == 'healthy' else None,
            'active_events': [{k: e[k] for k in ('id', 'title', 'country', 'date')} for e in relevant],
            'open_position': any(p['robot_id'] == r.name for p in ledger.positions),
            'pending_entry': any(p['robot_id'] == r.name for p in ledger.pending),
            'new_entries': ('risk_unknown' if available != 'healthy' else
                            'calendar_alert_only' if relevant else 'no_scheduled_alert_in_source'),
        }
    return out


def evaluate(registry: Registry, ledger: Ledger, calendar_snapshot: dict | None, now_utc_ms: int,
             *, calendar_now_ms: int | None = None,
             reference_budget_pct: float | None = None) -> dict:
    reference = REFERENCE_BUDGET if reference_budget_pct is None else float(reference_budget_pct)
    week, previous = _week_boundaries(now_utc_ms, registry.timezone)
    coverage = ledger.history_coverage
    history_status = _coverage_status(coverage, registry.since_ms, week, now_utc_ms)
    previous_status = _coverage_status(coverage, registry.since_ms, previous, now_utc_ms)
    closed, issues = defaultdict(list), defaultdict(list)
    for row in sorted(ledger.closed, key=lambda x: (x.closed_utc_ms, x.position_id)):
        if registry.since_ms <= row.closed_utc_ms <= now_utc_ms:
            closed[row.robot_id].append(row)
    for issue in ledger.issues:
        issues[issue.robot_id].append(issue)

    recs, winners, losers = {}, set(), set()
    for r in registry.robots:
        rows, flags = closed[r.name], issues[r.name]
        score, count, valid = _score(rows, flags, week, history_status == 'covered')
        old, _, _ = _score(rows, flags, previous, previous_status == 'covered')
        new = sum(previous <= t.closed_utc_ms < week and positive(t.initial_risk) for t in rows)
        action, reason = 'keep', 'score dans la zone neutre ou aucun budget à réallouer'
        if score is None:
            action = 'insufficient_data'
            reason = ('couverture historique complète non établie' if history_status != 'covered' else
                      f'{WINDOW} clôtures complètes et mesurables requises')
        elif score < -THRESHOLD:
            losers.add(r.name)
            action, reason = 'reduce', 'résultat net moyen inférieur à −0,10 R'
            if old is not None and old < -THRESHOLD and new >= 3:
                action, reason = 'suggest_pause', 'deux revues négatives et au moins trois nouvelles clôtures'
        elif score > THRESHOLD:
            winners.add(r.name)
        recs[r.name] = {'score_R': score, 'previous_score_R': old, 'review_closed_count': count,
                        'review_measured_count': valid, 'action': action, 'reason': reason, 'budgets': {},
                        'observed_closed_count': len(rows), 'net_observed': math.fsum(t.net for t in rows),
                        'last_observed_trade': asdict(rows[-1]) if rows else None,
                        'reconciliation_issues': len(flags)}

    if losers:
        for name in winners:
            recs[name].update(action='increase', reason='score supérieur à +0,10 R et budget libéré')

    plans = {}
    for cap in ((reference,) if reference_budget_pct is not None else BUDGETS):
        neutral = cap / len(recs)
        step = min(0.10*cap, 0.30*neutral)
        bump = min(step, step*len(losers)/len(winners)) if winners else 0.0
        key = f'{cap:.2f}'
        for name, rec in recs.items():
            delta = -step if name in losers else bump if name in winners else 0.0
            target = neutral + delta
            advise = rec['action']
            if delta > 0:
                advise = 'increase'
            rec['budgets'][key] = {'target_pct': target,
                                   'risk_amount': ledger.equity * target/100 if positive(ledger.equity) else None,
                                   'action': advise}
        allocated = math.fsum(r['budgets'][key]['target_pct'] for r in recs.values())
        plans[key] = {'shared_cap_pct': cap, 'unallocated_pct': max(0.0, cap - allocated)}

    known, unknown = {}, {}
    for kind in ('positions', 'pending'):
        items = getattr(ledger, kind)
        risks = [i['risk_amount'] for i in items if positive(i.get('risk_amount')) or
                 (type(i.get('risk_amount')) in (int, float) and i['risk_amount'] == 0)]
        missing = unknown[kind] = len(items) - len(risks)
        amount = math.fsum(risks)
        outside = ledger.unattributed.get('open_positions' if kind == 'positions' else 'pending_orders', 0)
        known[kind] = {'amount': amount if risks or not items else None, 'count': len(risks), 'scope': 'registered_robots',
                       'complete_pct': 100*amount/ledger.equity if not (missing or outside) and positive(ledger.equity) else None}
    return {'observation_only': True, 'as_of_utc_ms': now_utc_ms, 'review_utc_ms': week,
            'reference_budget_pct': reference,
            'history': {'status': history_status, 'coverage_declared': asdict(coverage) if coverage is not None else None},
            'currency': ledger.currency, 'equity': ledger.equity, 'budgets': plans, 'recommendations': recs,
            'calendar': _calendar(calendar_snapshot, (calendar_now_ms if calendar_now_ms is not None else now_utc_ms)/1000,
                                  registry.robots, ledger),
            'known_exposure': known, 'unknown_exposure': unknown, 'positions_observed': ledger.positions,
            'pending_observed': ledger.pending, 'unattributed': ledger.unattributed,
            'limitations': ['cibles théoriques, aucun ordre exécuté ou bloqué',
                            'les signaux privés non observés ne sont pas simulés']}
