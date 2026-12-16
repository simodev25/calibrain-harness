"""Long-lived MCP stdio client; one task owns initialization, calls and cleanup."""
from __future__ import annotations

import asyncio
import json
import os
from datetime import timedelta

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


class Mt5TransportError(RuntimeError):
    """The bridge/session failed (timeout, closed pipe, protocol): the connection is suspect."""


class Mt5ToolError(RuntimeError):
    """The bridge answered with a domain error (unknown symbol, no quote, risk refused...).

    Keeping this distinct from a transport failure stops ordinary rejected calls from tearing
    down a healthy connection."""


def subprocess_env(allow_trading: bool, *, timezone_name: str = "UTC", timezone_server: str = "") -> dict[str, str]:
    allowed = {"PATH", "HOME", "USER", "LANG", "LC_ALL", "SYSTEMROOT", "WINDIR", "TEMP", "TMP",
               "APPDATA", "LOCALAPPDATA", "MT5_WINEPREFIX", "MT5_TERMINAL_PATH", "MT5_RUNTIME_ROOT"}
    return {**{k: v for k, v in os.environ.items() if k in allowed},
            "MT5_ALLOW_TRADING": "1" if allow_trading else "0", "PYTHONUNBUFFERED": "1",
            "MT5_TIMEZONE": timezone_name, "MT5_TIMEZONE_SERVER": timezone_server}


class Mt5McpClient:
    def __init__(self, command: str, args: list[str], allow_trading: bool = False, *,
                 timezone_name: str = "UTC", timezone_server: str = ""):
        self.command, self.args, self.allow_trading = command, args, allow_trading
        self.timezone_name, self.timezone_server = timezone_name, timezone_server
        self.connected = False
        self.error: str | None = None
        self._fail_streak = 0
        self._inflight = 0
        self._task: asyncio.Task | None = None
        self._queue: asyncio.Queue = asyncio.Queue()
        self.tools: set[str] = set()
        self.entry_blocker = None

    async def start(self) -> None:
        if self._task:
            raise RuntimeError("MCP client already started")
        self._ready = asyncio.get_running_loop().create_future()
        self._task = asyncio.create_task(self._run(), name="mt5-mcp")
        try:
            await asyncio.wait_for(asyncio.shield(self._ready), 45)
        except BaseException:
            await self.stop()
            raise

    async def _run(self) -> None:
        current = None
        try:
            params = StdioServerParameters(command=self.command, args=self.args,
                env=subprocess_env(self.allow_trading, timezone_name=self.timezone_name, timezone_server=self.timezone_server))
            async with stdio_client(params) as (reader, writer):
                async with ClientSession(reader, writer, read_timeout_seconds=timedelta(seconds=30)) as session:
                    await session.initialize()
                    self.tools = {t.name for t in (await session.list_tools()).tools}
                    self.connected, self.error = True, None
                    self._ready.set_result(None)
                    while True:
                        item = await self._queue.get()
                        if item is None:
                            break
                        name, args, current, before_send = item
                        if current.cancelled():
                            continue
                        try:
                            if name not in self.tools:
                                raise Mt5ToolError(f"MT5 MCP capability unavailable: {name}")
                            guard = before_send
                            if guard is None and name in {"place_protected_order", "place_pending", "place_eth_v1_order"}:
                                guard = self.entry_blocker
                            if guard is not None:
                                try:
                                    reason = guard()
                                except Exception as exc:
                                    reason = f"Last MT5 submission check failed: {exc}"
                                if reason:
                                    current.set_result({"status": "not_submitted", "reason": reason})
                                    current = None
                                    continue
                            result = await session.call_tool(name, args)
                            if result.isError:
                                raise Mt5ToolError(" ".join(getattr(x, "text", "") for x in result.content))
                            value = result.structuredContent
                            if value is None:
                                value = json.loads("".join(getattr(x, "text", "") for x in result.content))
                            if isinstance(value, dict) and set(value) == {"result"}:
                                value = value["result"]
                            if not isinstance(value, (dict, list)):
                                raise Mt5TransportError("Malformed MT5 MCP response")
                            if not current.done():
                                current.set_result(value)
                        except Mt5ToolError as exc:
                            if not current.done():
                                current.set_exception(exc)
                        except Exception as exc:
                            if not current.done():
                                current.set_exception(Mt5TransportError(str(exc)))
                        current = None
        except BaseException as exc:
            self.error = str(exc)[:500]
            if not self._ready.done():
                self._ready.set_exception(RuntimeError(f"MT5 MCP startup failed: {self.error}"))
        finally:
            self.connected = False
            if current and not current.done():
                current.set_exception(Mt5TransportError("MT5 MCP disconnected; write result may be uncertain"))
            while not self._queue.empty():
                item = self._queue.get_nowait()
                if item and not item[2].done():
                    item[2].set_exception(RuntimeError("MT5 MCP disconnected"))

    async def call(self, name: str, args: dict | None = None, *, timeout: float = 35, before_send=None):
        if not self.connected:
            raise RuntimeError(self.error or "MT5 MCP is not connected")
        future = asyncio.get_running_loop().create_future()
        await self._queue.put((name, args or {}, future, before_send))
        self._inflight += 1
        try:
            value = await asyncio.wait_for(future, timeout)
        except asyncio.TimeoutError as exc:
            self.mark_down("MT5 MCP timeout; write result uncertain, reconnect and reconcile before retry")
            raise RuntimeError(self.error) from exc
        except Exception as exc:  # domain errors keep the connection; transport failures do not
            self._on_call_error(exc)
            raise
        else:
            self._note_success()
            return value
        finally:
            self._inflight -= 1

    def mark_down(self, reason: str) -> None:
        """The bridge is considered unusable; the guard will restart it."""
        self.error = reason or self.error
        self.connected = False
        self._fail_streak = 0

    def _note_success(self) -> None:
        self._fail_streak = 0

    def _on_call_error(self, exc: Exception) -> None:
        # Only a transport/liveness failure counts. A domain (tool) error must never take the
        # connection down: two rejected calls in a row would otherwise restart a healthy bridge.
        if isinstance(exc, Mt5TransportError):
            self._note_failure(exc)

    def _note_failure(self, exc: Exception) -> None:
        self._fail_streak += 1
        if self._fail_streak >= 2:
            self.mark_down(str(exc) or "MT5 MCP call failed repeatedly")

    async def probe(self, *, timeout: float = 5) -> bool:
        """Cheap liveness check so a silently broken bridge is noticed without waiting for a
        decision cycle. Skipped while a real call is in flight (it would queue behind it and a
        short timeout could then kill a busy-but-healthy bridge)."""
        if self._inflight > 0:
            return True
        try:
            await self.call("account", timeout=timeout)
        except Exception as exc:  # noqa: BLE001
            self.mark_down(str(exc) or "MT5 MCP probe failed")
            return False
        self._note_success()
        return True

    async def stop(self) -> None:
        if self._task:
            self._task.cancel()
            await asyncio.gather(self._task, return_exceptions=True)
            self._task = None
        self.connected = False

    async def restart(self) -> None:
        """Tear down and re-establish the bridge. Safe after a timeout marked the client down."""
        await self.stop()
        await self.start()
