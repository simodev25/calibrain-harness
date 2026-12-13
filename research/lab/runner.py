"""Bounded, replayable G01 research cycle. No terminal/model imports or holdout reader."""
import argparse
from collections import Counter
import contextlib
import fcntl
import hashlib
import json
import math
import os
from pathlib import Path
import random
import re
from statistics import median
import tempfile
import time

from .market import CAPITAL, MINUTE, SERVER, SYMBOLS, ZONE, at, opportunity_days, path_features, position_units, settle, valid_quote
from .strategies import endpoint, residence, triangle

HERE = Path(__file__).resolve().parent
OUTPUT = HERE.parents[1] / 'data' / 'research-lab'
ARMS = {
    'G01-H07': ('residence', 'candidate', 11), 'G01-H07-low': ('residence', 'sensitivity', 10),
    'G01-H07-high': ('residence', 'sensitivity', 12), 'G01-H03': ('triangle', 'candidate', .1),
    'G01-H03-low': ('triangle', 'sensitivity', 0.), 'G01-H03-high': ('triangle', 'sensitivity', .2),
    'G01-H01': ('endpoint', 'control', None), 'G01-CASH': ('cash', 'control', None),
}
SCENARIOS = (
    dict(slip_bp=.5, fee_bp=.5, spread_multiplier=1),
    dict(slip_bp=1.5, fee_bp=1.5, spread_multiplier=1.5),
)
FOLDS = ('2025-01-01', '2025-04-01', '2025-07-01', '2025-10-01', '2026-01-01')


def sha(payload):
    return hashlib.sha256(payload).hexdigest()


def canonical(value):
    return (json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False) + '\n').encode()


def validate_rows(rows):
    if [row['day'] for row in rows] != opportunity_days():
        raise ValueError('Dataset does not match the G01 frozen calendar; no outside dates permitted')
    for row in rows:
        day = row['day']
        decision, expiry = at(day, 13), at(day, 15)
        for key, boundaries in {
            'signal': [(decision - 5000, decision - 1)] * 3,
            'entry': [(decision + i, decision + i + 10000) for i in (1000, 2000)],
            'exit': [(expiry + i, expiry + i + 10000) for i in (1000, 2000)],
        }.items():
            if len(row[key]) != len(boundaries) or any(
                    q is not None and (not valid_quote(q) or not low <= q[0] <= high)
                    for q, (low, high) in zip(row[key], boundaries)):
                raise ValueError(f'Invalid {key} archive boundary for {day}')


def input_snapshot(path):
    registered = json.loads((HERE / 'G01_DATASET.json').read_bytes())['sha256']
    if (not isinstance(registered, str) or re.fullmatch(r'[a-f0-9]{64}', registered) is None or
            path.resolve() != OUTPUT / 'datasets' / f'{registered}.json'):
        raise ValueError('Only the registered discovery snapshot is allowed; holdout reads are not implemented')
    payload = path.read_bytes()
    digest = sha(payload)
    if digest != registered:
        raise ValueError('Snapshot must be addressed by its SHA-256; hash mismatch')
    data = json.loads(payload)
    account = data['account']
    if (data.get('schema') != 1 or account.get('mode') != 'demo' or account.get('read_only') is not True or
            account.get('server') != SERVER or account.get('time_basis') != {'timezone': ZONE, 'server': SERVER} or
            any(data['specs'][s]['name'] != s for s in SYMBOLS)):
        raise ValueError('Unverified demo archive or inconsistent symbol identity')
    validate_rows(data['rows'])
    position_units(data['specs'][SYMBOLS[0]], account['leverage'])
    return data, digest


def volatility(path):
    return None if path is None else math.fsum(math.log(b / a)**2 for a, b in zip(path[1:], path[2:]))


def matched(rows, benchmark, seed=20261206):
    """Post-hoc exposure placebo, not a causal deployable policy."""
    lookup = {row['day']: row for row in benchmark}
    rng = random.Random(seed)
    result = {}
    for start, stop in zip(FOLDS, FOLDS[1:]):
        eligible = [r for r in rows if start <= r['day'] < stop and r['net'] is not None and
                    lookup[r['day']]['net'] is not None]
        if any(start <= r['day'] < stop and r['side'] in (-1, 1) and r['net'] is not None and
               lookup[r['day']]['net'] is None for r in rows):
            return None
        result.update((r['day'], 0.) for r in eligible)
        for side in (-1, 1):
            n = sum(r['side'] == side for r in eligible)
            available = [r['day'] for r in eligible if lookup[r['day']]['side'] == side]
            if n > len(available):
                return None
            for day in rng.sample(available, n):
                result[day] = lookup[day]['net']
    return result


def evolution(registry, experiments):
    """Prioritize untested, materially different mechanisms; never auto-admit code."""
    codes = {code for arm in experiments if arm['role'] == 'candidate' for code in arm['reason_codes']}
    hints = {'G01-H12': {'no_positive_oos', 'negative_stress', 'too_few_trades'},
             'G01-H10': {'unresolved_active_outcomes', 'insufficient_executable_coverage'},
             'G01-H04': {'negative_stress', 'unresolved_active_outcomes'}}
    return sorted([
        dict(id=h['id'], title=h['title'], state='HYPOTHESIS_DEFINED', required_data=h['datasets'],
             blocker=h['decision'], priority=h['score'] + 5 * len(hints.get(h['id'], set()) & codes))
        for h in registry if h['id'] not in ARMS], key=lambda h: (-h['priority'], h['id']))


def score(data, digest, run_id, registry):
    from .statistics import block_test, curve, holm, metrics, selection_diagnostics

    units, leverage = position_units(data['specs'][SYMBOLS[0]], data['account']['leverage'])
    panel = []
    for raw in data['rows']:
        day = raw['day']
        path = path_features(raw['m15'], raw['h1'], at(day, 9))
        panel.append((raw, day, path, volatility(path)))

    # Quarterly training stops before the first evaluation session. All traded labels stay intraday.
    training_starts = (FOLDS[0], *FOLDS[:-1])
    regime_thresholds = {}
    for start in set(training_starts):
        prior = [v for _, day, _, v in panel if day < start and v is not None]
        regime_thresholds[start] = median(prior) if prior else None
    execution_opportunities = {day: all(q is not None for q in raw['entry'] + raw['exit']) for raw, day, _, _ in panel}
    series = {}
    for arm_id, (family, _, param) in ARMS.items():
        base, stress = [], []
        for raw, day, path, v in panel:
            side = (0 if family == 'cash' else endpoint(path) if family == 'endpoint' else
                    residence(path, param) if family == 'residence' else triangle(raw['signal'], at(day, 13), param))
            start = max((f for f in FOLDS[:-1] if f <= day), default=FOLDS[0])
            cut = regime_thresholds[start]
            regime = None if cut is None or v is None else 'high' if v > cut else 'low'
            for i, (target, costs) in enumerate(zip((base, stress), SCENARIOS)):
                entry, exit_quote = raw['entry'][i], raw['exit'][i]
                net, notional, status = settle(side, entry, exit_quote, units, leverage, **costs)
                target.append(dict(day=day, side=side, net=net, notional=notional, status=status, regime=regime,
                                   entry_ms=entry[0] if status in ('closed', 'exit_unknown') else None,
                                   exit_ms=exit_quote[0] if status == 'closed' else None))
        series[arm_id] = (base, stress)

    def oos(rows):
        return [r for r in rows if FOLDS[0] <= r['day'] < FOLDS[-1]]

    def dev(rows):
        return [r for r in rows if r['day'] < FOLDS[0]]

    report, p_values, nulls = {}, {}, {}
    benchmark = oos(series['G01-H01'][0])
    diagnostic = selection_diagnostics({key: {r['day']: r['net'] for r in oos(series[key][0])}
                                        for key, (_, role, _) in ARMS.items() if role != 'control'}, trial_count=6)
    for key, (family, role, parameter) in ARMS.items():
        base, stress = series[key]
        evaluation, stressed = oos(base), oos(stress)
        current = report[key] = dict(id=key, family=family, role=role, parameter=parameter, reason_codes=[],
                                    status='CONTROL' if role == 'control' else 'BACKTESTING',
                                    metrics=metrics(evaluation), development=metrics(dev(base)), stress=metrics(stressed),
                                    observed_statuses=dict(Counter(r['status'] for r in evaluation)),
                                    stress_statuses=dict(Counter(r['status'] for r in stressed)),
                                    curve=curve(evaluation),
                                    feature_coverage=sum(r['side'] is not None for r in evaluation) / len(evaluation),
                                    executable_coverage=sum(execution_opportunities[r['day']] for r in evaluation) / len(evaluation),
                                    folds={f'2025-Q{i}': metrics([r for r in evaluation if start <= r['day'] < stop])
                                           for i, (start, stop) in enumerate(zip(FOLDS, FOLDS[1:]), 1)},
                                    regimes={m: metrics([r for r in evaluation if r['regime'] == m]) for m in ('high', 'low')},
                                    dsr=diagnostic['dsr'].get(key), pbo=diagnostic['pbo'])
        if role == 'candidate':
            placebo = matched(evaluation, benchmark)
            baseline_known = {r['day'] for r in benchmark if r['net'] is not None}
            controls = {'cash': {r['day']: 0. for r in evaluation if r['day'] in baseline_known},
                        'matched_exposure': placebo}
            current['comparisons'] = {}
            for name, reference in controls.items():
                paired = {r['day']: r['net'] - reference[r['day']] if reference is not None and
                          r['net'] is not None and r['day'] in reference else None for r in evaluation}
                test = block_test(paired) if current['metrics']['trades'] else None
                current['comparisons'][name] = test
                p_values[f'{key}:{name}'] = test.get('p') if test else None
            nulls[key] = placebo

    def above(value, threshold, strict=False):
        return value is not None and (value > threshold if strict else value >= threshold)

    adjusted = holm(p_values)
    for key, item in report.items():
        if item['role'] == 'control':
            continue
        m = item['metrics']
        checks = {
            'insufficient_feature_coverage': item['feature_coverage'] >= .95,
            'insufficient_executable_coverage': item['executable_coverage'] >= .95,
            'too_few_trades': m['trades'] >= 100,
            'too_few_active_weeks': m['active_weeks'] >= 26,
            'no_positive_is': above(item['development']['mean_usd'], 0, strict=True),
            'no_positive_oos': above(m['mean_usd'], 0, strict=True),
            'profit_factor': above(m['profit_factor'], 1.2),
            'sharpe': above(m['sharpe'], .75),
            'drawdown': m['max_drawdown'] is not None and m['max_drawdown'] <= .05,
            'negative_stress': above(item['stress']['net_usd'], 0, strict=True),
            'unstable_folds': sum(above(f['net_usd'], 0, strict=True) for f in item['folds'].values()) >= 3,
            'unstable_regimes': all(f['trades'] >= 20 and above(f['net_usd'], 0, strict=True) for f in item['regimes'].values()),
            'unresolved_active_outcomes': all(r['net'] is not None for scenario in series[key] for r in scenario
                                              if r['side'] in (-1, 1)),
        }
        if item['role'] == 'candidate':
            checks['sensitivity'] = all(above(report[key + tail]['metrics']['net_usd'], 0, strict=True) and
                                        all(r['net'] is not None for r in oos(series[key + tail][0])
                                            if r['side'] in (-1, 1)) for tail in ('-low', '-high'))
            checks['dsr'] = above(item['dsr'], .95)
            checks['pbo'] = item['pbo'] is not None and item['pbo'] <= .30
            for name, comp in item['comparisons'].items():
                p = adjusted[f'{key}:{name}']
                if comp:
                    comp['holm_p'] = p
                checks[f'no_evidence_vs_{name}'] = (comp is not None and above(comp['low'], 0, strict=True) and
                                                   p is not None and p <= .05)
        item['reason_codes'] = [k for k, passed in checks.items() if not passed]
        item['status'] = ('ARCHIVED' if item['role'] == 'sensitivity' else
                          'REJECTED' if item['reason_codes'] else 'ROBUSTNESS_TESTING')

    experiments = list(report.values())
    study = dict(schema=1, run_id=run_id, generation='G01', hypotheses_count=len(registry),
                 holdout_status='UNOPENED; prospective 2026-12-07 through 2027-12-06 UTC',
                 dataset_sha256=digest, experiments=experiments, diagnostics=diagnostic,
                 regime_training_thresholds=regime_thresholds, next_generation=evolution(registry, experiments),
                 resources=dict(sdk_history_requests=sum(data['calls'].values()), capture_seconds=data['elapsed_seconds'],
                                research_fee_usd=0, orders_submitted=0),
                 execution_model=dict(symbol=SYMBOLS[0], size_base_units=units, capital_usd=CAPITAL,
                                      simulated_leverage=leverage, scenarios=SCENARIOS))
    return study, dict(replay=series, matched_controls=nulls)


def write_atomic(path, payload):
    with tempfile.NamedTemporaryFile(dir=path.parent, prefix='.lab-', delete=False) as f:
        temp = Path(f.name)
        try:
            f.write(payload)
            f.flush()
            os.fsync(f.fileno())
            os.replace(temp, path)
        finally:
            temp.unlink(missing_ok=True)


@contextlib.contextmanager
def exclusive(root):
    root.mkdir(parents=True, exist_ok=True)
    with (root / '.writer.lock').open('a') as fd:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        yield


def read_run(root, run_id):
    path = root / 'runs' / 'G01.json'
    if not path.exists():
        return None
    stored = json.loads(path.read_bytes())
    if stored['report']['run_id'] != run_id:
        raise ValueError('G01 already scored with a different dataset or protocol; never overwrite or retune it')
    return stored


def publish(root, report, detail):
    """One bundle is the authoritative commit; latest is a repairable read model."""
    run_dir = root / 'runs'
    run_dir.mkdir(parents=True, exist_ok=True)
    stored = read_run(root, report['run_id'])
    if stored is not None:
        if canonical(stored) != canonical(dict(report=report, detail=detail)):
            raise ValueError('Stored result no longer matches reproduced run')
        write_atomic(root / 'latest.json', canonical(stored['report']))
        return False
    write_atomic(run_dir / 'G01.json', canonical(dict(report=report, detail=detail)))
    write_atomic(root / 'latest.json', canonical(report))
    return True


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot', type=Path)
    parser.add_argument('--verify', action='store_true', help='Replay an existing run and compare scientific results')
    args = parser.parse_args()
    with exclusive(OUTPUT):
        dataset, digest = input_snapshot(args.snapshot)
        names = ('capture.py', 'market.py', 'strategies.py', 'runner.py', 'statistics.py',
                 'HYPOTHESIS_REGISTRY.json', 'G01_DATASET.json', 'LAB_ARCHITECTURE.md')
        files = {p: sha((HERE / p).read_bytes()) for p in names}
        run_id = sha(canonical(dict(dataset=digest, protocol=files)))
        stored = read_run(OUTPUT, run_id)
        if stored and not args.verify:
            write_atomic(OUTPUT / 'latest.json', canonical(stored['report']))
            print(f'Already evaluated: {run_id}')
            return
        if args.verify and not stored:
            parser.error('no existing experiment to verify')
        register = json.loads((HERE / 'HYPOTHESIS_REGISTRY.json').read_bytes())
        registry = [dict(h, score=sum(w * r for w, r in zip(register['weights_percent'], h['ratings'])) / 5)
                    for h in register['hypotheses']]
        started = time.monotonic()
        report, detail = score(dataset, digest, run_id, registry)
        report['protocol_hashes'] = files
        capture_history = json.loads((HERE / 'G01_DATASET.json').read_bytes())
        report['resources']['quarantined_sdk_history_requests'] = capture_history['previous_unscored_history_requests']
        report['resources']['quarantined_capture_seconds'] = capture_history['previous_unscored_capture_seconds']
        report['resources']['score_seconds'] = (stored['report']['resources']['score_seconds'] if stored else
                                                round(time.monotonic() - started, 3))
        if args.verify:
            if canonical(stored) != canonical(dict(report=report, detail=detail)):
                raise ValueError('Stored result no longer matches reproduced run')
        else:
            publish(OUTPUT, report, detail)
        print(f'{"Reproduced" if args.verify else "Published"}: {run_id}')


if __name__ == '__main__':
    main()
