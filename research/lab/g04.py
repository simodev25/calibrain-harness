"""G04: cross-sectional FX momentum on a basket of six majors (a panel mechanism,
distinct from the single-asset G01-G03 families). Discovery on 2023; evaluation on
2024. Read-only MT5 capture only; no orders, models or holdout reads.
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
from research.lab.market import CAPITAL, MINUTE, SERVER, ZONE, at, path_features, position_units, settle, valid_quote

GENERATION = 'G04'
SYMBOLS = ('EURUSD.pro', 'GBPUSD.pro', 'USDJPY.pro', 'AUDUSD.pro', 'USDCAD.pro', 'NZDUSD.pro')
START, END = '2023-01-01', '2024-12-31'
HOLIDAYS = {'2023-01-01', '2023-04-07', '2023-12-25', '2023-12-26', '2024-01-01', '2024-03-29', '2024-12-25', '2024-12-26'}
FOLDS = ('2024-01-01', '2024-04-01', '2024-07-01', '2024-10-01', '2025-01-01')
FOLD_LABELS = ('2024-Q1', '2024-Q2', '2024-Q3', '2024-Q4')
DEV_END = FOLDS[0]  # 2023 = development; 2024 = evaluation
SCENARIOS = (dict(slip_bp=.5, fee_bp=.5, spread_multiplier=1),
             dict(slip_bp=1.5, fee_bp=1.5, spread_multiplier=1.5))
LOT = 0.10
OUTPUT = Path(__file__).resolve().parents[2] / 'data' / 'research-lab'
ARMS = {
    'G04-XS-2': ('xs', 2), 'G04-XS-1': ('xs', 1), 'G04-XS-3': ('xs', 3),
    'G04-LONG': ('long', None), 'G04-RAND': ('rand', 2), 'G04-CASH': ('cash', None),
}
ROLES = {k: ('candidate' if k == 'G04-XS-2' else 'sensitivity' if k in ('G04-XS-1', 'G04-XS-3') else 'control')
         for k in ARMS}


def canonical(value):
    return (json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False) + '\n').encode()


def sha(payload):
    return hashlib.sha256(payload).hexdigest()


def write_atomic(path, payload):
    import os
    import tempfile
    with tempfile.NamedTemporaryFile(dir=Path(path).parent, prefix='.g04-', delete=False) as f:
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


def g04_days():
    start, end = date.fromisoformat(START), date.fromisoformat(END)
    span = (end - start).days + 1
    return [d.isoformat() for d in (start + timedelta(days=i) for i in range(span))
            if d.weekday() < 5 and d.isoformat() not in HOLIDAYS]


def cross_sectional_signal(returns, k):
    valid = {s: r for s, r in returns.items() if r is not None}
    if k < 1 or len(valid) < 2 * k:
        return None
    ranked = sorted(valid, key=lambda s: (-valid[s], s))
    return tuple(ranked[:k]), tuple(ranked[-k:])


def random_signal(returns, k, seed=20261206):
    valid = {s: r for s, r in returns.items() if r is not None}
    if k < 1 or len(valid) < 2 * k:
        return None
    ordered = sorted(valid)
    rng = random.Random(seed)
    rng.shuffle(ordered)
    return tuple(sorted(ordered[:k])), tuple(sorted(ordered[-k:]))


def units_leverage(data):
    spec = data.get('specs', {}).get(SYMBOLS[0])
    if spec:
        return position_units(spec, data['account']['leverage'])
    return 10000.0, 30


def validate_g04_rows(rows):
    if [row['day'] for row in rows] != g04_days():
        raise ValueError('Dataset does not match the G04 frozen calendar; no outside dates permitted')
    for row in rows:
        day = row['day']
        if set(row['pairs']) != set(SYMBOLS):
            raise ValueError(f'Incomplete basket on {day}')
        for sym, p in row['pairs'].items():
            for key, boundaries in {
                'entry': [(at(day, 13) + i, at(day, 13) + i + 10000) for i in (1000, 2000)],
                'exit': [(at(day, 15) + i, at(day, 15) + i + 10000) for i in (1000, 2000)],
            }.items():
                if len(p[key]) != 2 or any(
                        q is not None and (not valid_quote(q) or not lo <= q[0] <= hi)
                        for q, (lo, hi) in zip(p[key], boundaries)):
                    raise ValueError(f'Invalid {key} boundary for {sym} on {day}')


def input_g04_snapshot(path):
    registered = json.loads((Path(__file__).resolve().parent / 'G04_DATASET.json').read_bytes())['sha256']
    if (not isinstance(registered, str) or re.fullmatch(r'[a-f0-9]{64}', registered) is None
            or Path(path).resolve() != OUTPUT / 'datasets' / f'{registered}.json'):
        raise ValueError('Only the registered G04 snapshot is allowed; holdout reads are not implemented')
    payload = Path(path).read_bytes()
    digest = sha(payload)
    if digest != registered:
        raise ValueError('Registered G04 snapshot hash mismatch')
    data = json.loads(payload)
    account = data['account']
    if (data.get('schema') != 1 or account.get('mode') != 'demo' or account.get('read_only') is not True
            or account.get('server') != SERVER or account.get('time_basis') != {'timezone': ZONE, 'server': SERVER}
            or any(data['specs'][s]['name'] != s for s in SYMBOLS)):
        raise ValueError('Unverified demo archive or inconsistent symbol identity')
    validate_g04_rows(data['rows'])
    units_leverage(data)
    return data, digest


def _returns(row):
    out = {}
    for sym, p in row['pairs'].items():
        path = path_features(p['path'], p['h1'], at(row['day'], 9))
        out[sym] = None if path is None else (path[-1] - path[0]) / path[0]
    return out


def _legs(family, param, returns, day):
    if family == 'cash':
        return [], []
    if family == 'long':
        return [s for s in SYMBOLS if returns.get(s) is not None], []
    signal = (random_signal if family == 'rand' else cross_sectional_signal)
    if family == 'rand':
        seed = int(hashlib.sha256(day.encode()).hexdigest(), 16) % (2 ** 31)
        picked = signal(returns, param, seed=seed)
    else:
        picked = signal(returns, param)
    return ([], []) if picked is None else picked


def _portfolio(family, param, row, units, leverage, scenario, specs):
    longs, shorts = _legs(family, param, _returns(row), row['day'])
    net, notional, legs = 0.0, 0.0, 0
    for sym, side in [(s, 1) for s in longs] + [(s, -1) for s in shorts]:
        q = row['pairs'][sym]
        leg, leg_notional, status = settle(side, q['entry'][scenario], q['exit'][scenario], units, leverage, **SCENARIOS[scenario])
        if status != 'closed':
            return None, None, 0
        rate = _usd_rate(specs.get(sym, {}).get('currency_profit'), row, scenario)
        if rate is None:
            return None, None, 0
        net += leg / rate
        notional += leg_notional / rate
        legs += 1
    return net, notional, legs


def _usd_rate(profit_currency, row, scenario):
    """Convert a leg's P&L into USD. USD-quoted pairs need no conversion; JPY/CAD
    legs divide by the matching USD/XXX mid (both present in the basket)."""
    if profit_currency in (None, 'USD'):
        return 1.0
    sym = {'JPY': 'USDJPY.pro', 'CAD': 'USDCAD.pro'}.get(profit_currency)
    quote = row['pairs'].get(sym, {}).get('exit', [None, None])[scenario]
    if not quote:
        return None
    mid = (quote[1] + quote[2]) / 2
    return mid if mid > 0 else None


def score_g04(data, digest, run_id, registry):
    from research.lab.statistics import block_test, curve, holm, metrics, selection_diagnostics

    units, leverage = units_leverage(data)
    specs = data.get('specs', {})
    panel = [(raw, raw['day']) for raw in data['rows']]
    exec_ok = {day: all(all(q is not None for q in p['entry'] + p['exit']) for p in raw['pairs'].values())
               for raw, day in panel}
    series = {}
    for arm, (family, param) in ARMS.items():
        base, stress = [], []
        for raw, day in panel:
            for scenario, target in ((0, base), (1, stress)):
                net, notional, legs = _portfolio(family, param, raw, units, leverage, scenario, specs)
                target.append(dict(day=day, side=(0 if family == 'cash' else 1), net=net, notional=notional,
                                   status=('flat' if family == 'cash' else 'closed' if net is not None else 'missing'),
                                   legs=legs))
        series[arm] = (base, stress)

    def enrich(rows):
        m = metrics(rows)
        m['legs'] = sum(r['legs'] for r in rows)
        m['active_days'] = sum(1 for r in rows if r['side'] == 1 and r['net'] is not None)
        return m

    oos = lambda rows: [r for r in rows if FOLDS[0] <= r['day'] < FOLDS[-1]]
    dev = lambda rows: [r for r in rows if r['day'] < DEV_END]
    benchmark = oos(series['G04-LONG'][0])
    benchmark_by_day = {r['day']: r['net'] for r in benchmark}
    rand_by_day = {r['day']: r['net'] for r in oos(series['G04-RAND'][0])}
    diagnostic = selection_diagnostics({k: {r['day']: r['net'] for r in oos(series[k][0])}
                                        for k, role in ROLES.items() if role != 'control'}, trial_count=3)
    report, p_values = {}, {}
    for arm, (family, param) in ARMS.items():
        role = ROLES[arm]
        base, stress = series[arm]
        evaluation, stressed = oos(base), oos(stress)
        item = report[arm] = dict(id=arm, family=family, role=role, parameter=param, reason_codes=[],
                                  status='CONTROL' if role == 'control' else 'BACKTESTING',
                                  metrics=enrich(evaluation), development=enrich(dev(base)), stress=enrich(stressed),
                                  observed_statuses=dict(Counter(r['status'] for r in evaluation)),
                                  stress_statuses=dict(Counter(r['status'] for r in stressed)), curve=curve(evaluation),
                                  feature_coverage=sum(r['side'] == 0 or r['net'] is not None for r in evaluation) / len(evaluation),
                                  executable_coverage=sum(exec_ok[r['day']] for r in evaluation) / len(evaluation),
                                  folds={label: enrich([r for r in evaluation if start <= r['day'] < stop])
                                         for label, (start, stop) in zip(FOLD_LABELS, zip(FOLDS, FOLDS[1:]))},
                                  dsr=diagnostic['dsr'].get(arm), pbo=diagnostic['pbo'])
        if role == 'candidate':
            current = {}
            for name, reference in (('cash', {r['day']: 0. for r in evaluation}),
                                    ('all_long', {r['day']: benchmark_by_day.get(r['day']) for r in evaluation}),
                                    ('random_cross_section', {r['day']: rand_by_day.get(r['day']) for r in evaluation})):
                paired = {r['day']: r['net'] - reference[r['day']] if reference.get(r['day']) is not None and r['net'] is not None
                          else None for r in evaluation}
                test = block_test(paired) if item['metrics']['active_days'] else None
                current[name] = test
                p_values[f'{arm}:{name}'] = test.get('p') if test else None
            item['comparisons'] = current

    def above(value, threshold, strict=False):
        return value is not None and (value > threshold if strict else value >= threshold)

    adjusted = holm(p_values)
    for arm, item in report.items():
        if item['role'] == 'control':
            continue
        m = item['metrics']
        checks = {
            'insufficient_feature_coverage': item['feature_coverage'] >= .95,
            'insufficient_executable_coverage': item['executable_coverage'] >= .95,
            'too_few_legs': m['legs'] >= 100, 'too_few_active_days': m['active_days'] >= 100,
            'no_positive_is': above(item['development']['mean_usd'], 0, strict=True),
            'no_positive_oos': above(m['mean_usd'], 0, strict=True),
            'profit_factor': above(m['profit_factor'], 1.2), 'sharpe': above(m['sharpe'], .75),
            'drawdown': m['max_drawdown'] is not None and m['max_drawdown'] <= .05,
            'negative_stress': above(item['stress']['net_usd'], 0, strict=True),
            'unstable_folds': sum(above(f['net_usd'], 0, strict=True) for f in item['folds'].values()) >= 3,
            'unresolved': all(r['net'] is not None for scenario in series[arm] for r in scenario if r['side'] == 1),
        }
        if item['role'] == 'candidate':
            checks['sensitivity'] = all(above(report[arm + tail]['metrics']['net_usd'], 0, strict=True)
                                        for tail in ('-1', '-3') if arm + tail in report)
            checks['dsr'] = above(item['dsr'], .95)
            checks['pbo'] = item['pbo'] is not None and item['pbo'] <= .30
            for name, comp in item['comparisons'].items():
                p = adjusted[f'{arm}:{name}']
                if comp:
                    comp['holm_p'] = p
                checks[f'no_evidence_vs_{name}'] = (comp is not None and above(comp['low'], 0, strict=True)
                                                   and p is not None and p <= .05)
        item['reason_codes'] = [k for k, passed in checks.items() if not passed]
        item['status'] = ('ARCHIVED' if item['role'] == 'sensitivity' else
                          'REJECTED' if item['reason_codes'] else 'ROBUSTNESS_TESTING')

    gross = 0.0
    for raw, day in panel:
        if FOLDS[0] <= day < FOLDS[-1]:
            for sym, p in raw['pairs'].items():
                if p['entry'][0] and p['exit'][0]:
                    mid_in = (p['entry'][0][1] + p['entry'][0][2]) / 2
                    mid_out = (p['exit'][0][1] + p['exit'][0][2]) / 2
                    rate = _usd_rate(specs.get(sym, {}).get('currency_profit'), raw, 0) or 1.0
                    gross += abs(mid_out - mid_in) / mid_in * units / rate
    study = dict(schema=1, run_id=run_id, generation=GENERATION, hypotheses_count=len(registry),
                 holdout_status='UNOPENED; reserved 2026-12-06..2027-12-06 UTC untouched',
                 dataset_sha256=digest, experiments=list(report.values()), diagnostics=diagnostic,
                 capacity={'gross_absolute_legs_usd': gross, 'note': 'sum of |per-pair move| over the basket; an upper bound on any side selection'},
                 resources=dict(sdk_history_requests=sum(data['calls'].values()), capture_seconds=data['elapsed_seconds'],
                                research_fee_usd=0, orders_submitted=0),
                 execution_model=dict(basket=list(SYMBOLS), size_base_units=units, capital_usd=CAPITAL,
                                      simulated_leverage=leverage, scenarios=SCENARIOS))
    return study, dict(replay=series)


def read_run(root, run_id):
    path = root / 'runs' / 'G04.json'
    if not path.exists():
        return None
    stored = json.loads(path.read_bytes())
    if stored['report']['run_id'] != run_id:
        raise ValueError('G04 already scored with a different dataset or protocol; never overwrite it')
    return stored


def publish_g04(root, report, detail):
    run_dir = root / 'runs'
    run_dir.mkdir(parents=True, exist_ok=True)
    stored = read_run(root, report['run_id'])
    if stored is not None:
        if canonical(stored) != canonical(dict(report=report, detail=detail)):
            raise ValueError('Stored G04 result no longer matches reproduced run')
        write_atomic(root / 'latest.json', canonical(stored['report']))
        return False
    write_atomic(run_dir / 'G04.json', canonical(dict(report=report, detail=detail)))
    write_atomic(root / 'latest.json', canonical(report))
    return True


def capture_g04(bridge):
    started = time.monotonic()
    counts = Counter()
    account = manifest_account(bridge.account())
    catalogue = {s['symbol'] for s in bridge.symbols()}
    if not set(SYMBOLS) <= catalogue:
        raise ValueError('Frozen exact symbol absent from demo catalogue')
    specs = {s: {k: v for k, v in bridge.symbol_info(s).items() if k in SPEC_FIELDS} for s in SYMBOLS}
    units_leverage({'specs': specs, 'account': account})

    def budget(name):
        if sum(counts.values()) >= 8000 or time.monotonic() - started > 900:
            raise RuntimeError('G04 capture budget exhausted before the full panel')
        counts[name] += 1

    months = defaultdict(list)
    for day in g04_days():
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
            pairs = {}
            for symbol in SYMBOLS:
                read = lambda lo, hi, s=symbol: (budget('ticks'), native_ticks(bridge, s, lo, hi))[1]
                pairs[symbol] = dict(
                    path=[paths[symbol]['15'].get(start + i * 15 * MINUTE) for i in range(16)],
                    h1=paths[symbol]['60'].get(at(day, 12)),
                    entry=execution_quotes(read, decision), exit=execution_quotes(read, exit_ms))
            rows.append(dict(day=day, pairs=pairs))
        print(f'G04 captured through {month[-1]} ({len(rows)} sessions; P&L not scored)', flush=True)
    if manifest_account(bridge.account()) != account:
        raise ValueError('Demo account metadata changed during capture')
    return dict(schema=1, account=account, specs=specs, calls=dict(counts), rows=rows,
                captured_utc=datetime.now(timezone.utc).isoformat(), elapsed_seconds=round(time.monotonic() - started, 3))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--capture', type=Path, help='Capture a new G04 archive into this directory')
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
            result = capture_g04(Mt5Bridge(mt5, allow_trading=False, timezone_name=ZONE, timezone_server=SERVER))
            result.update(sdk=mt5.__version__, tzdata=tzdata.__version__)
            payload = canonical(result)
            digest = sha(payload)
            path = args.capture / f'{digest}.json'
            if path.exists():
                raise FileExistsError('Refusing to overwrite an existing G04 archive')
            path.write_bytes(payload)
            print(f'Verified G04 demo archive: {path.name}', flush=True)
        finally:
            mt5.shutdown()
        return
    if not args.snapshot:
        parser.error('a registered snapshot path is required unless --capture is given')
    with exclusive(OUTPUT):
        dataset, digest = input_g04_snapshot(args.snapshot)
        names = ('g04.py', 'capture.py', 'market.py', 'statistics.py', 'HYPOTHESIS_REGISTRY_G04.json', 'G04_DATASET.json')
        files = {p: sha((Path(__file__).resolve().parent / p).read_bytes()) for p in names}
        run_id = sha(canonical(dict(dataset=digest, protocol=files, generation=GENERATION)))
        stored = read_run(OUTPUT, run_id)
        if stored and not args.verify:
            write_atomic(OUTPUT / 'latest.json', canonical(stored['report']))
            print(f'Already evaluated: {run_id}')
            return
        if args.verify and not stored:
            parser.error('no existing G04 experiment to verify')
        registry = json.loads((Path(__file__).resolve().parent / 'HYPOTHESIS_REGISTRY_G04.json').read_bytes())['hypotheses']
        started = time.monotonic()
        report, detail = score_g04(dataset, digest, run_id, registry)
        report['protocol_hashes'] = files
        report['resources']['score_seconds'] = (stored['report']['resources']['score_seconds'] if stored
                                                else round(time.monotonic() - started, 3))
        if args.verify:
            if canonical(stored) != canonical(dict(report=report, detail=detail)):
                raise ValueError('Stored G04 result no longer matches reproduced run')
        else:
            publish_g04(OUTPUT, report, detail)
        print(f'{"Reproduced" if args.verify else "Published"}: {run_id}')


if __name__ == '__main__':
    main()
