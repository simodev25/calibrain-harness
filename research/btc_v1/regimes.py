"""BTC V1 research — T2: is the edge concentrated in a regime? (ex-ante features only)

Each trade is tagged with a feature knowable *before* the entry: the realized
range of the 60 minutes of ticks preceding it, and the UTC hour. Computed from
the tick tape, not from reconstructed M1, because the archive is collected in
bounded windows and its M1 has gaps. No future information is used.
Read-only, no orders.

Run:  .venv/bin/python -B -m research.btc_v1.regimes
"""
from __future__ import annotations

import datetime as dt
import json
import statistics as st
from pathlib import Path

from research.btc_v1 import collect
from research.ea_analysis.scraper_gold.clone_tick_verdict import _tape

CACHE = Path("data/tick-cache/BTCUSD")
OUT = Path("research/btc_v1/regimes.json")
LOOKBACK_MS = 3_600_000
MIN_POINTS = 60


def _prior_bids(tape, opened_s: int):
    hi = opened_s * 1000
    lo = hi - LOOKBACK_MS
    return [b for ms, b, _ in tape if lo <= ms < hi]


def _range_pct(bids: list[float]) -> float | None:
    if len(bids) < MIN_POINTS:
        return None
    high, low, close = max(bids), min(bids), bids[-1]
    if low <= 0 or high <= low or close <= 0:
        return None
    return (high - low) / close * 100


def _terciles(values: list[float]) -> tuple[float, float]:
    ordered = sorted(values)
    return ordered[len(ordered) // 3], ordered[2 * len(ordered) // 3]


def _stats(rs: list[float]) -> dict:
    return {"trades": len(rs), "net_r": round(sum(rs), 3),
            "mean_r": round(st.mean(rs), 4) if rs else None,
            "win_pct": round(100 * sum(r > 0 for r in rs) / len(rs), 1) if rs else None}


def main() -> None:
    trades = collect.load()
    days = sorted({t["day"] for t in trades})
    tapes = {}
    for d in days:
        tape = _tape(CACHE, dt.date.fromisoformat(d))
        if tape:
            tapes[d] = tape

    tagged, unmeasured = [], 0
    for t in trades:
        tape = tapes.get(t["day"])
        feature = _range_pct(_prior_bids(tape, t["opened"])) if tape else None
        if feature is None:
            unmeasured += 1
        hour = dt.datetime.fromtimestamp(t["opened"], dt.timezone.utc).hour
        tagged.append({**t, "vol_pct": feature, "hour": hour})
    measured = [t for t in tagged if t["vol_pct"] is not None]

    if len(measured) < 30:
        raise SystemExit(f"too few measured trades: {len(measured)}")

    lo, hi = _terciles([t["vol_pct"] for t in measured])
    buckets = {"low": [], "mid": [], "high": []}
    for t in measured:
        buckets["low" if t["vol_pct"] < lo else "high" if t["vol_pct"] >= hi else "mid"].append(t["r"])

    sessions = {"00-08": [], "08-13": [], "13-21": [], "21-24": []}
    hours: dict[int, list] = {}
    for t in tagged:
        h = t["hour"]
        key = "00-08" if h < 8 else "08-13" if h < 13 else "13-21" if h < 21 else "21-24"
        sessions[key].append(t["r"])
        hours.setdefault(h, []).append(t["r"])

    report = {
        "trades_total": len(tagged), "trades_with_feature": len(measured), "unmeasured": unmeasured,
        "vol_tercile_bounds_pct": [round(lo, 4), round(hi, 4)],
        "by_vol_tercile": {k: _stats(v) for k, v in buckets.items()},
        "by_session_utc": {k: _stats(v) for k, v in sessions.items()},
        "by_hour_utc": {k: _stats(v) for k, v in sorted(hours.items())},
    }
    OUT.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps({k: report[k] for k in ("trades_total", "trades_with_feature", "unmeasured",
                                             "vol_tercile_bounds_pct", "by_vol_tercile",
                                             "by_session_utc")}, indent=2))
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()
