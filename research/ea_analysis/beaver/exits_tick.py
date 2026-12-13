"""Does the intra-minute tick order explain the multi-year P&L? Native entries, offline.

Replays each native stop entry through MT5-style 1-minute OHLC ticks (O,H,L,C or O,L,H,C)
with a constant 0.80 USD trailing stop, bounded by the native exit time.

python -B -m research.ea_analysis.beaver.exits_tick [--verify]
"""
import argparse
import json
from array import array
from bisect import bisect_right
from pathlib import Path

from .attribution import completed_run, joined_positions
from .exits import BRANCH, _ts
from .levels import DEFAULT_MT5, HERE, digest, rate_rows
from .run import save

TRAIL = 80
ORDERS = ('OHLC', 'OLHC')


def m1_full(hist, years=range(2018, 2026)):
    times = array('q'); opens = array('i'); highs = array('i'); lows = array('i'); closes = array('i')
    for year in years:
        for t, op, hi, lo, cl, _sp, volume in rate_rows(hist / f'{year}.hcc'):
            if volume:
                times.append(t); opens.append(op); highs.append(hi); lows.append(lo); closes.append(cl)
    return times, opens, highs, lows, closes


def simulate(side, entry, stop, target, start, stop_time, bars, order='OLHC', trail=TRAIL):
    """Return the exit price in cents, or None if still open at stop_time."""
    times, opens, highs, lows, closes = bars
    i = bisect_right(times, start - 1); j = bisect_right(times, stop_time)
    extreme = entry
    for k in range(i, j):
        sequence = (opens[k], highs[k], lows[k], closes[k]) if order == 'OHLC' else \
                   (opens[k], lows[k], highs[k], closes[k])
        for px in sequence:
            if side == 1:
                extreme = max(extreme, px)
                if px <= stop:
                    return stop
                if target is not None and px >= target:
                    return target
                stop = max(stop, extreme - trail)
            else:
                extreme = min(extreme, px)
                if px >= stop:
                    return stop
                if target is not None and px <= target:
                    return target
                stop = min(stop, extreme + trail)
    return None


def _pf(nets):
    gain = sum(x for x in nets if x > 0); loss = -sum(x for x in nets if x < 0)
    return (gain / loss) if loss else None


def run(positions, bars, order, signature=BRANCH):
    native, simulated = [], []
    for p in positions:
        if p.signature() != signature:
            continue
        entry = round(float(p.entry.fill.price) * 100)
        stop = round(float(p.entry.sl) * 100)
        target = None if p.entry.tp is None else round(float(p.entry.tp) * 100)
        native.append(float(p.exit.net) * 0.01 / float(p.exit.fill.lots))
        exit_price = simulate(p.sign, entry, stop, target, _ts(p.entry.fill.time), _ts(p.exit.fill.time), bars, order)
        if exit_price is None:
            exit_price = round(float(p.exit.fill.price) * 100)
        simulated.append(p.sign * (exit_price - entry) / 100.0)
    return dict(positions=len(native), native_pf=_pf(native), simulated_pf=_pf(simulated),
                native_net=round(sum(native), 2), simulated_net=round(sum(simulated), 2))


def study(mt5, log):
    positions = joined_positions(mt5 / 'GB_2018_2025.htm', log, completed_run(log))
    bars = m1_full(mt5 / 'Bases/OANDATMS-MT5/history/GOLD.pro')
    train = [p for p in positions if int(p.exit.fill.time[:4]) < 2022]
    evaluation = [p for p in positions if int(p.exit.fill.time[:4]) >= 2022]
    out = {}
    for order in ORDERS:
        out[order] = {'2018-21': run(train, bars, order), '2022-25': run(evaluation, bars, order)}
    return dict(branch=BRANCH, by_order=out, code_sha256={f.name: digest(f) for f in (Path(__file__), HERE / 'exits.py')})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--mt5', type=Path, default=DEFAULT_MT5)
    parser.add_argument('--log', type=Path)
    parser.add_argument('--out', type=Path, default=HERE / 'results_exits_tick.json')
    parser.add_argument('--verify', action='store_true')
    args = parser.parse_args()
    result = study(args.mt5, args.log or args.mt5 / 'Tester/Agent-127.0.0.1-3000/logs/20261206.log')
    save(args.out, (json.dumps(result, sort_keys=True, indent=2, allow_nan=False) + '\n').encode(), args.verify)
    for order, block in result['by_order'].items():
        for period in ('2018-21', '2022-25'):
            s = block[period]
            print(order, period, 'native_pf', round(s['native_pf'], 3), 'sim_pf', round(s['simulated_pf'], 3),
                  'sim_net', s['simulated_net'])


if __name__ == '__main__':
    main()
