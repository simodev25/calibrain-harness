"""Broker-native bars/quotes through MCP. No centralized book or synthetic flow."""
from __future__ import annotations

import asyncio
import hashlib
import math
import time
from typing import Any

from ..broker.mt5_mcp import Mt5ToolError
from .store import Bar, MarketStore, SymbolState, TIMEFRAMES

MAX_CLOSE_LAG_S = 30
_MAP_MAX_LAG_MS = 10 * 60 * 1000
_M5_MS = 5 * 60 * 1000
_DAY_MS = 24 * 60 * 60 * 1000
_M15_CONTEXT_TFS = ("60", "240", "15")


def quote_display(state: SymbolState, now: float, connected: bool) -> dict[str, Any]:
    """Re-age cached broker quotes for the dashboard, without mutating trading inputs."""
    stamp = state.last_update if math.isfinite(state.last_update) and state.last_update > 0 else None
    age = now - stamp if stamp is not None else state.ticker.get("quote_age_s")
    stale = (not connected or stamp is None or not isinstance(age, (int, float))
             or not math.isfinite(age) or age > 30 or age < -5 or bool(state.ticker.get("quote_stale", True)))
    return {**state.ticker, "quote_time_s": stamp, "quote_age_s": age, "quote_stale": stale, "feed_connected": connected}


def close_is_recent(bar_time_ms: int, timeframe: str, now: float | None = None, *,
                    close_time_ms: int | None = None) -> bool:
    """Backfill updates history, never emits a live signal for an old candle."""
    now = time.time() if now is None else now
    end = close_time_ms/1000 if close_time_ms is not None else bar_time_ms/1000 + int(timeframe)*60
    return 0 <= now-end <= MAX_CLOSE_LAG_S


def mt5_market_map(store: MarketStore, now: float) -> list[dict[str, Any]]:
    """Exact 24h return, or a separately labelled prior daily close for the map only."""
    rows = []
    now_ms = int(now * 1000)
    for symbol in store.symbols:
        row = {"symbol": symbol, "pct24h": None, "previous_close_pct": None, "as_of": None}
        state = store[symbol]
        closes = {}
        if state.source == "mt5":
            for bar in state.closed_bars("5"):
                end = bar.end_t if bar.end_t is not None else bar.t + _M5_MS
                if end <= now_ms:
                    closes[end] = bar.c
        if closes:
            latest = max(closes)
            base, price = closes.get(latest - _DAY_MS), closes[latest]
            field = 'pct24h'
            if base is None and state.map_session:
                ref = state.map_session
                if ref['start'] <= (latest - _M5_MS) / 1000 and now < ref['end']:
                    base, field = ref['close'], 'previous_close_pct'
            if now_ms - latest <= _MAP_MAX_LAG_MS and base is not None and all(
                math.isfinite(v) and v > 0 for v in (base, price)
            ):
                move = 100 * (price / base - 1)
                if math.isfinite(move):
                    row.update({field: round(move, 4), 'as_of': latest // 1000})
        rows.append(row)
    return rows


class Mt5Feed:
    def __init__(self, store: MarketStore, client):
        self.store, self.client = store, client
        self.on_bar_close = []
        self.on_m15_close = []  # analysis-only; gets the close before the lower-priority reads
        self._stop = asyncio.Event()
        self._callbacks: set[asyncio.Task] = set()
        self._last_minute: int | None = None
        self._clock_warnings: set[tuple] = set()

    async def _verified_account(self, *, allow_bind: bool = False) -> dict:
        account = await self.client.call("account")
        if account.get("mode") != "demo" or not account.get("account_id"):
            self.store.ws_connected = False
            raise PermissionError("MT5 integration requires a verified demo account")
        previous = self.store.context.get("broker_account", {}).get("account_id")
        if (previous is None and not allow_bind) or (previous is not None and previous != account["account_id"]):
            self.store.ws_connected = False
            raise PermissionError("MT5 feed account identity is unbound or changed")
        return account

    async def warmup(self) -> None:
        account = await self._verified_account(allow_bind=True)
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

    async def _bars(self, symbol: str, tf: str, *, warmup: bool = False, notify: bool = True) -> Bar | None:
        raw = await self.client.call("candles", {"symbol": symbol, "timeframe": tf, "count": 1000 if warmup else 3})
        truncated = bool(raw and raw[0].get("clock_warning"))
        if truncated:
            key = (symbol, tf, raw[0].get("clock_history_truncated_before_raw_time"))
            if key not in self._clock_warnings:
                self._clock_warnings.add(key)
                self.store.record_error(f"mt5_clock:{symbol}:{tf}", "History truncated after DST uncertainty: "+raw[0]["clock_warning"])
        now = int(time.time()*1000)
        st = self.store[symbol]
        if tf == '5':
            reference = raw[-1].get('map_session') if raw else None
            st.map_session = reference if isinstance(reference, dict) and all(
                type(reference.get(k)) in (int, float) and math.isfinite(reference[k]) and reference[k] > 0
                for k in ('start', 'end', 'close')) and reference['start'] < reference['end'] else None
        previous = max((b.t for b in st.closed_bars(tf)), default=-1)
        bars = [Bar(int(r["time"])*1000, r["open"], r["high"], r["low"], r["close"],
                    r["tick_volume"], None, closed=int(r.get("close_time", r["time"]+int(tf)*60))*1000 <= now,
                    end_t=int(r.get("close_time", r["time"]+int(tf)*60))*1000, spread_points=r.get("spread_points"))
                for r in sorted(raw, key=lambda r: r["time"])]
        if warmup or truncated:  # discard pre-uncertainty cache; this reload cannot create a signal
            st.bars[tf] = bars
            return
        for bar in bars:
            st.upsert_bar(tf, bar)
        newest = max(st.closed_bars(tf), key=lambda b: b.t, default=None)
        if newest and newest.t > previous:
            if notify:
                self._emit_close(self.on_bar_close, symbol, tf, newest)
            return newest
        return None

    def _emit_close(self, callbacks, symbol: str, tf: str, bar: Bar) -> None:
        if close_is_recent(bar.t, tf, close_time_ms=bar.end_t):
            for callback in callbacks:
                task = asyncio.create_task(callback(symbol, tf, bar.end_t))
                self._callbacks.add(task)
                task.add_done_callback(self._callbacks.discard)

    async def _poll_quote(self, symbol: str) -> None:
        try:
            await self._quote(symbol)
        except Mt5ToolError as exc:
            self.store[symbol].ticker["quote_stale"] = True
            self.store.record_error(f"mt5_quote:{symbol}", str(exc))

    async def _poll_bars(self, symbol: str, tf: str, *, notify: bool = True) -> tuple[bool, Bar | None]:
        try:
            return True, await self._bars(symbol, tf, notify=notify)
        except Mt5ToolError as exc:
            self.store.record_error(f"mt5_bars:{symbol}:{tf}", str(exc))
            return False, None

    async def poll_once(self) -> None:
        # Revalidate account identity on every polling round.
        await self._verified_account()
        self.store.ws_connected = True
        minute = int(time.time())//60
        bars_due = minute != self._last_minute
        if bars_due and self.on_m15_close:
            # Read M15 and its context before per-symbol M1/M5 reads can age out
            # the close on a long watchlist. Keep general close notifications in
            # their normal per-symbol timeframe order, with the same freshness gate.
            early: dict[str, dict[str, Bar]] = {}
            for symbol in self.store.symbols:
                await self._poll_quote(symbol)
                context_ok = True
                closes = early[symbol] = {}
                for tf in _M15_CONTEXT_TFS:
                    ok, bar = await self._poll_bars(symbol, tf, notify=False)
                    context_ok &= ok
                    if bar is not None:
                        closes[tf] = bar
                if context_ok and "15" in closes:
                    self._emit_close(self.on_m15_close, symbol, "15", closes["15"])
            for symbol, closes in early.items():
                for tf in TIMEFRAMES:
                    if tf not in _M15_CONTEXT_TFS:
                        await self._poll_bars(symbol, tf)
                    elif tf in closes:
                        self._emit_close(self.on_bar_close, symbol, tf, closes[tf])
        else:
            for symbol in self.store.symbols:
                await self._poll_quote(symbol)
                if bars_due:
                    for tf in TIMEFRAMES:
                        await self._poll_bars(symbol, tf)
        if bars_due:
            # A quote polled only at the top of a bar cycle waits the whole cycle for its
            # next one. On the live watchlist that reached ~29 s against a 30 s staleness
            # gate, so a single slow call blocked the model with ``stale_quote``. Refresh
            # every quote again at the end so no symbol ever waits a full cycle.
            for symbol in self.store.symbols:
                await self._poll_quote(symbol)
        self._last_minute = minute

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
        await self._verified_account()
        raw = await self.client.call("candles", {"symbol": symbol, "timeframe": "1", "count": 10000,
                                               "start_ms": start_ms, "end_ms": end_ms})
        now = int(time.time()*1000)
        return sorted({int(r["time"])*1000: (int(r["time"])*1000, r["open"], r["high"], r["low"], r["close"])
                       for r in raw if start_ms <= int(r["time"])*1000 < min(end_ms, now-60000)}.values())

    def stop(self) -> None:
        self._stop.set()
        for task in self._callbacks:
            task.cancel()
