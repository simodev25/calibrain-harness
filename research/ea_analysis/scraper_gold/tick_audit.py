"""Validate a synthesized OHLC tape against observable quotes and bracket edits."""
from __future__ import annotations

import argparse
from bisect import bisect_left, bisect_right
import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path

from ..beaver.data import INDEX, RATE, minutes
from .admission_audit import MT5, load_run
from .rank_audit import cents, ts

DISTANCE = {('A', 'buy'): 150, ('A', 'sell'): 150, ('B', 'buy'): 150, ('B', 'sell'): 110,
            ('C', 'buy'): 134, ('C', 'sell'): 120, ('D', 'buy'): 130, ('D', 'sell'): 70}


def rates_until(path, end):
    if path.stem != '2026':
        yield from (row for row in minutes(path) if row[0] < end)
        return
    # Validate only the prefix used by the audit. A live last block may be open.
    buf = path.read_bytes()
    symbol = path.parent.name
    if len(buf) < 15144 or buf[164:200].decode('utf-16le').rstrip('\x00') != symbol:
        raise ValueError(f'Cache {symbol} invalide')
    blocks = []
    for i in range(228, 15144 - INDEX.size + 1, INDEX.size):
        day, n, _, _, size, off = INDEX.unpack_from(buf, i)
        if not day:
            break
        if off < 15144 or off + size > len(buf) or size < 189 or buf[off:off+2] != b'\x81\x00':
            raise ValueError('Bloc M1 invalide')
        if size == 189:
            continue
        first = RATE.unpack_from(buf, off + 189)[0]
        if first >= end:
            continue
        if not 0 < n <= 1440 or size != 189 + n * RATE.size:
            raise ValueError('Bloc M1 incomplet dans le périmètre')
        blocks.append((first, off, size))
    previous = -1
    for _, off, size in sorted(blocks):
        for t, o, h, l, c, vol, sp, _ in RATE.iter_unpack(memoryview(buf)[off+189:off+size]):
            if t >= end:
                break
            if t <= previous or t % 60 or not 0 < l <= min(o, c) <= max(o, c) <= h or sp < 0 or vol < 0:
                raise ValueError(f'Barre incohérente : {t}')
            previous = t
            yield t, *(round(p * 100) for p in (o, h, l, c)), sp, vol


def nodes(row, previous_rising=True):
    t, o, h, l, c, spread, _vol = row
    rising = c > o or (c == o and not previous_rising)
    a, b = (l, h) if rising else (h, l)
    return tuple((t + dt, bid, bid + spread) for dt, bid in zip((0, 20, 40, 59), (o, a, b, c)))


def tape(rates):
    previous_rising = True
    for row in rates.values():
        if not row[-1]:
            continue
        yield from nodes(row, previous_rising)
        previous_rising = row[4] > row[1] or (row[4] == row[1] and not previous_rising)


def quote_at(rates, t):
    row = rates.get(t - t % 60)
    if row is not None:
        return next(((b, a) for stamp, b, a in nodes(row) if stamp == t), None)
    return None


def first_crossing(ticks, last_index, end_index, price, side):
    for i in range(last_index + 1, end_index):
        t, bid, ask = ticks[i]
        if (ask >= price if side == 'buy' else bid <= price):
            return t
    return None


def conditional_fills(events, pairs, rates, quotes):
    ticks = list(tape(rates))
    times = [node[0] for node in ticks]
    deals = {e['data']['order']: e for e in events if e['kind'] == 'deal'}
    counts = Counter()
    first = {}
    for _, order in pairs:
        start, end = ts(order['open']), ts(order['close'])
        price, side = cents(order['price']), order['type'].split()[0]
        status = order['state']
        bound = bisect_right(times, end) if status == 'filled' else bisect_left(times, end)
        hit = first_crossing(ticks, bisect_right(times, start)-1, bound, price, side)
        outcome = 'native_time' if hit == end else 'before_end' if hit is not None else 'none_before_end'
        counts[status + '/' + outcome] += 1
        if status == 'filled':
            deal = deals[int(order['ticket'])]
            counts['fill_price_exact'] += cents(deal['data']['px']) == price
        if (status == 'filled' and outcome != 'native_time') or (status == 'canceled' and hit is not None):
            first.setdefault(status, dict(ticket=int(order['ticket']), time=order['close'], price=price,
                                          candidate=hit, quote=quotes.get(end),
                                          bar=rates.get(end-end%60)))
    return dict(counts=counts, first_disagreement=first)


def bracket_exit(ticks, side, opened_at, stop, target, mods):
    sign = 1 if side == 'buy' else -1
    edits = iter(mods)
    next_edit = next(edits, None)
    for t, bid, ask in ticks:
        q = bid if sign == 1 else ask
        if t > opened_at:
            if sign*(q-stop) <= 0:
                return t, 'sl_trigger', stop
            if sign*(q-target) >= 0:
                return t, 'tp_trigger', target
        while next_edit is not None and next_edit[0] == t:
            stop = next_edit[1]
            next_edit = next(edits, None)
    return None


def virtual_return(ticks, side, opened_at, stop, target, distance, mods=(), *, tp_return=False):
    sign = 1 if side == 'buy' else -1
    stop, target = sign * stop, sign * target
    edits = dict(mods)
    guard = None
    for t, bid, ask in ticks:
        px = sign * (bid if sign == 1 else ask)
        if t == opened_at:
            if px < target:
                return None
            guard = target if tp_return else px - distance
        elif guard is not None:
            if px <= stop or px >= target:
                return None
            if px < guard:
                return t, sign * px
        if t in edits:
            stop = sign * edits[t]
    return None


def conditional_exits(events, pairs, rates):
    orders = {int(r['ticket']): r for _, r in pairs}
    entries, exits, links = {}, {}, {}
    mods = defaultdict(list)
    market = None
    for e in events:
        k, d = e['kind'], e['data']
        t = ts(e['time'])
        if k == 'modify':
            mods[d['ticket']].append((t, cents(d['sl'])))
        elif k in ('sl_trigger', 'tp_trigger'):
            links[d['close']] = d['ticket'], k
        elif k == 'market_close':
            market = d['ticket']
        elif k == 'deal':
            if d['order'] in orders:
                entries[d['order']] = t
            elif d['order'] in links:
                ticket, reason = links.pop(d['order'])
                exits[ticket] = t, reason, cents(d['px'])
            elif market is not None:
                exits[market] = t, 'market_close', cents(d['px'])
                market = None
    if exits.keys() != entries.keys() or links or market is not None:
        raise ValueError('Sorties conditionnelles non réconciliées')
    ticks = list(tape(rates))
    times = [node[0] for node in ticks]
    counts = Counter()
    first = {}
    virtual = {'distance': defaultdict(list), 'tp_return': defaultdict(list)}
    for ticket, entry in entries.items():
        order = orders[ticket]
        actual = exits[ticket]
        arm = ticks[bisect_left(times, entry):bisect_right(times, actual[0])]
        pred = bracket_exit(arm, order['type'].split()[0], entry, cents(order['sl']),
                            cents(order['tp']), mods[ticket])
        result = 'exact' if pred == actual else 'no_cross' if pred is None else 'discrepancy'
        counts[actual[1] + '/' + result] += 1
        if result != 'exact' and not (actual[1] == 'market_close' and pred is None):
            first.setdefault(actual[1], dict(ticket=ticket, actual=actual, predicted=pred))
        engine, side = order['engine'][-1], order['type'].split()[0]
        for name, values in virtual.items():
            hit = virtual_return(arm, side, entry, cents(order['sl']), cents(order['tp']),
                                 DISTANCE[engine, side], mods[ticket], tp_return=name == 'tp_return')
            if hit is not None:
                values[hit[0]].append((ticket, hit[1], engine))
    virtual_results = {}
    for name, values in virtual.items():
        for policy in ('all', 'newest', 'newest_no_b'):
            selected = []
            for t, contenders in values.items():
                eligible = [x for x in contenders if x[2] != 'B'] if policy == 'newest_no_b' else contenders
                winners = eligible if policy == 'all' else [max(eligible)] if eligible else []
                selected.extend((tk, t, px) for tk, px, _ in winners)
            matches = [(tk, t, px) for tk, t, px in selected if exits[tk] == (t, 'market_close', px)]
            extras = [dict(ticket=tk, time=t, price=px) for tk, t, px in selected
                      if exits[tk] != (t, 'market_close', px)]
            virtual_results[f'{name}/{policy}'] = dict(matched=len(matches), extras=extras)
    return dict(counts=counts, first_disagreement=first, conditional_virtual=virtual_results)


def stop_distance(side, stop, quote):
    bid, ask = quote
    return bid - stop if side == 'buy' else stop - ask


def trailing_candidate(side, opened, stop, quote, activation, distance, step,
                       strict=False):
    p = quote[0] if side == 'buy' else -quote[1]
    s = 1 if side == 'buy' else -1
    proposed = p - distance
    gain = p - s * opened
    if (gain > activation if strict else gain >= activation) and proposed - s * stop >= step:
        return s * proposed
    return None


def threshold_evidence(points):
    points = list(points)
    edits = [(gain, step) for gain, step, edit in points if edit]
    gain = min((g for g, _ in edits), default=None)
    step = min((s for _, s in edits), default=None)
    forced = None if gain is None else sum(g >= gain and s >= step and not edit for g, s, edit in points)
    return dict(min_gain=gain, min_step=step, observed_edits=len(edits), forced_unobserved_edits=forced)


def threshold_ranges(points):
    points = list(points)
    evidence = threshold_evidence(points)
    ceiling = evidence['min_step']
    if ceiling is None:
        return []
    result = []
    for activation in range(evidence['min_gain'] + 1):
        minimum = max((s + 1 for g, s, edit in points if not edit and g >= activation), default=1)
        minimum = max(1, minimum)
        if minimum <= ceiling:
            result.append((activation, minimum, ceiling))
    return result


def priority_scores(contests):
    result = dict.fromkeys(('contests', 'oldest', 'newest', 'engine_order', 'reverse_engine_order'), 0)
    for winner, engine, others in contests:
        if not others:
            continue
        eligible = [(winner, engine), *others]
        result['contests'] += 1
        result['oldest'] += min(eligible)[0] == winner
        result['newest'] += max(eligible)[0] == winner
        result['engine_order'] += min(eligible, key=lambda row: (row[1], row[0]))[0] == winner
        result['reverse_engine_order'] += max(eligible, key=lambda row: (row[1], row[0]))[0] == winner
    return result


def conditional_priority(events, snapshots, final, pairs, quotes, regions):
    limits = {}
    for engine, sides in regions.items():
        for side in ('buy', 'sell'):
            ranges = sides.get(side, {}).get('threshold_region', {}).get('ranges', ())
            if ranges:
                limits[engine, side] = max(a for a, _, _ in ranges), max(hi for _, _, hi in ranges)
    orders = {int(r['ticket']): r for _, r in pairs}
    stops = {ticket: cents(r['sl']) for ticket, r in orders.items()}
    entry = {}
    contests = []
    examples = {}
    for e in events:
        d = e['data']
        if e['kind'] == 'deal' and d['order'] in orders:
            entry[d['order']] = cents(d['px'])
        if e['kind'] != 'modify':
            continue
        t = ts(e['time'])
        quote = quotes.get(t)
        winner = d['ticket']
        positions = snapshots[e['seq']].positions
        engine = positions[winner].engine
        if quote is not None:
            eligible = []
            for ticket, p in positions.items():
                key = p.engine, p.side
                if ticket == winner or key not in limits:
                    continue
                sign = 1 if p.side == 'buy' else -1
                executable, opposite = quote if sign == 1 else quote[::-1]
                if sign*(opposite - cents(orders[ticket]['tp'])) >= 0 or sign*(executable - stops[ticket]) <= 0:
                    continue
                if trailing_candidate(p.side, entry[ticket], stops[ticket], quote,
                                      limits[key][0], DISTANCE[key], limits[key][1]) is not None:
                    eligible.append((ticket, p.engine))
            contests.append((winner, engine, eligible))
            if eligible:
                examples.setdefault('first', dict(time=e['time'], winner=(winner, engine), others=eligible))
                if any(tk > winner for tk, _ in eligible):
                    examples.setdefault('first_newest_mismatch', dict(time=e['time'], winner=(winner, engine),
                                                                      others=eligible))
        stops[winner] = cents(d['sl'])
    return dict(scores=priority_scores(contests), examples=examples)


def conditional_thresholds(events, snapshots, final, pairs, rates, *, engine_filter='C'):
    """Given native entry and stop state, falsify simple monotone edit thresholds."""
    p = {int(r['ticket']): r for _, r in pairs}
    opened = {}
    opened_at = {}
    entry_conflict = {}
    trailing_sl = {t: cents(r['sl']) for t, r in p.items()}
    observations = defaultdict(list)
    witnessed = defaultdict(list)
    current = set()
    stamps = defaultdict(list)
    multi_edit_examples = []
    last_edit = None
    for event in events:
        stamps[ts(event['time'])].append(event)
    for t, bid, ask in tape(rates):
            batch = stamps.pop(t, ())
            if batch:
                before = snapshots[batch[0]['seq']].positions
                after = snapshots.get(batch[-1]['seq'] + 1, final).positions
                current = set(after)
                edited = {e['data']['ticket']: cents(e['data']['sl']) for e in batch if e['kind'] == 'modify'}
                for event in batch:
                    d = event['data']
                    if event['kind'] == 'deal' and d['order'] in after and d['order'] not in before:
                        ticket = d['order']
                        opened[ticket] = cents(d['px'])
                        opened_at[ticket] = t
                        entry_conflict[ticket] = any(edited_ticket != ticket for edited_ticket in edited)
                # A new position may be trailed on this tick; a position closed
                # on the same tick is excluded, including a modification before exit.
            else:
                before = {ticket: None for ticket in current}
                edited = {}
            if len(edited) > 1:
                multi_edit_examples.append(dict(t=t, tickets=sorted(edited)))
            for ticket in current:
                order = p[ticket]
                engine, side = order['engine'][-1], order['type'].split()[0]
                if engine != engine_filter or ticket not in opened:
                    continue
                quote, sign = (bid, 1) if side == 'buy' else (ask, -1)
                edit = ticket in edited
                proposed = quote - sign * DISTANCE[engine, side]
                if edit and edited[ticket] != proposed:
                    raise ValueError('Le SL observé ne suit pas la distance testée')
                gain, motion = sign * (quote - opened[ticket]), sign * (proposed - trailing_sl[ticket])
                observations[side].append((gain, motion, edit))
                witnessed[side].append(dict(t=t, ticket=ticket, opened=opened[ticket],
                                            old_sl=trailing_sl[ticket], candidate=proposed,
                                            gain=gain, step=motion, modified=edit,
                                            spread=ask-bid, other_edit=len(edited) > int(edit),
                                            first_tick=ticket not in before,
                                            tp_crossed=sign * (quote - cents(order['tp'])) >= 0,
                                            tp_opposite=sign * ((ask if sign == 1 else bid) - cents(order['tp'])),
                                            age=t - opened_at[ticket], entry_conflict=entry_conflict[ticket],
                                            seconds_since_edit=t - last_edit if last_edit is not None else None))
            trailing_sl.update(edited)
            if edited:
                last_edit = t
    report = {}
    for side, points in observations.items():
        stat = threshold_evidence(points)
        extra = [w for w in witnessed[side] if not w['modified'] and w['gain'] >= stat['min_gain']
                 and w['step'] >= stat['min_step']] if stat['min_gain'] is not None else []
        report[side] = dict(stat, ticks=len(points), first_forced_unobserved=extra[0] if extra else None,
                            overlaps={k: sum(w[k] for w in extra) for k in
                                      ('other_edit', 'first_tick', 'tp_crossed')},
                            first_clean_extra=next((w for w in extra if not any(w[k] for k in
                                                    ('other_edit', 'first_tick', 'tp_crossed'))), None),
                            unmatched_after_single_edit=[w for w in extra if not w['other_edit'] and not w['tp_crossed']])
        for delay in (0, 20):
            def reserved(w):
                return w['other_edit'] or (w['seconds_since_edit'] is not None and w['seconds_since_edit'] <= delay)
            report[side][f'cooldown_{delay}'] = dict(
                extra=sum(not reserved(w) for w in extra),
                extra_away_from_tp=sum(not reserved(w) and not w['tp_crossed'] for w in extra),
                real_edits_lost=sum(w['modified'] and reserved(w) for w in witnessed[side]))
        for label, only_conflict in (('entry_cooldown_20', False), ('entry_conflict_cooldown_20', True)):
            def reserved(w):
                return w['other_edit'] or (w['age'] <= 20 and (w['entry_conflict'] or not only_conflict))
            losses = [w for w in witnessed[side] if w['modified'] and reserved(w)]
            report[side][label] = dict(extra_away_from_tp=sum(not reserved(w) and not w['tp_crossed'] for w in extra),
                                       real_edits_lost=len(losses), first_loss=losses[0] if losses else None)
        for label, boundary in (('opposite_tp_touch', 0), ('opposite_tp_cross', 1)):
            report[side][label] = dict(
                extra=sum(not w['other_edit'] and not w['tp_crossed'] and w['tp_opposite'] < boundary for w in extra),
                real_edits_lost=sum(w['modified'] and w['tp_opposite'] >= boundary for w in witnessed[side]))
        admissible = [(w['gain'], w['step'], w['modified']) for w in witnessed[side]
                      if w['modified'] or not (w['other_edit'] or w['tp_crossed'] or w['tp_opposite'] >= 0)]
        result = threshold_ranges(admissible)
        report[side]['threshold_region'] = dict(pairs=sum(hi-lo+1 for _, lo, hi in result), ranges=result)
    report['off_grid_deals'] = sum(e['kind'] == 'deal' for batch in stamps.values() for e in batch)
    report['ticks_with_multiple_edits'] = len(multi_edit_examples)
    report['first_multiple_edits'] = multi_edit_examples[0] if multi_edit_examples else None
    return report


def observe(events, pairs, quotes):
    engines = {int(r['ticket']): r['engine'].removeprefix('Scrap ') for _, r in pairs}
    coverage, distances, changes = defaultdict(Counter), defaultdict(Counter), defaultdict(Counter)
    minima = {}
    exceptions = []
    last_sl = {int(r['ticket']): cents(r['sl']) for _, r in pairs}
    for e in events:
        k, d = e['kind'], e['data']
        if k not in ('place_stop', 'market_close', 'modify'):
            continue
        c = coverage[k]
        c['n'] += 1
        q = quotes.get(ts(e['time']))
        if q is None:
            c['outside'] += 1
            continue
        if k != 'modify':
            c['bid'] += q[0] == cents(d['bid'])
            c['ask'] += q[1] == cents(d['ask'])
            continue
        ticket, side, sl = d['ticket'], d['side'], cents(d['sl'])
        key = engines[ticket], side
        label = '/'.join(key)
        distance = stop_distance(side, sl, q)
        distances[label][distance] += 1
        s = 1 if side == 'buy' else -1
        move = s * (sl - last_sl[ticket])
        last_sl[ticket] = sl
        changes[label][move] += 1
        if distance == DISTANCE[key]:
            c['fixed_distance'] += 1
            gain = s * (q[0 if s == 1 else 1] - cents(d['open']))
            minima[label] = min(minima.get(label, (gain, move))[0], gain), min(minima.get(label, (gain, move))[1], move)
        else:
            exceptions.append(dict(time=e['time'], seq=e['seq'], ticket=ticket, engine_side=label,
                                   quote=q, stop=sl, distance=distance, expected=DISTANCE[key]))
    return dict(coverage=coverage, distance_counts=distances,
                observed_limits={key: dict(min_gain=lo[0], min_step=lo[1], n_moves=sum(changes[key].values()))
                                 for key, lo in minima.items()}, exceptions=exceptions)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run', choices=('6m', '2y'), required=True)
    parser.add_argument('--mt5', type=Path, default=Path(MT5))
    parser.add_argument('--other-engines', action='store_true', help='audit threshold model on A, B and D')
    args = parser.parse_args()
    long = args.run == '2y'
    events, snapshots, final, pairs = load_run(args.mt5, long)
    history = args.mt5 / 'bases/OANDATMS-MT5/history/GOLD.pro'
    digest = hashlib.sha256()
    rates = {}
    start = ts('2025.01.02 00:00:00' if long else '2026.06.01 00:00:00')
    end = ts('2026.12.01 00:00:00')
    for year in ((2025, 2026) if long else (2026,)):
        for row in rates_until(history / f'{year}.hcc', end):
            if row[0] >= start:
                rates[row[0]] = row
                digest.update((','.join(map(str, row)) + '\n').encode())
    wanted = {ts(e['time']) for e in events}
    quotes = {t: (b, a) for t, b, a in tape(rates) if t in wanted}
    result = observe(events, pairs, quotes)
    result['conditional_fills'] = conditional_fills(events, pairs, rates, quotes)
    result['conditional_exits'] = conditional_exits(events, pairs, rates)
    result['conditional_c_thresholds'] = conditional_thresholds(events, snapshots, final, pairs, rates)
    if args.other_engines:
        result['other_thresholds'] = {engine: conditional_thresholds(events, snapshots, final, pairs, rates,
                                                                     engine_filter=engine)
                                      for engine in ('A', 'B', 'D')}
        result['conditional_priority'] = conditional_priority(
            events, snapshots, final, pairs, quotes, {'C': result['conditional_c_thresholds'],
                                                      **result['other_thresholds']})
    result.update(run=args.run, rates=len(rates), rates_sha256=digest.hexdigest())
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == '__main__':
    main()
