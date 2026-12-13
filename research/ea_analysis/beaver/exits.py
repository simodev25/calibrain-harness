"""Native exit-management characterization for the PF 1.780 run; offline, no broker API.

Reconstructs, from the agent log + report, how Gold Beaver moves each position's
stop loss (the "Smooth" protection). read-only, stdlib only.

python -B -m research.ea_analysis.beaver.exits [--verify]
"""
import argparse
import json
import sys
from array import array
from bisect import bisect_right
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

from .attribution import completed_run, joined_positions
from .levels import DEFAULT_MT5, HERE, digest, rate_rows
from .run import save

BRANCH = 'stop 3.00/10.00'
CUT_YEAR = 2022
YEARS = range(2018, 2026)


def m1_store(hist, years=YEARS):
    """Continuous M1 (seconds, high cents, low cents) from the local caches."""
    times = array('q'); highs = array('i'); lows = array('i')
    for year in years:
        for t, _op, hi, lo, _close, _spread, volume in rate_rows(hist / f'{year}.hcc'):
            if volume:
                times.append(t); highs.append(hi); lows.append(lo)
    return times, highs, lows


def _ts(text):
    return int(datetime.strptime(text, '%Y.%m.%d %H:%M:%S').replace(tzinfo=timezone.utc).timestamp())


def extreme(times, highs, lows, start, stop, side):
    """Favourable extreme (high for a buy, low for a sell) over [start, stop]."""
    i = bisect_right(times, start - 1); j = bisect_right(times, stop)
    if i >= j:
        return None
    return max(highs[i:j]) if side == 1 else min(lows[i:j])


def invariants(position):
    """Return (stop-only-tightens, take-profit-fixed); both must hold for a 'Smooth' stop."""
    locks = [position.lock(sl) for _, sl, _ in position.edits]
    tightens = all(b >= a for a, b in zip(locks, locks[1:]))
    tp_fixed = all(tp == position.entry.tp for _, _, tp in position.edits)
    return tightens, tp_fixed


def facts_for(position, times, highs, lows):
    """Per-position exit facts. Raises if a native edit violates the stop invariants."""
    tightens, tp_fixed = invariants(position)
    if not (tightens and tp_fixed):
        raise ValueError('Native stop loosened or take-profit changed')
    entry_t = _ts(position.entry.fill.time)
    row = dict(year=int(position.exit.fill.time[:4]), revised=bool(position.edits),
               edits=len(position.edits), exit=position.exit_type, net=float(position.exit.net))
    if position.edits:
        edit_t, edit_sl, _ = position.edits[0]
        m = extreme(times, highs, lows, entry_t, _ts(edit_t), position.sign)
        row['first_lock_cents'] = round(float(position.lock(edit_sl)) * 100)
        row['delay_s'] = _ts(edit_t) - entry_t
        row['first_extreme_minus_sl_cents'] = None if m is None else m - round(float(edit_sl) * 100)
    return row


def _q(values):
    values = sorted(values)
    if not values:
        return None
    return [values[0], values[(len(values) - 1) // 4], values[len(values) // 2],
            values[3 * (len(values) - 1) // 4], values[-1]]


def _distribution(rows, key):
    values = [r[key] for r in rows if key in r and r[key] is not None]
    return dict(n=len(values), q=_q(values), hist=Counter(values).most_common(12))


def summarize(rows):
    train = [r for r in rows if r['year'] < CUT_YEAR]
    evaluation = [r for r in rows if r['year'] >= CUT_YEAR]
    out = {}
    for label, sub in (('2018-21', train), ('2022-25', evaluation)):
        revised = [r for r in sub if r['revised']]
        exits = Counter(r['exit'] for r in sub)
        net = {}
        for r in sub:
            net[r['exit']] = round(net.get(r['exit'], 0.0) + r['net'], 2)
        out[label] = dict(positions=len(sub), revised=len(revised),
                          revisions=sum(r['edits'] for r in sub),
                          first_lock_cents=_distribution(revised, 'first_lock_cents'),
                          first_extreme_minus_sl_cents=_distribution(revised, 'first_extreme_minus_sl_cents'),
                          delay_s=_distribution(revised, 'delay_s'),
                          exits={k: [exits[k], net[k]] for k in sorted(exits)})
    return out


def study(mt5, log):
    report = mt5 / 'GB_2018_2025.htm'
    bounds = completed_run(log)
    positions = joined_positions(report, log, bounds)
    times, highs, lows = m1_store(mt5 / 'Bases/OANDATMS-MT5/history/GOLD.pro')
    branch = [p for p in positions if p.signature() == BRANCH]
    rows = [facts_for(p, times, highs, lows) for p in branch]
    return dict(branch=BRANCH, positions=len(positions), branch_positions=len(branch),
                report_sha256=digest(report), segments=summarize(rows), facts=rows,
                code_sha256={f.name: digest(f) for f in (Path(__file__), HERE / 'attribution.py')})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--mt5', type=Path, default=DEFAULT_MT5)
    parser.add_argument('--log', type=Path)
    parser.add_argument('--out', type=Path, default=HERE / 'results_exits.json')
    parser.add_argument('--verify', action='store_true')
    args = parser.parse_args()
    sys.setrecursionlimit(10000)
    result = study(args.mt5, args.log or args.mt5 / 'Tester/Agent-127.0.0.1-3000/logs/20261206.log')
    save(args.out, (json.dumps(result, sort_keys=True, indent=2, allow_nan=False) + '\n').encode(), args.verify)
    for label, seg in result['segments'].items():
        print(label, 'positions', seg['positions'], 'revised', seg['revised'],
              'first_lock', seg['first_lock_cents']['q'], 'extreme-sl', seg['first_extreme_minus_sl_cents']['q'])


if __name__ == '__main__':
    main()
