"""E24: conditional level audit, not an autonomous trading replay."""
from __future__ import annotations

import argparse
import bisect
import csv
import hashlib
import json
from collections import Counter, defaultdict
from decimal import Decimal
from pathlib import Path

from . import model
from .analyze_levels import MT5, _minutes_tolerant, ts
from .analyze_levels4 import _next_strict

HERE = Path(__file__).resolve().parent
END = '2026.12.01 00:00:00'
E24_WINDOWS = {
    ('A', 'buy'): (10, 7), ('A', 'sell'): (10, 7),
    ('B', 'buy'): (15, 0), ('B', 'sell'): (10, 0),
    ('C', 'buy'): (7, 5), ('C', 'sell'): (7, 5),
    ('D', 'buy'): (30, 7), ('D', 'sell'): (24, 7),
}
PRICE_WINDOWS = {**E24_WINDOWS, ('B', 'buy'): (13, 0), ('D', 'buy'): (26, 20), ('D', 'sell'): (26, 20)}


def cents(value):
    n = Decimal(str(value)) * 100
    if not n.is_finite() or n != n.to_integral_value():
        raise ValueError(f'Prix hors grille : {value}')
    return int(n)


def reconcile(events, orders):
    """Exact one-to-one pose signature; resolve each terminal event by ticket."""
    def log_key(e):
        d = e['data']
        return e['time'], d['side'] + ' stop', *(cents(d[k]) for k in ('px', 'sl', 'tp'))

    def report_key(r):
        return r['open'], r['type'], *(cents(r[k]) for k in ('price', 'sl', 'tp'))

    placed = [e for e in events if e['kind'] == 'place_stop']
    pkeys = [log_key(e) for e in placed]
    rkeys = [report_key(r) for r in orders]
    if len(set(pkeys)) != len(pkeys) or len(set(rkeys)) != len(rkeys):
        raise ValueError('Signature de pose ambiguë')
    if set(pkeys) != set(rkeys):
        raise ValueError('Poses non réconciliées entre journal et rapport')
    by_ticket = {int(r['ticket']): r for r in orders}
    if len(by_ticket) != len(orders):
        raise ValueError('Ticket dupliqué')
    if any(r['close'] < r['open'] for r in orders):
        raise ValueError('Fin de ticket avant sa pose')
    ended = set()
    for e in events:
        if e['kind'] not in ('cancel', 'cancel_eot', 'trigger'):
            continue
        d = e['data']
        t = d['ticket']
        r = by_ticket.get(t)
        state = 'filled' if e['kind'] == 'trigger' else 'canceled'
        if (t in ended or not r or (r['close'], r['state'], r['type'], cents(r['price']))
                != (e['time'], state, d['side'] + ' stop', cents(d['px']))):
            raise ValueError(f'Fin incompatible pour le ticket {t}')
        ended.add(t)
    if ended != by_ticket.keys():
        raise ValueError('Fin manquante pour au moins un ticket')
    by_signature = dict(zip(rkeys, orders))
    return [(e, by_signature[k]) for e, k in zip(placed, pkeys)]


class PivotBook:
    """Offset levels from an exact, signed H1 record book, indexed in cents."""

    def __init__(self, bars, left=7, right=None):
        self.right = left if right is None else right
        self.starts = [t for _, _, t in bars]
        self.direction = {}
        for side, column in ((1, 0), (-1, 1)):
            values = [side * b[column] for b in bars]
            pivots = [j for j in range(left, len(bars) - self.right)
                      if values[j] == max(values[j-left:j+self.right+1])]
            self.direction[side] = values, pivots, _next_strict(values, True)

    def ranked(self, now, side, offset, quote, *, causal=True, touch=False, minimum=1,
               current_hour=(None, None), oldest_age=None):
        i = bisect.bisect_right(self.starts, now - 3600) - 1
        values, pivots, broken = self.direction[side]
        visible = i - self.right if causal else i
        extreme = current_hour[0 if side == 1 else 1]
        result = set()
        for j in pivots:
            if j > visible:
                break
            if oldest_age is not None and i - j > oldest_age:
                continue
            level = values[j] - offset
            if broken[j] <= i or level - side * quote < minimum:
                continue
            if extreme is not None and values[j] < side * extreme:
                continue
            if touch and any(v >= level for v in values[j+self.right+1:i+1]):
                continue
            result.add(level)
        return [side * x for x in sorted(result)]


def conditional_prices(bars):
    """Frozen archival candidate for levels only; not a scheduler or parity claim."""
    books = {window: PivotBook(bars, *window) for window in set(PRICE_WINDOWS.values())}
    return {key: books[window] for key, window in PRICE_WINDOWS.items()}


def open_hour_prefixes(rows):
    """High/low of the current hour as of the start of each observed minute."""
    prefixes = {}
    hour = None
    for t, _, high, low, _ in rows:
        h = t - t % 3600
        if h != hour:
            hour, hi, lo = h, None, None
        prefixes[t] = hi, lo
        hi, lo = (high, low) if hi is None else (max(hi, high), min(lo, low))
    return prefixes


def load_market(folder, start_year):
    bars = {}
    openings = {}
    prefixes = {}
    digest = hashlib.sha256()
    previous = -1
    for year in range(start_year, 2027):
        path = folder / f'{year}.hcc'
        rows = sorted(r for r in _minutes_tolerant(path) if r[0] < _END_EPOCH)
        if not rows:
            raise ValueError(f'Aucune minute dans {path}')
        prefixes.update(open_hour_prefixes(rows))
        for t, op, high, low, close in rows:
            if t <= previous or t % 60 or not 0 < low <= min(op, close) <= max(op, close) <= high:
                raise ValueError(f'M1 incohérente : {path.name}, {t}')
            previous = t
            digest.update(f'{t},{op},{high},{low},{close}\n'.encode())
            openings[t] = op
            h = t - t % 3600
            bar = bars.setdefault(h, [high, low])
            bar[0] = max(bar[0], high)
            bar[1] = min(bar[1], low)
    return [(hi, lo, t) for t, (hi, lo) in bars.items()], openings, prefixes, digest.hexdigest()


_END_EPOCH = ts(END)


def read_pair(trace, table):
    with trace.open() as f:
        events = [json.loads(line, parse_float=Decimal) for line in f]
    with table.open(newline='') as f:
        return reconcile(events, list(csv.DictReader(f)))


class ReviewClock:
    def __init__(self, openings):
        self.first = {}
        hours = {}
        for t in sorted(openings):
            self.first.setdefault(t - t % 900, t)
            hours.setdefault(t - t % 3600, t)
        self.bars = list(self.first)
        self.hours = hours
        self.hour_starts = list(hours)

    def deadlines(self, t, minutes=900):
        """Wall-clock ceiling to M15, versus a count of recorded M15 bars."""
        wall = bisect.bisect_left(self.bars, (t + minutes * 60 + 899) // 900 * 900)
        count = bisect.bisect_left(self.bars, t - t % 900) + minutes // 15
        return tuple(self.first[self.bars[i]] if i < len(self.bars) else None
                     for i in (wall, count))

    def hourly_reviews(self, start, end, *, align_m15=False):
        lo = bisect.bisect_right(self.hour_starts, start)
        hi = bisect.bisect_right(self.hour_starts, end)
        for h in self.hour_starts[lo:hi]:
            t = self.hours[h]
            if align_m15:
                ix = bisect.bisect_left(self.bars, (t + 899) // 900 * 900)
                if ix == len(self.bars) or self.bars[ix] >= h + 3600:
                    continue
                t = self.first[self.bars[ix]]
            if t <= end:
                yield t


def audit_clock(pairs, bars, openings, prefixes, forced=()):
    clock = ReviewClock(openings)
    short_book = PivotBook(bars, *E24_WINDOWS['C', 'sell'])
    names = ('wall_15h', 'bars_60')
    counts = {name: Counter() for name in (*names, 'different_deadlines')}
    sells = defaultdict(Counter)
    exceptions = {}
    forced = set(forced)
    for _, r in pairs:
        if r['engine'] != 'Scrap C':
            continue
        actual = ts(r['close'])
        terminal = 'end_of_test' if int(r['ticket']) in forced else r['state']
        predicted = clock.deadlines(ts(r['open']))
        for name, expected in zip(names, predicted):
            status = ('unknown' if expected is None else 'equal' if expected == actual
                      else 'native_before' if actual < expected else 'native_after')
            counts[name][f'{terminal}/{status}'] += 1
        if None not in predicted and predicted[0] != predicted[1]:
            winner = next((n for n, p in zip(names, predicted)
                           if terminal == 'canceled' and p == actual), 'neither')
            counts['different_deadlines'][winner] += 1
        if r['type'] != 'sell stop':
            continue
        year, start, price = r['open'][:4], ts(r['open']), cents(r['price'])
        wall = predicted[0]
        reviews = {}
        end = min(wall - 1, actual) if wall is not None else actual
        for t in clock.hourly_reviews(start, end):
            candidates = short_book.ranked(t, -1, 250, openings[t], current_hour=prefixes[t])
            if candidates and (px := candidates[0]) != price:
                reviews.setdefault('any_revision', t)
                if px > price:
                    reviews.setdefault('closer_revision', t)
        for t in clock.hourly_reviews(start, end, align_m15=True):
            candidates = short_book.ranked(t, -1, 250, openings[t], current_hour=prefixes[t])
            if candidates and candidates[0] > price:
                reviews['aligned_m15'] = t
                break
        for name in ('wall_15h', 'any_revision', 'closer_revision', 'aligned_m15'):
            expected = reviews.get(name, wall)
            outcome = ('unknown' if expected is None else 'equal' if expected == actual
                       else 'native_before' if actual < expected else 'native_after')
            sells[year, name][f'{terminal}/{outcome}'] += 1
            if name == 'closer_revision' and terminal != 'filled' and outcome != 'equal':
                exceptions.setdefault(year, []).append(dict(
                    ticket=int(r['ticket']), open=r['open'], close=r['close'], expected=expected,
                    terminal=terminal))
    return counts, {'/'.join(k): v for k, v in sorted(sells.items())}, exceptions


def diagnose(pairs, bars, openings, prefixes):
    book = PivotBook(bars)
    asym = {window: PivotBook(bars, *window) for window in set(E24_WINDOWS.values())}
    archival_prices = conditional_prices(bars)
    total = defaultdict(Counter)
    first = {}
    first_asym = {}
    first_partial = {}
    first_archival = {}
    for e, order in pairs:
        d = e['data']
        side = 1 if d['side'] == 'buy' else -1
        target, sl, tp = (cents(d[k]) for k in ('px', 'sl', 'tp'))
        family = d['side'], (side * (target - sl) / 100, side * (tp - target) / 100)
        engine = order['engine'].removeprefix('Scrap ')
        if model.ENGINE_OF.get(family) != engine:
            raise ValueError(f'Désaccord moteur pour le ticket {order["ticket"]}')
        offset = cents(model.ENTRY_OFFSET[family])
        t = ts(e['time'])
        quote = cents(d['ask' if side == 1 else 'bid'])
        legacy = book.ranked(t, side, offset, quote, causal=False, minimum=0)
        ranked = book.ranked(t, side, offset, quote)
        nearest = ranked[0] if ranked else None
        second = ranked[1] if len(ranked) >= 2 else None
        spaced = next((v for v in ranked if side * (v - quote) >= 1000), None)
        touched = book.ranked(t, side, offset, quote, touch=True)
        touch_nearest = touched[0] if touched else None
        window = E24_WINDOWS[(engine, d['side'])]
        arank = asym[window].ranked(t, side, offset, quote)
        ahit = bool(arank and arank[0] == target)
        prefix = prefixes.get(t - t % 60)
        if prefix is None:
            raise ValueError(f'M1 absente à {e["time"]}, ticket {order["ticket"]}')
        prank = asym[window].ranked(t, side, offset, quote, current_hour=prefix)
        phit = bool(prank and prank[0] == target)
        final_rank = archival_prices[engine, d['side']].ranked(
            t, side, offset, quote, current_hour=prefix if engine in ('C', 'D') else (None, None))
        fits = bool(final_rank and final_rank[0] == target)
        stats = {
            'n': 1, 'm1_off_open': t % 60 != 0,
            'm1_bid_match': t % 60 == 0 and openings.get(t) == cents(d['bid']),
            'legacy_5c': bool(legacy and abs(legacy[0] - target) <= 5),
            'legacy_exact': bool(legacy and legacy[0] == target),
            'nearest': nearest == target, 'second': second == target,
            'gap_10': spaced == target, 'gap_gain': spaced == target and nearest != target,
            'gap_loss': spaced != target and nearest == target,
            'touch': touch_nearest == target,
            'touch_gain': touch_nearest == target and nearest != target,
            'touch_loss': touch_nearest != target and nearest == target,
            'missing': target not in ranked,
            'touch_removed_native': target in ranked and target not in touched,
            'asymmetric': ahit, 'asymmetric_missing': target not in arank,
            'partial_hour': phit, 'partial_gain': phit and not ahit,
            'partial_loss': ahit and not phit,
            'archival_exact': fits,
        }
        year = e['time'][:4]
        total[(year, engine, d['side'])].update(stats)
        context = {'time': e['time'], 'seq': e['seq'], 'ticket': int(order['ticket']),
                   'engine': engine, 'side': d['side'], 'bid': cents(d['bid']),
                   'ask': cents(d['ask']), 'm1_open': openings.get(t), 'target': target}
        if nearest != target:
            first.setdefault(year, dict(context, candidates=ranked[:4]))
        if not ahit:
            first_asym.setdefault(year, dict(context, candidates=arank[:4], window=window))
        if not phit:
            first_partial.setdefault(year, dict(context, candidates=prank[:4], window=window))
        if not fits:
            first_archival.setdefault(year, dict(context, candidates=final_rank[:4],
                                                  window=PRICE_WINDOWS[(engine, d['side'])]))
        if engine == 'C' and not ahit and phit:
            first_partial.setdefault(year + '/C/gain', dict(
                context, before=arank[:4], after=prank[:4], current_hour=prefix, window=window))
    return {'groups': {'/'.join(k): v for k, v in sorted(total.items())},
            'first': first, 'first_asymmetric': first_asym, 'first_partial': first_partial,
            'first_archival': first_archival}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--history', type=Path,
                    default=Path(MT5) / 'bases/OANDATMS-MT5/history/GOLD.pro')
    ap.add_argument('--run', choices=('6m', '6m-legacy-warmup', '2y'), required=True)
    args = ap.parse_args()
    long = args.run == '2y'
    trace = 'native_2y_events.jsonl' if long else 'native_events2.jsonl'
    table = 'orders_2y.csv' if long else 'orders_6m.csv'
    first_year = 2024 if long else 2026 if args.run == '6m-legacy-warmup' else 2025
    trace_path = HERE / 'reference' / trace
    pairs = read_pair(trace_path, HERE / 'reference' / table)
    with trace_path.open() as f:
        forced = {e['data']['ticket'] for line in f if (e := json.loads(line))['kind'] == 'cancel_eot'}
    bars, openings, prefixes, digest = load_market(args.history, first_year)
    result = diagnose(pairs, bars, openings, prefixes)
    clock, revision, exceptions = audit_clock(pairs, bars, openings, prefixes, forced)
    result.update(conditional_c_clock=clock, conditional_c_sell_revision=revision,
                  c_sell_revision_exceptions=exceptions)
    result.update(run=args.run, input_m1_rows=len(openings), input_m1_sha256=digest)
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == '__main__':
    main()
