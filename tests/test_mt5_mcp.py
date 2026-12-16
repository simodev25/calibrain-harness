import asyncio
import sys

import pytest

from ctb.broker.mt5_mcp import Mt5McpClient, subprocess_env


SERVER = """
import asyncio, os
from mcp.server.fastmcp import FastMCP
m = FastMCP("offline-fixture")
@m.tool()
def account() -> dict:
    return {"mode":"demo", "currency":"EUR", "secret":os.environ.get("OPENROUTER_API_KEY")}
@m.tool()
def fail() -> dict:
    raise ValueError("demo refusal")
@m.tool()
def place_pending() -> dict:
    raise ValueError("unexpected broker write")
@m.tool()
async def slow() -> dict:
    await asyncio.sleep(10)
    return {"ok":True}
m.run(transport="stdio")
"""


def test_stdio_roundtrip_and_errors_without_secret_environment(tmp_path, monkeypatch):
    monkeypatch.setenv("OPENROUTER_API_KEY", "must-not-leak")
    path = tmp_path / "fixture.py"
    path.write_text(SERVER)
    async def run():
        client = Mt5McpClient(sys.executable, [str(path)])
        try:
            await client.start()
            data = await client.call("account")
            assert data == {"mode": "demo", "currency": "EUR", "secret": None}
            assert client.connected
            with pytest.raises(RuntimeError, match="demo refusal"):
                await client.call("fail")
        finally:
            await client.stop()
        assert not client.connected
    asyncio.run(run())


def test_timeout_is_fail_closed_and_not_retried(tmp_path):
    path = tmp_path / "fixture.py"
    path.write_text(SERVER)
    async def run():
        client = Mt5McpClient(sys.executable, [str(path)])
        try:
            await client.start()
            with pytest.raises(RuntimeError, match="uncertain|timeout"):
                await client.call("slow", timeout=.05)
            assert not client.connected
            with pytest.raises(RuntimeError):
                await client.call("account")
        finally:
            await client.stop()
    asyncio.run(run())


def test_child_environment_has_no_model_or_broker_credentials(monkeypatch):
    monkeypatch.setenv("BYBIT_DEMO_API_SECRET", "secret")
    monkeypatch.setenv("OPENROUTER_API_KEY", "secret")
    monkeypatch.setenv("MT5_ALLOW_TRADING", "1")
    env = subprocess_env(False)
    assert "OPENROUTER_API_KEY" not in env and "BYBIT_DEMO_API_SECRET" not in env
    assert env["MT5_ALLOW_TRADING"] == "0"


def test_queued_rpc_can_be_denied_before_the_stdio_request_is_sent(tmp_path):
    path = tmp_path / "fixture.py"
    path.write_text(SERVER)

    async def run():
        client = Mt5McpClient(sys.executable, [str(path)])
        try:
            await client.start()
            reply = await client.call("fail", before_send=lambda: "Auto-trade is off")
            assert reply == {"status": "not_submitted", "reason": "Auto-trade is off"}
            client.entry_blocker = lambda: "Unresolved EXUNU exposure"
            reply = await client.call("place_pending")
            assert reply == {"status": "not_submitted", "reason": "Unresolved EXUNU exposure"}
            assert client.connected
        finally:
            await client.stop()
    asyncio.run(run())
