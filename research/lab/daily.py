"""G06: simple daily time-series momentum on ~22 years of D1 bars (2005-2026).

The simplest documented mechanism: go long when the daily close is above its own
past close, otherwise flat (or short). Return-space, so no currency conversion is
needed; execution is approximated by charging one spread per position change.
Read-only MT5 capture; no orders, models or holdout reads.
"""
import argparse
from collections import Counter
from datetime import date, datetime, timezone
import hashlib
import json
import math
from pathlib import Path
import re
import statistics
import sys
import time

if __package__ in (None, ''):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from research.lab.capture import manifest_account
from research.lab.market import SERVER, ZONE


def canonical(value):
    return (json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False) + '\n').encode()

GENERATION = 'G06'
SYMBOLS = ('EURUSD.pro', 'GBPUSD.pro', 'USDJPY.pro', 'AUDUSD.pro', 'USDCAD.pro', 'NZDUSD.pro')
START, END = '2005-01-01', '2026-12-05'
DEV_END = '2016-01-01'          # 2005-2015 development, 2016-2026 evaluation
FOLDS = ('2016-01-01', '2019-01-01', '2022-01-01', '2025-01-01', '2028-01-01')
COST_BP = 1.0
PERIODS = 252
OUTPUT = Path(__file__).resolve().parents[2] / 'data' / 'research-lab'
ARMS = {
    'G06-TSMOM-252-LF': ('long_flat', 252), 'G06-TSMOM-126-LF': ('long_flat', 126),
    'G06-TSMOM-252-LS': ('long_short', 252), 'G06-BH': ('buy_hold', None), 'G06-CASH': ('cash', None),
}
ROLES = {k: ('candidate' if k == 'G06-TSMOM-252-LF' else
             'sensitivity' if k in ('G06-TSMOM-126-LF', 'G06-TSMOM-252-LS') else 'control') for k in ARMS}


def sha(payload):
    return hashlib.sha256(payload).hexdigest()


def tsmom_positions(closes, lookback, mode):
    positions = []
    for i, close in enumerate(closes):
        if i < lookback:
            positions.append(0)
            continue
        up = close > closes[i - lookback]
        positions.append((1 if up else 0) if mode == 'long_flat' else (1 if up else -1))
    return positions


def strategy_returns(closes, positions, cost_bp):
    gross, net = [0.0], [0.0]
    turnover = 0.0
    for i in range(1, len(closes)):
        r = closes[i] / closes[i - 1] - 1
        g = positions[i - 1] * r
        cost = abs(positions[i - 1] - positions[i - 2]) * cost_bp / 10000 if i >= 2 else 0.0
        gross.append(g)
        net.append(g - cost)
        turnover += abs(positions[i] - positions[i - 1])
    return gross, net, turnover / max(len(closes) - 1, 1)


def daily_metrics(net, periods=PERIODS):
    n = len(net)
    if n == 0:
        return dict(n=n, net_return=0.0, mean=None, ann_return=None, ann_vol=None, sharpe=None,
                    sortino=None, max_dd=0.0, hit=None, turnover=None)
    mean = statistics.fmean(net)
    vol = statistics.stdev(net) if n > 1 else 0.0
    downside = math.sqrt(sum(min(x, 0.0) ** 2 for x in net) / n)
    equity, peak, max_dd = 1.0, 1.0, 0.0
    for x in net:
        equity *= (1 + x)
        peak = max(peak, equity)
        max_dd = min(max_dd, equity / peak - 1)
    return dict(n=n, net_return=equity - 1, mean=mean, ann_return=mean * periods,
                ann_vol=vol * math.sqrt(periods), sharpe=(mean / vol * math.sqrt(periods)) if vol else None,
                sortino=(mean / downside * math.sqrt(periods)) if downside else None,
                max_dd=max_dd, hit=sum(x > 0 for x in net) / n)


def _series(bars):
    """Return (dates, closes) for valid daily bars, in time order (bar times are ms)."""
    rows = sorted({b[0] // 86_400_000: b for b in bars}.values(), key=lambda b: b[0])
    dates = [datetime.fromtimestamp(b[0] / 1000, timezone.utc).date().isoformat() for b in rows]
    return dates, [b[4] for b in rows]


def _arm_series(family, param, bars_all):
    """Equal-weight portfolio daily net returns, dates, per-instrument nets."""
    per = {}
    dates_ref = None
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
        else:
            positions = tsmom_positions(closes, param, family)
        _, net, _ = strategy_returns(closes, positions, COST_BP)
        per[sym] = dict(zip(dates, net))
        dates_ref = dates_ref or set(dates)
        dates_ref &= set(dates)
    if not per:
        return {}, None, {}
    common = sorted(dates_ref)
    portfolio = {d: statistics.fmean(per[s][d] for s in per) for d in common}
    return portfolio, common, per


def study_daily(data, digest, run_id, registry):
    from research.lab.statistics import block_test, holm

    bars_all = data['bars']
    series, per_instrument, report = {}, {}, {}
    for arm, (family, param) in ARMS.items():
        port, common, per = _arm_series(family, param, bars_all)
        series[arm] = port
        per_instrument[arm] = {s: daily_metrics([v[d] for d in sorted(v)]) for s, v in per.items()}
        report[arm] = _summarize(arm, family, param, port, common, per)

    # inference vs cash and buy-and-hold, on evaluation years only
    bench_bh = series['G06-BH']
    p_values = {}
    for arm, role in ROLES.items():
        if role not in ('candidate',):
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
        eval_folds = item['folds']
        checks = {
            'too_few_observations': m['n'] >= 2000,
            'no_positive_is': above(item['development']['mean'], 0, strict=True),
            'no_positive_oos': above(m['mean'], 0, strict=True),
            'sharpe': above(m['sharpe'], .75), 'drawdown': m['max_dd'] is not None and m['max_dd'] >= -0.20,
            'unstable_folds': sum(above(f['mean'], 0, strict=True) for f in eval_folds.values()) >= 3,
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
                 dataset_sha256=digest, experiments=list(report.values()),
                 unit='daily log-free simple returns; equal-weight across available majors; cost = 1 bp per position change',
                 resources=dict(sdk_history_requests=sum(data['calls'].values()), capture_seconds=data['elapsed_seconds'],
                                paid_usd=0, orders_submitted=0),
                 evaluation={'development': '2005-2015', 'evaluation': '2016-2026', 'folds': list(FOLDS)})
    return study, dict(series=series, per_instrument=per_instrument)


def _summarize(arm, family, param, port, common, per):
    common = common or []
    ev = [d for d in common if FOLDS[0] <= d < FOLDS[-1]] if common else []
    dev = [d for d in common if d < DEV_END] if common else []
    folds = {}
    for label, (a, b) in zip([f'{f[:4]}' for f in FOLDS[:-1]], zip(FOLDS, FOLDS[1:])):
        folds[label] = daily_metrics([port[d] for d in common if a <= d < b])
    metrics = daily_metrics([port[d] for d in ev])
    metrics['active_days'] = sum(1 for d in ev if port[d] != 0)
    return dict(id=arm, family=family, role=ROLES[arm], parameter=param, reason_codes=[],
                status=('CONTROL' if ROLES[arm] == 'control' else 'BACKTESTING'),
                metrics=metrics, development=daily_metrics([port[d] for d in dev]), folds=folds,
                instruments=len(per))


def read_run(root, run_id):
    path = root / 'runs' / 'G06.json'
    if not path.exists():
        return None
    stored = json.loads(path.read_bytes())
    if stored['report']['run_id'] != run_id:
        raise ValueError('G06 already scored with a different dataset or protocol; never overwrite it')
    return stored


def publish(root, report, detail):
    run_dir = root / 'runs'
    run_dir.mkdir(parents=True, exist_ok=True)
    stored = read_run(root, report['run_id'])
    if stored is not None:
        if canonical(stored) != canonical(dict(report=report, detail=detail)):
            raise ValueError('Stored G06 result no longer matches reproduced run')
        (root / 'latest.json').write_bytes(canonical(stored['report']))
        return False
    (run_dir / 'G06.json').write_bytes(canonical(dict(report=report, detail=detail)))
    (root / 'latest.json').write_bytes(canonical(report))
    return True


def input_g06_snapshot(path):
    registered = json.loads((Path(__file__).resolve().parent / 'G06_DATASET.json').read_bytes())['sha256']
    if (not isinstance(registered, str) or re.fullmatch(r'[a-f0-9]{64}', registered) is None
            or Path(path).resolve() != OUTPUT / 'daily' / f'{registered}.json'):
        raise ValueError('Only the registered G06 snapshot is allowed; holdout reads are not implemented')
    payload = Path(path).read_bytes()
    if sha(payload) != registered:
        raise ValueError('Registered G06 snapshot hash mismatch')
    data = json.loads(payload)
    if data.get('schema') != 1 or any(s not in data['bars'] for s in SYMBOLS):
        raise ValueError('Incomplete G06 daily archive')
    return data, registered


def capture_daily(bridge):
    started = time.monotonic()
    account = manifest_account(bridge.account())
    counts = Counter()
    sdk, clock = bridge.sdk, bridge.clock
    bars = {}
    for sym in SYMBOLS:
        bridge.symbol_info(sym)  # selects into Market Watch
        frm = datetime.fromtimestamp(clock.from_utc(datetime.fromisoformat(START).replace(tzinfo=timezone.utc).timestamp()), timezone.utc)
        to = datetime.fromtimestamp(clock.from_utc(datetime.fromisoformat(END).replace(tzinfo=timezone.utc).timestamp()), timezone.utc)
        raw = sdk.copy_rates_range(sym, sdk.TIMEFRAME_D1, frm, to)
        counts[f'D1_{sym}'] += 1
        if raw is None:
            raise RuntimeError(f'D1 history unavailable for {sym}: {sdk.last_error()}')
        bars[sym] = [[int(r['time']) * 1000, float(r['open']), float(r['high']), float(r['low']),
                      float(r['close']), int(r['tick_volume']), int(r['spread']), int(r['real_volume'])] for r in raw]
        print(f'{sym}: {len(bars[sym])} D1 bars', flush=True)
    if manifest_account(bridge.account()) != account:
        raise ValueError('Demo account metadata changed during capture')
    return dict(schema=1, account={k: account[k] for k in ('mode', 'read_only', 'server', 'time_basis')},
                bars=bars, calls=dict(counts), captured_utc=datetime.now(timezone.utc).isoformat(),
                elapsed_seconds=round(time.monotonic() - started, 3))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--capture', type=Path)
    parser.add_argument('snapshot', nargs='?', type=Path)
    parser.add_argument('--verify', action='store_true')
    args = parser.parse_args()
    if args.capture:
        import site
        site.addsitedir(str(Path(sys.executable).parent / 'site-packages'))
        import MetaTrader5 as mt5
        from ctb.broker.mt5_bridge import Mt5Bridge
        if not mt5.initialize(r'C:\Program Files\MetaTrader 5\terminal64.exe', timeout=15000):
            raise RuntimeError(f'Cannot attach to existing MT5 terminal: {mt5.last_error()}')
        try:
            result = capture_daily(Mt5Bridge(mt5, allow_trading=False, timezone_name=ZONE, timezone_server=SERVER))
            payload = canonical(result)
            path = args.capture / f'{sha(payload)}.json'
            args.capture.mkdir(parents=True, exist_ok=True)
            if path.exists():
                raise FileExistsError('Refusing to overwrite an existing G06 archive')
            path.write_bytes(payload)
            print(f'Verified G06 daily archive: {path.name}', flush=True)
        finally:
            mt5.shutdown()
        return
    if not args.snapshot:
        parser.error('a registered snapshot path is required unless --capture is given')
    dataset, digest = input_g06_snapshot(args.snapshot)
    names = ('daily.py', 'capture.py', 'market.py', 'statistics.py', 'runner.py', 'HYPOTHESIS_REGISTRY_G06.json', 'G06_DATASET.json')
    files = {p: sha((Path(__file__).resolve().parent / p).read_bytes()) for p in names}
    run_id = sha(canonical(dict(dataset=digest, protocol=files, generation=GENERATION)))
    stored = read_run(OUTPUT, run_id)
    if stored and not args.verify:
        (OUTPUT / 'latest.json').write_bytes(canonical(stored['report']))
        print(f'Already evaluated: {run_id}')
        return
    if args.verify and not stored:
        parser.error('no existing G06 experiment to verify')
    registry = json.loads((Path(__file__).resolve().parent / 'HYPOTHESIS_REGISTRY_G06.json').read_bytes())['hypotheses']
    started = time.monotonic()
    report, detail = study_daily(dataset, digest, run_id, registry)
    report['protocol_hashes'] = files
    report['resources']['score_seconds'] = stored['report']['resources']['score_seconds'] if stored else round(time.monotonic() - started, 4)
    if args.verify:
        if canonical(stored) != canonical(dict(report=report, detail=detail)):
            raise ValueError('Stored G06 result no longer matches reproduced run')
    else:
        publish(OUTPUT, report, detail)
    print(f'{"Reproduced" if args.verify else "Published"}: {run_id}')


if __name__ == '__main__':
    main()
