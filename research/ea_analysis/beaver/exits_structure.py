"""Structure of the native trailing stop: which price reference, and is the distance constant?

Offline diagnostics only; no broker API. Backs the V6 conclusion in SORTIE_STRUCTURE.md.

python -B -m research.ea_analysis.beaver.exits_structure [--verify]
"""
import argparse
import json
from array import array
from bisect import bisect_right
from collections import Counter, defaultdict
from datetime import datetime, timezone
from statistics import mean, median
from pathlib import Path

from .attribution import completed_run, joined_positions
from .exits import BRANCH, _ts, m1_store
from .levels import DEFAULT_MT5, HERE, digest
from .run import save


def _prefix_range(highs, lows):
    pref = [0]
    for hi, lo in zip(highs, lows):
        pref.append(pref[-1] + (hi - lo))
    return pref


def atr(pref, index, window=15):
    """Mean M1 high-low range over `window` completed bars, in cents."""
    return None if index < window else (pref[index] - pref[index - window]) / window


def implied_distances(positions, times, highs, lows, signature=BRANCH):
    """Per native edit: signed gap between the favourable M1 extreme and the new stop."""
    pref = _prefix_range(highs, lows)
    rows = []
    for p in positions:
        if p.signature() != signature or not p.edits:
            continue
        start = bisect_right(times, _ts(p.entry.fill.time) - 1)
        for edit_time, edit_sl, _ in p.edits:
            end = bisect_right(times, _ts(edit_time))
            if end <= start:
                continue
            window = slice(start, end)
            extreme = max(highs[window]) if p.sign == 1 else min(lows[window])
            rows.append(dict(dist=p.sign * (extreme - round(float(edit_sl) * 100)),
                             atr=atr(pref, end)))
    return rows


def _q(values):
    values = sorted(values)
    return None if not values else [values[0], values[(len(values) - 1) // 4], values[len(values) // 2],
                                    values[3 * (len(values) - 1) // 4], values[-1]]


def study(mt5, log):
    report = mt5 / 'GB_2018_2025.htm'
    positions = joined_positions(report, log, completed_run(log))
    times, highs, lows = m1_store(mt5 / 'Bases/OANDATMS-MT5/history/GOLD.pro')
    rows = implied_distances(positions, times, highs, lows)
    dist = [r['dist'] for r in rows]
    buckets = defaultdict(list)
    for r in rows:
        if r['atr'] is not None:
            buckets[int(r['atr'] // 50) * 50].append(r['dist'])
    return dict(branch=BRANCH, edits=len(rows),
                implied_distance_q=_q(dist),
                implied_distance_hist=Counter(dist).most_common(10),
                by_atr_bucket={str(k): dict(n=len(v), median=median(v), mean=mean(v))
                               for k, v in sorted(buckets.items()) if len(v) >= 20},
                report_sha256=digest(report), code_sha256={f.name: digest(f) for f in (Path(__file__), HERE / 'exits.py')})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--mt5', type=Path, default=DEFAULT_MT5)
    parser.add_argument('--log', type=Path)
    parser.add_argument('--out', type=Path, default=HERE / 'results_exits_structure.json')
    parser.add_argument('--verify', action='store_true')
    args = parser.parse_args()
    result = study(args.mt5, args.log or args.mt5 / 'Tester/Agent-127.0.0.1-3000/logs/20261206.log')
    save(args.out, (json.dumps(result, sort_keys=True, indent=2, allow_nan=False) + '\n').encode(), args.verify)
    print('implied distance q (cents)', result['implied_distance_q'])
    for bucket, stats in result['by_atr_bucket'].items():
        print('ATR', bucket, stats)


if __name__ == '__main__':
    main()
