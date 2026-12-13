"""Reproduce one week's triggers and P&L from the native placements. Offline, no broker API.

Each native pending stop is replayed on M1: trigger, then a constant-distance trailing
stop (0.80 USD from the favourable M1 extreme), exit on stop or take-profit.

python -B -m research.ea_analysis.beaver.week_sim [--verify]
"""
import argparse
import csv
import json
from array import array
from bisect import bisect_right
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

from .levels import DEFAULT_MT5, HERE, digest, rate_rows
from .run import save
from .week import load_placements

TRAIL = 80  # cents
LOT = 0.12  # observed lot for the stop entries


def m1_week(hist, start=1796083200):
    times = array('q'); opens = array('i'); highs = array('i'); lows = array('i'); closes = array('i')
    for t, op, hi, lo, cl, _sp, volume in rate_rows(hist):
        if volume and t >= start:
            times.append(t); opens.append(op); highs.append(hi); lows.append(lo); closes.append(cl)
    return times, opens, highs, lows, closes


def simulate(side, price_cents, sl_dist, tp_dist, start, end, bars, trail=TRAIL, order='OHLC'):
    """Replay one pending stop through MT5-style 1-minute OHLC ticks (O,H,L,C or O,L,H,C)."""
    times, opens, highs, lows, closes = bars
    i = bisect_right(times, start - 1); j = bisect_right(times, end)
    entry = stop = target = extreme = None
    for k in range(i, j):
        sequence = (opens[k], highs[k], lows[k], closes[k]) if order == 'OHLC' else \
                   (opens[k], lows[k], highs[k], closes[k])
        for px in sequence:
            if entry is None:
                if (side == 1 and px >= price_cents) or (side == -1 and px <= price_cents):
                    entry = price_cents
                    stop = entry - side * sl_dist
                    target = entry + side * tp_dist
                    extreme = entry
                continue
            if side == 1:
                extreme = max(extreme, px)
                if px <= stop:
                    return entry, 'sl', stop
                if px >= target:
                    return entry, 'tp', target
                stop = max(stop, extreme - trail)
            else:
                extreme = min(extreme, px)
                if px >= stop:
                    return entry, 'sl', stop
                if px <= target:
                    return entry, 'tp', target
                stop = min(stop, extreme + trail)
    if entry is None:
        return None, None, None
    return entry, 'open', None


def _ts(text):
    return int(datetime.strptime(text, '%Y.%m.%d %H:%M:%S').replace(tzinfo=timezone.utc).timestamp())


def native_trades(csv_path):
    rows = list(csv.DictReader(csv_path.open(), delimiter=';'))
    return [dict(side=r['Side'].lower(), open_time=r['OpenTime'], open_price=float(r['OpenPrice']),
                 net=float(r['NetProfit']), reason=r['ReasonClose']) for r in rows]


def run_order(placements, bars, end, order):
    results = []
    for t, side, price, sl, tp in placements:
        sign = 1 if side == 'buy' else -1
        entry, reason, exit_ = simulate(sign, round(price * 100), round((price - sl) * 100 * sign),
                                        round((tp - price) * 100 * sign), t, end, bars, order=order)
        net = 0.0 if exit_ is None else sign * (exit_ - entry) / 100.0 * 100 * LOT
        results.append(dict(time=datetime.fromtimestamp(t, timezone.utc).strftime('%Y.%m.%d %H:%M:%S'),
                            side=side, price=price, triggered=entry is not None, reason=reason,
                            net=round(net, 2)))
    return results


def study(mt5, log):
    placements = load_placements(log)
    hist = mt5 / 'Bases/OANDATMS-MT5/history/GOLD.pro/2026.hcc'
    bars = m1_week(hist)
    end = bars[0][-1] + 60
    native = mt5 / 'Tester/Agent-127.0.0.1-3001/MQL5/Files/Bober_GOLD.pro_Mode38_r01_Trades.csv'
    trades = native_trades(native)
    by_order = {}
    for order in ('OHLC', 'OLHC'):
        rows = run_order(placements, bars, end, order)
        triggered = [r for r in rows if r['triggered']]
        by_order[order] = dict(triggered=len(triggered), simulated_net=round(sum(r['net'] for r in triggered), 2),
                               reasons=dict(Counter(str(r['reason']) for r in rows)), rows=rows)
    return dict(placements=len(placements), by_order=by_order,
                native_trades=len(trades), native_net=round(sum(r['net'] for r in trades), 2), native=trades)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--mt5', type=Path, default=DEFAULT_MT5)
    parser.add_argument('--log', type=Path)
    parser.add_argument('--out', type=Path, default=HERE / 'results_week_sim.json')
    parser.add_argument('--verify', action='store_true')
    args = parser.parse_args()
    result = study(args.mt5, args.log or args.mt5 / 'Tester/Agent-127.0.0.1-3001/logs/20261207.log')
    save(args.out, (json.dumps(result, sort_keys=True, indent=2, allow_nan=False) + '\n').encode(), args.verify)
    print('placements', result['placements'], '| native trades', result['native_trades'],
          'native net', result['native_net'])
    for order, block in result['by_order'].items():
        print(' order', order, 'triggered', block['triggered'], 'sim net', block['simulated_net'],
              'reasons', block['reasons'])


if __name__ == '__main__':
    main()
