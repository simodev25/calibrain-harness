"""Replay positions from entry intents only; native edits are comparison data."""
from __future__ import annotations

import argparse
import json
from collections import Counter, defaultdict
from dataclasses import dataclass
from itertools import zip_longest
from pathlib import Path

from .admission_audit import MT5, load_run
from .rank_audit import PivotBook, ReviewClock, cents, load_market, ts
from .tick_audit import DISTANCE, rates_until, tape, trailing_candidate

# Fixed hypotheses at the high corner of the conditional E57/E58 regions.
LIMITS = {('A', 'buy'): (72, 70), ('A', 'sell'): (71, 46),
          ('B', 'buy'): (105, 90), ('B', 'sell'): (70, 49),
          ('C', 'buy'): (45, 70), ('C', 'sell'): (81, 140),
          ('D', 'buy'): (140, 172), ('D', 'sell'): (291, 1121)}


@dataclass(frozen=True)
class Entry:
    ref: int  # local ordinal of the accepted order's placement, not a native ticket
    engine: str
    side: str
    price: int
    sl: int
    tp: int
    placed_at: int = 0

    def crossed(self, quote):
        bid, ask = quote
        return ask >= self.price if self.side == 'buy' else bid <= self.price


@dataclass
class Position:
    entry: Entry
    sl: int
    virtual_sl: int | None

    @property
    def sign(self):
        return 1 if self.entry.side == 'buy' else -1

    def executable(self, quote):
        return quote[0 if self.sign == 1 else 1]

    @classmethod
    def from_fill(cls, entry, quote):
        position = cls(entry, entry.sl, None)
        q = position.executable(quote)
        if entry.engine != 'B' and position.sign*(q-entry.tp) >= 0:
            position.virtual_sl = q - position.sign*DISTANCE[entry.engine, entry.side]
        return position

    def protective_exit(self, quote):
        q = self.executable(quote)
        if self.sign*(q-self.sl) <= 0:
            return 'sl_trigger', self.sl
        if self.sign*(q-self.entry.tp) >= 0:
            return 'tp_trigger', self.entry.tp
        return None

    def virtual_exit(self, quote):
        q = self.executable(quote)
        if self.virtual_sl is not None and self.sign*(q-self.virtual_sl) < 0:
            return q
        return None

    def next_stop(self, quote, strict=False, *, limits=None):
        entry = self.entry
        opposite = quote[1 if self.sign == 1 else 0]
        if self.sign*(opposite-entry.tp) >= 0:
            return None
        gain, step = (LIMITS if limits is None else limits)[entry.engine, entry.side]
        return trailing_candidate(entry.side, entry.price, self.sl, quote, gain,
                                  DISTANCE[entry.engine, entry.side], step,
                                  strict=strict)


def simulate_positions(ticks, entries, sessions, *, order_policy, session_policy='none',
                       placements=None, cancellations=None, predicted_cancels=None, record_cancels=False,
                       deferred_cancel_record=False):
    live = {}
    pending = {}
    placements = placements or {}
    cancellations = cancellations or {}
    predicted_cancels = predicted_cancels or {}
    intent_times = iter(sorted(placements.keys() | cancellations.keys() | predicted_cancels.keys()))
    next_intent = next(intent_times, None)
    previous_quote = None
    for t, bid, ask in ticks:
        deferred = []
        while next_intent is not None and next_intent <= t:
            for ref in cancellations.get(next_intent, ()):
                pending.pop(ref, None)
            for ref in predicted_cancels.get(next_intent, ()):
                found = pending.pop(ref, None)
                if found is not None and record_cancels:
                    evt = next_intent, 'cancel', ref, found[0].price
                    if deferred_cancel_record and next_intent == t:
                        deferred.append(evt)
                    else:
                        yield evt
            for intent in placements.get(next_intent, ()):
                pending[intent.ref] = intent, next_intent
            next_intent = next(intent_times, None)
        quote = bid, ask
        if order_policy == 'placement':
            order = sorted(live)
        elif order_policy == 'fill':
            order = list(live)
        elif order_policy == 'distance':
            old_quote = previous_quote if previous_quote is not None else quote
            order = sorted(live, key=lambda ref: (abs(live[ref].sl - live[ref].executable(old_quote)), ref))
        else:
            raise ValueError('Politique de priorité inconnue')
        for ref in order:
            if (exit_at := live[ref].protective_exit(quote)) is not None:
                kind, price = exit_at
                yield t, kind, ref, price
                del live[ref]
        crossed = []
        for ref, (intent, placed) in sorted(pending.items()):
            if t > placed and intent.crossed(quote):
                crossed.append(intent)
                del pending[ref]
                yield t, 'fill', ref, intent.price
        for entry in (*entries.get(t, ()), *crossed):
            live[entry.ref] = Position.from_fill(entry, quote)
        for ref in sessions.get(t, ()):
            if ref in live:
                yield t, 'market_close', ref, live.pop(ref).executable(quote)
        if session_policy != 'none':
            clock = t % 86400
            for ref, p in sorted(live.items()):
                if p.entry.engine != 'B':
                    continue
                if clock == 22*3600+15*60 or (clock == 300 and
                        (session_policy == 'simple' or p.entry.placed_at // 86400 < t // 86400)):
                    yield t, 'market_close', ref, p.executable(quote)
                    del live[ref]
        yield from deferred
        for ref in sorted(live, reverse=True):
            if (q := live[ref].virtual_exit(quote)) is not None:
                yield t, 'market_close', ref, q
                del live[ref]
                break
        for ref in sorted(live, reverse=True):
            p = live[ref]
            proposed = p.next_stop(quote)
            if proposed is not None:
                p.sl = proposed
                yield t, 'modify', ref, proposed
                break
        previous_quote = quote


def prepare(events, pairs, *, compare_cancels=frozenset()):
    orders = {int(r['ticket']): (i, r) for i, (_, r) in enumerate(pairs, 1)}
    tickets = {ref: tk for tk, (ref, _) in orders.items()}
    entries, sessions = defaultdict(list), defaultdict(list)
    out = []
    simultaneous = defaultdict(list)
    placements, cancellations = defaultdict(list), defaultdict(list)
    with_fills = []
    links = {}
    market = None
    for event, r in pairs:
        ref = orders[int(r['ticket'])][0]
        t = ts(event['time'])
        placements[t].append(Entry(ref, r['engine'][-1], r['type'].split()[0], cents(r['price']),
                                   cents(r['sl']), cents(r['tp']), t))
    for e in events:
        k, d = e['kind'], e['data']
        t = ts(e['time'])
        if k == 'modify':
            out.append((t, k, orders[d['ticket']][0], cents(d['sl'])))
            with_fills.append(out[-1])
        elif k in ('cancel', 'cancel_eot'):
            ref, order = orders[d['ticket']]
            cancellations[t].append(ref)
            if k == 'cancel' and ref in compare_cancels:
                with_fills.append((t, k, ref, cents(order['price'])))
        elif k in ('sl_trigger', 'tp_trigger'):
            links[d['close']] = d['ticket'], k
        elif k == 'market_close':
            market = d['ticket']
        elif k == 'deal':
            if d['order'] in orders:
                ref, r = orders[d['order']]
                entries[t].append(Entry(ref, r['engine'][-1], d['side'], cents(d['px']),
                                        cents(r['sl']), cents(r['tp']), ts(r['open'])))
                with_fills.append((t, 'fill', ref, cents(d['px'])))
            elif d['order'] in links:
                tk, reason = links.pop(d['order'])
                ref = orders[tk][0]
                out.append((t, reason, ref, cents(d['px'])))
                with_fills.append(out[-1])
                simultaneous[t].append(ref)
            elif market is not None:
                ref, r = orders[market]
                out.append((t, 'market_close', ref, cents(d['px'])))
                with_fills.append(out[-1])
                if r['engine'] == 'Scrap B':
                    sessions[t].append(ref)
                market = None
    return entries, sessions, out, tickets, [refs for refs in simultaneous.values() if len(refs) > 1], placements, cancellations, with_fills


def plan_c_short_cancels(placements, bars, openings, prefixes, end, *, friday=False):
    from datetime import datetime, timezone

    clock = ReviewClock(openings)
    book = PivotBook(bars, 7, 5)
    results = defaultdict(list)
    friday_times = [t for t in clock.first.values() if t % 86400 == 22*3600
                    and datetime.fromtimestamp(t, timezone.utc).weekday() == 4] if friday else []
    from bisect import bisect_right

    for stamp, orders in placements.items():
        for intent in orders:
            if (intent.engine, intent.side) != ('C', 'sell'):
                continue
            expiry, _ = clock.deadlines(stamp)
            boundary = expiry if expiry is not None else end
            if friday:
                j = bisect_right(friday_times, stamp)
                if j < len(friday_times):
                    boundary = min(boundary, friday_times[j])
            for t in clock.hourly_reviews(stamp, boundary - 1):
                rank = book.ranked(t, -1, 250, openings[t], current_hour=prefixes[t])
                if rank and rank[0] > intent.price:
                    boundary = t
                    break
            if boundary < end:
                results[boundary].append(intent.ref)
    return results


def first_disagreement(expected, candidate, tickets):
    def diagnostic(item):
        if item is None:
            return None
        t, kind, ref, price = item
        return dict(epoch=t, kind=kind, order_ref=ref, observed_ticket=tickets[ref], price_cents=price)
    for i, (left, right) in enumerate(zip_longest(expected, candidate)):
        if left != right:
            return dict(equal_prefix=i, reference=diagnostic(left), candidate=diagnostic(right))
    return dict(equal_prefix=len(expected), reference=None, candidate=None)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run', choices=('6m', '2y'), required=True)
    parser.add_argument('--mt5', type=Path, default=Path(MT5))
    parser.add_argument('--predict-c-short-cancels', action='store_true')
    args = parser.parse_args()
    long = args.run == '2y'
    events, _, _, pairs = load_run(args.mt5, long)
    entries, sessions, observed, tickets, simult, placements, cancellations, with_fills = prepare(events, pairs)
    start = ts('2025.01.02 00:00:00' if long else '2026.06.01 00:00:00')
    end = ts('2026.12.01 00:00:00')
    hist = args.mt5 / 'bases/OANDATMS-MT5/history/GOLD.pro'
    rates = {row[0]: row for year in ((2025, 2026) if long else (2026,))
             for row in rates_until(hist / f'{year}.hcc', end) if row[0] >= start}
    arms = {}
    for policy in ('fill', 'placement', 'distance'):
        for label, forced in (('session_oracle', sessions), ('no_session', {})):
            trace = simulate_positions(tape(rates), entries, forced, order_policy=policy)
            arms[f'{policy}/{label}'] = first_disagreement(observed, trace, tickets)
    for policy in ('simple', 'carry'):
        trace = simulate_positions(tape(rates), entries, {}, order_policy='placement', session_policy=policy)
        arms[f'placement/session_{policy}'] = first_disagreement(observed, trace, tickets)
    trace = simulate_positions(tape(rates), {}, {}, order_policy='placement', session_policy='simple',
                               placements=placements, cancellations=cancellations)
    arms['placement/intents_only'] = first_disagreement(with_fills, trace, tickets)
    if args.predict_c_short_cancels:
        scope = {intent.ref: intent.price for ints in placements.values() for intent in ints
                 if (intent.engine, intent.side) == ('C', 'sell')}
        by_ticket = {ticket: ref for ref, ticket in tickets.items()}
        partial = defaultdict(list)
        cancels = []
        for event in events:
            if event['kind'] not in ('cancel', 'cancel_eot'):
                continue
            ref = by_ticket[event['data']['ticket']]
            t = ts(event['time'])
            if ref not in scope or event['kind'] == 'cancel_eot':
                partial[t].append(ref)
            else:
                cancels.append((t, 'cancel', ref, scope[ref]))
        expected = prepare(events, pairs, compare_cancels=scope)[-1]
        bars, opens, prefixes, _ = load_market(hist, 2024 if long else 2025)
        for label, friday, deferred in (('c_short_clock', False, False), ('c_short_clock_plus_friday', True, False),
                                        ('c_short_clock_session_first', True, True)):
            planned = plan_c_short_cancels(placements, bars, opens, prefixes, end, friday=friday)
            trace = simulate_positions(tape(rates), {}, {}, order_policy='placement', session_policy='simple',
                                       placements=placements, cancellations=partial, predicted_cancels=planned,
                                       record_cancels=True, deferred_cancel_record=deferred)
            arms[label] = first_disagreement(expected, trace, tickets)
            predicted = {ref: t for t, refs in planned.items() for ref in refs}
            actual = {ref: t for t, _, ref, _ in cancels}
            actual_fills = {ref: t for t, kind, ref, _ in with_fills if kind == 'fill' and ref in scope}
            outcomes = Counter()
            for ref, t in actual.items():
                g = predicted.get(ref)
                outcomes['cancel_exact' if g == t else 'cancel_too_early' if g is not None and g < t
                         else 'cancel_too_late_or_missing'] += 1
            for ref, t in actual_fills.items():
                g = predicted.get(ref)
                outcomes['would_cancel_before_fill' if g is not None and g <= t else 'fill_unblocked'] += 1
            arms[label]['cancel_outcomes'] = outcomes
    print(json.dumps(dict(expected=len(observed), simultaneous=len(simult),
                          simultaneous_in_placement_order=sum(refs == sorted(refs) for refs in simult),
                          expected_with_fills=len(with_fills), arms=arms), indent=2))


if __name__ == '__main__':
    main()
