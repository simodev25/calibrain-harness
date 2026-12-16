"""BTC V1 research — probe real demo fills, then clean up.

Measures the ONE thing the archive cannot: what the broker actually fills.
Two arms, minimum volume, position closed immediately after every fill:

- ``market``: a protected market order, filled vs the quote at submission;
- ``stop``: a native stop order a short distance away, filled vs its level.

Every trial is bounded in time; an untriggered stop is cancelled. Any error
aborts the run and the cleanup closes/cancels whatever this probe created.
Demo only: the bridge itself refuses anything else.

Run:  .venv/bin/python -B -m research.btc_v1.fill_probe --market 10 --stop 10
"""
from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
import time
from pathlib import Path

from ctb.broker.mt5_mcp import Mt5McpClient

SYMBOL = "BTCUSD"
VOLUME = 0.001
OUT = Path("research/btc_v1/fill_probe.json")
SERVER, ZONE = "OANDATMS-MT5", "Europe/Warsaw"


def _prefix() -> str:
    return "btc-fill-probe:" + hashlib.sha256(str(time.time_ns()).encode()).hexdigest()[:10]


async def _quote(b) -> dict:
    return await b.call("quote", {"symbol": SYMBOL}, timeout=10)


async def _btc_positions(b) -> list[dict]:
    return [p for p in await b.call("positions", timeout=10) if p.get("symbol") == SYMBOL]


async def _btc_pendings(b) -> list[dict]:
    return await b.call("pending_orders", {"symbol": SYMBOL}, timeout=10)


async def _wait_flat(b, timeout_s: float = 20.0) -> None:
    deadline = time.monotonic() + timeout_s
    while time.monotonic() < deadline:
        if not await _btc_positions(b) and not await _btc_pendings(b):
            return
        await asyncio.sleep(0.5)
    raise RuntimeError("BTC exposure did not clear")


async def market_trial(b, side: str, trial: int) -> dict:
    await _wait_flat(b)
    q = await _quote(b)
    entry_ref = q["ask"] if side == "long" else q["bid"]
    sl = entry_ref - 200 if side == "long" else entry_ref + 200
    tp = entry_ref + 2000 if side == "long" else entry_ref - 2000
    rid = f"{_prefix()}:m{trial}"
    placed = await b.call("place_protected_order", {
        "symbol": SYMBOL, "side": side, "volume": VOLUME, "stop_loss": sl,
        "take_profit": tp, "request_id": rid}, timeout=30)
    pos = (placed or {}).get("position") or {}
    ticket = pos.get("ticket")
    record = {"arm": "market", "trial": trial, "side": side,
              "quote_ms": q.get("time_ms"), "quote_bid": q.get("bid"), "quote_ask": q.get("ask"),
              "reference_price": entry_ref, "status": (placed or {}).get("status"),
              "ticket": ticket, "fill_price": pos.get("price_open"),
              "fill_time_ms": pos.get("time_msc")}
    if ticket:
        await b.call("close_position", {"ticket": ticket}, timeout=30)
        record["closed"] = True
    return record


async def stop_trial(b, side: str, trial: int, *, distance: float, wait_s: float) -> dict:
    await _wait_flat(b)
    q = await _quote(b)
    level = round((q["ask"] + distance) if side == "long" else (q["bid"] - distance), 2)
    sl = level - 200 if side == "long" else level + 200
    tp = level + 2000 if side == "long" else level - 2000
    rid = f"{_prefix()}:s{trial}"
    placed = await b.call("place_pending", {
        "symbol": SYMBOL, "side": side, "volume": VOLUME, "price": level,
        "stop_loss": sl, "take_profit": tp, "request_id": rid}, timeout=30)
    ticket = (placed or {}).get("ticket")
    record = {"arm": "stop", "trial": trial, "side": side, "level": level,
              "quote_ms": q.get("time_ms"), "quote_bid": q.get("bid"), "quote_ask": q.get("ask"),
              "order": ticket, "distance": distance, "filled": False}
    deadline = time.monotonic() + wait_s
    fill = None
    while time.monotonic() < deadline:
        positions = await _btc_positions(b)
        mine = [p for p in positions if p.get("comment", "").startswith("cb:")]
        if mine:
            fill = mine[0]
            break
        if not await _btc_pendings(b):
            break
        await asyncio.sleep(0.25)
    if fill:
        record.update({"filled": True, "fill_price": fill.get("price_open"),
                       "fill_time_ms": fill.get("time_msc"), "ticket": fill.get("ticket")})
        await b.call("close_position", {"ticket": fill["ticket"]}, timeout=30)
        record["closed"] = True
    elif ticket:
        try:
            await b.call("cancel_pending", {"ticket": ticket}, timeout=30)
            record["cancelled"] = True
        except Exception as exc:  # noqa: BLE001
            record["cancel_error"] = str(exc)[:200]
    return record


async def cleanup(b) -> dict:
    closed, cancelled = [], []
    for p in await _btc_positions(b):
        if p.get("owned"):
            await b.call("close_position", {"ticket": p["ticket"]}, timeout=30)
            closed.append(p["ticket"])
    for o in await _btc_pendings(b):
        if str(o.get("comment", "")).startswith("cb:"):
            await b.call("cancel_pending", {"ticket": o["ticket"]}, timeout=30)
            cancelled.append(o["ticket"])
    return {"closed": closed, "cancelled": cancelled}


async def main() -> None:
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--market", type=int, default=10)
    cli.add_argument("--stop", type=int, default=10)
    cli.add_argument("--distance", type=float, default=0.20, help="stop distance from the market, in price")
    cli.add_argument("--wait", type=float, default=45.0, help="seconds to wait for a stop to trigger")
    cli.add_argument("--out", type=Path, default=OUT)
    args = cli.parse_args()

    b = Mt5McpClient("/bin/bash", [str(Path("scripts/mt5-mcp.sh").resolve())], allow_trading=True,
                     timezone_name=ZONE, timezone_server=SERVER)
    records: list[dict] = []
    try:
        await b.start()
        account = await b.call("account", timeout=10)
        assert account["mode"] == "demo" and account["hedging"] and account["can_trade"], "demo hedging only"
        assert account["server"] == SERVER, "unexpected broker server"
        info = await b.call("symbol_info", {"symbol": SYMBOL}, timeout=10)
        print(json.dumps({"account": account["account_id"], "mode": account["mode"],
                          "currency": account["currency"], "volume_min": info["volume_min"],
                          "tick": info["trade_tick_size"], "stops_level": info["trade_stops_level"]}))
        for i in range(args.market):
            side = "long" if i % 2 == 0 else "short"
            records.append(await market_trial(b, side, i))
            await asyncio.sleep(0.7)
        for i in range(args.stop):
            side = "long" if i % 2 == 0 else "short"
            records.append(await stop_trial(b, side, i, distance=args.distance, wait_s=args.wait))
            await asyncio.sleep(0.7)
    finally:
        try:
            result = await cleanup(b)
        except Exception as exc:  # noqa: BLE001
            result = {"error": str(exc)[:300]}
        await b.stop()
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps({"records": records, "cleanup": result}, indent=2), encoding="utf-8")
        print(json.dumps({"records": len(records), "cleanup": result}))


if __name__ == "__main__":
    asyncio.run(main())
