"""Bounded read-only OANDA demo collector for the frozen ETHUSD study."""
from __future__ import annotations

import argparse
import asyncio
from contextlib import closing
from dataclasses import dataclass
from datetime import datetime, timezone
import fcntl
import gzip
import hashlib
import json
import math
import os
from pathlib import Path
import re
import shutil
import sqlite3
import subprocess
import sys
import time
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data/eth-prospective"
DB = OUT / "ETHUSD.sqlite3"
SERVER, ZONE, SYMBOL = "OANDATMS-MT5", "Europe/Warsaw", "ETHUSD"
START, END = (int(datetime(y, m, d, tzinfo=timezone.utc).timestamp()) * 1000
              for y, m, d in ((2026, 12, 15), (2027, 2, 9)))
WINDOW, SETTLE, RETRY, GRACE = 600_000, 90_000, 3_600_000, 172_800_000
LIMIT = 6
WRITE_TOOLS = {"place_pending", "place_protected_order", "cancel_pending", "close_position", "modify_position_stop"}


@dataclass(frozen=True)
class Window:
    status: str
    count: int = 0
    digest: str | None = None
    payload: bytes | None = None
    reason: str | None = None


def initialize(db, market_id):
    db.executescript("""
        CREATE TABLE IF NOT EXISTS metadata (k TEXT PRIMARY KEY, v TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS attempts (
            id INTEGER PRIMARY KEY, start_ms INTEGER NOT NULL, observed_ms INTEGER NOT NULL,
            status TEXT NOT NULL, count INTEGER NOT NULL, digest TEXT, ticks_gzip BLOB, reason TEXT
        );
        CREATE INDEX IF NOT EXISTS attempts_window ON attempts(start_ms);
    """)
    meta = dict(schema=1, market_id=market_id, server=SERVER, zone=ZONE, symbol=SYMBOL,
                start_ms=START, end_ms=END, window_ms=WINDOW)
    with db:
        old = dict(db.execute("SELECT k,v FROM metadata"))
        declared = {k: str(v) for k, v in meta.items()}
        if old and old != declared:
            raise ValueError("Pinned quote archive identity or scope differs")
        if not old:
            db.executemany("INSERT INTO metadata VALUES (?,?)", declared.items())


def due(db, now):
    if now < START + WINDOW + SETTLE or now >= END + GRACE:
        return []
    seen = {a: (tries, last, covered) for a, tries, last, covered in db.execute("""
        SELECT start_ms, COUNT(*), MAX(observed_ms), MAX(status='covered')
        FROM attempts GROUP BY start_ms
    """)}
    stop = min(END, START + (now - SETTLE - START) // WINDOW * WINDOW)
    slots = range(START, stop, WINDOW)
    new = [a for a in slots if a not in seen]
    retries = [a for a, (n, last, ok) in sorted(seen.items())
               if a < stop and n < 3 and not ok and now - last >= RETRY]
    if retries and new:
        # Reserve one slot for a retry without letting old failures consume a catch-up pass.
        return new[:LIMIT - 1] + retries[:LIMIT - min(len(new), LIMIT - 1)]
    return (new + retries)[:LIMIT]


def encode_window(start, reply):
    if not isinstance(reply, dict) or type(reply.get("covered")) is not bool:
        return Window("error", reason="invalid_reply")
    rows = reply.get("ticks")
    if not isinstance(rows, (tuple, list)):
        return Window("error", reason="invalid_ticks")
    end = start + WINDOW
    keep = []
    last = start
    for row in rows:
        if not isinstance(row, (tuple, list)) or len(row) != 3:
            return Window("error", reason="invalid_quote")
        ms, bid, ask = row
        if (type(ms) is not int or not last <= ms <= end
                or not all(type(p) in (int, float) and math.isfinite(p) for p in (bid, ask))
                or not 0 < bid <= ask):
            return Window("error", reason="invalid_quote")
        if ms < end:
            keep.append(row)
        last = ms
    payload = json.dumps(keep, separators=(",", ":"), allow_nan=False).encode()
    status = "covered" if reply["covered"] and keep else "unverified"
    return Window(status, len(keep), hashlib.sha256(payload).hexdigest(),
                  gzip.compress(payload, mtime=0), None if status == "covered" else "boundary_witness_missing_or_empty")


def save(db, start, observed, window):
    with db:
        db.execute("""INSERT INTO attempts(start_ms,observed_ms,status,count,digest,ticks_gzip,reason)
                      VALUES (?,?,?,?,?,?,?)""",
                   (start, observed, window.status, window.count, window.digest, window.payload, window.reason))


def now_ms():
    return int(time.time() * 1000)


def app_market():
    with urllib.request.urlopen("http://127.0.0.1:8800/api/overview", timeout=5) as response:
        app = json.load(response)
    mt5, settings = app["mt5"], app["settings"]
    market = settings.get("market_id")
    if (mt5.get("mode") != "demo" or mt5.get("connected") is not True
            or (app.get("account") or {}).get("mode") != "demo"
            or not re.fullmatch(r"mt5:[0-9a-f]{20}", market or "")
            or settings.get("mt5_timezone") != ZONE or settings.get("mt5_timezone_server") != SERVER):
        raise RuntimeError("Calibrain has no verified demo connection for the pinned server and timezone")
    return market


def terminal_pid():
    ps = subprocess.run(["/usr/bin/pgrep", "-f", r"terminal64[.]exe"],
                        capture_output=True, text=True, timeout=3)
    ids = ps.stdout.split()
    if ps.returncode != 0 or len(ids) != 1 or not ids[0].isdigit():
        raise RuntimeError("One already-running MT5 terminal is required")
    return ids[0]


async def collect(db, market, windows):
    # Do not import settings or credentials; no login or trade tools are configured.
    sys.path.insert(0, str(ROOT))
    from ctb.broker.mt5_mcp import Mt5McpClient, Mt5ToolError

    p = terminal_pid()
    # The existing repo launcher resolves the Wine prefix and its Windows SDK.
    os.environ["MT5_RUNTIME_ROOT"] = str(ROOT.parent)
    client = Mt5McpClient("/bin/bash", [str(ROOT / "scripts/mt5-mcp.sh")],
                          allow_trading=False, timezone_name=ZONE, timezone_server=SERVER)
    try:
        await client.start()
        a = await client.call("account", timeout=8)
        aid = a.get("account_id")
        if (a.get("mode") != "demo" or a.get("read_only") is not True or a.get("can_trade") is not False
                or a.get("server") != SERVER or a.get("time_basis") != {"server": SERVER, "timezone": ZONE}
                or not aid or "mt5:" + hashlib.sha256(aid.encode()).hexdigest()[:20] != market
                or WRITE_TOOLS & client.tools or "quote_history" not in client.tools):
            raise RuntimeError("Pinned read-only demo verification failed")
        for start in windows:
            if terminal_pid() != p or app_market() != market:
                raise RuntimeError("MT5 terminal or demo account changed during collection")
            try:
                reply = await client.call("quote_history",
                    {"symbol": SYMBOL, "start_ms": start, "end_ms": start + WINDOW}, timeout=10)
            except Mt5ToolError:
                record = Window("error", reason="broker_refused_window")
            except RuntimeError as err:
                save(db, start, now_ms(), Window("error", reason="bridge_unavailable"))
                raise RuntimeError("Read bridge interrupted; remaining windows left for retry") from err
            else:
                record = encode_window(start, reply)
            save(db, start, now_ms(), record)
            print(f"{start} {record.status} {record.count} ticks", flush=True)
    finally:
        await client.stop()


def status():
    if not DB.exists():
        return {"state": "not_initialized"}
    with closing(sqlite3.connect(DB.as_uri() + "?mode=ro", uri=True)) as db:
        counts = dict(db.execute("""SELECT status, COUNT(*) FROM attempts
              WHERE id IN (SELECT MAX(id) FROM attempts GROUP BY start_ms) GROUP BY status"""))
        last = db.execute("SELECT MAX(observed_ms) FROM attempts").fetchone()[0]
    now = now_ms()
    return dict(state="waiting_for_window" if now < START + WINDOW + SETTLE else
                "window_closed" if now >= END + GRACE else "collecting_window",
                first_eligible_utc=datetime.fromtimestamp((START+WINDOW+SETTLE)/1000, timezone.utc).isoformat(),
                total_windows=(END-START)//WINDOW, attempted=sum(counts.values()), windows=counts,
                last_attempt_ms=last)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--status", action="store_true")
    args = parser.parse_args()
    if args.status:
        print(json.dumps(status()))
        return
    if now_ms() >= END + GRACE:
        return
    OUT.mkdir(parents=True, exist_ok=True)
    if shutil.disk_usage(OUT).free < 2 * 1024**3:
        raise RuntimeError("Need at least 2 GiB free before collecting")
    with (OUT / "collector.lock").open("a") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            return
        market = app_market()
        with closing(sqlite3.connect(DB)) as db:
            initialize(db, market)
            windows = due(db, now_ms())
            if windows:
                asyncio.run(collect(db, market, windows))


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"ETH collect: {type(exc).__name__}: {exc}", file=sys.stderr, flush=True)
        sys.exit(1)
