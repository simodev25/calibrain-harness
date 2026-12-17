"""Read-only: time the engine's HTTP endpoints through an M15 close burst.

No model call, no write. Answers one question: is the observer's own polling
path slow during the burst, and which endpoint dominates it?
"""
import asyncio
import json
import statistics
import time
import urllib.parse
from datetime import UTC, datetime
from pathlib import Path

import aiohttp

from research.jev_forex_observer import FX, MODEL

ROOT = "http://127.0.0.1:8800"
SYMBOLS = ("EURUSD.pro", "EURJPY.pro", "GBPCAD.pro")
BAR = int(__import__("sys").argv[1])
OUT = Path(__file__).resolve().parent.parent / "data/jev-fx-preflight-20261217" / f"endpoint-latency-{BAR}.json"


async def timed(session, path):
    t0 = time.perf_counter()
    try:
        async with session.get(ROOT + path, allow_redirects=False) as r:
            await r.read()
            ok = r.status == 200
    except Exception:
        return None, time.perf_counter() - t0
    return ok, time.perf_counter() - t0


async def main():
    samples = {"overview": [], "mt5": [], "list": [], "detail": [], "market": []}
    first_list, first_detail = {}, {}
    async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=5), trust_env=False) as s:
        while time.time() < BAR:
            await asyncio.sleep(min(5, BAR - time.time()))
        print(json.dumps({"started": datetime.fromtimestamp(BAR, UTC).isoformat()}), flush=True)
        while time.time() < BAR + 45:
            for kind, path in (("overview", "/api/overview"), ("mt5", "/api/mt5")):
                _, dt = await timed(s, path)
                samples[kind].append(round(dt, 3))
            for sym in SYMBOLS:
                ok, dt = await timed(s, f"/api/decisions?" + urllib.parse.urlencode({"symbol": sym, "limit": 4}))
                samples["list"].append(round(dt, 3))
                if not ok:
                    continue
                if sym not in first_list:
                    first_list[sym] = round(time.time() - BAR, 3)
                _, dt = await timed(s, f"/api/market/{sym}?tf=15")
                samples["market"].append(round(dt, 3))
            await asyncio.sleep(0.5)

        async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=5), trust_env=False) as s:
            for sym in SYMBOLS:
                async with s.get(ROOT + "/api/decisions?" + urllib.parse.urlencode({"symbol": sym, "limit": 4})) as r:
                    rows = await r.json()
                for row in rows:
                    if row.get("symbol") != sym:
                        continue
                    _, dt = await timed(s, f"/api/decision/{row['id']}")
                    samples["detail"].append(round(dt, 3))
                    first_detail.setdefault(sym, round(time.time() - BAR, 3))
                    break

    def stat(values):
        return {"n": len(values), "median": statistics.median(values) if values else None,
                "p90": sorted(values)[int(len(values) * 0.9)] if values else None,
                "max": max(values) if values else None}

    result = {
        "bar_utc": datetime.fromtimestamp(BAR, UTC).isoformat(),
        "read_only_no_model": True,
        "endpoint_latency_s": {k: stat(v) for k, v in samples.items()},
        "first_list_seen_s": first_list,
        "first_detail_seen_s": first_detail,
    }
    OUT.write_text(json.dumps(result, indent=2))
    print(json.dumps(result), flush=True)


asyncio.run(main())
