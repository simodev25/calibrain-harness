"""Reproduce one week of Mode-38 levels: is each native stop at the 96-M15 extreme -/+1..2 USD?

Read-only, offline. Ground truth = the agent log of the week's run.

python -B -m research.ea_analysis.beaver.week --verify
"""
import argparse
import json
import re
from collections import Counter, deque
from datetime import datetime, timezone
from pathlib import Path

from .levels import DEFAULT_MT5, HERE, digest, rate_rows
from .run import save

PLACED = re.compile(r'(\d{4}\.\d\d\.\d\d \d\d:\d\d:\d\d)\s+(buy|sell) stop ([\d.]+) GOLD\.pro at ([\d.]+) '
                    r'sl: ([\d.]+) tp: ([\d.]+) \(([\d.]+) / ([\d.]+) / ([\d.]+)\)')
OFFSETS = (0, 1, 2)
TOLERANCE = 0.005
LOOKBACKS = (96, 144, 192)


def load_placements(log):
    """Unique native stop placements of the week: (timestamp, side, price, sl, tp)."""
    seen, out = set(), []
    for line in log.open(encoding='utf-16'):
        text = line.rstrip().split('\t')[-1]
        m = PLACED.search(text)
        if not m:
            continue
        key = (m.group(1), m.group(2), m.group(4))
        if key in seen:
            continue
        seen.add(key)
        t = int(datetime.strptime(m.group(1), '%Y.%m.%d %H:%M:%S').replace(tzinfo=timezone.utc).timestamp())
        out.append((t, m.group(2), float(m.group(4)), float(m.group(5)), float(m.group(6))))
    return sorted(out)


def rolling_anchors(hist, lookback=96):
    """96-completed-M15 high/low keyed by each M5-open timestamp."""
    bars = deque(maxlen=lookback)
    current = hi = lo = None
    anchors = {}
    for t, _op, h, l, _cl, _sp, volume in rate_rows(hist):
        if not volume:
            continue
        quarter = t // 900
        if quarter != current:
            if current is not None:
                bars.append((hi, lo))
            current, hi, lo = quarter, h, l
        else:
            hi, lo = max(hi, h), min(lo, l)
        if len(bars) == lookback and t % 300 == 0:
            anchors[t] = (max(x[0] for x in bars) / 100, min(x[1] for x in bars) / 100)
    return anchors


def anchor_at(anchors, t):
    m5 = t - (t % 300)
    return anchors.get(m5) or anchors.get(m5 - 300)


def signature(price, side, sl, tp):
    d = 1 if side == 'buy' else -1
    return f'{d * (price - sl):.2f}/{d * (tp - price):.2f}'


def evaluate(placements, anchors):
    rows = []
    for t, side, price, sl, tp in placements:
        anchor = anchor_at(anchors, t)
        entry = dict(time=datetime.fromtimestamp(t, timezone.utc).strftime('%Y.%m.%d %H:%M:%S'),
                     side=side, price=price, signature=signature(price, side, sl, tp))
        if anchor is None:
            entry['match'] = None
        else:
            hi, lo = anchor
            levels = [(hi - off, off) for off in OFFSETS] if side == 'buy' else [(lo + off, off) for off in OFFSETS]
            hit = next((off for level, off in levels if abs(price - level) < TOLERANCE), None)
            entry['match'] = hit
            entry['anchor'] = [hi, lo]
        rows.append(entry)
    matched = [r for r in rows if r['match'] is not None]
    return dict(placements=len(rows), matched=len(matched), rate=len(matched) / len(rows) if rows else None,
                by_offset=Counter(r['match'] for r in matched),
                by_signature=Counter(r['signature'] for r in rows).most_common(),
                matched_by_signature=Counter(r['signature'] for r in matched).most_common(),
                misses=[r for r in rows if r['match'] is None], rows=rows)


def study(mt5, log):
    placements = load_placements(log)
    hist = mt5 / 'Bases/OANDATMS-MT5/history/GOLD.pro/2026.hcc'
    by_lookback = {}
    for lookback in LOOKBACKS:
        by_lookback[str(lookback)] = evaluate(placements, rolling_anchors(hist, lookback))
    result = dict(by_lookback=by_lookback, primary=by_lookback[str(LOOKBACKS[0])],
                  window=[placements[0][0], placements[-1][0]])
    return dict(week=result, history_sha256=digest(hist), code_sha256=digest(Path(__file__)))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--mt5', type=Path, default=DEFAULT_MT5)
    parser.add_argument('--log', type=Path)
    parser.add_argument('--out', type=Path, default=HERE / 'results_week.json')
    parser.add_argument('--verify', action='store_true')
    args = parser.parse_args()
    log = args.log or args.mt5 / 'Tester/Agent-127.0.0.1-3001/logs/20261207.log'
    result = study(args.mt5, log)
    save(args.out, (json.dumps(result, sort_keys=True, indent=2, allow_nan=False) + '\n').encode(), args.verify)
    for lookback, w in result['week']['by_lookback'].items():
        print('lookback', lookback, 'M15:', w['matched'], '/', w['placements'],
              '(%.0f%%)' % (100 * w['rate']), 'by offset', dict(w['by_offset']))
    print('signatures', result['week']['primary']['by_signature'])


if __name__ == '__main__':
    main()
