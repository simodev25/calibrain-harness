"""G02 generation: unseen years (2022 development, 2023 evaluation) and a second
pair (GBPUSD). Reuses the validated G01 engine primitives; does not modify or
rescore G01. Read-only MT5 capture only; no orders, models or holdout reads.
"""
import argparse
from collections import Counter, defaultdict
import contextlib
from datetime import date, timedelta, timezone, datetime
import hashlib
import json
import math
from pathlib import Path
import re
import sys
import time

if __package__ in (None, ''):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from research.lab.capture import SPEC_FIELDS, execution_quotes, manifest_account, native_ticks
from research.lab.market import CAPITAL, MINUTE, SERVER, ZONE, at, boundary, path_features, position_units, settle, valid_quote

OUTPUT = Path(__file__).resolve().parents[2] / 'data' / 'research-lab'


def canonical(value):
    return (json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False) + '\n').encode()


def sha(payload):
    return hashlib.sha256(payload).hexdigest()


def write_atomic(path, payload):
    import os
    import tempfile
    with tempfile.NamedTemporaryFile(dir=Path(path).parent, prefix='.g02-', delete=False) as f:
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
    import fcntl
    Path(root).mkdir(parents=True, exist_ok=True)
    with (Path(root) / '.writer.lock').open('a') as fd:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        yield

GENERATION = 'G02'
SYMBOLS = ('EURUSD.pro', 'GBPUSD.pro')
START, END = '2022-01-01', '2023-12-31'
HOLIDAYS = {'2022-01-01', '2022-04-15', '2022-12-25', '2022-12-26', '2023-01-01', '2023-04-07', '2023-12-25', '2023-12-26'}
FOLDS = ('2023-07-01', '2023-10-01', '2024-01-01')
FOLD_LABELS = ('2023H2-Q1', '2023H2-Q2')
DEV_END = FOLDS[0]  # thresholds fit on 2023 H1 only; MT5 M15 history is unavailable before late 2022
SCENARIOS = (dict(slip_bp=.5, fee_bp=.5, spread_multiplier=1),
             dict(slip_bp=1.5, fee_bp=1.5, spread_multiplier=1.5))
ARMS = {
    'G02-H04': ('efficiency', 'candidate', .5), 'G02-H04-low': ('efficiency', 'sensitivity', .4),
    'G02-H04-high': ('efficiency', 'sensitivity', .6),
    'G02-H08': ('lead', 'candidate', 'median'), 'G02-H08-low': ('lead', 'sensitivity', 'q25'),
    'G02-H08-high': ('lead', 'sensitivity', 'q75'),
    'G02-MOM': ('endpoint', 'control', None), 'G02-CASH': ('cash', 'control', None),
}


def g02_days():
    start, end = date.fromisoformat(START), date.fromisoformat(END)
    span = (end - start).days + 1
    return [d.isoformat() for d in (start + timedelta(days=i) for i in range(span))
            if d.weekday() < 5 and d.isoformat() not in HOLIDAYS]


def path_efficiency(path):
    if path is None:
        return None
    net = abs(path[-1] - path[0])
    travel = math.fsum(abs(b - a) for a, b in zip(path, path[1:]))
    return 0.0 if travel == 0 else net / travel


def efficiency_signal(path, threshold):
    if path is None:
        return None
    direction = (path[-1] > path[0]) - (path[-1] < path[0])
    return direction if direction and path_efficiency(path) >= threshold else 0


def lead_signal(path, strength=None):
    if path is None:
        return None
    move = path[-1] - path[0]
    if strength is not None and abs(move) < strength:
        return 0
    return (move > 0) - (move < 0)


def _quantile(values, fraction):
    ordered = sorted(values)
    return ordered[min(len(ordered) - 1, int(fraction * len(ordered)))] if ordered else 0.0


def capacity_bound(rows, units, leverage):
    """Non-tradable ex-post best of long/short/cash at the fixed slots."""
    result = {}
    for index, (name, costs) in enumerate((('base_usd', SCENARIOS[0]), ('stress_usd', SCENARIOS[1]))):
        total, observed = 0.0, 0
        for row in rows:
            options = []
            for side in (1, -1):
                net, _, status = settle(side, row['entry'][index], row['exit'][index], units, leverage, **costs)
                if status == 'closed':
                    options.append(net)
            if options:
                total += max(0.0, *options)
                observed += 1
        result[name] = total
        result[f'{name}_days'] = observed
    return result


def units_leverage(data):
    spec = data.get('specs', {}).get(SYMBOLS[0])
    if spec:
        return position_units(spec, data['account']['leverage'])
    return 10000.0, 30


def validate_g02_rows(rows):
    if [row['day'] for row in rows] != g02_days():
        raise ValueError('Dataset does not match the G02 frozen calendar; no outside dates permitted')
    for row in rows:
        day = row['day']
        for key, boundaries in {
            'entry': [(at(day, 13) + i, at(day, 13) + i + 10000) for i in (1000, 2000)],
            'exit': [(at(day, 15) + i, at(day, 15) + i + 10000) for i in (1000, 2000)],
        }.items():
            if len(row[key]) != len(boundaries) or any(
                    q is not None and (not valid_quote(q) or not lo <= q[0] <= hi)
                    for q, (lo, hi) in zip(row[key], boundaries)):
                raise ValueError(f'Invalid {key} archive boundary for {day}')


def input_g02_snapshot(path):
    registered = json.loads((Path(__file__).resolve().parent / 'G02_DATASET.json').read_bytes())['sha256']
    if (not isinstance(registered, str) or re.fullmatch(r'[a-f0-9]{64}', registered) is None
            or Path(path).resolve() != OUTPUT / 'datasets' / f'{registered}.json'):
        raise ValueError('Only the registered G02 snapshot is allowed; holdout reads are not implemented')
    payload = Path(path).read_bytes()
    digest = sha(payload)
    if digest != registered:
        raise ValueError('Registered G02 snapshot hash mismatch')
    data = json.loads(payload)
    account = data['account']
    if (data.get('schema') != 1 or account.get('mode') != 'demo' or account.get('read_only') is not True
            or account.get('server') != SERVER or account.get('time_basis') != {'timezone': ZONE, 'server': SERVER}
            or any(data['specs'][s]['name'] != s for s in SYMBOLS)):
        raise ValueError('Unverified demo archive or inconsistent symbol identity')
    validate_g02_rows(data['rows'])
    units_leverage(data)
    return data, digest


def _side(family, param, row, lead_thresholds):
    eur = path_features(row['eurusd'], row['eurusd_h1'], at(row['day'], 9))
    gbp = path_features(row['gbpusd'], row['gbpusd_h1'], at(row['day'], 9))
    if family == 'cash':
        return 0
    if family == 'efficiency':
        return efficiency_signal(eur, param)
    if family == 'endpoint':
        return (eur[-1] > eur[0]) - (eur[-1] < eur[0]) if eur else None
    if family == 'lead':
        return lead_signal(gbp, lead_thresholds[param])
    raise ValueError(family)


def _matched(rows, benchmark, seed=20261206):
    import random
    lookup = {r['day']: r for r in benchmark}
    rng = random.Random(seed)
    result = {}
    for start, stop in zip(FOLDS, FOLDS[1:]):
        eligible = [r for r in rows if start <= r['day'] < stop and r['net'] is not None and lookup[r['day']]['net'] is not None]
        result.update((r['day'], 0.) for r in eligible)
        for side in (-1, 1):
            n = sum(r['side'] == side for r in eligible)
            available = [r['day'] for r in eligible if lookup[r['day']]['side'] == side]
            if n > len(available):
                return None
            for day in rng.sample(available, n):
                result[day] = lookup[day]['net']
    return result


def score_g02(data, digest, run_id, registry):
    from research.lab.statistics import block_test, curve, holm, metrics, selection_diagnostics

    units, leverage = units_leverage(data)
    panel = []
    for raw in data['rows']:
        path = path_features(raw['eurusd'], raw['eurusd_h1'], at(raw['day'], 9))
        panel.append((raw, raw['day'], path))
    dev_moves = [abs(path[-1] - path[0]) for _, day, path in panel if day < FOLDS[0] and path]
    lead_thresholds = {'q25': _quantile(dev_moves, .25), 'median': _quantile(dev_moves, .5), 'q75': _quantile(dev_moves, .75)}
    dev_variance = [math.fsum(math.log(b / a) ** 2 for a, b in zip(path[1:], path[2:])) for _, day, path in panel
                    if day < FOLDS[0] and path and len(path) > 2]
    regime_cut = _quantile(dev_variance, .5) if dev_variance else None
    exec_ok = {day: all(q is not None for q in raw['entry'] + raw['exit']) for raw, day, _ in panel}
    series = {}
    for arm, (family, _, param) in ARMS.items():
        base, stress = [], []
        for raw, day, path in panel:
            side = _side(family, param, raw, lead_thresholds)
            variance = None if path is None else math.fsum(math.log(b / a) ** 2 for a, b in zip(path[1:], path[2:]))
            regime = None if regime_cut is None or variance is None else ('high' if variance > regime_cut else 'low')
            for index, (target, costs) in enumerate(zip((base, stress), SCENARIOS)):
                net, notional, status = settle(side, raw['entry'][index], raw['exit'][index], units, leverage, **costs)
                target.append(dict(day=day, side=side, net=net, notional=notional, status=status, regime=regime))
        series[arm] = (base, stress)

    oos = lambda rows: [r for r in rows if FOLDS[0] <= r['day'] < FOLDS[-1]]
    dev = lambda rows: [r for r in rows if r['day'] < FOLDS[0]]
    benchmark = oos(series['G02-MOM'][0])
    diagnostic = selection_diagnostics({k: {r['day']: r['net'] for r in oos(series[k][0])}
                                        for k, (_, role, _) in ARMS.items() if role != 'control'}, trial_count=6)
    report, p_values = {}, {}
    for key, (family, role, param) in ARMS.items():
        base, stress = series[key]
        evaluation, stressed = oos(base), oos(stress)
        item = report[key] = dict(id=key, family=family, role=role, parameter=param, reason_codes=[],
                                  status='CONTROL' if role == 'control' else 'BACKTESTING',
                                  metrics=metrics(evaluation), development=metrics(dev(base)), stress=metrics(stressed),
                                  observed_statuses=dict(Counter(r['status'] for r in evaluation)),
                                  stress_statuses=dict(Counter(r['status'] for r in stressed)), curve=curve(evaluation),
                                  feature_coverage=sum(r['side'] is not None for r in evaluation) / len(evaluation),
                                  executable_coverage=sum(exec_ok[r['day']] for r in evaluation) / len(evaluation),
                                  folds={label: metrics([r for r in evaluation if start <= r['day'] < stop])
                                         for label, (start, stop) in zip(FOLD_LABELS, zip(FOLDS, FOLDS[1:]))},
                                  regimes={m: metrics([r for r in evaluation if r['regime'] == m]) for m in ('high', 'low')},
                                  dsr=diagnostic['dsr'].get(key), pbo=diagnostic['pbo'])
        if role == 'candidate':
            placebo = _matched(evaluation, benchmark)
            current = {}
            for name, reference in (('cash', {r['day']: 0. for r in evaluation}), ('matched_exposure', placebo)):
                paired = {r['day']: r['net'] - reference[r['day']] if reference is not None and r['net'] is not None
                          and r['day'] in reference else None for r in evaluation}
                test = block_test(paired) if item['metrics']['trades'] else None
                current[name] = test
                p_values[f'{key}:{name}'] = test.get('p') if test else None
            item['comparisons'] = current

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
            'too_few_trades': m['trades'] >= 100, 'too_few_active_weeks': m['active_weeks'] >= 26,
            'no_positive_is': above(item['development']['mean_usd'], 0, strict=True),
            'no_positive_oos': above(m['mean_usd'], 0, strict=True),
            'profit_factor': above(m['profit_factor'], 1.2), 'sharpe': above(m['sharpe'], .75),
            'drawdown': m['max_drawdown'] is not None and m['max_drawdown'] <= .05,
            'negative_stress': above(item['stress']['net_usd'], 0, strict=True),
            'unstable_folds': all(above(f['net_usd'], 0, strict=True) for f in item['folds'].values()),
            'unstable_regimes': all(f['trades'] >= 20 and above(f['net_usd'], 0, strict=True) for f in item['regimes'].values()),
            'unresolved_active_outcomes': all(r['net'] is not None for scenario in series[key] for r in scenario if r['side'] in (-1, 1)),
        }
        if item['role'] == 'candidate':
            checks['sensitivity'] = all(above(report[key + tail]['metrics']['net_usd'], 0, strict=True)
                                        for tail in ('-low', '-high'))
            checks['dsr'] = above(item['dsr'], .95)
            checks['pbo'] = item['pbo'] is not None and item['pbo'] <= .30
            for name, comp in item['comparisons'].items():
                p = adjusted[f'{key}:{name}']
                if comp:
                    comp['holm_p'] = p
                checks[f'no_evidence_vs_{name}'] = (comp is not None and above(comp['low'], 0, strict=True)
                                                   and p is not None and p <= .05)
        item['reason_codes'] = [k for k, passed in checks.items() if not passed]
        item['status'] = ('ARCHIVED' if item['role'] == 'sensitivity' else
                          'REJECTED' if item['reason_codes'] else 'ROBUSTNESS_TESTING')

    experiments = list(report.values())
    study = dict(schema=1, run_id=run_id, generation=GENERATION, hypotheses_count=len(registry),
                 holdout_status='UNOPENED; G01 prospective holdout and any G02 holdout untouched',
                 dataset_sha256=digest, experiments=experiments, diagnostics=diagnostic,
                 capacity_bound=capacity_bound([raw for raw, day, _ in panel if FOLDS[0] <= day < FOLDS[-1]], units, leverage),
                 lead_thresholds=lead_thresholds, regime_training_threshold=regime_cut,
                 resources=dict(sdk_history_requests=sum(data['calls'].values()), capture_seconds=data['elapsed_seconds'],
                                research_fee_usd=0, orders_submitted=0),
                 execution_model=dict(symbol=SYMBOLS[0], size_base_units=units, capital_usd=CAPITAL,
                                      simulated_leverage=leverage, scenarios=SCENARIOS))
    return study, dict(replay=series)


def read_run(root, run_id):
    path = root / 'runs' / 'G02.json'
    if not path.exists():
        return None
    stored = json.loads(path.read_bytes())
    if stored['report']['run_id'] != run_id:
        raise ValueError('G02 already scored with a different dataset or protocol; never overwrite it')
    return stored


def publish_g02(root, report, detail):
    run_dir = root / 'runs'
    run_dir.mkdir(parents=True, exist_ok=True)
    stored = read_run(root, report['run_id'])
    if stored is not None:
        if canonical(stored) != canonical(dict(report=report, detail=detail)):
            raise ValueError('Stored G02 result no longer matches reproduced run')
        write_atomic(root / 'latest.json', canonical(stored['report']))
        return False
    write_atomic(run_dir / 'G02.json', canonical(dict(report=report, detail=detail)))
    write_atomic(root / 'latest.json', canonical(report))
    return True


def capture_g02(bridge):
    started = time.monotonic()
    counts = Counter()
    account = manifest_account(bridge.account())
    catalogue = {s['symbol'] for s in bridge.symbols()}
    if not set(SYMBOLS) <= catalogue:
        raise ValueError('Frozen exact symbol absent from demo catalogue')
    specs = {s: {k: v for k, v in bridge.symbol_info(s).items() if k in SPEC_FIELDS} for s in SYMBOLS}
    units_leverage({'specs': specs, 'account': account})

    def budget(name):
        if sum(counts.values()) >= 2400 or time.monotonic() - started > 420:
            raise RuntimeError('G02 capture budget exhausted before the full panel')
        counts[name] += 1

    days = g02_days()
    months = defaultdict(list)
    for day in days:
        months[day[:7]].append(day)
    rows = []
    for month in months.values():
        paths = {}
        for symbol in SYMBOLS:
            by_tf = {}
            for tf in ('15', '60'):
                budget(f'candles_{symbol}_{tf}')
                bars = bridge.candles(symbol, tf, start_ms=at(month[0], 9), end_ms=at(month[-1], 13) - 1)
                index = {}
                for b in bars:
                    stamp = b['time'] * 1000
                    if b['close_time'] * 1000 == stamp + int(tf) * MINUTE:
                        index[stamp] = [stamp, b['open'], b['high'], b['low'], b['close']]
                by_tf[tf] = index
            paths[symbol] = by_tf
        for day in month:
            start, decision, exit_ms = at(day, 9), at(day, 13), at(day, 15)
            read = lambda lo, hi: (budget('ticks'), native_ticks(bridge, SYMBOLS[0], lo, hi))[1]
            entry = execution_quotes(read, decision)
            exit_rows = execution_quotes(read, exit_ms)
            rows.append(dict(
                day=day,
                eurusd=[paths[SYMBOLS[0]]['15'].get(start + i * 15 * MINUTE) for i in range(16)],
                eurusd_h1=paths[SYMBOLS[0]]['60'].get(at(day, 12)),
                gbpusd=[paths[SYMBOLS[1]]['15'].get(start + i * 15 * MINUTE) for i in range(16)],
                gbpusd_h1=paths[SYMBOLS[1]]['60'].get(at(day, 12)),
                entry=entry, exit=exit_rows))
        print(f'G02 captured through {month[-1]} ({len(rows)} sessions; P&L not scored)', flush=True)
    if manifest_account(bridge.account()) != account:
        raise ValueError('Demo account metadata changed during capture')
    return dict(schema=1, account=account, specs=specs, calls=dict(counts), rows=rows,
                captured_utc=datetime.now(timezone.utc).isoformat(), elapsed_seconds=round(time.monotonic() - started, 3))


def _write_capture(output, result):
    payload = canonical(result)
    digest = sha(payload)
    path = output / f'{digest}.json'
    if path.exists():
        raise FileExistsError('Refusing to overwrite an existing G02 archive')
    path.write_bytes(payload)
    return path.name


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--capture', type=Path, help='Capture a new G02 archive into this directory')
    parser.add_argument('snapshot', nargs='?', type=Path)
    parser.add_argument('--verify', action='store_true')
    args = parser.parse_args()
    if args.capture:
        import site
        site.addsitedir(str(Path(sys.executable).parent / 'site-packages'))
        import MetaTrader5 as mt5
        import tzdata
        from ctb.broker.mt5_bridge import Mt5Bridge
        if not mt5.initialize(r'C:\Program Files\MetaTrader 5\terminal64.exe', timeout=15000):
            raise RuntimeError(f'Cannot attach to existing MT5 terminal: error {mt5.last_error()[0]}')
        try:
            result = capture_g02(Mt5Bridge(mt5, allow_trading=False, timezone_name=ZONE, timezone_server=SERVER))
            result.update(sdk=mt5.__version__, tzdata=tzdata.__version__)
            name = _write_capture(args.capture, result)
            print(f'Verified G02 demo archive: {name}', flush=True)
        finally:
            mt5.shutdown()
        return
    if not args.snapshot:
        parser.error('a registered snapshot path is required unless --capture is given')
    with exclusive(OUTPUT):
        dataset, digest = input_g02_snapshot(args.snapshot)
        names = ('g02.py', 'capture.py', 'market.py', 'strategies.py', 'runner.py', 'statistics.py',
                 'HYPOTHESIS_REGISTRY_G02.json', 'G02_DATASET.json')
        files = {p: sha((Path(__file__).resolve().parent / p).read_bytes()) for p in names}
        run_id = sha(canonical(dict(dataset=digest, protocol=files, generation=GENERATION)))
        stored = read_run(OUTPUT, run_id)
        if stored and not args.verify:
            write_atomic(OUTPUT / 'latest.json', canonical(stored['report']))
            print(f'Already evaluated: {run_id}')
            return
        if args.verify and not stored:
            parser.error('no existing G02 experiment to verify')
        register = json.loads((Path(__file__).resolve().parent / 'HYPOTHESIS_REGISTRY_G02.json').read_bytes())
        registry = [dict(h, score=sum(w * r for w, r in zip(register['weights_percent'], h['ratings'])) / 5)
                    for h in register['hypotheses']]
        started = time.monotonic()
        report, detail = score_g02(dataset, digest, run_id, registry)
        report['protocol_hashes'] = files
        report['resources']['score_seconds'] = (stored['report']['resources']['score_seconds'] if stored
                                                else round(time.monotonic() - started, 3))
        if args.verify:
            if canonical(stored) != canonical(dict(report=report, detail=detail)):
                raise ValueError('Stored G02 result no longer matches reproduced run')
        else:
            publish_g02(OUTPUT, report, detail)
        print(f'{"Reproduced" if args.verify else "Published"}: {run_id}')


if __name__ == '__main__':
    main()
