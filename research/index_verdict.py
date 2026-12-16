"""Index routes — rerun the clone verdict on executable ticks, net of the real spread.

The published index verdicts used the archive's own (tight) spread. This reruns
them, then subtracts the LIVE spread measured at the broker, which is the number
that actually decides viability. Read-only, no orders.

Run:  .venv/bin/python -B -m research.index_verdict [--index us500|both]
"""
from __future__ import annotations

import argparse
import json
import statistics as st
from pathlib import Path

from research.ea_analysis.scraper_gold import clone_tick_verdict as V

OUT = Path("research/index_verdict.json")
ROUTES = {"scraper-us500": "US500.pro", "scraper-us100": "US100.pro"}
#: Live spreads measured at the broker on 2026-12-15 (research/cost_screen.json).
LIVE_SPREAD_BP = {"US500.pro": 1.01, "US100.pro": 0.54}


def run(model: str, symbol: str) -> dict:
    cache = Path("data/tick-cache") / symbol
    days = V.cached_days(cache)
    if not days:
        return {"model": model, "symbol": symbol, "note": "no ticks"}
    res = V.verdict(model, cache, days)
    trades = res["trades"]
    spread = LIVE_SPREAD_BP.get(symbol)
    risk_bp = None
    rs = []
    for d in days:
        rs += [t["r"] for t in V.replay_day(model, cache, d)["trades"]]
    if rs and spread is not None:
        # R in bp is not exported; approximate the median R from the published median
        # risk of this route when available, else report the absolute cost only.
        risk_bp = {"US500.pro": 58.85, "US100.pro": 103.22}.get(symbol)
    out = {**res, "live_spread_bp": spread}
    if risk_bp and spread is not None:
        cost_r = spread / risk_bp
        out["cost_r_per_trade"] = round(cost_r, 4)
        out["net_r_after_live_spread"] = round(res["net_r"] - trades * cost_r, 3)
        out["mean_r_after_live_spread"] = round(res["mean_r"] - cost_r, 4) if res["mean_r"] else None
    return out


def main() -> None:
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--index", choices=("us500", "us100", "both"), default="both")
    cli.add_argument("--out", type=Path, default=OUT)
    args = cli.parse_args()
    models = {"us500": ["scraper-us500"], "us100": ["scraper-us100"],
              "both": ["scraper-us500", "scraper-us100"]}[args.index]
    results = [run(m, ROUTES[m]) for m in models]
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(results, indent=2), encoding="utf-8")
    for r in results:
        print(json.dumps(r))
    print(f"wrote {args.out}")


if __name__ == "__main__":
    main()
