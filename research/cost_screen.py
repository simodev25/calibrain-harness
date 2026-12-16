"""Cost screen — which routes are structurally viable at the broker's real spread?

The crypto finding (live spread 20-35 bp vs 1-2 bp archived) means a backtest's
assumed spread can be wildly optimistic. This measures the LIVE spread for every
watched symbol and compares it to each route's typical risk (R), read from the
closed trades the engine already recorded. A route whose spread exceeds ~10 % of
R is structurally handicapped, whatever its signal. Read-only, no orders.

Run:  .venv/bin/python -B -m research.cost_screen [--samples 8]
"""
from __future__ import annotations

import argparse
import asyncio
import json
import sqlite3
import statistics as st
from pathlib import Path

from ctb.broker.mt5_mcp import Mt5McpClient

OUT = Path("research/cost_screen.json")
DB = Path("data/ctb.db")
SERVER, ZONE = "OANDATMS-MT5", "Europe/Warsaw"


def risks_by_symbol(db_path: Path) -> dict[str, dict]:
    """Median R in bp of price, from the engine's own closed trades."""
    con = sqlite3.connect(db_path)
    con.row_factory = sqlite3.Row
    out: dict[str, dict] = {}
    for r in con.execute(
            "SELECT symbol, side, entry_price, sl_price, entry_price AS e FROM trades "
            "WHERE venue='mt5' AND entry_price>0 AND sl_price>0 AND status='closed'"):
        e, sl = r["entry_price"], r["sl_price"]
        if not e or not sl:
            continue
        bp = abs(e - sl) / e * 10_000
        if 0 < bp < 5_000:
            out.setdefault(r["symbol"], {"bp": [], "n": 0})["bp"].append(bp)
    con.close()
    return {s: {"trades": len(v["bp"]), "median_r_bp": round(st.median(v["bp"]), 2)}
            for s, v in out.items() if v["bp"]}


async def live_spreads(symbols: list[str], samples: int) -> dict[str, dict]:
    b = Mt5McpClient("/bin/bash", [str(Path("scripts/mt5-mcp.sh").resolve())], allow_trading=False,
                     timezone_name=ZONE, timezone_server=SERVER)
    out: dict[str, dict] = {}
    try:
        await b.start()
        for sym in symbols:
            vals = []
            for _ in range(samples):
                try:
                    q = await b.call("quote", {"symbol": sym}, timeout=10)
                except Exception as exc:  # noqa: BLE001
                    out[sym] = {"error": str(exc)[:120]}
                    break
                if q.get("bid", 0) > 0 and not q.get("stale"):
                    vals.append((q["ask"] - q["bid"]) / q["bid"] * 10_000)
                await asyncio.sleep(0.45)
            if vals:
                out[sym] = {"samples": len(vals), "median_bp": round(st.median(vals), 2),
                            "min_bp": round(min(vals), 2), "max_bp": round(max(vals), 2)}
    finally:
        await b.stop()
    return out


def main() -> None:
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--samples", type=int, default=8)
    cli.add_argument("--out", type=Path, default=OUT)
    args = cli.parse_args()

    with __import__("urllib.request", fromlist=["x"]).urlopen("http://127.0.0.1:8800/api/overview", timeout=10) as f:
        overview = json.load(f)
    symbols = overview["settings"]["symbols"]
    routes = overview["settings"]["symbol_models"]
    spreads = asyncio.run(live_spreads(symbols, args.samples))
    risks = risks_by_symbol(DB)

    rows = []
    for sym in symbols:
        sp = spreads.get(sym, {})
        r = risks.get(sym)
        row = {"symbol": sym, "route": routes.get(sym, "jev"),
               "live_spread_bp": sp.get("median_bp"), "spread_min_bp": sp.get("min_bp"),
               "median_r_bp": r["median_r_bp"] if r else None, "r_trades": r["trades"] if r else 0}
        if row["live_spread_bp"] and row["median_r_bp"]:
            row["spread_pct_of_r"] = round(100 * row["live_spread_bp"] / row["median_r_bp"], 1)
            row["viable"] = row["spread_pct_of_r"] <= 10
        rows.append(row)

    rows.sort(key=lambda x: (x.get("spread_pct_of_r") is None, x.get("spread_pct_of_r") or 9e9))
    report = {"symbols": len(rows), "routes": dict(sorted(routes.items())), "rows": rows}
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, indent=2), encoding="utf-8")
    for row in rows:
        print(json.dumps(row))
    print(f"wrote {args.out}")


if __name__ == "__main__":
    main()
