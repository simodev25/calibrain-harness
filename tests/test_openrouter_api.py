"""Exercise the real local API with network-free model transport."""
import asyncio
import json

from aiohttp.test_utils import TestClient, TestServer

from ctb import config, engine as engine_mod, runs
from ctb.config import Settings
from ctb.engine import Engine
from ctb.kairos.client import SystemOneClient
from ctb.server import make_app
from test_openrouter import Reply, Session


async def serve(tmp_path, monkeypatch, check):
    monkeypatch.setenv("OPENROUTER_API_KEY", "sk-or-private-123456789")
    monkeypatch.setenv("CTB_OPENROUTER_MODEL", "typesafe/jev-1.14")
    monkeypatch.setattr(engine_mod, "save_env", lambda updates: config.save_env(updates, tmp_path / ".env"))
    engine = Engine(Settings(db_path=tmp_path / "api.db", venue="mt5", market_id="mt5:test", symbols=["EURUSD.pro"]))
    engine.session = Session(Reply(200, {"model": "typesafe/jev-1.14",
                                        "answers": {"is_check": {"type": "noul", "noul": 1}}, "usage": {}}))
    engine.kairos = SystemOneClient(engine.s.model_spec, engine.session)
    engine.run = runs.ensure(engine.db, engine.s)
    async def noop():
        pass
    engine.start = engine.stop = noop  # only skip public market feeds/lifecycle
    async with TestClient(TestServer(make_app(engine))) as client:
        try:
            await check(client, engine)
        finally:
            engine.db.conn.close()


def test_keys_and_overview_expose_only_openrouter_and_never_secrets(tmp_path, monkeypatch):
    async def check(client, engine):
        resp = await client.get("/api/keys")
        assert resp.status == 200
        keys = await resp.json()
        assert keys["openrouter"]["set"] is True
        assert keys["openrouter"]["hint"] == "…6789"
        assert "kairos" not in keys and "jev" not in keys
        assert "bybit" not in keys and "bybit_venues" not in keys
        assert keys["mt5"]["connected"] is False
        overview = await (await client.get("/api/overview")).json()
        settings = overview["settings"]
        assert settings["model_provider"] == "openrouter"
        assert settings["model_id"] == "typesafe/jev-1.14"
        assert set(settings["models"]) == {"typesafe/jev-1.14", "typesafe/jev-1.13"}
        assert "sk-or-private" not in json.dumps([keys, overview])
        assert "minara.cloud" not in json.dumps([keys, overview])
    asyncio.run(serve(tmp_path, monkeypatch, check))


def test_overview_reports_verified_forex_choice_capability_without_exposing_account_pin(tmp_path, monkeypatch):
    async def check(client, engine):
        engine.forex_choice_demo_market = "fixture-pin-not-for-api"
        engine.store.context["broker_account"] = {"protected_entry_deadline": True}
        overview = await (await client.get("/api/overview")).json()
        assert overview["forex_choice_pilot"] == {"version": "choice-margin-v1", "configured": True}
        assert overview["mt5"]["protected_entry_deadline"] is True
        assert "fixture-pin-not-for-api" not in json.dumps(overview)

    asyncio.run(serve(tmp_path, monkeypatch, check))


def test_openrouter_key_routes_and_retired_providers(tmp_path, monkeypatch):
    async def check(client, engine):
        for path in ("/api/keys/kairos", "/api/keys/jev", "/api/keys/kairos/test", "/api/keys/jev/test"):
            resp = await client.post(path, json={"api_key": "do-not-save"})
            assert resp.status in (404, 410)
        assert not (tmp_path / ".env").exists()
        resp = await client.post("/api/keys/openrouter", json={"api_key": "sk-or-private-123456789"})
        assert resp.status == 200
        assert (await resp.json())["ok"] is True
        assert (tmp_path / ".env").read_text() == "OPENROUTER_API_KEY=sk-or-private-123456789\n"
        # Test uses the selected model and the same sole-provider destination.
        assert engine.session.requests[0][0] == "https://openrouter.ai/api/v1/systemone"
        resp = await client.post("/api/keys/openrouter", json={"api_key": ""})
        assert resp.status == 400
    asyncio.run(serve(tmp_path, monkeypatch, check))


def test_model_route_accepts_model_id_not_direct_provider(tmp_path, monkeypatch):
    async def check(client, engine):
        resp = await client.post("/api/model", json={"model_id": "typesafe/jev-1.13"})
        assert resp.status == 200
        result = await resp.json()
        assert result["model_provider"] == "openrouter"
        assert result["model_id"] == "typesafe/jev-1.13"
        for body in ({"provider": "kairos"}, {"model_id": "typesafe/jev-router"}, [], {"model_id": None}):
            resp = await client.post("/api/model", json=body)
            assert resp.status in (400, 409)
        assert engine.s.model_id == "typesafe/jev-1.13"
    asyncio.run(serve(tmp_path, monkeypatch, check))


def test_current_evaluation_defaults_and_historical_run_scope(tmp_path, monkeypatch):
    async def check(client, engine):
        historical = runs.start(engine.db, engine.s, name="historical")
        engine.db.update("runs", historical["id"], {"config_json": {**historical["config_json"], "model_id": "typesafe/jev-1.13"}})
        for model_id, run_id in [("typesafe/jev-1.14", 99), ("typesafe/jev-1.13", historical["id"])]:
            engine.db.insert("decisions", {"ts": 1, "symbol": "BTCUSDT", "model_provider": "openrouter",
                                           "model_id": model_id, "market_id": engine.s.market_id, "run_id": run_id, "request_bytes": 100, "decision_tf": "5",
                                           "parsed_json": {"direction": {"p": 0.5}}})
        m = await (await client.get("/api/metrics")).json()
        assert m["generated_from"]["model_id"] == "typesafe/jev-1.14"
        assert m["ops"]["requests"] == 1
        v = await (await client.get("/api/validation")).json()
        assert v["filters"]["model_id"] == "typesafe/jev-1.14"
        v = await (await client.get("/api/validation?model_id=typesafe%2Fjev-1.13")).json()
        assert v["decisions"] == 1
        m = await (await client.get(f"/api/metrics?run={historical['id']}")).json()
        assert m["generated_from"]["model_id"] is None
        assert m["ops"]["requests"] == 1
        md = await (await client.get(f"/api/report?run={historical['id']}")).text()
        assert "typesafe/jev-1.13" in md
    asyncio.run(serve(tmp_path, monkeypatch, check))


def test_new_key_route_retains_origin_and_json_guards(tmp_path, monkeypatch):
    async def check(client, engine):
        resp = await client.post("/api/keys/openrouter", data="key=bad")
        assert resp.status == 415
        resp = await client.post("/api/keys/openrouter", json={"api_key": "bad"},
                                 headers={"Origin": "https://evil.example"})
        assert resp.status == 403
        assert not (tmp_path / ".env").exists()
    asyncio.run(serve(tmp_path, monkeypatch, check))


def test_live_signal_history_does_not_relabel_an_old_model_as_current(tmp_path, monkeypatch):
    async def check(client, engine):
        for model_id in ("typesafe/jev-1.14", "typesafe/jev-1.13"):
            engine.db.insert("decisions", {"ts": 1, "symbol": "BTCUSDT", "model_provider": "openrouter",
                                           "model_id": model_id, "market_id": engine.s.market_id, "decision_json": {}})
        rows = await (await client.get("/api/decisions")).json()
        assert len(rows) == 1
        assert rows[0]["model_id"] == "typesafe/jev-1.14"
        rows = await (await client.get("/api/decisions?model_id=typesafe%2Fjev-1.13")).json()
        assert len(rows) == 1
        assert rows[0]["model_id"] == "typesafe/jev-1.13"
    asyncio.run(serve(tmp_path, monkeypatch, check))


def test_recovery_blocks_new_trading_and_requests_but_keeps_close_and_kill_available(tmp_path, monkeypatch):
    from types import SimpleNamespace
    async def check(client, engine):
        engine.model_recovery = True
        events = []
        async def close(symbol, reason):
            events.append(("close", symbol))
            return True
        async def kill(reason):
            events.append(("kill", reason))
        engine.executor = SimpleNamespace(halted_reason=None, close=close, kill=kill)
        resp = await client.post("/api/trading", json={"enabled": True})
        assert resp.status == 409
        assert engine.s.trading_enabled is False
        resp = await client.post("/api/decide", json={"symbol": "BTCUSDT"})
        assert resp.status == 409
        assert not engine.session.requests
        resp = await client.post("/api/close", json={"symbol": "BTCUSDT"})
        assert resp.status == 200
        resp = await client.post("/api/kill", json={})
        assert resp.status == 200
        assert [kind for kind, _ in events] == ["close", "kill"]
    asyncio.run(serve(tmp_path, monkeypatch, check))
