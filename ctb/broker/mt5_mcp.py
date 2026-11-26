"""Long-lived MCP stdio client; one task owns initialization, calls and cleanup."""
from __future__ import annotations

import asyncio
import json
import os
from datetime import timedelta

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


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
        self._task: asyncio.Task | None = None
        self._queue: asyncio.Queue = asyncio.Queue()
        self.tools: set[str] = set()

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
                        name, args, current = item
                        if current.cancelled():
                            continue
                        try:
                            if name not in self.tools:
                                raise RuntimeError(f"MT5 MCP capability unavailable: {name}")
                            result = await session.call_tool(name, args)
                            if result.isError:
                                raise RuntimeError(" ".join(getattr(x, "text", "") for x in result.content))
                            value = result.structuredContent
                            if value is None:
                                value = json.loads("".join(getattr(x, "text", "") for x in result.content))
                            if isinstance(value, dict) and set(value) == {"result"}:
                                value = value["result"]
                            if not isinstance(value, (dict, list)):
                                raise RuntimeError("Malformed MT5 MCP response")
                            if not current.done():
                                current.set_result(value)
                        except Exception as exc:
                            if not current.done():
                                current.set_exception(RuntimeError(str(exc)))
                        current = None
        except BaseException as exc:
            self.error = str(exc)[:500]
            if not self._ready.done():
                self._ready.set_exception(RuntimeError(f"MT5 MCP startup failed: {self.error}"))
        finally:
            self.connected = False
            if current and not current.done():
                current.set_exception(RuntimeError("MT5 MCP disconnected; write result may be uncertain"))
            while not self._queue.empty():
                item = self._queue.get_nowait()
                if item and not item[2].done():
                    item[2].set_exception(RuntimeError("MT5 MCP disconnected"))

    async def call(self, name: str, args: dict | None = None, *, timeout: float = 35):
        if not self.connected:
            raise RuntimeError(self.error or "MT5 MCP is not connected")
        future = asyncio.get_running_loop().create_future()
        await self._queue.put((name, args or {}, future))
        try:
            return await asyncio.wait_for(future, timeout)
        except asyncio.TimeoutError as exc:
            self.connected = False
            self.error = "MT5 MCP timeout; write result uncertain, reconnect and reconcile before retry"
            raise RuntimeError(self.error) from exc

    async def stop(self) -> None:
        if self._task:
            self._task.cancel()
            await asyncio.gather(self._task, return_exceptions=True)
            self._task = None
        self.connected = False
