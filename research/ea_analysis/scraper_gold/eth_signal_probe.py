"""Is there an exploitable ETH signal on ticks? Measure before building.

Two classic, principled candidates are measured on the cached tick tape:
return autocorrelation (momentum vs mean-reversion) and signed tick imbalance
(order-flow) as a predictor of the next move. Nothing trades here.
"""
from __future__ import annotations

import pickle
import statistics as st
from pathlib import Path

CACHE = Path("data/tick-cache/ETHUSD")


def minute_features(tape):
    """Per-minute (signed tick count, open, close) from a raw tick tape."""
    out = {}
    prev_mid = None
    for ms, bid, ask in tape:
        mid = (bid + ask) / 2
        m = ms // 60000
        row = out.get(m)
        if row is None:
            out[m] = [0, mid, mid, mid]   # imbalance, open, close, last_mid
        else:
            row[2] = mid
        if prev_mid is not None:
            out[m][0] += 1 if mid > prev_mid else (-1 if mid < prev_mid else 0)
        prev_mid = mid
    return {m: (r[0], r[1], r[2]) for m, r in out.items()}


def _corr(xs, ys):
    if len(xs) < 30:
        return None
    mx, my = st.mean(xs), st.mean(ys)
    dx = sum((x - mx) ** 2 for x in xs) ** .5
    dy = sum((y - my) ** 2 for y in ys) ** .5
    if not dx or not dy:
        return None
    return sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / (dx * dy)


def measure(days):
    """Return (autocorrelation, imbalance->next-return IC) over the given days."""
    rets = {}          # minute -> return
    imb = {}           # minute -> signed tick count
    for day in days:
        path = CACHE / f"{day}.pkl"
        if not path.exists():
            continue
        feat = minute_features(pickle.loads(path.read_bytes()))
        for m, (imbalance, o, c) in feat.items():
            if o:
                rets[m] = (c - o) / o
                imb[m] = imbalance
    # autocorrelation of 1-minute returns
    ac1 = _corr([rets[m] for m in rets], [rets.get(m + 1, 0.0) for m in rets])
    # imbalance predicts the next 5-minute return
    xs, ys = [], []
    for m, v in imb.items():
        if all(m + k in rets for k in range(1, 6)):
            fwd = sum(rets[m + k] for k in range(1, 6))
            xs.append(v)
            ys.append(fwd)
    return {"minutes": len(rets), "autocorr_1m": ac1, "imbalance_ic_5m": _corr(xs, ys)}
