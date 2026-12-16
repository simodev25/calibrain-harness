"""Slippage probe — what does a stop order really pay when the price approaches it?

The engine's cost model charges a flat 2.50 bp of stop slippage on every symbol.
The first probe used stops 0.20 from the market, which trigger on a gentle tick
and cannot test that assumption. This places a stop a realistic distance away and
waits for the price to reach it, so the fill is measured on an approach.

The side is chosen toward recent momentum so trials actually trigger. Minimum
volume, position closed immediately, untriggered orders cancelled. Demo only.
Read-only apart from the probe orders it creates and removes.

Run:  .venv/bin/python -B -m research.slippage_probe --symbol EURUSD.pro --distance-bp 5 --trials 12
"""
from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
import time
from pathlib import Path

from ctb.broker.mt5_mcp import Mt5McpClient

OUT = Path("research/slippage_probe.json")
SERVER, ZONE = "OANDATMS-MT5", "Europe/Warsaw"


def _rid(symbol: str, i: int) -> str:
    tag = hashlib.sha256(f"{symbol}:{time.time_ns()}".encode()).hexdigest()[:10]
    return f"slip-probe:{tag}:{i}"


async def _quote(b, symbol: str) -> dict:
    return await b.call("quote", {"symbol": symbol}, timeout=10)


async def _exposure(b, symbol: str):
    pos = [p for p in await b.call("positions", timeout=10) if p.get("symbol") == symbol]
    pend = await b.call("pending_orders", {"symbol": symbol}, timeout=10)
    return pos, pend


async def _flat(b, symbol: str, timeout_s: float = 20.0) -> None:
    deadline = time.monotonic() + timeout_s
    while time.monotonic() < deadline:
        pos, pend = await _exposure(b, symbol)
        if not pos and not pend:
            return
        await asyncio.sleep(0.5)
    raise RuntimeError(f"{symbol} exposure did not clear")


async def cleanup(b, symbol: str) -> dict:
    closed, cancelled = [], []
    pos, pend = await _exposure(b, symbol)
    for p in pos:
        if p.get("owned"):
            await b.call("close_position", {"ticket": p["ticket"]}, timeout=30)
            closed.append(p["ticket"])
    for o in pend:
        if str(o.get("comment", "")).startswith("cb:"):
            await b.call("cancel_pending", {"ticket": o["ticket"]}, timeout=30)
            cancelled.append(o["ticket"])
    return {"closed": closed, "cancelled": cancelled}


async def momentum(b, symbol: str, samples: int = 5, gap: float = 1.2) -> float:
    """Sign of the recent mid drift, so the stop is placed toward the move."""
    mids = []
    for _ in range(samples):
        q = await _quote(b, symbol)
        mids.append((q["bid"] + q["ask"]) / 2)
        await asyncio.sleep(gap)
    return 1.0 if mids[-1] >= mids[0] else -1.0


async def one(b, symbol: str, i: int, *, distance_bp: float, wait_s: float) -> dict:
    await _flat(b, symbol)
    direction = await momentum(b, symbol)
    side = "long" if direction > 0 else "short"
    q = await _quote(b, symbol)
    ref = q["ask"] if side == "long" else q["bid"]
    info = await b.call("symbol_info", {"symbol": symbol}, timeout=10)
    volume = float(info["volume_min"])
    distance = ref * distance_bp / 10_000
    level = round(ref + distance if side == "long" else ref - distance, 5)
    sl = round(level - ref * 30 / 10_000 if side == "long" else level + ref * 30 / 10_000, 5)
    tp = round(level + ref * 60 / 10_000 if side == "long" else level - ref * 60 / 10_000, 5)
    placed = await b.call("place_pending", {
        "symbol": symbol, "side": side, "volume": volume, "price": level,
        "stop_loss": sl, "take_profit": tp, "request_id": _rid(symbol, i)}, timeout=30)
    ticket = (placed or {}).get("ticket")
    rec = {"symbol": symbol, "trial": i, "side": side, "distance_bp": distance_bp,
           "volume": volume, "level": level, "ref": ref, "order": ticket, "filled": False,
           "quote_ms": q.get("time_ms")}
    deadline = time.monotonic() + wait_s
    while time.monotonic() < deadline:
        pos, pend = await _exposure(b, symbol)
        mine = [p for p in pos if str(p.get("comment", "")).startswith("cb:")]
        if mine:
            rec.update({"filled": True, "fill_price": mine[0].get("price_open"),
                        "fill_time_ms": mine[0].get("time_msc"), "ticket": mine[0]["ticket"]})
            await b.call("close_position", {"ticket": mine[0]["ticket"]}, timeout=30)
            rec["closed"] = True
            break
        if not pend:
            rec["vanished"] = True
            break
        await asyncio.sleep(0.3)
    if not rec["filled"] and not rec.get("vanished"):
        rec["timed_out"] = True
    if ticket and not rec["filled"]:
        try:
            await b.call("cancel_pending", {"ticket": ticket}, timeout=30)
            rec["cancelled"] = True
        except Exception as exc:  # noqa: BLE001
            rec["cancel_error"] = str(exc)[:200]
    if rec["filled"]:
        sign = 1 if side == "long" else -1
        rec["slippage_bp"] = round(sign * (rec["fill_price"] - level) / level * 10_000, 4)
    return rec


async def main() -> None:
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--symbol", default="EURUSD.pro")
    cli.add_argument("--distance-bp", type=float, default=5.0)
    cli.add_argument("--trials", type=int, default=12)
    cli.add_argument("--wait", type=float, default=240.0)
    cli.add_argument("--out", type=Path, default=OUT)
    args = cli.parse_args()

    b = Mt5McpClient("/bin/bash", [str(Path("scripts/mt5-mcp.sh").resolve())], allow_trading=True,
                     timezone_name=ZONE, timezone_server=SERVER)
    records = []
    try:
        await b.start()
        account = await b.call("account", timeout=10)
        assert account["mode"] == "demo" and account["hedging"] and account["can_trade"], "demo hedging only"
        print(json.dumps({"account": account["account_id"], "symbol": args.symbol,
                          "distance_bp": args.distance_bp, "trials": args.trials}))
        for i in range(args.trials):
            rec = await one(b, args.symbol, i, distance_bp=args.distance_bp, wait_s=args.wait)
            records.append(rec)
            print(json.dumps(rec), flush=True)
            await asyncio.sleep(0.8)
    finally:
        try:
            result = await cleanup(b, args.symbol)
        except Exception as exc:  # noqa: BLE001
            result = {"error": str(exc)[:300]}
        await b.stop()
        args.out.write_text(json.dumps({"records": records, "cleanup": result}, indent=2), encoding="utf-8")
        filled = [r["slippage_bp"] for r in records if r.get("filled")]
        print(json.dumps({"filled": len(filled), "cleanup": result,
                          "median_slippage_bp": sorted(filled)[len(filled) // 2] if filled else None,
                          "max_slippage_bp": max(filled) if filled else None}))


if __name__ == "__main__":
    asyncio.run(main())
