"""Bounded read-only OANDA demo collector for executable ticks of any symbol.

It answers one question honestly: does a Scraper clone share the ETH clone's
defect on *executable* ticks? The M1 tape cannot answer it (it reconstructs a
path the market never took). Ticks are fetched in the bridge's verified
10-minute windows, exactly like the ETH cache, and written one day per file as
``data/tick-cache/<SYMBOL>/YYYY-MM-DD.pkl`` (a list of ``(ms, bid, ask)``).

Read-only and demo-pinned: no order tool is ever configured, and the account is
re-verified as read-only demo before and after the run. Resumable: a day is done
only when both its ``.pkl`` and ``.done`` marker exist. Nothing trades.
"""
from __future__ import annotations

import argparse
import asyncio
from datetime import date, datetime, time as dtime, timedelta, timezone
from pathlib import Path
import fcntl
import hashlib
import json
import math
import os
import pickle
import subprocess
import sys
import time
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
SERVER, ZONE = "OANDATMS-MT5", "Europe/Warsaw"
WINDOW = 600_000                     # the bridge's verified window cap
WRITE_TOOLS = {"place_pending", "place_protected_order", "cancel_pending", "close_position",
               "modify_position_stop"}


def cache_dir(symbol: str) -> Path:
    return ROOT / "data/tick-cache" / symbol


def days(first: date, last: date):
    """Weekdays only, matching the ETH cache the tick study was built on."""
    out, d = [], first
    while d <= last:
        if d.weekday() < 5:
            out.append(d)
        d += timedelta(days=1)
    return out


def day_start_ms(d: date) -> int:
    return int(datetime.combine(d, dtime.min, timezone.utc).timestamp()) * 1000


def done(out: Path, day: date) -> bool:
    return (out / f"{day}.pkl").exists() and (out / f"{day}.done").exists()


def pending(out: Path, first: date, last: date):
    return [d for d in days(first, last) if not done(out, d)]


def terminal_pid() -> str:
    ps = subprocess.run(["/usr/bin/pgrep", "-f", r"terminal64[.]exe"], capture_output=True, text=True, timeout=3)
    ids = ps.stdout.split()
    if ps.returncode != 0 or len(ids) != 1 or not ids[0].isdigit():
        raise RuntimeError("One already-running MT5 terminal is required")
    return ids[0]


def app_market() -> str:
    with urllib.request.urlopen("http://127.0.0.1:8800/api/overview", timeout=5) as response:
        app = json.load(response)
    mt5, settings = app["mt5"], app["settings"]
    market = settings.get("market_id")
    if (mt5.get("mode") != "demo" or mt5.get("connected") is not True
            or (app.get("account") or {}).get("mode") != "demo"
            or not market or settings.get("mt5_timezone") != ZONE
            or settings.get("mt5_timezone_server") != SERVER):
        raise RuntimeError("Calibrain has no verified demo connection for the pinned server and timezone")
    return market


def encode(start: int, reply) -> tuple[list, bool]:
    """Ticks of one verified window, or an empty list when coverage is unproven."""
    end = start + WINDOW
    if not isinstance(reply, dict) or reply.get("covered") is not True:
        return [], False
    rows = reply.get("ticks")
    if not isinstance(rows, (list, tuple)):
        return [], False
    keep, last = [], start - 1
    for row in rows:
        if not isinstance(row, (list, tuple)) or len(row) != 3:
            return [], False
        ms, bid, ask = row
        if (type(ms) is not int or ms < last or not start <= ms < end
                or not all(type(p) in (int, float) and math.isfinite(p) for p in (bid, ask))
                or not 0 < bid <= ask):
            return [], False
        keep.append((ms, float(bid), float(ask)))
        last = ms
    return keep, True


async def collect_day(client, out: Path, symbol: str, day: date) -> dict:
    """Fetch one day in verified windows; retry the uncovered ones, then write it."""
    base = day_start_ms(day)
    ticks, uncovered = [], {}
    for i in range(86400_000 // WINDOW):
        start = base + i * WINDOW
        ok, reason = False, "uncovered"
        for attempt in range(3):
            try:
                reply = await client.call("quote_history",
                                          {"symbol": symbol, "start_ms": start, "end_ms": start + WINDOW}, timeout=25)
            except Exception as exc:  # noqa: BLE001  a lost reply is never a silent empty window
                reason = f"{type(exc).__name__}"
                await asyncio.sleep(0.5)
                continue
            chunk, ok = encode(start, reply)
            if ok:
                ticks.extend(chunk)
            break          # a clean reply is final: a closed market is not a failure to retry
        if not ok:
            uncovered[start] = reason
    ticks.sort(key=lambda t: t[0])
    payload = pickle.dumps(ticks, protocol=4)
    tmp = out / f"{day}.pkl.tmp"
    tmp.write_bytes(payload)
    os.replace(tmp, out / f"{day}.pkl")
    (out / f"{day}.done").write_text(json.dumps(
        {"day": str(day), "symbol": symbol, "ticks": len(ticks), "windows": 86400_000 // WINDOW,
         "uncovered_windows": sorted(uncovered), "uncovered": len(uncovered),
         "first_ms": ticks[0][0] if ticks else None, "last_ms": ticks[-1][0] if ticks else None,
         "sha256": hashlib.sha256(payload).hexdigest()}, sort_keys=True) + "\n")
    return {"day": str(day), "status": "done", "ticks": len(ticks), "uncovered": len(uncovered)}


async def collect(symbol: str, first: date, last: date):
    sys.path.insert(0, str(ROOT))
    from ctb.broker.mt5_mcp import Mt5McpClient

    out = cache_dir(symbol)
    out.mkdir(parents=True, exist_ok=True)
    p = terminal_pid()
    market = app_market()
    os.environ["MT5_RUNTIME_ROOT"] = str(ROOT.parent)
    client = Mt5McpClient("/bin/bash", [str(ROOT / "scripts/mt5-mcp.sh")],
                          allow_trading=False, timezone_name=ZONE, timezone_server=SERVER)
    try:
        await client.start()
        a = await client.call("account", timeout=8)
        aid = a.get("account_id")
        if (a.get("mode") != "demo" or a.get("read_only") is not True or a.get("can_trade") is not False
                or a.get("server") != SERVER or WRITE_TOOLS & client.tools
                or not aid or "mt5:" + hashlib.sha256(aid.encode()).hexdigest()[:20] != market):
            raise RuntimeError("Pinned read-only demo verification failed")
        for day in pending(out, first, last):
            if terminal_pid() != p or app_market() != market:
                raise RuntimeError("MT5 terminal or demo account changed during collection")
            t0 = time.time()
            result = await collect_day(client, out, symbol, day)
            result["seconds"] = round(time.time() - t0, 1)
            print(json.dumps(result), flush=True)
    finally:
        await client.stop()


def status(symbol: str, first: date, last: date) -> dict:
    out = cache_dir(symbol)
    ds = days(first, last)
    have = [d for d in ds if done(out, d)]
    ticks = 0
    for d in have:
        try:
            ticks += int(json.loads((out / f"{d}.done").read_text())["ticks"])
        except Exception:  # noqa: BLE001
            pass
    return {"symbol": symbol, "window": [str(first), str(last)], "days_total": len(ds),
            "days_done": len(have), "days_left": len(ds) - len(have), "ticks": ticks,
            "next": str(next((d for d in ds if not done(out, d)), None))}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--symbol", default="BTCUSD")
    ap.add_argument("--start", required=True)
    ap.add_argument("--end", required=True)
    ap.add_argument("--status", action="store_true")
    args = ap.parse_args()
    first, last = date.fromisoformat(args.start), date.fromisoformat(args.end)
    if args.status:
        print(json.dumps(status(args.symbol, first, last)))
        return
    out = cache_dir(args.symbol)
    out.mkdir(parents=True, exist_ok=True)
    with (out / "collector.lock").open("a") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            print(f"another {args.symbol} collector is running")
            return
        asyncio.run(collect(args.symbol, first, last))


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:  # noqa: BLE001
        print(f"tick collect: {type(exc).__name__}: {exc}", file=sys.stderr, flush=True)
        sys.exit(1)
