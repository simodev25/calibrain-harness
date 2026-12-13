"""Arming calendar: one batch per side, released by touch or lifetime; offline, no broker API.

python -B -m research.ea_analysis.beaver.calendar [--verify]
"""
import argparse
import json
from array import array
from bisect import bisect_left
from collections import Counter
from itertools import chain, takewhile
from pathlib import Path

from .levels import CUT, DEFAULT_MT5, HERE, digest, load_orders, rate_rows
from .run import save
from .timing import LONG_END, opportunities, score

TTL_HOURS = (2, 4, 6, 12, 24, 48, 72, 120, 205)
DISTANCE = 2000
OFFSETS = (100, 200)


def replay(slotmap, times, highs, lows, distance=DISTANCE, ttl_s=0, offsets=OFFSETS):
    """At most one live batch per side; a side frees on touch (M1) or after ttl_s seconds."""
    book = {1: {}, -1: {}}
    orders = Counter()
    for t, hi, lo in zip(times, highs, lows):
        for side in (1, -1):
            drop = [p for p, exp in book[side].items()
                    if (hi >= p if side == 1 else lo <= p) or (ttl_s and t >= exp)]
            for p in drop:
                del book[side][p]
        if t % 300 == 0 and t in slotmap:
            sh, sl, ask, bid = slotmap[t]
            for side, anchor, quote in ((1, sh, ask), (-1, sl, bid)):
                if book[side] or side * (anchor - quote) < distance:
                    continue
                for off in offsets:
                    p = anchor - side * off
                    book[side][p] = t + ttl_s
                    orders[t // 60, side, p] += 1
    return orders


def _m1(hist, end=LONG_END):
    times = array('q'); highs = array('i'); lows = array('i')
    for year in range(2018, 2027):
        for t, _op, hi, lo, _cl, _sp, volume in rate_rows(hist / f'{year}.hcc'):
            if volume and t < end:
                times.append(t); highs.append(hi); lows.append(lo)
    return times, highs, lows


def _slots(hist, start, stop):
    rows = (r for r in takewhile(lambda r: r[0] < stop,
            chain.from_iterable(rate_rows(hist / f'{y}.hcc') for y in range(2018, 2027))) if r[-1])
    return {s[0]: (s[1], s[2], s[3], s[4]) for s in opportunities(rows) if start <= s[0] < stop}


def _native(log, start, stop):
    return Counter((o.t // 60, o.side, o.price) for o in load_orders(log)
                   if start <= o.t < stop and (o.sl, o.tp) == (300, 1000))


def study(mt5, log):
    hist = mt5 / 'Bases/OANDATMS-MT5/history/GOLD.pro'
    times, highs, lows = _m1(hist)
    segments = {}
    for label, start, stop in (('2018-21', 1514764800, CUT), ('2022-25', CUT, LONG_END)):
        slotmap = _slots(hist, start, stop)
        native = _native(log, start, stop)
        i, j = bisect_left(times, start), bisect_left(times, stop)
        segments[label] = {'native': native.total(), 'm5_opens': len(slotmap),
                           'by_ttl': {str(h): score(replay(slotmap, times[i:j], highs[i:j], lows[i:j], ttl_s=h * 3600), native)
                                      for h in TTL_HOURS}}
    return dict(branch='stop 3.00/10.00', distance=DISTANCE, offsets=list(OFFSETS),
                segments=segments, code_sha256=digest(Path(__file__)))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--mt5', type=Path, default=DEFAULT_MT5)
    parser.add_argument('--log', type=Path)
    parser.add_argument('--out', type=Path, default=HERE / 'results_calendar.json')
    parser.add_argument('--verify', action='store_true')
    args = parser.parse_args()
    result = study(args.mt5, args.log or args.mt5 / 'Tester/Agent-127.0.0.1-3000/logs/20261206.log')
    save(args.out, (json.dumps(result, sort_keys=True, indent=2, allow_nan=False) + '\n').encode(), args.verify)
    for label, seg in result['segments'].items():
        for ttl, s in seg['by_ttl'].items():
            print(label, 'ttl', ttl, 'pred', s['predicted'], 'recall %.1f%%' % (100 * s['recall']),
                  'precision %.1f%%' % (100 * s['precision']))


if __name__ == '__main__':
    main()
