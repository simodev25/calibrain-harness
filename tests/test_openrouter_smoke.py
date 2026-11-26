import os
import subprocess
import sys

import pytest


@pytest.mark.parametrize("model", [None, "typesafe/jev-1.14", "typesafe/jev-1.13"])
def test_smoke_uses_openrouter_and_stops_before_network_without_key(model):
    env = {**os.environ, "CTB_ENV_FILE": os.devnull, "CTB_MODEL_PROVIDER": "kairos"}
    env.pop("OPENROUTER_API_KEY", None)
    cmd = [sys.executable, "scripts/kairos_smoke.py", "BTCUSDT"]
    if model:
        cmd += ["--model", model]
    result = subprocess.run(cmd, env=env, text=True, capture_output=True, timeout=10)
    assert result.returncode == 1
    assert "OPENROUTER_API_KEY is not set" in result.stderr
    assert "Traceback" not in result.stderr


@pytest.mark.parametrize("model", ["kairos", "jev", "typesafe/jev-router", "~typesafe/jev-latest"])
def test_smoke_rejects_direct_or_unsupported_models_before_network(model):
    result = subprocess.run([sys.executable, "scripts/kairos_smoke.py", "BTCUSDT", "--model", model],
                            env={**os.environ, "CTB_ENV_FILE": os.devnull}, text=True, capture_output=True, timeout=10)
    assert result.returncode == 2
    assert "invalid choice" in result.stderr
    assert "Traceback" not in result.stderr


def test_missing_model_key_is_reported_before_unrelated_market_configuration():
    env = {**os.environ, "CTB_ENV_FILE": os.devnull, "CTB_MT5_SYMBOLS": ""}
    env.pop("OPENROUTER_API_KEY", None)
    result = subprocess.run([sys.executable, "scripts/kairos_smoke.py", "EURUSD.pro"],
                            env=env, text=True, capture_output=True, timeout=10)
    assert result.returncode == 1
    assert "OPENROUTER_API_KEY is not set" in result.stderr
    assert "Traceback" not in result.stderr


def test_model_smoke_uses_readonly_mt5_and_preserves_exact_symbol(monkeypatch):
    import asyncio
    from scripts import kairos_smoke as smoke
    from test_mt5_market import FeedClient
    from ctb.kairos.client import KairosError
    clients = []
    class MCP(FeedClient):
        def __init__(self, command, args, allow_trading, *, timezone_name="UTC", timezone_server=""):
            super().__init__()
            assert allow_trading is False
            self.stopped = False
            clients.append(self)
        async def start(self): pass
        async def stop(self): self.stopped = True
    def forbidden(*args, **kwargs):
        raise AssertionError("Model smoke must not construct a Bybit feed")
    async def ask(self, state, questions, **kwargs):
        assert state["instrument"].startswith("EURUSD.pro")
        assert state["market_data"]["source"] == "MT5 broker"
        raise KairosError("offline_fixture", "request boundary reached")
    monkeypatch.setenv("OPENROUTER_API_KEY", "offline-test-key")
    monkeypatch.setattr(smoke, "Mt5McpClient", MCP, raising=False)
    monkeypatch.setattr(smoke, "BybitPublicFeed", forbidden, raising=False)
    monkeypatch.setattr(smoke.SystemOneClient, "ask", ask)
    with pytest.raises(SystemExit, match="offline_fixture"):
        asyncio.run(smoke.main("EURUSD.pro", "typesafe/jev-1.14"))
    assert clients and clients[0].stopped
    assert all(args.get("symbol", "EURUSD.pro") == "EURUSD.pro" for _, args in clients[0].calls)
