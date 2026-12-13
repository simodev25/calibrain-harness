"""Watchdog that reconnects the engine's MCP bridge after a disconnect.

The MCP client marks itself disconnected on the first timeout and never retries
(`ctb/broker/mt5_mcp.py`), so a transient bridge hang becomes a permanent outage. This guard
detects a sustained disconnection and restarts the client, with a bounded exponential backoff so
a broken bridge is retried calmly instead of in a tight loop.

The clock and the sleep are injected so the behaviour is testable without real waiting.
"""
from __future__ import annotations

import asyncio
import time
from typing import Any, Callable


class McpGuard:
    def __init__(self, client: Any, *, interval: float = 10.0, min_down: float = 20.0,
                 base_backoff: float = 30.0, max_backoff: float = 300.0,
                 restart_timeout: float = 60.0,
                 on_event: Callable[[str, Any], None] | None = None,
                 clock: Callable[[], float] = time.monotonic,
                 sleep: Callable[[float], Any] = asyncio.sleep):
        self.client = client
        self.interval = interval
        self.min_down = min_down
        self.base_backoff = base_backoff
        self.max_backoff = max_backoff
        self.restart_timeout = restart_timeout
        self.on_event = on_event or (lambda kind, detail=None: None)
        self.clock = clock
        self.sleep = sleep
        self._down_since: float | None = None
        self._next_try: float | None = None
        self._backoff = base_backoff

    def _reset(self) -> None:
        self._down_since = None
        self._next_try = None
        self._backoff = self.base_backoff

    def _safe_event(self, kind: str, detail: object = None) -> None:
        # A failing event sink (e.g. a locked DB) must never kill the watchdog.
        try:
            self.on_event(kind, detail)
        except Exception:  # noqa: BLE001
            pass

    async def run(self) -> None:
        while True:
            await self.sleep(self.interval)
            now = self.clock()
            alive = bool(getattr(self.client, "connected", False))
            probe = getattr(self.client, "probe", None)
            if alive and probe is not None:
                # A bridge can stay "connected" while every call fails (dead terminal). Probe so
                # the failure becomes visible and the restart below can act on it.
                try:
                    alive = bool(await probe())
                except Exception:  # noqa: BLE001
                    alive = False
            if alive:
                self._reset()
                continue
            if self._down_since is None:
                self._down_since = now
            if now - self._down_since < self.min_down:
                continue
            if self._next_try is not None and now < self._next_try:
                continue
            try:
                await asyncio.wait_for(self.client.restart(), self.restart_timeout)
            except Exception as exc:  # noqa: BLE001 - bridge failures are expected here
                self._safe_event("fail", exc)
            else:
                self._safe_event("ok", None)
            # Space attempts out whether or not the restart returned: the backoff is only reset
            # once a later tick confirms health, so a bridge that flaps on start cannot spin.
            self._down_since = None
            self._next_try = now + self._backoff
            self._backoff = min(self.max_backoff, self._backoff * 2)
            continue


def reconnect_events(emit, ensure_executor):
    """Build the guard's on_event callback.

    emit(level, kind, message) writes a persisted event; ensure_executor() is called after a
    successful reconnect so a bridge that failed at boot can still come up. ensure_executor must be
    idempotent — it is invoked on every success."""
    def handler(kind: str, detail: object = None) -> None:
        if kind == "ok":
            emit("info", "mt5_reconnect", "MT5 bridge reconnected automatically")
            ensure_executor()
        else:
            emit("warn", "mt5_reconnect_failed", f"MT5 bridge reconnect failed: {detail}")
    return handler
