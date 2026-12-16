"""Index clone calibration — is the gold scale and the spread gate coherent?

The clone reuses gold's geometry after scaling every price so the median M15
range matches gold's reference. The spread gates (b_spread, c_spread, d_spread)
are absolute thresholds compared against the SCALED spread, so a symbol whose
real spread scales above them can never place for those engines. This measures
that directly. Read-only, no orders.

Run:  .venv/bin/python -B -m research.clone_calibration [--stride 10]
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import statistics as st
from pathlib import Path

from ctb.backtest import scraper_clone as clone
from ctb.broker.mt5_clock import BrokerClock
from research.ea_analysis.scraper_gold.clone_tick_verdict import _m1_rows, _tape, cached_days

OUT = Path("research/clone_calibration.json")
ROUTES = {"GOLD.pro": "scraper-gold", "US500.pro": "scraper-us500", "US100.pro": "scraper-us100",
          "BTCUSD": "scraper-btc", "ETHUSD": "scraper-eth"}
GATES = {"b_spread": 80, "c_spread": 79, "d_spread": 79}


def measure(symbol: str, stride: int) -> dict:
    cache = Path("data/tick-cache") / symbol
    days = cached_days(cache)[::stride] if cache.exists() else []
    if not days:
        return {"symbol": symbol, "note": "no tick cache"}
    clock = BrokerClock("Europe/Warsaw", "OANDATMS-MT5")
    raw_spread_points, scaled_spread, factors = [], [], []
    for d in days[:6]:
        tape = _tape(cache, d)
        if not tape:
            continue
        start = int(dt.datetime.combine(d, dt.time(), dt.timezone.utc).timestamp()) * 1000
        rows = _m1_rows(symbol, cache, start, start + 86_400_000, clock)
        try:
            factor = clone.base.scale_factor(rows, symbol, before=start // 1000)
        except Exception:  # noqa: BLE001
            continue
        info_point = None
        # spread in the archive rows is cents: recover the raw point from the tick
        for ms, bid, ask in tape[:2000]:
            raw_spread_points.append((ask - bid))
        factors.append(factor)
        scaled_spread += [(a - b) * 100 * factor for ms, b, a in tape[:20000]]
    if not scaled_spread:
        return {"symbol": symbol, "note": "no usable ticks"}
    factor = st.median(factors)
    out = {
        "symbol": symbol, "days": len(days), "scale_factor_median": round(factor, 4),
        "raw_spread_price_median": round(st.median(raw_spread_points), 4),
        "scaled_spread_cents_median": round(st.median(scaled_spread), 1),
        "scaled_spread_cents_p90": round(sorted(scaled_spread)[int(0.9 * (len(scaled_spread) - 1))], 1),
    }
    out["gates"] = GATES
    out["spread_at_or_above_b_gate_pct"] = round(
        100 * sum(x >= GATES["b_spread"] for x in scaled_spread) / len(scaled_spread), 1)
    out["b_engine_can_place"] = out["spread_at_or_above_b_gate_pct"] < 50
    return out


def main() -> None:
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--stride", type=int, default=40)
    cli.add_argument("--out", type=Path, default=OUT)
    args = cli.parse_args()
    rows = [{"symbol": s, "route": m, **measure(s, args.stride)} for s, m in ROUTES.items()]
    args.out.write_text(json.dumps(rows, indent=2), encoding="utf-8")
    for r in rows:
        print(json.dumps(r))
    print(f"wrote {args.out}")


if __name__ == "__main__":
    main()
