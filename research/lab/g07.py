"""G07: simple daily counter-mechanisms on the G06 daily panel (no new capture).

Two documented "opposites" of trend, tested on 22 years of D1 bars: short-horizon
mean reversion and day-of-week seasonality (fitted on development years only).
Return space; 1 bp per position change. Read-only; no orders, models or holdout.
"""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import statistics
import sys
import time

if __package__ in (None, ''):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from research.lab.daily import (COST_BP, DEV_END, FOLDS, SYMBOLS, _series, canonical, daily_metrics,
                                strategy_returns)

GENERATION = 'G07'
OUTPUT = Path(__file__).resolve().parents[2] / 'data' / 'research-lab'
ARMS = {
    'G07-MR-5': ('reversal', (5, 'long_short')), 'G07-MR-1': ('reversal', (1, 'long_short')),
    'G07-MR-20': ('reversal', (20, 'long_short')),
    'G07-DOW': ('dow', None), 'G07-BH': ('buy_hold', None), 'G07-CASH': ('cash', None),
}
ROLES = {k: ('candidate' if k == 'G07-MR-5' else
             'sensitivity' if k in ('G07-MR-1', 'G07-MR-20', 'G07-DOW') else 'control') for k in ARMS}


def sha(payload):
    return hashlib.sha256(payload).hexdigest()


def reversal_positions(closes, lookback, mode):
    out = []
    for i, close in enumerate(closes):
        if i < lookback:
            out.append(0)
            continue
        down = close < closes[i - lookback]
        if mode == 'long_flat':
            out.append(1 if down else 0)
        else:
            out.append(1 if down else -1)
    return out


def best_weekday(dates, returns):
    by_day = {}
    for d, r in zip(dates, returns):
        by_day.setdefault(datetime.fromisoformat(d).weekday(), []).append(r)
    if not by_day:
        return None
    return max(by_day, key=lambda w: (statistics.fmean(by_day[w]), -w))


def _pooled_dev(bars_all):
    dates, returns = [], []
    for bars in bars_all.values():
        ds, closes = _series(bars)
        for i in range(1, len(closes)):
            if ds[i] < DEV_END:
                dates.append(ds[i])
                returns.append(closes[i] / closes[i - 1] - 1)
    return dates, returns


def _portfolio(family, param, bars_all, dow_weekday):
    per = {}
    ref = None
    for sym in SYMBOLS:
        bars = bars_all.get(sym)
        if not bars:
            continue
        dates, closes = _series(bars)
        if len(closes) < 300:
            continue
        if family == 'buy_hold':
            positions = [1] * len(closes)
        elif family == 'cash':
            positions = [0] * len(closes)
        elif family == 'reversal':
            positions = reversal_positions(closes, param[0], param[1])
        else:  # dow
            positions = [1 if datetime.fromisoformat(d).weekday() == dow_weekday else 0 for d in dates]
        _, net, _ = strategy_returns(closes, positions, COST_BP)
        per[sym] = dict(zip(dates, net))
        ref = set(dates) if ref is None else ref & set(dates)
    if not per:
        return {}, []
    common = sorted(ref)
    return {d: statistics.fmean(per[s][d] for s in per) for d in common}, common


def _summarize(arm, port, common):
    ev = [d for d in common if FOLDS[0] <= d < FOLDS[-1]]
    dev = [d for d in common if d < DEV_END]
    folds = {f[:4]: daily_metrics([port[d] for d in common if a <= d < b]) for f, (a, b) in zip(FOLDS[:-1], zip(FOLDS, FOLDS[1:]))}
    metrics = daily_metrics([port[d] for d in ev])
    metrics['active_days'] = sum(1 for d in ev if port[d] != 0)
    return dict(id=arm, family=ARMS[arm][0], role=ROLES[arm], parameter=ARMS[arm][1], reason_codes=[],
                status=('CONTROL' if ROLES[arm] == 'control' else 'BACKTESTING'),
                metrics=metrics, development=daily_metrics([port[d] for d in dev]), folds=folds)


def study_g07(data, digest, run_id, registry):
    from research.lab.statistics import block_test, holm

    bars_all = data['bars']
    dow_weekday = best_weekday(*_pooled_dev(bars_all))
    series, report = {}, {}
    for arm, (family, param) in ARMS.items():
        port, common = _portfolio(family, param, bars_all, dow_weekday)
        series[arm] = port
        report[arm] = _summarize(arm, port, common)

    bench_bh = series['G07-BH']
    p_values = {}
    for arm, role in ROLES.items():
        if role != 'candidate':
            continue
        for name, ref in (('cash', None), ('buy_hold', bench_bh)):
            paired = {}
            for d, v in series[arm].items():
                if d < FOLDS[0] or d >= FOLDS[-1] or v is None:
                    continue
                paired[d] = v - (0.0 if ref is None else ref.get(d)) if (ref is None or ref.get(d) is not None) else None
            test = block_test(paired) if paired else None
            report[arm].setdefault('comparisons', {})[name] = test
            p_values[f'{arm}:{name}'] = test.get('p') if test else None
    adjusted = holm(p_values)

    def above(value, threshold, strict=False):
        return value is not None and (value > threshold if strict else value >= threshold)

    for arm, item in report.items():
        if item['role'] == 'control':
            continue
        m = item['metrics']
        checks = {
            'too_few_observations': m['n'] >= 2000,
            'no_positive_is': above(item['development']['mean'], 0, strict=True),
            'no_positive_oos': above(m['mean'], 0, strict=True),
            'sharpe': above(m['sharpe'], .75), 'drawdown': m['max_dd'] is not None and m['max_dd'] >= -0.20,
            'unstable_folds': sum(above(f['mean'], 0, strict=True) for f in item['folds'].values()) >= 3,
        }
        if item['role'] == 'candidate':
            for name, comp in item['comparisons'].items():
                p = adjusted[f'{arm}:{name}']
                if comp:
                    comp['holm_p'] = p
                checks[f'no_evidence_vs_{name}'] = (comp is not None and above(comp['low'], 0, strict=True)
                                                   and p is not None and p <= .05)
        item['reason_codes'] = [k for k, passed in checks.items() if not passed]
        item['status'] = ('ARCHIVED' if item['role'] == 'sensitivity' else
                          'REJECTED' if item['reason_codes'] else 'ROBUSTNESS_TESTING')

    study = dict(schema=1, run_id=run_id, generation=GENERATION, hypotheses_count=len(registry),
                 holdout_status='UNOPENED; reserved 2026-12-06..2027-12-06 UTC untouched',
                 dataset_sha256=digest, dow_weekday=dow_weekday, experiments=list(report.values()),
                 unit='simple daily returns, equal weight across 6 majors, 1 bp per position change',
                 resources=dict(sdk_history_requests=0, capture_seconds=data['elapsed_seconds'], paid_usd=0, orders_submitted=0),
                 evaluation={'development': '2005-2015', 'evaluation': '2016-2026'})
    return study, dict(series=series)


def read_run(root, run_id):
    path = root / 'runs' / 'G07.json'
    if not path.exists():
        return None
    stored = json.loads(path.read_bytes())
    if stored['report']['run_id'] != run_id:
        raise ValueError('G07 already scored with a different dataset or protocol; never overwrite it')
    return stored


def publish(root, report, detail):
    (root / 'runs').mkdir(parents=True, exist_ok=True)
    stored = read_run(root, report['run_id'])
    if stored is not None:
        if canonical(stored) != canonical(dict(report=report, detail=detail)):
            raise ValueError('Stored G07 result no longer matches reproduced run')
        (root / 'latest.json').write_bytes(canonical(stored['report']))
        return False
    (root / 'runs' / 'G07.json').write_bytes(canonical(dict(report=report, detail=detail)))
    (root / 'latest.json').write_bytes(canonical(report))
    return True


def input_g07_snapshot(path):
    import re
    registered = json.loads((Path(__file__).resolve().parent / 'G07_DATASET.json').read_bytes())['sha256']
    if (not isinstance(registered, str) or re.fullmatch(r'[a-f0-9]{64}', registered) is None
            or Path(path).resolve() != OUTPUT / 'daily' / f'{registered}.json'):
        raise ValueError('Only the registered G07 snapshot is allowed; holdout reads are not implemented')
    payload = Path(path).read_bytes()
    if sha(payload) != registered:
        raise ValueError('Registered G07 snapshot hash mismatch')
    data = json.loads(payload)
    if data.get('schema') != 1 or any(s not in data['bars'] for s in SYMBOLS):
        raise ValueError('Incomplete G07 daily archive')
    return data, registered


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot', type=Path)
    parser.add_argument('--verify', action='store_true')
    args = parser.parse_args()
    dataset, digest = input_g07_snapshot(args.snapshot)
    names = ('g07.py', 'daily.py', 'statistics.py', 'HYPOTHESIS_REGISTRY_G07.json', 'G07_DATASET.json')
    files = {p: sha((Path(__file__).resolve().parent / p).read_bytes()) for p in names}
    run_id = sha(canonical(dict(dataset=digest, protocol=files, generation=GENERATION)))
    stored = read_run(OUTPUT, run_id)
    if stored and not args.verify:
        (OUTPUT / 'latest.json').write_bytes(canonical(stored['report']))
        print(f'Already evaluated: {run_id}')
        return
    if args.verify and not stored:
        parser.error('no existing G07 experiment to verify')
    registry = json.loads((Path(__file__).resolve().parent / 'HYPOTHESIS_REGISTRY_G07.json').read_bytes())['hypotheses']
    started = time.monotonic()
    report, detail = study_g07(dataset, digest, run_id, registry)
    report['protocol_hashes'] = files
    report['resources']['score_seconds'] = stored['report']['resources']['score_seconds'] if stored else round(time.monotonic() - started, 4)
    if args.verify:
        if canonical(stored) != canonical(dict(report=report, detail=detail)):
            raise ValueError('Stored G07 result no longer matches reproduced run')
    else:
        publish(OUTPUT, report, detail)
    print(f'{"Reproduced" if args.verify else "Published"}: {run_id}')


if __name__ == '__main__':
    main()
