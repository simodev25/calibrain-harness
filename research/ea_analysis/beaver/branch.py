"""Isolate one sub-strategy (magic) from the native runs and describe its full life cycle.

Only orders that were FILLED have a recoverable magic; cancelled orders cannot be
attributed and are deliberately left out. Read-only, offline.

python -B -m research.ea_analysis.beaver.branch [--verify]
"""
import argparse
from collections import Counter, defaultdict
from decimal import Decimal as D
from datetime import datetime
import json
from pathlib import Path
from statistics import median

from . import short_audit as au
from .levels import HERE, digest
from .passage_source import read_period
from .passages import stamp
from .run import save

MAGICS = (945, 946, 947, 948, 949, 950, 951, 952, 953, 962, 963, 987, 988, 989)


def lifecycle(magic, orders, pos):
    rows = []
    for o in orders:
        q = pos.get(o['id'])
        if not q or q['magic'] != magic:
            continue
        rows.append(dict(place_t=o['t'], side=o['s'], price=o['px'], sl=o['sl'], tp=o['tp'],
                         fill_t=q['t'], exit_t=q['xt'], exit_px=q['xp'], why=q['why'],
                         edits=list(q['edits']), profit=q['profit'], vol=str(q['vol'])))
    return sorted(rows, key=lambda r: r['place_t'])


def _q(values):
    v = sorted(values)
    return None if not v else [v[0], v[len(v) // 4], v[len(v) // 2], v[3 * (len(v) - 1) // 4], v[-1]]


def describe(rows):
    if not rows:
        return dict(n=0)
    sl = [r['side'] * (r['price'] - r['sl']) for r in rows]
    tp = [r['side'] * (r['tp'] - r['price']) for r in rows]
    hold = [(r['exit_t'] - r['fill_t']) / 60 for r in rows]
    delay = [(r['fill_t'] - r['place_t']) / 60 for r in rows]
    fills = Counter((r['side'], r['price']) for r in rows)
    edits = Counter(len(r['edits']) for r in rows)
    first_lock = [r['side'] * (r['edits'][0][1] - r['price']) for r in rows if r['edits']]
    return dict(n=len(rows),
                sides=Counter(r['side'] for r in rows),
                sl_signature=Counter(f'{x}' for x in sl).most_common(8),
                tp_signature=Counter(f'{x}' for x in tp).most_common(8),
                place_minute_mod5=Counter(r['place_t'] % 300 for r in rows).most_common(6),
                place_minute_mod15=Counter(r['place_t'] % 900 for r in rows).most_common(6),
                place_seconds=Counter(r['place_t'] % 60 for r in rows).most_common(6),
                hold_minutes=_q(hold), delay_place_to_fill_minutes=_q(delay),
                exits=Counter(r['why'] for r in rows),
                edits_distribution=dict(edits),
                first_lock_cents=_q([round(x * 100) for x in first_lock]),
                twin_same_price=sum(v > 1 for v in fills.values()),
                examples=[dict(place=stamp(r['place_t']), side=r['side'], price=r['price'],
                               fill=stamp(r['fill_t']), exit=stamp(r['exit_t']), exit_px=r['exit_px'],
                               edits=[(stamp(t), s / 100) for t, s in r['edits']][:6]) for r in rows[:4]])


def study():
    out = {}
    for label, port, start, end in au.PERIODS:
        orders, pos, _, _ = read_period(au.DEFAULT_MT5, port, start, end)
        out[label] = {m: describe(lifecycle(m, orders, pos)) for m in MAGICS}
    return dict(periods=out, code_sha256=digest(Path(__file__)))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--verify', action='store_true')
    p.add_argument('--out', type=Path, default=HERE / 'results_branch.json')
    a = p.parse_args()
    r = study()
    save(a.out, (json.dumps(r, sort_keys=True, indent=2, default=str) + '\n').encode(), a.verify)
    for label, magics in r['periods'].items():
        for m, d in magics.items():
            if d['n']:
                print(label, m, 'n', d['n'], 'sl', d['sl_signature'][:2], 'setup min%5', d['place_minute_mod5'][:2],
                      'sec', d['place_seconds'][:2], 'exits', dict(d['exits']))


if __name__ == '__main__':
    main()
