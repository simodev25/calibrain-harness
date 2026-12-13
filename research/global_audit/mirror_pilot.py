"""Offline diagnostic defined in MIRROR_PROTOCOL.md; emits JSON to stdout."""
import csv
import gzip
import hashlib
import json
import math
from collections import Counter
from datetime import datetime
from fractions import Fraction
from pathlib import Path
from statistics import mean, median

HERE = Path(__file__).resolve().parent
SRC = HERE.parents[1] / 'data/analyses/2026-12-05-jev-semaine'
FILES = ['decisions.csv', 'dossiers-primaires.jsonl.gz']
K = ('target_first', 'stop_first', 'neither')


def probs(p):
    # Decimal strings in the archive are exact for the purpose of the <= tie rule.
    v = [Fraction(str(p[k])) for k in K]
    assert len(p) == 3 and all(0 <= x <= 1 for x in v) and abs(sum(v) - 1) < .031
    return [x / sum(v) for x in v]


def distance(d):
    result = []
    for a, b in [('long_bracket', 'short_bracket'), ('short_bracket', 'long_bracket')]:
        p, q = probs(d['primary'][a]['probs']), probs(d['paired_mirror'][b]['probs'])
        result.append(sum(abs(x - y) for x, y in zip(p, q)) / 2)
    return mean(result)


def ts(s):
    return datetime.fromisoformat(s).timestamp()


def run():
    cut, end = map(ts, ('2026-12-03T00:00:00+00:00', '2026-12-05T00:00:00+00:00'))
    with (SRC / FILES[0]).open(encoding='utf-8-sig', newline='') as f:
        ds = sorted(csv.DictReader(f), key=lambda r: (ts(r['utc']), int(r['id'])))
    due, kept = {}, {}
    purged = Counter()
    for r in ds:
        if r['analyse_seule'] != 'False':
            continue
        t, sym = ts(r['utc']), r['instrument']
        if t < due.get(sym, 0):
            continue
        due[sym] = math.ceil(t / 60) * 60 + 60 * int(r['horizon_min'])
        if t < cut < due[sym] or due[sym] > end:
            purged['split' if t < cut else 'end'] += 1
            continue
        r['segment'] = 'train' if t < cut else 'test'
        kept[int(r['id'])] = r
    with gzip.open(SRC / FILES[1], 'rt') as f:
        for line in f:
            d = json.loads(line)
            r = kept.get(d['decision_id'])
            if r is None:
                continue
            assert 'distance' not in r and d['symbol'] == r['instrument'] and d['utc'] == r['utc']
            r['distance'] = distance(d)
            if r['brier_jev_miroir']:
                # Independently reconstruct the archived Brier for aligned labels.
                b = mean(sum((p - int(k == r['issue_' + side])) ** 2 for k, p in
                             zip(K, probs(d['mirrored_result'][side + '_bracket']['probs'])))
                         for side in ('long', 'short'))
                assert abs(b - float(r['brier_jev_miroir'])) < 5.1e-7
    assert all('distance' in r for r in kept.values())
    train = [r for r in kept.values() if r['segment'] == 'train']
    threshold = median(r['distance'] for r in train)
    test = [r for r in kept.values() if r['segment'] == 'test']

    def summary(rows):
        labeled = [r for r in rows if r['brier_frequences'] and r['brier_jev_miroir']]
        out = {'candidates': len(rows), 'scored': len(labeled), 'symbols_scored': len({r['instrument'] for r in labeled})}
        if not labeled:
            return out
        h = [float(r['brier_frequences']) for r in labeled]
        j = [float(r['brier_jev_miroir']) for r in labeled]
        mix = [b if r['distance'] <= threshold else a for r, a, b in zip(labeled, h, j)]
        return {**out, 'baseline': mean(h), 'jev': mean(j), 'selective': mean(mix), 'gain': mean(h) - mean(mix)}

    by_day = {day: summary([r for r in test if r['utc'][:10] == day]) for day in sorted({r['utc'][:10] for r in test})}
    all_scores = summary(test)
    return {'sha256_inputs': {f: hashlib.sha256((SRC / f).read_bytes()).hexdigest() for f in FILES},
            'train_n': len(train), 'threshold': float(threshold), 'cut_exact': str(threshold),
            'test_exact_ties': sum(r['distance'] == threshold for r in test), 'purged': dict(purged), 'test': all_scores,
            'low_disagreement': summary([r for r in test if r['distance'] <= threshold]),
            'high_disagreement': summary([r for r in test if r['distance'] > threshold]), 'days': by_day,
            'passes_pilot_screen': all_scores.get('gain', 0) >= .005 and all_scores['scored'] >= 30
            and len(by_day) == 2 and all(v.get('gain', 0) > 0 for v in by_day.values())}


if __name__ == '__main__':
    print(json.dumps(run(), indent=2, allow_nan=False))
