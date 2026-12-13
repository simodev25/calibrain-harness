"""Cancellation structure of the Mode-38 pending book (InpStaleSweep). Offline, no broker API.

python -B -m research.ea_analysis.beaver.sweep [--verify]
"""
import argparse
import json
from collections import Counter
from datetime import datetime, timezone
from itertools import chain, takewhile
from pathlib import Path

from .levels import CUT, DEFAULT_MT5, HERE, digest, rate_rows
from .run import save
from .timing import LONG_END, opportunities


def direction(side, old_price, new_prices):
    """Whether a re-placement moves the level inward (toward the market) or outward."""
    deltas = [side * (p - old_price) for p in new_prices]
    if all(d < 0 for d in deltas):
        return 'inward'
    if all(d > 0 for d in deltas):
        return 'outward'
    return 'mixed'


def _minute(text):
    dt = datetime.strptime(text, '%Y.%m.%d %H:%M:%S').replace(tzinfo=timezone.utc)
    return int(dt.timestamp()) // 60


def _anchors(hist, stop):
    rows = (r for r in takewhile(lambda z: z[0] < stop,
            chain.from_iterable(rate_rows(hist / f'{y}.hcc') for y in range(2018, 2027))) if r[-1])
    anchors = {}
    for t, hi, lo, _ask, _bid in opportunities(rows):
        anchors[(t // 60, 1)] = hi
        anchors[(t // 60, -1)] = lo
    return anchors


def _quantiles(values):
    values = sorted(values)
    if not values:
        return None
    return [values[0], values[(len(values) - 1) // 4], values[len(values) // 2],
            values[3 * (len(values) - 1) // 4], values[-1]]


def structure(ledger, anchors, start_year='2018', end_year='2022'):
    tickets = {t[0]: dict(zip(ledger['ticket_columns'], t)) for t in ledger['tickets']}
    cancels = [t for t in tickets.values()
               if start_year <= t['opened'][:4] < end_year and t['reason'] == 'unspecified']
    by_minute = Counter(datetime.strptime(t['ended'], '%Y.%m.%d %H:%M:%S').strftime('%H:%M') for t in cancels)
    by_weekday_time = Counter(datetime.strptime(t['ended'], '%Y.%m.%d %H:%M:%S').strftime('%a %H:%M') for t in cancels)
    same_second = direction_counts = 0
    dirs = Counter(); on_anchor = available = 0
    magnitude = []; ages = []
    for t in cancels:
        nxt = t.get('next_side')
        if not nxt or nxt[0] != 0 or not nxt[1]:
            continue
        same_second += 1
        side = 1 if t['side'] == 'buy' else -1
        prices = [float(tickets[i]['requested_price']) for i in nxt[1] if i in tickets]
        old = float(t['requested_price'])
        dirs[direction(side, old, prices)] += 1
        magnitude.append(round(min(side * (old - p) for p in prices) * 100))
        ages.append((datetime.strptime(t['ended'], '%Y.%m.%d %H:%M:%S')
                     - datetime.strptime(t['opened'], '%Y.%m.%d %H:%M:%S')).total_seconds() / 3600)
        anchor = anchors.get((_minute(t['ended']), side))
        if anchor is not None:
            available += 1
            usd = anchor / 100
            if any(abs(p - (usd - side * off / 100)) < 1e-9 for p in prices for off in (100, 200)):
                on_anchor += 1
    return dict(unspecified_cancels=len(cancels), same_second_replacements=same_second,
                direction=dict(dirs), lands_on_current_anchor=on_anchor, anchor_available=available,
                reanchor_magnitude_cents=_quantiles(magnitude), reanchor_age_hours=_quantiles(ages),
                top_minutes=by_minute.most_common(8), top_weekday_minutes=by_weekday_time.most_common(8),
                distinct_sweep_dates_fri_1440=len({t['ended'][:10] for t in cancels
                                                   if t['ended'][11:16] == '14:40'}))


def study(mt5):
    ledger = json.loads((HERE / 'native_book.json').read_bytes())
    anchors = _anchors(mt5 / 'Bases/OANDATMS-MT5/history/GOLD.pro', LONG_END)
    return dict(train=structure(ledger, anchors, '2018', '2022'),
                evaluation=structure(ledger, anchors, '2022', '2026'),
                ledger_sha256=digest(HERE / 'native_book.json'), code_sha256=digest(Path(__file__)))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--mt5', type=Path, default=DEFAULT_MT5)
    parser.add_argument('--out', type=Path, default=HERE / 'results_sweep.json')
    parser.add_argument('--verify', action='store_true')
    args = parser.parse_args()
    result = study(args.mt5)
    save(args.out, (json.dumps(result, sort_keys=True, indent=2, allow_nan=False) + '\n').encode(), args.verify)
    for label in ('train', 'evaluation'):
        s = result[label]
        print(label, 'cancels', s['unspecified_cancels'], 'same-second', s['same_second_replacements'],
              'dirs', s['direction'], 'on-anchor', s['lands_on_current_anchor'], '/', s['anchor_available'])
        print('   top minutes', s['top_minutes'][:4])


if __name__ == '__main__':
    main()
