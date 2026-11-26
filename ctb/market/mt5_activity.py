"""Display-only observations from closed broker M1 bars, never trades or model inputs."""
from __future__ import annotations

import math
from statistics import median
from typing import Any

from .store import MarketStore

_MINUTE_MS = 60_000
_WINDOW_MIN = 60
_BASELINE_BARS = 20


def _nonnegative(value: Any) -> bool:
    return type(value) in (int, float) and math.isfinite(value) and value >= 0


def mt5_quote_activity(store: MarketStore, now: float) -> dict[str, Any]:
    """Return up to 80 quote observations; exclude history gaps and unfinished bars."""
    now_ms = int(now * 1000)
    cutoff = now_ms - _WINDOW_MIN * _MINUTE_MS
    lookback = cutoff - _BASELINE_BARS * _MINUTE_MS
    events: list[dict[str, Any]] = []
    available = False
    for symbol in store.symbols:
        state = store[symbol]
        if state.source != "mt5":
            continue
        bars = {}
        for bar in reversed(state.bars["1"]):
            end = bar.end_t if bar.end_t is not None else bar.t + _MINUTE_MS
            if end < lookback:
                break  # the feed supplies chronologically ordered history
            if bar.closed and end <= now_ms and end - bar.t == _MINUTE_MS:
                bars[end] = bar
        for end, bar in bars.items():
            previous = bars.get(end - _MINUTE_MS)
            if end <= cutoff or previous is None:
                continue
            row = {"symbol": symbol, "ts": end // 1000}
            if all(_nonnegative(v) and v > 0 for v in (previous.c, bar.c)):
                available = True
                bp = (bar.c / previous.c - 1) * 10_000
                if math.isfinite(bp) and abs(round(bp, 9)) >= 5:
                    events.append({**row, "kind": "price_move", "value": round(bp, 2)})
            old, new = previous.spread_points, bar.spread_points
            if _nonnegative(old) and old > 0 and _nonnegative(new) and new >= old * 1.5 and new - old >= 2:
                events.append({**row, "kind": "spread_widening", "value": new, "baseline": old})
            if _nonnegative(bar.v) and bar.v >= 10:
                prior = [bars.get(end - i * _MINUTE_MS) for i in range(1, _BASELINE_BARS + 1)]
                if all(p is not None and _nonnegative(p.v) for p in prior):
                    base = median(p.v for p in prior)
                    if base > 0 and bar.v >= base * 2 and bar.v - base >= 10:
                        events.append({**row, "kind": "tick_spike", "value": bar.v, "baseline": base})
    events.sort(key=lambda row: row["ts"], reverse=True)
    return {"source": "mt5", "window_min": _WINDOW_MIN, "available": available or bool(events), "events": events[:80]}
