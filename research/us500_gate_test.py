"""US500 clone — does the gold-tuned spread gate starve engines B/C/D?

The gate compares the SCALED spread to an absolute threshold (b=80, c=79, d=79
scaled cents). After scaling, US500's spread lands at 63-107, so on most ticks
engines B/C/D cannot place at all. This measures the verdict with the gate
relaxed, on the same days, to see whether the starvation explains the result.
Read-only, no orders. Nothing is chosen on a held-out slice: this is a
diagnostic over the whole window, and any winner would need its own split.

Run:  .venv/bin/python -B -m research.us500_gate_test [--stride 10]
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from research.ea_analysis.scraper_gold import clone_tick_verdict as V

MODEL, SYMBOL = "scraper-us500", "US500.pro"
CACHE = Path("data/tick-cache/US500.pro")
OUT = Path("research/us500_gate_test.json")


def measure(days, params=None) -> dict:
    rs, by_engine = [], {}
    for d in days:
        for t in V.replay_day(MODEL, CACHE, d, params=params)["trades"]:
            rs.append(t["r"])
            e = by_engine.setdefault(t["engine"], [0, 0.0])
            e[0] += 1
            e[1] += t["r"]
    return {"trades": len(rs), "net_r": round(sum(rs), 3),
            "mean_r": round(sum(rs) / len(rs), 4) if rs else None,
            "by_engine": {k: {"trades": v[0], "net_r": round(v[1], 2)} for k, v in sorted(by_engine.items())}}


def main() -> None:
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--stride", type=int, default=10)
    args = cli.parse_args()
    days = V.cached_days(CACHE)[::args.stride]
    configs = {
        "baseline (79/79/80)": None,
        "gates x1.5": {"b_spread": 120, "c_spread": 119, "d_spread": 119},
        "gates x2.0": {"b_spread": 160, "c_spread": 158, "d_spread": 158},
        "gates x3.0": {"b_spread": 240, "c_spread": 237, "d_spread": 237},
    }
    rows = []
    for name, params in configs.items():
        r = measure(days, params)
        rows.append({"config": name, **r})
        print(json.dumps({"config": name, **r}))
    OUT.write_text(json.dumps({"model": MODEL, "days": len(days), "configs": rows}, indent=2), encoding="utf-8")
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()
