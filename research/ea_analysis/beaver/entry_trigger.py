"""Entry-trigger diagnostic: is a fresh 96-M15 extreme what makes the EA place? Offline.

python -B -m research.ea_analysis.beaver.entry_trigger [--verify]
"""
import argparse
import json
from collections import Counter
from itertools import chain, takewhile
from pathlib import Path

from .levels import CUT, DEFAULT_MT5, HERE, digest, load_orders, rate_rows
from .run import save
from .timing import END, LONG_END, opportunities

SPLIT = CUT


def enrich(pairs):
    """pairs = list of (anchor_changed, native_placed_this_open)."""
    c = Counter(pairs)
    changed = c[(True, True)] + c[(True, False)]
    unchanged = c[(False, True)] + c[(False, False)]
    when_changed = c[(True, True)] / changed if changed else None
    when_unchanged = c[(False, True)] / unchanged if unchanged else None
    return dict(changed_opens=changed, unchanged_opens=unchanged,
                native_share_when_changed=when_changed, native_share_when_unchanged=when_unchanged,
                enrichment=(when_changed / when_unchanged) if when_changed and when_unchanged else None)


def segment(hist, log, start, stop):
    rows = (r for r in takewhile(lambda r: r[0] < stop,
            chain.from_iterable(rate_rows(hist / f'{y}.hcc') for y in range(2018, 2027))) if r[-1])
    slots = [s for s in opportunities(rows) if start <= s[0] < stop]
    placements = [o for o in load_orders(log) if start <= o.t < stop and (o.sl, o.tp) == (300, 1000)]
    by_minute = Counter((o.t // 60, o.side) for o in placements)
    previous, pairs = {}, []
    for t, hi, lo, _ask, _bid in slots:
        for side, anchor in ((1, hi), (-1, lo)):
            changed = previous.get(side) != anchor
            previous[side] = anchor
            pairs.append((changed, by_minute.get((t // 60, side), 0) > 0))
    days = len({t // 86400 for t, *_ in slots}) or 1
    return dict(m5_opens=len(slots), days=days, native_placements=len(placements),
                native_placement_minutes=len(by_minute),
                native_per_day=len(placements) / days,
                placement_minutes_per_day=len(by_minute) / days,
                trigger=enrich(pairs))


def study(mt5, log):
    hist = mt5 / 'Bases/OANDATMS-MT5/history/GOLD.pro'
    return dict(branch='stop 3.00/10.00',
                train=segment(hist, log, 1514764800, SPLIT),
                evaluation=segment(hist, log, SPLIT, LONG_END),
                code_sha256=digest(Path(__file__)))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--mt5', type=Path, default=DEFAULT_MT5)
    parser.add_argument('--log', type=Path)
    parser.add_argument('--out', type=Path, default=HERE / 'results_entry_trigger.json')
    parser.add_argument('--verify', action='store_true')
    args = parser.parse_args()
    result = study(args.mt5, args.log or args.mt5 / 'Tester/Agent-127.0.0.1-3000/logs/20261206.log')
    save(args.out, (json.dumps(result, sort_keys=True, indent=2, allow_nan=False) + '\n').encode(), args.verify)
    for label in ('train', 'evaluation'):
        s = result[label]
        print(label, 'placements/day', round(s['native_per_day'], 2),
              'minutes/day', round(s['placement_minutes_per_day'], 2),
              'enrichment', round(s['trigger']['enrichment'], 3))


if __name__ == '__main__':
    main()
