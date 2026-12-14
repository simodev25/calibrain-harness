"""Read-only probe: depth and speed of the broker's tick history for any symbol.

No writes, no orders. Tells us whether an honest tick verdict is collectable and
how long it would take, before committing to a long background collection.
"""
from __future__ import annotations

import asyncio
import os
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
SERVER, ZONE = "OANDATMS-MT5", "Europe/Warsaw"
DATES = ((2026, 12, 10), (2026, 6, 15), (2025, 6, 15), (2025, 2, 17))


def ms(y, m, d, hh=12):
    return int(datetime(y, m, d, hh, tzinfo=timezone.utc).timestamp()) * 1000


async def main(symbols):
    sys.path.insert(0, str(ROOT))
    from ctb.broker.mt5_mcp import Mt5McpClient

    os.environ["MT5_RUNTIME_ROOT"] = str(ROOT.parent)
    client = Mt5McpClient("/bin/bash", [str(ROOT / "scripts/mt5-mcp.sh")],
                          allow_trading=False, timezone_name=ZONE, timezone_server=SERVER)
    try:
        await client.start()
        a = await client.call("account", timeout=8)
        if a.get("mode") != "demo" or a.get("read_only") is not True:
            print("NOT a verified read-only demo; aborting")
            return
        print("account:", {k: a.get(k) for k in ("mode", "read_only", "can_trade", "server")})
        for symbol in symbols:
            print(f"\n--- {symbol} ---")
            for (y, m, d) in DATES:
                start = ms(y, m, d)
                t0 = time.time()
                try:
                    r = await client.call("quote_history",
                                          {"symbol": symbol, "start_ms": start, "end_ms": start + 600_000}, timeout=25)
                    print(f"  {y}-{m:02d}-{d:02d}  covered={r.get('covered')}  ticks={len(r.get('ticks', ()))}  {time.time()-t0:.2f}s")
                except Exception as exc:  # noqa: BLE001
                    print(f"  {y}-{m:02d}-{d:02d}  ERROR {type(exc).__name__}: {str(exc)[:70]}  {time.time()-t0:.2f}s")
    finally:
        await client.stop()


if __name__ == "__main__":
    asyncio.run(main(sys.argv[1:] or ["BTCUSD"]))
