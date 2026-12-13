"""Exit-rule fit with native entries given; offline, no broker API.

Conditional test: does an entry-anchored trailing stop reproduce the native stop
path? Entries are received from the log, not predicted.

python -B -m research.ea_analysis.beaver.exits_sim [--verify]
"""
import argparse
import json
from bisect import bisect_right
from itertools import accumulate
from pathlib import Path

from .attribution import completed_run, joined_positions
from .exits import BRANCH, m1_store, _ts
from .levels import DEFAULT_MT5, HERE, digest
from .run import save

INITIAL = range(240, 321, 10)
DISTANCE = range(60, 141, 10)
ACTIVATION = (0, 50, 100, 150, 200, 210, 220, 250, 300)


def predict(sign, entry, fav, initial_dist, distance, act):
    """Stop in cents: fixed distance below entry until profit reaches act, then trail the extreme."""
    if sign * (fav - entry) < act:
        return entry - sign * initial_dist
    return fav - sign * distance


def build_edits(positions, times, highs, lows, signature=BRANCH):
    """One record per native stop revision, with the favourable extreme reached by then."""
    records = []
    for pid, p in enumerate(positions):
        if p.signature() != signature or not p.edits:
            continue
        entry = round(float(p.entry.fill.price) * 100)
        i = bisect_right(times, _ts(p.entry.fill.time) - 1); j = bisect_right(times, _ts(p.edits[-1][0]))
        if i >= j:
            continue
        values = highs[i:j] if p.sign == 1 else lows[i:j]
        fav = list(accumulate(values, max if p.sign == 1 else min))
        for edit_time, edit_sl, _ in p.edits:
            k = bisect_right(times, _ts(edit_time)) - 1 - i
            if 0 <= k < len(fav):
                records.append(dict(position=pid, side=p.sign, entry=entry, fav=fav[k],
                                    native_sl=round(float(edit_sl) * 100), year=int(p.exit.fill.time[:4])))
    return records


def score(records, initial_dist, distance, act):
    errors = []
    per_position = {}
    for r in records:
        pred = predict(r['side'], r['entry'], r['fav'], initial_dist, distance, act)
        err = pred - r['native_sl']
        errors.append((err, r['position']))
        per_position[r['position']] = per_position.get(r['position'], True) and err == 0
    out = summarize(errors)
    out['positions_all_exact'] = sum(per_position.values())
    out['positions'] = len(per_position)
    return out


def summarize(rows):
    """rows = iterable of (error_cents, position_id)."""
    rows = list(rows)
    return dict(edits=len(rows), exact=sum(e == 0 for e, _ in rows),
                within_10=sum(abs(e) <= 10 for e, _ in rows))


def _fit(records, initials, distances, acts):
    best = None
    for initial_dist in initials:
        for distance in distances:
            for act in acts:
                s = score(records, initial_dist, distance, act)
                key = (s['exact'], s['within_10'], s['positions_all_exact'])
                if best is None or key > best[0]:
                    best = (key, dict(initial_dist=initial_dist, distance=distance, act=act), s)
    return best[1], best[2]


def study(mt5, log):
    report = mt5 / 'GB_2018_2025.htm'
    positions = joined_positions(report, log, completed_run(log))
    times, highs, lows = m1_store(mt5 / 'Bases/OANDATMS-MT5/history/GOLD.pro')
    edits = build_edits(positions, times, highs, lows)
    train = [r for r in edits if r['year'] < 2022]
    evaluation = [r for r in edits if r['year'] >= 2022]

    full, train_full = _fit(train, INITIAL, DISTANCE, ACTIVATION)
    no_act, _ = _fit(train, INITIAL, DISTANCE, (0,))
    no_initial, _ = _fit(train, (300,), DISTANCE, ACTIVATION)

    def evaluate(params):
        return {'params': params, 'train': score(train, **params), '2022-25': score(evaluation, **params)}

    return dict(branch=BRANCH, grid=dict(initial=list(INITIAL), distance=list(DISTANCE), activation=list(ACTIVATION)),
                selected=evaluate(full), controls={'activation_fixed_zero': evaluate(no_act),
                                                   'initial_fixed_300': evaluate(no_initial)},
                edits_total=len(edits), report_sha256=digest(report),
                code_sha256={f.name: digest(f) for f in (Path(__file__), HERE / 'exits.py')})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--mt5', type=Path, default=DEFAULT_MT5)
    parser.add_argument('--log', type=Path)
    parser.add_argument('--out', type=Path, default=HERE / 'results_exits_sim.json')
    parser.add_argument('--verify', action='store_true')
    args = parser.parse_args()
    result = study(args.mt5, args.log or args.mt5 / 'Tester/Agent-127.0.0.1-3000/logs/20261206.log')
    save(args.out, (json.dumps(result, sort_keys=True, indent=2, allow_nan=False) + '\n').encode(), args.verify)
    for name, block in [('selected', result['selected']), *result['controls'].items()]:
        p = block['params']
        print(name, p, '2018-21', block['train']['exact'], '/', block['train']['edits'],
              '2022-25', block['2022-25']['exact'], '/', block['2022-25']['edits'])


if __name__ == '__main__':
    main()
