"""Optional UI-only MT5 depth connection, isolated from the trading RPC queue."""
from __future__ import annotations

import asyncio
import math
import time

from ..broker.mt5_mcp import Mt5McpClient
from ..config import Settings


def unavailable_depth(symbol: str) -> dict:
    return {"symbol": symbol, "available": False, "bids": [], "asks": [], "size_unit": "broker", "sampled_at": None}


def _positive(value) -> bool:
    return not isinstance(value, bool) and isinstance(value, (int, float)) and math.isfinite(value) and value > 0


def _valid_levels(levels) -> bool:
    return isinstance(levels, list) and 0 < len(levels) <= 15 and all(
        isinstance(p, list) and len(p) == 2 and all(_positive(v) for v in p) for p in levels
    )


class Mt5Depth:
    def __init__(self, settings: Settings):
        self.settings = settings
        self.client: Mt5McpClient | None = None
        self.account_id: str | None = None
        self.lock = asyncio.Lock()
        self.retry_at = 0.0
        self.cache: tuple[str, str, float, dict] | None = None

    async def snapshot(self, symbol: str, account_id: str) -> dict:
        empty = unavailable_depth(symbol)
        now = time.monotonic()
        if self.cache and self.cache[:2] == (symbol, account_id) and now - self.cache[2] < 1:
            return self.cache[3]
        if now < self.retry_at or self.lock.locked():
            return empty  # don't queue UI requests behind a slow broker
        async with self.lock:
            try:
                if self.client is None or not self.client.connected or self.account_id != account_id:
                    await self._close_client()
                    s = self.settings
                    self.client = Mt5McpClient(s.mt5_command, s.mt5_args, allow_trading=False,
                                                timezone_name=s.mt5_timezone, timezone_server=s.mt5_timezone_server)
                    await asyncio.wait_for(self.client.start(), timeout=8)
                    actual = await self.client.call("account", timeout=3)
                    if not (actual.get("mode") == "demo" and actual.get("account_id") == account_id and
                            actual.get("read_only") is True and "market_depth" in self.client.tools):
                        raise RuntimeError("MT5 display account or capability mismatch")
                    self.account_id = account_id
                book = await self.client.call("market_depth", {"symbol": symbol}, timeout=3)
                bids, asks = book.get("bids"), book.get("asks")
                if (book.get("symbol") != symbol or book.get("available") is not True or book.get("size_unit") != "broker"
                        or not _positive(book.get("sampled_at")) or not _valid_levels(bids) or not _valid_levels(asks)
                        or max(p for p, _ in bids) >= min(p for p, _ in asks)):
                    book = empty
                else:
                    book = {**empty, "available": True, "sampled_at": book["sampled_at"],
                            "bids": sorted(bids, reverse=True), "asks": sorted(asks)}
                self.cache = (symbol, account_id, time.monotonic(), book)
                return book
            except Exception:
                await self._close_client()
                self.retry_at = time.monotonic() + 10
                return empty

    async def _close_client(self) -> None:
        client, self.client = self.client, None
        self.account_id = None
        self.cache = None
        if client is None:
            return
        try:
            if client.connected and "release_depth" in client.tools:
                await client.call("release_depth", timeout=2)
        except Exception:
            pass  # shutting the isolated process down also releases its subscription
        finally:
            await client.stop()

    async def close(self) -> None:
        async with self.lock:
            await self._close_client()
