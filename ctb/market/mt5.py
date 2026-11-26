"""Broker-native bars/quotes through MCP. No centralized book or synthetic flow."""
from __future__ import annotations

import asyncio
import hashlib
import time
from typing import Any

from .store import Bar, MarketStore, TIMEFRAMES

MAX_CLOSE_LAG_S = 30


def close_is_recent(bar_time_ms: int, timeframe: str, now: float | None = None) -> bool:
    """Backfill updates history, never emits a live signal for an old candle."""
    now = time.time() if now is None else now
    end = bar_time_ms/1000 + int(timeframe)*60
    return 0 <= now-end <= MAX_CLOSE_LAG_S


class Mt5Feed:
    def __init__(self, store: MarketStore, client):
        self.store, self.client = store, client
        self.on_bar_close = []
        self._stop = asyncio.Event()
        self._callbacks: set[asyncio.Task] = set()
        self._last_minute: int | None = None

    async def warmup(self) -> None:
        account = await self.client.call("account")
        if account.get("mode") != "demo":
            raise PermissionError("MT5 integration requires a verified demo account")
        self.store.context["broker_account"] = account
        self.store.context["market_id"] = "mt5:"+hashlib.sha256(account["account_id"].encode()).hexdigest()[:20]
        for symbol in self.store.symbols:
            st = self.store[symbol]
            st.source = "mt5"
            st.instrument = await self.client.call("symbol_info", {"symbol": symbol})
            for tf in TIMEFRAMES:
                await self._bars(symbol, tf, warmup=True)
            await self._quote(symbol)
        self._last_minute = int(time.time())//60
        self.store.ws_connected = True  # compatibility field: MCP polling connection, not a fictitious WS

    async def _quote(self, symbol: str) -> None:
        q = await self.client.call("quote", {"symbol": symbol})
        st = self.store[symbol]
        st.ticker = {"lastPrice": q["last"], "bid1Price": q["bid"], "ask1Price": q["ask"],
                     "quote_stale": q["stale"], "quote_age_s": q["age_s"], "source": "mt5"}
        st.last_update = q["time_ms"]/1000
        self.store.ws_last_msg = time.time()
        self.store.ws_messages += 1

    async def _bars(self, symbol: str, tf: str, *, warmup: bool = False) -> None:
        raw = await self.client.call("candles", {"symbol": symbol, "timeframe": tf, "count": 1000 if warmup else 3})
        if raw and raw[0].get("clock_warning"):
            self.store.record_error(f"mt5_clock:{symbol}:{tf}", "History truncated after DST uncertainty: "+raw[0]["clock_warning"])
        now = int(time.time()*1000)
        st = self.store[symbol]
        previous = max((b.t for b in st.closed_bars(tf)), default=-1)
        bars = [Bar(int(r["time"])*1000, r["open"], r["high"], r["low"], r["close"],
                    r["tick_volume"], None, closed=int(r["time"])*1000+int(tf)*60000 <= now)
                for r in sorted(raw, key=lambda r: r["time"])]
        if warmup:
            st.bars[tf] = bars
            return
        for bar in bars:
            st.upsert_bar(tf, bar)
        newest = max((b.t for b in st.closed_bars(tf)), default=-1)
        if newest > previous and close_is_recent(newest, tf, now/1000):
            for callback in self.on_bar_close:
                task = asyncio.create_task(callback(symbol, tf))
                self._callbacks.add(task)
                task.add_done_callback(self._callbacks.discard)

    async def poll_once(self) -> None:
        # Revalidate account identity on every polling round.
        await self.client.call("account")
        minute = int(time.time())//60
        bars_due = minute != self._last_minute
        for symbol in self.store.symbols:
            await self._quote(symbol)
            if bars_due:
                for tf in TIMEFRAMES:
                    await self._bars(symbol, tf)
        self._last_minute = minute
        self.store.ws_connected = True

    async def poll_loop(self) -> None:
        while not self._stop.is_set():
            try:
                await self.poll_once()
            except Exception as exc:
                self.store.ws_connected = False
                self.store.record_error("mt5", str(exc))
            try:
                await asyncio.wait_for(self._stop.wait(), 2)
            except asyncio.TimeoutError:
                pass

    async def fetch_1m(self, symbol: str, start_ms: int, end_ms: int) -> list[tuple]:
        raw = await self.client.call("candles", {"symbol": symbol, "timeframe": "1", "count": 10000,
                                               "start_ms": start_ms, "end_ms": end_ms})
        now = int(time.time()*1000)
        return sorted({int(r["time"])*1000: (int(r["time"])*1000, r["open"], r["high"], r["low"], r["close"])
                       for r in raw if start_ms <= int(r["time"])*1000 < min(end_ms, now-60000)}.values())

    def stop(self) -> None:
        self._stop.set()
        for task in self._callbacks:
            task.cancel()
