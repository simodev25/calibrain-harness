"""BTC V1 research — Phase 0: reproduce and stress the existing BTC clone baseline.

Read-only measurement over the archived executable ticks. No orders, no live account.
Run:  .venv/bin/python -B -m research.btc_v1.baseline [--quick]
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import statistics as st
from pathlib import Path

from research.ea_analysis.scraper_gold import clone_tick_verdict as V

CACHE = Path("data/tick-cache/BTCUSD")
MODEL = "scraper-btc"


def measure(first: dt.date, last: dt.date) -> dict:
    days = [d for d in V.cached_days(CACHE) if first <= d <= last]
    if not days:
        return {"window": [str(first), str(last)], "days": 0, "note": "no ticks"}
    results = [V.replay_day(MODEL, CACHE, d) for d in days]
    trades = [t for r in results for t in r["trades"]]
    rs = [t["r"] for t in trades]
    signed = [(1 if t["side"] == "buy" else -1) * (t["exit"] - t["entry"]) / t["entry"] * 100
              for t in trades if t["entry"]]
    by_engine: dict[str, list] = {}
    for t in trades:
        e = by_engine.setdefault(t["engine"], [0, 0.0])
        e[0] += 1
        e[1] += t["r"]
    out = {
        "window": [str(first), str(last)], "days": len(days), "trades": len(trades),
        "net_r": round(sum(rs), 3), "mean_r": round(st.mean(rs), 4) if rs else None,
        "ci95_mean_r": V._ci95(rs), "win_pct": round(100 * sum(r > 0 for r in rs) / len(rs), 1) if rs else None,
        "stop_pct": round(100 * sum(1 for t in trades if t["reason"] == "sl_trigger") / len(trades), 1) if trades else None,
        "signed_edge_pct": round(st.mean(signed), 4) if signed else None,
        "ci95_signed_pct": V._ci95(signed),
        "net_r_after_1bp": round(sum(r - 0.026 for r in rs), 3) if rs else None,
        "net_r_after_2bp": round(sum(r - 0.052 for r in rs), 3) if rs else None,
        "by_engine": {k: {"trades": v[0], "net_r": round(v[1], 2)} for k, v in sorted(by_engine.items())},
    }
    if len(rs) >= 4:
        half = len(rs) // 2
        out["first_half_r"] = round(sum(rs[:half]), 2)
        out["second_half_r"] = round(sum(rs[half:]), 2)
    return out


def main() -> None:
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--quick", action="store_true", help="two ~10-day windows only")
    cli.add_argument("--out", type=Path, default=Path("research/btc_v1/baseline.json"))
    args = cli.parse_args()

    if args.quick:
        windows = [(dt.date(2026, 12, 1), dt.date(2026, 12, 11)),
                   (dt.date(2025, 3, 3), dt.date(2025, 3, 14))]
    else:
        windows = [(dt.date(2025, 2, 16), dt.date(2025, 12, 31)),
                   (dt.date(2026, 2, 16), dt.date(2026, 12, 11)),
                   (dt.date(2025, 2, 16), dt.date(2025, 7, 31)),
                   (dt.date(2025, 8, 1), dt.date(2025, 12, 31)),
                   (dt.date(2026, 2, 16), dt.date(2026, 7, 31)),
                   (dt.date(2026, 8, 1), dt.date(2026, 12, 11))]

    report = {"cache": str(CACHE), "cached_days": len(V.cached_days(CACHE)), "windows": []}
    for first, last in windows:
        w = measure(first, last)
        report["windows"].append(w)
        print(json.dumps({k: w.get(k) for k in
                          ("window", "days", "trades", "net_r", "net_r_after_1bp", "mean_r",
                           "ci95_mean_r", "signed_edge_pct", "ci95_signed_pct", "win_pct",
                           "first_half_r", "second_half_r", "by_engine")}), flush=True)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(f"wrote {args.out}")


if __name__ == "__main__":
    main()
