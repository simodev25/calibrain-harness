"""E37–E39: conditional admission and timing audits; no connection to MT5."""
from __future__ import annotations

import argparse
from bisect import bisect_left, bisect_right
import importlib.util
import json
from collections import Counter
from dataclasses import dataclass
from datetime import datetime, timezone
from decimal import Decimal, ROUND_DOWN
from pathlib import Path

from . import native_trace
from .compare_trace import chronological
from .ledger_audit import number
from .rank_audit import HERE, MT5, PivotBook, ReviewClock, cents, load_market, reconcile, ts

FACTOR = Decimal('5')  # audited cross-EA assumption, not a measured symbol specification


@dataclass(frozen=True)
class Pending:
    engine: str
    side: str
    price: int
    lot: Decimal


@dataclass(frozen=True)
class State:
    balance: Decimal
    pending: dict[int, Pending]
    positions: dict[int, Pending]


def replay_book(events, pairs, deals):
    """State immediately before each event, using report identity and log sequence."""
    poses = {e['seq']: int(r['ticket']) for e, r in pairs}
    engines = {int(r['ticket']): r['engine'].removeprefix('Scrap ') for _, r in pairs}
    seeds = [d for d in deals if d['Type'] == 'balance']
    by_deal = {int(d['Deal']): d for d in deals if d['Type'] in ('buy', 'sell')}
    if len(seeds) != 1 or len(by_deal) + 1 != len(deals):
        raise ValueError('Ajustement ou identifiant de deal non pris en charge')
    states, pending, awaiting, positions = {}, {}, {}, {}
    balance = number(seeds[0]['Balance'])
    closes = {}
    market = None
    for e in chronological(events):
        seq, stamp, kind, d = e['seq'], e['time'], e['kind'], e['data']
        states[seq] = State(balance, dict(pending), dict(positions))
        if market is not None and kind != 'deal':
            raise ValueError('Clôture marché sans deal immédiatement associé dans cet export')
        if kind == 'place_stop':
            ticket = poses[seq]
            pending[ticket] = Pending(engines[ticket], d['side'], cents(d['px']), number(d['lot']))
        elif kind in ('trigger', 'cancel', 'cancel_eot'):
            ticket = d['ticket']
            order = pending.pop(ticket)
            if kind == 'trigger':
                awaiting[ticket] = order
        elif kind == 'cancel_failed':
            order = pending.get(d['ticket'])
            if order is None or (order.side, order.price, order.lot) != (d['side'], cents(d['px']), number(d['lot'])):
                raise ValueError('Refus d’annulation sans ordre en attente compatible')
        elif kind in ('sl_trigger', 'tp_trigger'):
            closes[d['close']] = d['ticket']
        elif kind == 'market_close':
            market = stamp, d['ticket'], d['sym'], d['side'], number(d['lot'])
        elif kind == 'deal':
            row = by_deal.pop(d['deal'], None)
            if row is None or (
                stamp, d['order'], d['sym'], d['side'], number(d['lot']), cents(d['px']),
            ) != (row['Time'], int(row['Order']), row['Symbol'], row['Type'],
                  number(row['Volume']), cents(row['Price'])):
                raise ValueError(f"Deal incohérent : {d['deal']}")
            movement, order_ticket = row['Direction'], d['order']
            if market is not None and movement != 'out':
                raise ValueError('Une clôture marché ne correspond pas à une entrée')
            if movement == 'in':
                order = awaiting.pop(order_ticket)
                if order.side != d['side'] or order.lot != number(d['lot']):
                    raise ValueError('Entrée partielle ou de côté inattendu')
                positions[order_ticket] = order
            elif movement == 'out':
                if market is not None:
                    tm, ticket, sym, side, lot = market
                    if (stamp, d['sym'], d['side'], number(d['lot'])) != (tm, sym, side, lot):
                        raise ValueError('Clôture marché et deal incompatibles')
                    market = None
                else:
                    ticket = closes.pop(order_ticket, None)
                pos = positions.pop(ticket, None)
                if pos is None or pos.side == d['side'] or pos.lot != number(d['lot']):
                    raise ValueError(f"Identité ou volume de sortie non résolus : {d['deal']}")
            else:
                raise ValueError(f'Direction non prise en charge : {movement}')
            balance += sum(number(row[k]) for k in ('Profit', 'Swap', 'Commission'))
    if by_deal or pending or awaiting or positions or closes or market is not None:
        raise ValueError('Portefeuille non entièrement réconcilié en fin de passage')
    return states, State(balance, {}, {})


def reservations(state):
    return {s: sum((Decimal(o.price) * o.lot * FACTOR / 100
                   for o in state.pending.values() if o.side == s), Decimal(0))
            for s in ('buy', 'sell')}


def requirements(state, side, price, lot):
    reserved = reservations(state)
    reserved[side] += Decimal(price) * lot * FACTOR / 100
    return sum(reserved.values()), max(reserved.values())


def refusal_bounds(state, side, lot, budget):
    """New order price in dollars above which each budget would refuse it.

    Caller checks whether the opposite side already breaches the max budget.
    """
    reserved = reservations(state)
    return ((budget - sum(reserved.values())) / (lot * FACTOR),
            (budget - reserved[side]) / (lot * FACTOR))


def calendar_mask(t):
    """Broker wall-clock date encoded by ts; Friday arm is only a hypothesis."""
    dt = datetime.fromtimestamp(t, timezone.utc)
    if (dt.month == 12 and dt.day >= 18) or (dt.month == 1 and dt.day <= 4):
        return 'year_end'
    if dt.weekday() == 4 and dt.hour >= 22:
        return 'friday_22'
    return None


def hour_label(t):
    return datetime.fromtimestamp(t, timezone.utc).strftime('%H:%M')


def _occupied(state):
    return any((o.engine, o.side) == ('C', 'sell')
               for o in (*state.pending.values(), *state.positions.values()))


def _size(balance):
    return (balance / 100000).quantize(Decimal('.001'), rounding=ROUND_DOWN)


def compare_admission_states(before, after, price):
    def classify(s):
        if _occupied(s):
            return 'occupied'
        if s.positions:
            return 'positions_unscored'
        return 'budget' if requirements(s, 'sell', price, _size(s.balance))[0] > s.balance else 'free'

    a, b = classify(before), classify(after)
    return a if a == b else 'intra_second'


def audit_twins(runs):
    counts = Counter()
    rows = []
    for one, other in (('6m', '2y'), ('2y', '6m')):
        es, states, final, accepted = runs[other]
        times = [e['time'] for e in es]
        for time, winner in runs[one][-1].items():
            if time in accepted:
                if one == '6m':
                    counts['common'] += 1
                    for field in ('px', 'bid', 'ask'):
                        counts['common_same_' + field] += winner['data'][field] == accepted[time]['data'][field]
                continue
            lo, hi = bisect_left(times, time), bisect_right(times, time)
            pre = states[es[lo]['seq']] if lo < len(es) else final
            post = states[es[hi]['seq']] if hi < len(es) else final
            category = compare_admission_states(pre, post, cents(winner['data']['px']))
            counts[f'{one}_only/{category}'] += 1
            rows.append(dict(time=time, placed_in=one, price_cents=cents(winner['data']['px']),
                             other=category, same_second_events=[e['kind'] for e in es[lo:hi]]))
    return {'counts': counts, 'unpaired': rows}


def audit_admissions(events, states, pairs):
    by_seq = {e['seq']: r for e, r in pairs}
    totals = Counter()
    first = {}
    refusals = []
    supported_scales = {}
    for e in events:
        s, d = states[e['seq']], e['data']
        if e['kind'] == 'margin_refused':
            lot = _size(s.balance)
            budget = number(d['free_margin'])
            bounds = refusal_bounds(s, d['side'], lot, budget)
            refusals.append(dict(time=e['time'], engine=d['engine'], side=d['side'],
                                 pos=len(s.positions), pending=len(s.pending), budget=budget,
                                 lots_assumed=lot, sum_price_threshold=bounds[0],
                                 directional_price_threshold=bounds[1]))
        if e['kind'] == 'cancel_failed':
            totals['cancel_failed_observed'] += 1
        if e['kind'] != 'place_stop':
            continue
        totals['placed'] += 1
        if s.positions:
            totals['with_position_not_scored'] += 1
            continue
        totals['without_position'] += 1
        ref = d['ask'] if d['side'] == 'buy' else d['bid']
        for label, price in (('requested', d['px']), ('quote', ref)):
            for arm, value in zip(('sum', 'directional'), requirements(s, d['side'], cents(price), number(d['lot']))):
                key = label + '/' + arm
                scale_cap = s.balance / (value / FACTOR)
                if key not in supported_scales or scale_cap < supported_scales[key]['coefficient']:
                    supported_scales[key] = dict(coefficient=scale_cap, time=e['time'],
                                                  ticket=int(by_seq[e['seq']]['ticket']), balance=s.balance)
                supported = value <= s.balance
                totals[key + ('/allowed' if supported else '/unexplained_acceptance')] += 1
                if not supported:
                    first.setdefault(key, dict(time=e['time'], ticket=int(by_seq[e['seq']]['ticket']),
                                               required=value, balance=s.balance, pending=len(s.pending)))
    return dict(counts=totals, first=first, refusals=refusals, max_compatible_coefficient=supported_scales)


def audit_silences(events, states, final, pairs, bars, openings, prefixes, start, end):
    book = PivotBook(bars, 7, 5)
    clock = ReviewClock(openings)
    event_times = {e['seq']: ts(e['time']) for e in events}
    by_minute = {}
    for e, r in pairs:
        if r['engine'] == 'Scrap C' and r['type'] == 'sell stop':
            by_minute.setdefault(event_times[e['seq']], []).append(e)
    pointer = 0
    counts = Counter()
    first = {}
    last_candidate = None
    seen_poll = False
    last_sample = 0
    last_exit = None
    first_hour_after_exit = None
    first_m15_after_exit = None
    last_classifiable = None
    admissible_timing = {'native': Counter(), 'silent': Counter()}
    distances = {'native': [], 'silent': []}
    residual_days = Counter()
    grid = set(clock.first.values())
    counts['native_off_grid'] = sum(len(es) for t, es in by_minute.items() if t not in grid)
    for t in clock.first.values():
        if not start <= t < end:
            continue
        while pointer < len(events) and event_times[events[pointer]['seq']] < t:
            pointer += 1
        before = states[events[pointer]['seq']] if pointer < len(events) else final
        following = pointer
        while following < len(events) and event_times[events[following]['seq']] == t:
            following += 1
        after = states[events[following]['seq']] if following < len(events) else final
        rank = book.ranked(t, -1, 250, openings[t], current_hour=prefixes[t])
        level = rank[0] if rank else None
        native = by_minute.get(t, ())
        if len(native) > 1:
            raise ValueError('Plusieurs poses C vente à la même seconde')
        s = states[native[0]['seq']] if native else after
        decision_index = pointer if native else following
        if native:
            while events[decision_index]['seq'] != native[0]['seq']:
                decision_index += 1
        just_closed = just_canceled = False
        for event in events[last_sample:decision_index]:
            es = states[event['seq']]
            d = event['data']
            if event['kind'] == 'cancel':
                p = es.pending[d['ticket']]
                just_canceled |= (p.engine, p.side) == ('C', 'sell')
            elif event['kind'] == 'deal':
                next_state = states.get(event['seq'] + 1, final)
                if any((p.engine, p.side) == ('C', 'sell') and key not in next_state.positions
                       for key, p in es.positions.items()):
                    just_closed = True
                    last_exit = event_times[event['seq']]
                    first_hour_after_exit = next(clock.hourly_reviews(last_exit, end), None)
                    first_m15_after_exit = t
        last_sample = decision_index
        new_level = seen_poll and level != last_candidate
        new_hour_level = new_level and t == clock.hours[t - t % 3600]
        last_candidate, seen_poll = level, True
        if native:
            counts['native_on_grid'] += 1
        elif before != after:
            counts['silent_order_sensitive_unscored'] += 1
            last_classifiable = None
            continue
        if s.positions:
            counts['with_position_unscored'] += bool(native)
            if native:
                last_exit = first_hour_after_exit = first_m15_after_exit = None
            last_classifiable = None
            continue
        if _occupied(s):
            counts['native_occupied'] += bool(native)
            if native:
                last_exit = first_hour_after_exit = first_m15_after_exit = None
            last_classifiable = False
            continue
        counts['native_without_position'] += bool(native)
        if level is None:
            counts['native_no_level'] += bool(native)
            if native:
                last_exit = first_hour_after_exit = first_m15_after_exit = None
            last_classifiable = False
            continue
        lot = _size(s.balance)
        required, _ = requirements(s, 'sell', level, lot)
        label = 'native' if native else 'silent'
        if required > s.balance:
            counts[label + '_blocked'] += 1
            if native:
                last_exit = first_hour_after_exit = first_m15_after_exit = None
            last_classifiable = False
            continue
        counts[label + '_allowed'] += 1
        counts[label + '_allowed_price_equal'] += bool(native and cents(native[0]['data']['px']) == level)
        reason = calendar_mask(t)
        if reason:
            counts[label + '/calendar/' + reason] += 1
            last_classifiable = False
        else:
            counts[label + '/calendar/active'] += 1
            admissible_timing[label][hour_label(t)] += 1
            distances[label].append(openings[t] - level)
            if label == 'silent':
                residual_days[datetime.fromtimestamp(t, timezone.utc).date().isoformat()] += 1
            edge_label = 'unknown' if last_classifiable is None else 'steady' if last_classifiable else 'edge'
            counts[label + '/admission/' + edge_label] += 1
            if edge_label == 'edge':
                first.setdefault(label + '_admission_edge', dict(epoch=t, level_cents=level,
                                                                 required=required, balance=s.balance))
            last_classifiable = True
            if last_exit is not None:
                for arm, first_review in (('post_exit_h1', first_hour_after_exit),
                                          ('post_exit_first_m15', first_m15_after_exit)):
                    if first_review is not None and t == first_review:
                        counts[label + '/active_trigger/' + arm] += 1
                        first.setdefault(label + '/' + arm, dict(epoch=t, closure=last_exit, level_cents=level))
                        opposite = any((o.engine, o.side) == ('C', 'buy') for o in s.pending.values())
                        counts[label + '/' + arm + ('/opposite_present' if opposite else '/opposite_absent')] += 1
                        if arm == 'post_exit_first_m15':
                            counts[label + '/first_m15/' + ('new_level' if new_level else 'same_level')] += 1
        for arm, flag in (('new_level', new_level), ('new_hour_level', new_hour_level), ('after_position', just_closed),
                          ('after_pending', just_canceled), ('any_trigger', new_level or just_closed or just_canceled)):
            counts[label + '/trigger/' + arm] += flag
            if reason is None:
                counts[label + '/active_trigger/' + arm] += flag
        if not native:
            first.setdefault('surviving_silence', dict(epoch=t, bid_cents=openings[t], level_cents=level,
                                                       balance=s.balance, required=required, pending=len(s.pending)))
            if reason is None:
                first.setdefault('active_silence', dict(epoch=t, bid_cents=openings[t], level_cents=level,
                                                        balance=s.balance, required=required, pending=len(s.pending),
                                                        new_level=new_level))
        else:
            last_exit = first_hour_after_exit = first_m15_after_exit = None
    native_floor = min(distances['native'], default=None)
    distance_test = {name: dict(min_cents=min(values, default=None),
                                under_one_dollar=sum(v < 100 for v in values),
                                under_native_min=(sum(v < native_floor for v in values)
                                                  if native_floor is not None else None))
                     for name, values in distances.items()}
    return dict(counts=counts, first=first, admissible_timing=admissible_timing,
                distance_test=distance_test, residual_silent_days=residual_days)


def load_run(mt5, long):
    filename, html = ('native_2y_trace.txt', 'SG_2y.htm') if long else ('native_trace2.txt', 'SG_stabA.htm')
    spec = importlib.util.spec_from_file_location('sg_mt5_report', Path(__file__).resolve().parents[4]
                   / '.opencode/skills/mt5-ex5-to-python/scripts/mt5_report.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    report = module.extract(mt5 / html, 'utf-16')
    events = [e.as_dict() for e in native_trace.load(HERE / 'reference' / filename, extended=True)['events']]
    pairs = reconcile(events, [dict(open=row['Open Time'], ticket=row['Order'], engine=row['Comment'],
                                    type=row['Type'], price=row['Price'], sl=row['S / L'], tp=row['T / P'],
                                    close=row['Time'], state=row['State'])
                               for row in report['orders'] if row['Type'] in ('buy stop', 'sell stop')])
    states, final = replay_book(events, pairs, report['deals'])
    if final.balance != number(report['footer_totals'][-1]):
        raise ValueError('Solde final non réconcilié')
    return events, states, final, pairs


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run', type=str, choices=('6m', '2y', 'twins'), required=True)
    parser.add_argument('--mt5', type=Path, default=Path(MT5))
    args = parser.parse_args()
    if args.run == 'twins':
        runs = {}
        for run in ('6m', '2y'):
            events, states, final, pairs = load_run(args.mt5, run == '2y')
            poses = {e['time']: e for e, r in pairs if r['engine'] == 'Scrap C'
                     and r['type'] == 'sell stop' and e['time'] >= '2026.06.01'}
            runs[run] = events, states, final, poses
        print(json.dumps(audit_twins(runs), indent=2, sort_keys=True))
        return
    long = args.run == '2y'
    events, states, final, pairs = load_run(args.mt5, long)
    market = args.mt5 / 'bases/OANDATMS-MT5/history/GOLD.pro'
    bars, openings, prefixes, digest = load_market(market, 2024 if long else 2025)
    result = dict(run=args.run, final_balance=final.balance, market_sha256=digest,
                  admission=audit_admissions(events, states, pairs),
                  silences=audit_silences(events, states, final, pairs, bars, openings, prefixes,
                      ts('2025.01.02 00:00:00' if long else '2026.06.01 00:00:00'), ts('2026.12.01 00:00:00')))
    print(json.dumps(result, indent=2, sort_keys=True, default=str))


if __name__ == '__main__':
    main()
