"""Read-only connection smoke. Never enables writes, sends orders or prints credentials."""
import asyncio
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from ctb.broker.mt5_mcp import Mt5McpClient
from ctb.config import load_settings


async def main():
    settings = load_settings()
    client = Mt5McpClient(settings.mt5_command, settings.mt5_args, allow_trading=False,
                         timezone_name=settings.mt5_timezone, timezone_server=settings.mt5_timezone_server)
    try:
        await client.start()
        account = await client.call("account")
        print(json.dumps({k: account[k] for k in ("mode", "hedging", "currency", "read_only", "can_trade")}))
        if account["mode"] != "demo" or account["can_trade"]:
            raise RuntimeError("Expected a read-only demo connection")
        symbol = settings.symbols[0]
        quote = await client.call("quote", {"symbol": symbol})
        bars = await client.call("candles", {"symbol": symbol, "timeframe": "1", "count": 3})
        print(json.dumps({"symbol": symbol, "quote": quote, "bars": len(bars), "tools": sorted(client.tools)}))
    finally:
        await client.stop()


if __name__ == "__main__":
    asyncio.run(main())
