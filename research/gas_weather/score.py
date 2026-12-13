"""Pure, hand-checkable X22 math: heating-degree-days, revision, threshold, side, execution, bootstrap.

No I/O, no broker, no network. The join over the extracted files lives in study.py.
"""
from __future__ import annotations

import numpy as np

HDD_BASE_C = 18.3
B_DEFAULT = 10000


def hdd(temp_c: float, base_c: float = HDD_BASE_C) -> float:
    """Heating-degree-days for one daily mean temperature, floored at zero."""
    return max(0.0, base_c - temp_c)


def gwhdd(weights: dict, temps: dict) -> float:
    """Gas-weighted HDD over one target window.

    weights: {(lat, lon): w} ; temps: {(lat, lon): [synoptic temps in C]}.
    Daily mean per point, then HDD, then weighted sum. Missing points are an error (caller must
    supply a complete window for every point that carries weight)."""
    total = 0.0
    for point, w in weights.items():
        series = temps[point]
        if not series:
            raise ValueError(f"no temperatures for weighted point {point}")
        total += w * hdd(sum(series) / len(series))
    return total


def window_gwhdd(weights: dict, temps: dict) -> float:
    """Gas-weighted HDD over a multi-day target window.

    temps: {(lat, lon): {target_day: [synoptic temps in C]}}. Sums gwhdd across the days a point
    forecasts. Every weighted point must forecast every day of the window."""
    days = None
    for point in weights:
        keys = set(temps[point])
        days = keys if days is None else days & keys
    if not days:
        raise ValueError("no common target days across weighted points")
    return sum(gwhdd(weights, {p: temps[p][d] for p in weights}) for d in sorted(days))


def leg(side_: int, entry_bid: float, entry_ask: float, exit_bid: float, exit_ask: float):
    """Executable entry and exit for a side, plus the entry mid used as the bp denominator."""
    if side_ == 1:
        entry, exit_ = entry_ask, exit_bid
    elif side_ == -1:
        entry, exit_ = entry_bid, exit_ask
    else:
        raise ValueError("side must be +1 or -1")
    mid = (entry_bid + entry_ask) / 2.0
    return entry, exit_, mid


def revision(series: dict, day) -> float:
    """Same-window difference between this cycle and the previous calendar-day cycle."""
    from datetime import timedelta
    return series[day] - series[day - timedelta(days=1)]


def abs_threshold(revs: dict, q: float) -> float:
    """Empirical quantile of |delta| over the supplied (training) cycles."""
    values = np.abs(np.array(list(revs.values()), dtype=float))
    return float(np.quantile(values, q))


def side(delta: float, q: float) -> int:
    """+1 colder-than-usual surprise, -1 warmer; equality is never an event."""
    if delta > q:
        return 1
    if delta < -q:
        return -1
    return 0


def net_bp(side_: int, entry_fill: float, exit_fill: float, mid_entry: float,
           slip_bp: float = 0.0, fee_bp: float = 0.0) -> float:
    """Signed result in bp of notional, after an adverse slip on each of the two legs and a
    round-trip fee. entry_fill/exit_fill are already the executable sides for the given side."""
    gross = side_ * (exit_fill - entry_fill) / mid_entry * 1e4
    return gross - 2.0 * slip_bp - fee_bp


def block_ci(vals: dict, seed: int = 2145, b: int = B_DEFAULT, q=(0.025, 0.975)):
    """Percentile CI of the mean by resampling whole ISO weeks with replacement.

    vals: {date: value}. Keeps a day's observation together; small samples give wide intervals."""
    if not vals:
        return (float('nan'), float('nan'))
    weeks: dict = {}
    for day, v in vals.items():
        weeks.setdefault(day.isocalendar()[:2], []).append(v)
    labels = list(weeks)
    rng = np.random.default_rng(seed)
    pooled = {w: np.array(weeks[w], dtype=float) for w in labels}
    draws = np.empty(b, dtype=float)
    idx = rng.integers(0, len(labels), size=(b, len(labels)))
    for k in range(b):
        chosen = [pooled[labels[i]] for i in idx[k]]
        draws[k] = np.concatenate(chosen).mean()
    lo, hi = np.quantile(draws, q)
    return float(lo), float(hi)
