"""BTC V1 research — can the V1 gate even see a fresh quote on BTC?

The live V1 gate refuses a quote older than 1 s and needs ticks inside the
15 s window after an M1 close. This measures the archived BTC tick cadence:
inter-quote gaps, and the share of gaps above the gate's freshness budget.
Read-only, no orders.

Run:  .venv/bin/python -B -m research.btc_v1.tick_density [--stride N]
"""
from __future__ import annotations

import argparse
import json
import statistics as st
from pathlib import Path

from research.ea_analysis.scraper_gold.clone_tick_verdict import _tape, cached_days

CACHE = Path("data/tick-cache/BTCUSD")
OUT = Path("research/btc_v1/tick_density.json")


def main() -> None:
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--stride", type=int, default=10)
    args = cli.parse_args()
    days = cached_days(CACHE)[::args.stride]

    gaps, per_day = [], []
    for d in days:
        tape = _tape(CACHE, d)
        if not tape:
            continue
        stamps = sorted({ms for ms, _, _ in tape})
        if len(stamps) < 2:
            continue
        g = [b - a for a, b in zip(stamps, stamps[1:])]
        gaps += g
        per_day.append({"day": str(d), "quotes": len(tape), "unique_ms": len(stamps),
                        "median_gap_ms": st.median(g), "p95_gap_ms": sorted(g)[int(0.95 * (len(g) - 1))]})
    if not gaps:
        raise SystemExit("no ticks")
    ordered = sorted(gaps)
    n = len(ordered)
    report = {
        "days": len(per_day), "gaps": n,
        "median_gap_ms": st.median(ordered),
        "p90_gap_ms": ordered[int(0.90 * (n - 1))],
        "p95_gap_ms": ordered[int(0.95 * (n - 1))],
        "p99_gap_ms": ordered[int(0.99 * (n - 1))],
        "share_gap_over_1s_pct": round(100 * sum(x > 1000 for x in ordered) / n, 2),
        "share_gap_over_10s_pct": round(100 * sum(x > 10_000 for x in ordered) / n, 2),
        "share_gap_over_30s_pct": round(100 * sum(x > 30_000 for x in ordered) / n, 2),
        "mean_quotes_per_day": round(st.mean(d["quotes"] for d in per_day), 1),
        "median_p95_per_day_ms": st.median(d["p95_gap_ms"] for d in per_day),
    }
    OUT.write_text(json.dumps({**report, "per_day": per_day}, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()
