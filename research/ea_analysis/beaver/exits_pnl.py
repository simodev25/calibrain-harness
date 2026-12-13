"""Conditional P&L test: native entries fixed, only the exit rule varies.

Answers "does the exit rule explain the result?" without touching the entry model.
Offline, no broker API.

python -B -m research.ea_analysis.beaver.exits_pnl [--verify]
"""
import argparse
import json
from bisect import bisect_right
from decimal import Decimal as D
from pathlib import Path

from .attribution import completed_run, joined_positions
from .exits import BRANCH, m1_store, _ts
from .levels import DEFAULT_MT5, HERE, digest
from .run import save

OUNCES = 1.0  # 0.01 lot on GOLD.pro == 1 ounce
RULES = {
    'trail_80': dict(initial=240, distance=80, act=0, step=0),
    'old_210': dict(initial=210, distance=210, act=210, step=10),
    'trail_100': dict(initial=240, distance=100, act=0, step=0),
    'trail_60': dict(initial=240, distance=60, act=0, step=0),
}


def simulate(side, entry, stop, target, start, stop_time, times, highs, lows, rule):
    """Return the exit price reached by the rule, or None if still open at stop_time."""
    i = bisect_right(times, start - 1); j = bisect_right(times, stop_time)
    for k in range(i, j):
        hi, lo = highs[k], lows[k]
        if side == 1:
            if lo <= stop:
                return stop
            if target is not None and hi >= target:
                return target
            fav = hi
        else:
            if hi >= stop:
                return stop
            if target is not None and lo <= target:
                return target
            fav = lo
        if side * (fav - entry) >= rule['act']:
            new = fav - side * rule['distance']
            if side * (new - stop) >= rule['step']:
                stop = new
    return None


def _pf(nets):
    gain = sum(x for x in nets if x > 0); loss = -sum(x for x in nets if x < 0)
    return (gain / loss) if loss else None


def run_rule(positions, times, highs, lows, rule, signature=BRANCH):
    native, simulated = [], []
    for p in positions:
        if p.signature() != signature:
            continue
        entry = round(float(p.entry.fill.price) * 100)
        stop = round(float(p.entry.sl) * 100)
        target = None if p.entry.tp is None else round(float(p.entry.tp) * 100)
        native.append(float(p.exit.net) * 0.01 / float(p.exit.fill.lots))
        exit_price = simulate(p.sign, entry, stop, target, _ts(p.entry.fill.time), _ts(p.exit.fill.time),
                              times, highs, lows, rule)
        if exit_price is None:
            exit_price = round(float(p.exit.fill.price) * 100)
        simulated.append(p.sign * (exit_price - entry) / 100.0 * OUNCES)
    return dict(positions=len(native), native_pf=_pf(native), simulated_pf=_pf(simulated),
                native_net=round(sum(native), 2), simulated_net=round(sum(simulated), 2))


def study(mt5, log):
    report = mt5 / 'GB_2018_2025.htm'
    positions = joined_positions(report, log, completed_run(log))
    times, highs, lows = m1_store(mt5 / 'Bases/OANDATMS-MT5/history/GOLD.pro')
    train = [p for p in positions if int(p.exit.fill.time[:4]) < 2022]
    evaluation = [p for p in positions if int(p.exit.fill.time[:4]) >= 2022]
    out = {}
    for name, rule in RULES.items():
        out[name] = {'params': rule, '2018-21': run_rule(train, times, highs, lows, rule),
                     '2022-25': run_rule(evaluation, times, highs, lows, rule)}
    return dict(branch=BRANCH, rules=out, report_sha256=digest(report),
                code_sha256={f.name: digest(f) for f in (Path(__file__), HERE / 'exits.py')})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--mt5', type=Path, default=DEFAULT_MT5)
    parser.add_argument('--log', type=Path)
    parser.add_argument('--out', type=Path, default=HERE / 'results_exits_pnl.json')
    parser.add_argument('--verify', action='store_true')
    args = parser.parse_args()
    result = study(args.mt5, args.log or args.mt5 / 'Tester/Agent-127.0.0.1-3000/logs/20261206.log')
    save(args.out, (json.dumps(result, sort_keys=True, indent=2, allow_nan=False) + '\n').encode(), args.verify)
    for name, block in result['rules'].items():
        for period in ('2018-21', '2022-25'):
            s = block[period]
            pf = None if s['simulated_pf'] is None else round(s['simulated_pf'], 3)
            print(name, period, 'native_pf', round(s['native_pf'], 3), 'sim_pf', pf, 'sim_net', s['simulated_net'])


if __name__ == '__main__':
    main()
