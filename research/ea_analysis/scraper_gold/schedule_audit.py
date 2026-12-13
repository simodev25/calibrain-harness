"""E78: placement/cancel scheduler audit — grid, gating rules, scoring.

Reads the sealed 2y reference, rebuilds the decision grid (M15 boundaries plus
00:05), and scores candidate *gating* rules against the native C-sell
placements.  No MT5 process, no account access: archives only.
"""
from __future__ import annotations

import argparse
import bisect
from collections import Counter
from decimal import Decimal
from pathlib import Path

from . import model
from .rank_audit import MT5, ReviewClock, cents, conditional_prices, load_market, ts
from . import admission_audit as ad


def is_decision_instant(t):
    """A placement/cancel instant: an M15 boundary, or 00:05 (weekly open)."""
    return t % 900 == 0 or ((t // 3600) % 24 == 0 and (t // 60) % 60 == 5)


def grid_points(openings):
    clock = ReviewClock(openings)
    return sorted(t for t in clock.first.values() if is_decision_instant(t))


def state_lookup(events, states, final):
    et = {e['seq']: ts(e['time']) for e in events}
    keys = sorted(et)
    times = [et[k] for k in keys]

    def before(t):
        j = bisect.bisect_left(times, t)
        return states[keys[j]] if j < len(keys) else final
    return before


def native_actions(pairs, events, engine, side):
    meta = {int(o['ticket']): o for _, o in pairs}
    places, cancels = {}, set()
    for e, o in pairs:
        if o['engine'] == f'Scrap {engine}' and o['type'] == f'{side} stop':
            places[ts(e['time'])] = cents(o['price'])
    for e in events:
        tk = e['data'].get('ticket')
        if tk in meta and meta[tk]['engine'] == f'Scrap {engine}' and meta[tk]['type'] == f'{side} stop':
            if e['kind'] in ('cancel', 'cancel_eot'):
                cancels.add(ts(e['time']))
    return places, cancels


def occupied(state, engine, side):
    return any((o.engine, o.side) == (engine, side)
               for o in (*state.pending.values(), *state.positions.values()))


def run(engine, side, long=True):
    base = Path(MT5)
    events, states, final, pairs = ad.load_run(base, long)
    bars, openings, prefixes, _ = load_market(base / 'bases/OANDATMS-MT5/history/GOLD.pro', 2024)
    book = conditional_prices(bars)[(engine, side)]
    before = state_lookup(events, states, final)
    places, _cancels = native_actions(pairs, events, engine, side)
    family = next(f for (s, f), e in model.ENGINE_OF.items() if e == engine and s == side)
    off = cents(model.ENTRY_OFFSET[(side, family)])
    side_i = 1 if side == 'buy' else -1
    lo, hi = ts('2025.01.02 00:00:00'), ts('2026.12.01 00:00:00')
    grid = grid_points(openings)
    rows = []
    prev_cand = None
    prev_free = None
    for t in grid:
        if not (lo <= t < hi):
            continue
        s = before(t)
        occ = occupied(s, engine, side)
        rank = book.ranked(t, side_i, off, openings[t], current_hour=prefixes.get(t))
        cand = rank[0] if rank else None
        rows.append(dict(t=t, occ=occ, cand=cand, prev_cand=prev_cand,
                         prev_free=prev_free, placed=t in places))
        prev_cand = cand
        prev_free = not occ

    def d(c, t):
        return abs(c - openings[t]) if c is not None else None

    defs = {
        'any_cand': lambda r: r['cand'] is not None,
        'changed': lambda r: r['cand'] is not None and r['cand'] != r['prev_cand'],
        'closer': lambda r: r['cand'] is not None and r['prev_cand'] is not None
                            and d(r['cand'], r['t']) < d(r['prev_cand'], r['t']),
        'became_free': lambda r: r['prev_free'] is False,
        'closer_or_free': lambda r: (r['cand'] is not None) and (
            (r['prev_cand'] is not None and d(r['cand'], r['t']) < d(r['prev_cand'], r['t']))
            or r['prev_free'] is False),
        'changed_or_free': lambda r: (r['cand'] is not None) and (
            (r['cand'] != r['prev_cand']) or r['prev_free'] is False),
    }
    out = {}
    for name, fn in defs.items():
        tp = fp = fn_ = tn = 0
        for r in rows:
            if r['occ']:
                continue
            pred = bool(fn(r))
            act = r['placed']
            if pred and act:
                tp += 1
            elif pred and not act:
                fp += 1
            elif not pred and act:
                fn_ += 1
            else:
                tn += 1
        out[name] = dict(tp=tp, fp=fp, fn=fn_, tn=tn,
                         recall=round(tp / (tp + fn_), 4) if tp + fn_ else None,
                         precision=round(tp / (tp + fp), 4) if tp + fp else None)
    return dict(engine=engine, side=side, grid_points=len(rows),
                native_places=len(places), rules=out)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--run', choices=('2y', '6m'), default='2y')
    ap.add_argument('--engine', default='C')
    ap.add_argument('--side', default='sell')
    args = ap.parse_args()
    print(run(args.engine, args.side, long=args.run == '2y'))


if __name__ == '__main__':
    main()
