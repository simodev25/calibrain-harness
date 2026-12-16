"""BTC V1 research — what does the spread actually cost, and where is break-even?

The clone route enters with a STOP order, whose fill the archive cannot resolve.
But the spread itself is directly observable, and so is the break-even slippage:
the edge per trade divided by the median risk. This puts a concrete number next
to the execution question. Read-only, no orders.

Run:  .venv/bin/python -B -m research.btc_v1.spread_budget [--stride 10]
"""
from __future__ import annotations

import argparse
import json
import statistics as st
from pathlib import Path

from research.btc_v1 import collect
from research.ea_analysis.scraper_gold.clone_tick_verdict import _tape, cached_days

CACHE = Path("data/tick-cache/BTCUSD")
OUT = Path("research/btc_v1/spread_budget.json")


def main() -> None:
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--stride", type=int, default=10)
    args = cli.parse_args()

    spreads_bp = []
    for d in cached_days(CACHE)[::args.stride]:
        tape = _tape(CACHE, d)
        if not tape:
            continue
        for _, bid, ask in tape:
            if bid > 0:
                spreads_bp.append((ask - bid) / bid * 10_000)

    trades = collect.load()
    # R is |level - initial SL| in price; the risk in bp of price is what a cost
    # in bp has to be compared against.
    risk_bp = []
    for t in trades:
        entry = t.get("entry")
        exit_ = t.get("exit")
        if not entry or not exit_:
            continue
        # Recover the stop distance from the trade's own R: R = move / risk.
        if t["r"] != 0 and entry:
            move_bp = abs(exit_ - entry) / entry * 10_000
            risk_bp.append(move_bp / abs(t["r"]))
    risk_bp = [x for x in risk_bp if 0 < x < 10_000]

    med_spread = st.median(spreads_bp) if spreads_bp else None
    med_risk_bp = st.median(risk_bp) if risk_bp else None
    edge_r = st.mean(t["r"] for t in trades)
    edge_bp = edge_r * med_risk_bp if med_risk_bp else None

    report = {
        "days_sampled": len(cached_days(CACHE)[::args.stride]),
        "quotes": len(spreads_bp),
        "spread_bp_median": round(med_spread, 3) if med_spread else None,
        "spread_bp_p90": round(sorted(spreads_bp)[int(0.9 * (len(spreads_bp) - 1))], 3) if spreads_bp else None,
        "median_risk_bp_of_price": round(med_risk_bp, 2) if med_risk_bp else None,
        "edge_r_per_trade": round(edge_r, 4),
        "break_even_cost_bp_of_price": round(edge_bp, 3) if edge_bp else None,
        "round_trip_spread_bp": round(2 * med_spread, 3) if med_spread else None,
        "spread_only_eats_pct_of_edge": round(100 * 2 * med_spread / edge_bp, 1)
        if med_spread and edge_bp else None,
    }
    OUT.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()
