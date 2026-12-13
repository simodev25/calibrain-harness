"""Reproduce a one-month Mode-38 run from its native report: levels, triggers, P&L.

Offline. Ground truth = the MT5 tester report (Orders + Deals).

python -B -m research.ea_analysis.beaver.month [--verify]
"""
import argparse
import json
from array import array
from bisect import bisect_right
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

from .levels import DEFAULT_MT5, HERE, digest, rate_rows
from .run import save
from .week import rolling_anchors
from .week_sim import simulate

LOT = 0.12
ORDERS = ('OLHC', 'OHLC')
TRAIL_PCT = 0.0003  # inp_trailing_pct = 0.03% of price
PINNED = HERE.parents[2] / 'data/research-lab/beaver_pending/2026.hcc'


def _rows(path):
    from ..beaver_reference import _rows as rows
    return rows(path)


def report_placements(path):
    section = header = None
    placements = []
    for row in _rows(path):
        if len(row) == 1 and row[0] in ('Orders', 'Deals'):
            section, header = row[0], 0
            continue
        if not any(row):
            continue
        if section == 'Orders':
            header += 1
            if header == 1:
                continue
            if row[3] in ('buy stop', 'sell stop'):
                t = int(datetime.strptime(row[0], '%Y.%m.%d %H:%M:%S').replace(tzinfo=timezone.utc).timestamp())
                placements.append((t, row[3], float(row[5]), float(row[6]), float(row[7])))
    return placements


def report_net(path):
    section = header = None
    net = 0.0
    for row in _rows(path):
        if len(row) == 1 and row[0] in ('Orders', 'Deals'):
            section, header = row[0], 0
            continue
        if not any(row):
            continue
        if section == 'Deals':
            header += 1
            if header == 1 or row[3] == 'balance' or len(row) < 11:
                continue
            net += sum(float(x.replace(' ', '')) for x in (row[8], row[9], row[10]) if x)
    return round(net, 2)


def m1_month(hist, start, end):
    times = array('q'); opens = array('i'); highs = array('i'); lows = array('i'); closes = array('i')
    for t, op, hi, lo, cl, _sp, volume in rate_rows(hist):
        if volume and start <= t < end:
            times.append(t); opens.append(op); highs.append(hi); lows.append(lo); closes.append(cl)
    return times, opens, highs, lows, closes


def study(mt5, report, hist):
    placements = report_placements(report)
    start = placements[0][0]; end = placements[-1][0] + 86400
    bars = m1_month(hist, start - 86400, end + 86400)
    anchors = rolling_anchors(hist)
    def anchor_at(t):
        m5 = t - (t % 300)
        return anchors.get(m5) or anchors.get(m5 - 300)
    matched = 0
    for t, side, price, sl, tp in placements:
        a = anchor_at(t)
        if not a:
            continue
        hi, lo = a
        levels = [hi, hi - 1, hi - 2] if side == 'buy stop' else [lo, lo + 1, lo + 2]
        matched += any(abs(price - x) < 0.005 for x in levels)
    by_order = {}
    for order in ORDERS:
        nets = []
        for t, side, price, sl, tp in placements:
            sign = 1 if side == 'buy stop' else -1
            trail = max(1, round(TRAIL_PCT * price * 100))
            entry, reason, exit_ = simulate(sign, round(price * 100), round((price - sl) * 100 * sign),
                                            round((tp - price) * 100 * sign), t, end, bars, trail=trail, order=order)
            nets.append(0.0 if exit_ is None else sign * (exit_ - entry) / 100.0 * 100 * LOT)
        by_order[order] = dict(simulated_net=round(sum(nets), 2),
                               triggered=sum(1 for n in nets if n != 0.0))
    return dict(placements=len(placements), level_match=matched, level_rate=matched / len(placements),
                trail_pct=TRAIL_PCT, by_order=by_order, native_net=report_net(report),
                signatures=Counter(f'{((1 if s=="buy stop" else -1)*(p-sl)):.2f}/'
                                   f'{((1 if s=="buy stop" else -1)*(tp-p)):.2f}'
                                   for _, s, p, sl, tp in placements).most_common(),
                hist_sha256=digest(hist), code_sha256=digest(Path(__file__)))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--mt5', type=Path, default=DEFAULT_MT5)
    parser.add_argument('--report', type=Path, default=DEFAULT_MT5 / 'gb_month_2026_11.htm')
    parser.add_argument('--history', type=Path, default=PINNED)
    parser.add_argument('--out', type=Path, default=HERE / 'results_month.json')
    parser.add_argument('--verify', action='store_true')
    args = parser.parse_args()
    result = study(args.mt5, args.report, args.history)
    save(args.out, (json.dumps(result, sort_keys=True, indent=2, allow_nan=False) + '\n').encode(), args.verify)
    print('placements', result['placements'], 'level match %.0f%%' % (100 * result['level_rate']),
          'native net', result['native_net'])
    for order, block in result['by_order'].items():
        print(' order', order, 'sim net', block['simulated_net'], 'triggered', block['triggered'])


if __name__ == '__main__':
    main()
