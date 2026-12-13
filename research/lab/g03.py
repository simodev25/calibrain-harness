"""G03 confirmation: the path-efficiency and cross-pair-lead rules frozen by G02,
evaluated on a held-out year (2026-01-01..2026-11-30) the lab has never touched and
that ends before the reserved 2026-12-07 prospective holdout. No parameters are refit.
Read-only MT5 capture only; no orders, models or holdout reads.
"""
import argparse
from collections import Counter, defaultdict
import contextlib
from datetime import date, timedelta, timezone, datetime
import hashlib
import json
import math
from pathlib import Path
import random
import re
import sys
import time

if __package__ in (None, ''):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from research.lab.capture import SPEC_FIELDS, execution_quotes, manifest_account, native_ticks
from research.lab.g02 import efficiency_signal, lead_signal, path_efficiency, units_leverage
from research.lab.market import CAPITAL, MINUTE, SERVER, ZONE, at, boundary, path_features, position_units, settle, valid_quote

GENERATION = 'G03'
SYMBOLS = ('EURUSD.pro', 'GBPUSD.pro')
START, END = '2026-01-01', '2026-11-30'
HOLIDAYS = {'2026-01-01', '2026-04-03'}
FOLDS = ('2026-01-01', '2026-04-01', '2026-07-01', '2026-10-01', '2026-12-01')
FOLD_LABELS = ('2026-Q1', '2026-Q2', '2026-Q3', '2026-Q4')
SCENARIOS = (dict(slip_bp=.5, fee_bp=.5, spread_multiplier=1),
             dict(slip_bp=1.5, fee_bp=1.5, spread_multiplier=1.5))
# Frozen verbatim from the G02 report (no refit on 2026). See tests/test_research_lab_g03.py.
REGIME_CUT = 3.954399583874675e-06
LEAD_THRESHOLDS = {'median': 0.0017100000000001003, 'q25': 0.0006699999999999484, 'q75': 0.002650000000000041}
ARMS = {
    'G03-H04': ('efficiency', .5), 'G03-H04-low': ('efficiency', .4), 'G03-H04-high': ('efficiency', .6),
    'G03-H08': ('lead', 'median'), 'G03-H08-low': ('lead', 'q25'), 'G03-H08-high': ('lead', 'q75'),
    'G03-MOM': ('endpoint', None), 'G03-CASH': ('cash', None),
}
ROLES = {k: ('candidate' if k in ('G03-H04', 'G03-H08') else
             'sensitivity' if '-low' in k or '-high' in k else 'control') for k in ARMS}
OUTPUT = Path(__file__).resolve().parents[2] / 'data' / 'research-lab'


def canonical(value):
    return (json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False) + '\n').encode()


def sha(payload):
    return hashlib.sha256(payload).hexdigest()


def write_atomic(path, payload):
    import os
    import tempfile
    with tempfile.NamedTemporaryFile(dir=Path(path).parent, prefix='.g03-', delete=False) as f:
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


def g03_days():
    start, end = date.fromisoformat(START), date.fromisoformat(END)
    span = (end - start).days + 1
    return [d.isoformat() for d in (start + timedelta(days=i) for i in range(span))
            if d.weekday() < 5 and d.isoformat() not in HOLIDAYS]


def validate_g03_rows(rows):
    if [row['day'] for row in rows] != g03_days():
        raise ValueError('Dataset does not match the G03 frozen calendar; no outside dates permitted')
    if rows and rows[-1]['day'] >= '2026-12-07':
        raise ValueError('G03 must never read into the reserved prospective holdout')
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


def input_g03_snapshot(path):
    registered = json.loads((Path(__file__).resolve().parent / 'G03_DATASET.json').read_bytes())['sha256']
    if (not isinstance(registered, str) or re.fullmatch(r'[a-f0-9]{64}', registered) is None
            or Path(path).resolve() != OUTPUT / 'datasets' / f'{registered}.json'):
        raise ValueError('Only the registered G03 snapshot is allowed; holdout reads are not implemented')
    payload = Path(path).read_bytes()
    digest = sha(payload)
    if digest != registered:
        raise ValueError('Registered G03 snapshot hash mismatch')
    data = json.loads(payload)
    account = data['account']
    if (data.get('schema') != 1 or account.get('mode') != 'demo' or account.get('read_only') is not True
            or account.get('server') != SERVER or account.get('time_basis') != {'timezone': ZONE, 'server': SERVER}
            or any(data['specs'][s]['name'] != s for s in SYMBOLS)):
        raise ValueError('Unverified demo archive or inconsistent symbol identity')
    validate_g03_rows(data['rows'])
    units_leverage(data)
    return data, digest


def _side(family, param, row):
    eur = path_features(row['eurusd'], row['eurusd_h1'], at(row['day'], 9))
    gbp = path_features(row['gbpusd'], row['gbpusd_h1'], at(row['day'], 9))
    if family == 'cash':
        return 0
    if family == 'efficiency':
        return efficiency_signal(eur, param)
    if family == 'endpoint':
        return (eur[-1] > eur[0]) - (eur[-1] < eur[0]) if eur else None
    if family == 'lead':
        return lead_signal(gbp, LEAD_THRESHOLDS[param])
    raise ValueError(family)


def _matched(rows, benchmark, seed=20261206):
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


def capacity_bound(rows, units, leverage):
    result = {}
    for index, (name, costs) in enumerate((('base_usd', SCENARIOS[0]), ('stress_usd', SCENARIOS[1]))):
        total = 0.0
        for row in rows:
            options = [settle(side, row['entry'][index], row['exit'][index], units, leverage, **costs)[0]
                       for side in (1, -1)]
            options = [o for o in options if o is not None]
            if options:
                total += max(0.0, *options)
        result[name] = total
    return result


def score_g03(data, digest, run_id, registry):
    from research.lab.statistics import block_test, curve, holm, metrics, selection_diagnostics

    units, leverage = units_leverage(data)
    panel = [(raw, raw['day']) for raw in data['rows']]
    exec_ok = {day: all(q is not None for q in raw['entry'] + raw['exit']) for raw, day in panel}
    series = {}
    for arm, (family, param) in ARMS.items():
        base, stress = [], []
        for raw, day in panel:
            side = _side(family, param, raw)
            eur = None if side is None else path_features(raw['eurusd'], raw['eurusd_h1'], at(day, 9))
            variance = None if eur is None else math.fsum(math.log(b / a) ** 2 for a, b in zip(eur[1:], eur[2:]))
            regime = 'unknown' if variance is None else ('high' if variance > REGIME_CUT else 'low')
            for index, (target, costs) in enumerate(zip((base, stress), SCENARIOS)):
                net, notional, status = settle(side, raw['entry'][index], raw['exit'][index], units, leverage, **costs)
                target.append(dict(day=day, side=side, net=net, notional=notional, status=status, regime=regime))
        series[arm] = (base, stress)

    oos = lambda rows: [r for r in rows if FOLDS[0] <= r['day'] < FOLDS[-1]]
    benchmark = oos(series['G03-MOM'][0])
    diagnostic = selection_diagnostics({k: {r['day']: r['net'] for r in oos(series[k][0])}
                                        for k, role in ROLES.items() if role != 'control'}, trial_count=6)
    report, p_values = {}, {}
    for key, (family, param) in ARMS.items():
        role = ROLES[key]
        base, stress = series[key]
        evaluation, stressed = oos(base), oos(stress)
        item = report[key] = dict(id=key, family=family, role=role, parameter=param, reason_codes=[],
                                  status='CONTROL' if role == 'control' else 'BACKTESTING',
                                  metrics=metrics(evaluation), stress=metrics(stressed),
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
            'no_positive_oos': above(m['mean_usd'], 0, strict=True),
            'profit_factor': above(m['profit_factor'], 1.2), 'sharpe': above(m['sharpe'], .75),
            'drawdown': m['max_drawdown'] is not None and m['max_drawdown'] <= .05,
            'negative_stress': above(item['stress']['net_usd'], 0, strict=True),
            'unstable_folds': sum(above(f['net_usd'], 0, strict=True) for f in item['folds'].values()) >= 3,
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

    study = dict(schema=1, run_id=run_id, generation=GENERATION, hypotheses_count=len(registry),
                 holdout_status='UNOPENED; reserved 2026-12-06..2027-12-06 UTC untouched (G03 ends 2026-11-30)',
                 dataset_sha256=digest, experiments=list(report.values()), diagnostics=diagnostic,
                 capacity_bound=capacity_bound([raw for raw, day in panel if FOLDS[0] <= day < FOLDS[-1]], units, leverage),
                 frozen={'efficiency_threshold': .5, 'lead_thresholds': LEAD_THRESHOLDS, 'regime_cut': REGIME_CUT,
                         'source': 'G02 report, no refit'},
                 resources=dict(sdk_history_requests=sum(data['calls'].values()), capture_seconds=data['elapsed_seconds'],
                                research_fee_usd=0, orders_submitted=0),
                 execution_model=dict(symbol=SYMBOLS[0], size_base_units=units, capital_usd=CAPITAL,
                                      simulated_leverage=leverage, scenarios=SCENARIOS))
    return study, dict(replay=series)


def read_run(root, run_id):
    path = root / 'runs' / 'G03.json'
    if not path.exists():
        return None
    stored = json.loads(path.read_bytes())
    if stored['report']['run_id'] != run_id:
        raise ValueError('G03 already scored with a different dataset or protocol; never overwrite it')
    return stored


def publish_g03(root, report, detail):
    run_dir = root / 'runs'
    run_dir.mkdir(parents=True, exist_ok=True)
    stored = read_run(root, report['run_id'])
    if stored is not None:
        if canonical(stored) != canonical(dict(report=report, detail=detail)):
            raise ValueError('Stored G03 result no longer matches reproduced run')
        write_atomic(root / 'latest.json', canonical(stored['report']))
        return False
    write_atomic(run_dir / 'G03.json', canonical(dict(report=report, detail=detail)))
    write_atomic(root / 'latest.json', canonical(report))
    return True


def capture_g03(bridge):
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
            raise RuntimeError('G03 capture budget exhausted before the full panel')
        counts[name] += 1

    months = defaultdict(list)
    for day in g03_days():
        months[day[:7]].append(day)
    rows = []
    for month in months.values():
        paths = {}
        for symbol in SYMBOLS:
            by_tf = {}
            for tf in ('15', '60'):
                budget(f'candles_{symbol}_{tf}')
                bars = bridge.candles(symbol, tf, start_ms=at(month[0], 9), end_ms=at(month[-1], 13) - 1)
                by_tf[tf] = {b['time'] * 1000: [b['time'] * 1000, b['open'], b['high'], b['low'], b['close']]
                             for b in bars if b['close_time'] * 1000 == b['time'] * 1000 + int(tf) * MINUTE}
            paths[symbol] = by_tf
        for day in month:
            start, decision, exit_ms = at(day, 9), at(day, 13), at(day, 15)
            read = lambda lo, hi: (budget('ticks'), native_ticks(bridge, SYMBOLS[0], lo, hi))[1]
            rows.append(dict(
                day=day,
                eurusd=[paths[SYMBOLS[0]]['15'].get(start + i * 15 * MINUTE) for i in range(16)],
                eurusd_h1=paths[SYMBOLS[0]]['60'].get(at(day, 12)),
                gbpusd=[paths[SYMBOLS[1]]['15'].get(start + i * 15 * MINUTE) for i in range(16)],
                gbpusd_h1=paths[SYMBOLS[1]]['60'].get(at(day, 12)),
                entry=execution_quotes(read, decision), exit=execution_quotes(read, exit_ms)))
        print(f'G03 captured through {month[-1]} ({len(rows)} sessions; P&L not scored)', flush=True)
    if manifest_account(bridge.account()) != account:
        raise ValueError('Demo account metadata changed during capture')
    return dict(schema=1, account=account, specs=specs, calls=dict(counts), rows=rows,
                captured_utc=datetime.now(timezone.utc).isoformat(), elapsed_seconds=round(time.monotonic() - started, 3))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--capture', type=Path, help='Capture a new G03 archive into this directory')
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
            result = capture_g03(Mt5Bridge(mt5, allow_trading=False, timezone_name=ZONE, timezone_server=SERVER))
            result.update(sdk=mt5.__version__, tzdata=tzdata.__version__)
            payload = canonical(result)
            digest = sha(payload)
            path = args.capture / f'{digest}.json'
            if path.exists():
                raise FileExistsError('Refusing to overwrite an existing G03 archive')
            path.write_bytes(payload)
            print(f'Verified G03 demo archive: {path.name}', flush=True)
        finally:
            mt5.shutdown()
        return
    if not args.snapshot:
        parser.error('a registered snapshot path is required unless --capture is given')
    with exclusive(OUTPUT):
        dataset, digest = input_g03_snapshot(args.snapshot)
        names = ('g03.py', 'g02.py', 'capture.py', 'market.py', 'runner.py', 'statistics.py',
                 'HYPOTHESIS_REGISTRY_G03.json', 'G03_DATASET.json')
        files = {p: sha((Path(__file__).resolve().parent / p).read_bytes()) for p in names}
        run_id = sha(canonical(dict(dataset=digest, protocol=files, generation=GENERATION)))
        stored = read_run(OUTPUT, run_id)
        if stored and not args.verify:
            write_atomic(OUTPUT / 'latest.json', canonical(stored['report']))
            print(f'Already evaluated: {run_id}')
            return
        if args.verify and not stored:
            parser.error('no existing G03 experiment to verify')
        registry = json.loads((Path(__file__).resolve().parent / 'HYPOTHESIS_REGISTRY_G03.json').read_bytes())['hypotheses']
        started = time.monotonic()
        report, detail = score_g03(dataset, digest, run_id, registry)
        report['protocol_hashes'] = files
        report['resources']['score_seconds'] = (stored['report']['resources']['score_seconds'] if stored
                                                else round(time.monotonic() - started, 3))
        if args.verify:
            if canonical(stored) != canonical(dict(report=report, detail=detail)):
                raise ValueError('Stored G03 result no longer matches reproduced run')
        else:
            publish_g03(OUTPUT, report, detail)
        print(f'{"Reproduced" if args.verify else "Published"}: {run_id}')


if __name__ == '__main__':
    main()
