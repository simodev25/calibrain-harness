"""HTTP -> real engine/feed/model client -> stdio MCP -> fake SDK -> SQLite -> HTTP.

Only MT5 and model service boundaries are simulated. No terminal, external model,
user DB, .env, or real order can be contacted by this test.
"""
import asyncio
import json
from pathlib import Path
import sys
import time
from types import SimpleNamespace as NS

from aiohttp import web
from aiohttp.test_utils import TestClient, TestServer

from ctb import engine as engine_mod
from ctb.broker import mt5_executor as executor_mod
from ctb.market import mt5 as feed_mod
from ctb.evaluation import labeler as labeler_mod
from ctb.config import Settings
from ctb.server import make_app


def test_http_decision_to_protected_mt5_trade_close_and_label(tmp_path, monkeypatch):
    monkeypatch.setenv("OPENROUTER_API_KEY", "e2e-only-not-a-real-key")
    epoch = int(time.time())//60*60+1
    clock = NS(value=epoch)
    fake_time = NS(time=lambda: clock.value)
    for module in (engine_mod, executor_mod, feed_mod, labeler_mod):
        monkeypatch.setattr(module, "time", fake_time)
    async def no_public_context(self):
        await asyncio.Event().wait()
    monkeypatch.setattr(engine_mod.ContextFeed, "loop", no_public_context)
    monkeypatch.setattr(engine_mod.CalendarFeed, "loop", no_public_context)
    settings = Settings(
        db_path=tmp_path/"isolated.db", kill_file=tmp_path/"KILL", venue="mt5", symbols=["EURUSD.pro"],
        mt5_command=sys.executable, mt5_args=[str(Path(__file__).parent/"fakes"/"mt5_e2e_server.py"), str(epoch)],
        mt5_allow_trading=True, mt5_commission_bp=0., trading_enabled=True,
        decision_tf="1", horizon_bars=2, bracket_mode="atr", min_sl_bp=20,
        symmetrize=False, dynamic_sizing=False, exploration_mode=True, trade_trigger="every_bar",
        direction_source="model", require_validated=False, require_big_move=False,
        slippage_bp=.1, stop_slip_bp=.1, time_exit_slip_bp=.1,
    )
    engine = engine_mod.Engine(settings)
    from ctb.market.economic_calendar import parse_weekly
    from datetime import datetime, timezone
    engine.calendar.install(parse_weekly([{
        "title": "Offline future fixture", "country": "EUR", "impact": "Low",
        "date": datetime.fromtimestamp(epoch, timezone.utc).isoformat(), "forecast": "", "previous": "",
    }], fetched_at=epoch), now=epoch)
    engine.probe_rate = 0
    model_requests = []
    async def model(request):
        body = await request.json()
        model_requests.append(body)
        assert request.headers["Authorization"] == "Bearer e2e-only-not-a-real-key"
        answers = {}
        for name, question in body["questions"].items():
            typ = question["type"]
            if typ == "noul":
                answers[name] = {"type": typ, "noul": .95}
            elif typ == "score":
                answers[name] = {"type": typ, "score": 4, "probabilities": [0, 0, 0, 0, 1]}
            else:
                options = list(question["criteria"])
                if name == "long_bracket":
                    probs = dict(target_first=.95, stop_first=.02, neither=.03)
                elif name == "short_bracket":
                    probs = dict(target_first=.02, stop_first=.95, neither=.03)
                else:
                    probs = {key: 1/len(options) for key in options}
                answers[name] = {"type": typ, "choice": max(probs, key=probs.get), "probabilities": probs}
        return web.json_response({"model": body["model"], "answers": answers,
                                  "id": "e2e-local", "usage": {"input_tokens": 10, "cost": 0}})

    async def run():
        fake_model = web.Application()
        fake_model.router.add_post("/v1/systemone", model)
        try:
            async with TestServer(fake_model) as model_server:
                async with TestClient(TestServer(make_app(engine))) as client:
                    engine.kairos.url = str(model_server.make_url("/v1/systemone"))  # HTTP boundary only
                    overview = await (await client.get("/api/overview")).json()
                    assert overview["settings"]["trading_enabled"] is False
                    assert overview["mt5"]["mode"] == "demo"
                    supervisor = await (await client.get("/api/supervisor")).json()
                    assert supervisor["mode"] == "observation" and not supervisor["enabled"]
                    assert supervisor["model_id"] == "deepseek/deepseek-v4.1-flash"
                    assert [m["id"] for m in supervisor["models"]] == [supervisor["model_id"]]
                    audit = await engine.mcp.call("audit")
                    assert audit["submissions"] == [], "Warmup/startup must never trade"
                    assert not model_requests, "Warmup must never spend model budget"
                    async with client.ws_connect("/ws") as ws:
                        assert await asyncio.wait_for(ws.receive_json(), 2) == {
                            "kind": "stop_all", "data": {"pending": False},
                        }
                        market = await asyncio.wait_for(ws.receive_json(), 10)
                        assert market["kind"] == "market"
                        enabled = await client.post("/api/trading", json={"enabled": True})
                        assert enabled.status == 200  # isolated fake broker ONLY
                        decision = await client.post("/api/decide", json={"symbol": "EURUSD.pro"})
                        assert decision.status == 200
                        result = await decision.json()
                        assert result["action"] == "long", result
                        assert await (await client.get("/api/trades")).json() == [], "Manual analysis must never trade with Auto-trade ON"
                        assert (await engine.mcp.call("audit"))["submissions"] == []
                        assert result["analysis_only"] is True
                        events = await (await client.get("/api/events")).json()
                        model_kinds = [ev["kind"] for ev in reversed(events) if ev["kind"] in
                                       ("model_request", "model_response", "model_decision")]
                        assert model_kinds == ["model_request", "model_response", "model_decision"]
                        assert all(ev["symbol"] == "EURUSD.pro" for ev in events if ev["kind"].startswith("model_"))
                        assert len(model_requests) == 1
                        assert model_requests[0]["model"] == "typesafe/jev-1.14"
                        assert model_requests[0]["state"]["market_data"]["source"] == "MT5 broker"
                        assert model_requests[0]["state"]["economic_calendar"]["actuals_available"] is False
                        # Same real engine and fake broker: no order during a real guard pause.
                        engine.calendar.install(parse_weekly([{
                            "title": "CPI y/y", "country": "USD", "impact": "High",
                            "date": datetime.fromtimestamp(epoch+600, timezone.utc).isoformat(),
                            "forecast": "0.3%", "previous": "0.2%",
                        }], fetched_at=epoch), now=epoch)
                        await engine.on_bar_close("EURUSD.pro", "1")
                        assert (await engine.mcp.call("audit"))["submissions"] == []
                        blocked = engine.db.one("SELECT decision_json FROM decisions WHERE probe IS NULL ORDER BY id DESC LIMIT 1")
                        assert blocked["decision_json"]["meta"]["calendar_risk"]["blocked"]
                        status = await (await client.get("/api/calendar")).json()
                        assert status["symbols"]["EURUSD.pro"]["blocked"]
                        # Restore only the isolated fixture; never changes the running user's feed.
                        engine.calendar.install(parse_weekly([{
                            "title": "Offline fixture", "country": "USD", "impact": "Low",
                            "date": datetime.fromtimestamp(epoch, timezone.utc).isoformat(), "forecast": "", "previous": "",
                        }], fetched_at=epoch), now=epoch)
                        await engine.on_bar_close("EURUSD.pro", "1")  # only the automatic trigger may execute
                        trades = await (await client.get("/api/trades")).json()
                        assert len(trades) == 1 and trades[0]["status"] == "open"
                        assert trades[0]["currency"] == "EUR" and trades[0]["market_id"] == engine.s.market_id
                        audit = await engine.mcp.call("audit")
                        assert len(audit["submissions"]) == 1
                        native = audit["submissions"][0]
                        assert native["sl"] > 0 and native["tp"] > 0
                        assert native["volume"] == trades[0]["qty"]
                        async def opened_event():
                            while True:
                                message = await ws.receive_json()
                                if message["kind"] == "trade":
                                    return message["data"]
                        notification = await asyncio.wait_for(opened_event(), 2)
                        assert notification == {
                            "action": "opened", "id": trades[0]["id"], "market_id": engine.s.market_id,
                            "broker_ticket": trades[0]["broker_ticket"], "symbol": "EURUSD.pro", "side": "long",
                            "opened_ts": epoch, "confirmed_ts": epoch,
                        }
                        from ctb.market.economic_calendar import EconomicCalendar
                        engine.calendar = EconomicCalendar()  # unavailable calendar must not prevent the exit
                        closed = await client.post("/api/close", json={"symbol": "EURUSD.pro"})
                        assert (await closed.json())["closed"]
                        async def closed_event():
                            while True:
                                event = await ws.receive_json()
                                assert event["kind"] != "trade", "sync/close must not repeat the opening beep"
                                if event["kind"] == "event" and event["data"].get("kind") == "mt5_closed":
                                    return event
                        await asyncio.wait_for(closed_event(), 10)  # actual engine reconciliation loop
                    trades = await (await client.get("/api/trades")).json()
                    assert trades[0]["status"] == "closed"
                    assert abs(trades[0]["realized_pnl"]-23.8) < 1e-8
                    assert trades[0]["fees"] == 1.
                    audit = await engine.mcp.call("audit")
                    assert len(audit["submissions"]) == 2 and audit["positions"] == 0
                    clock.value += result["horizon_min"]*60+180
                    assert await engine.labeler.run_once() == 3
                    metrics = await (await client.get("/api/metrics")).json()
                    assert metrics["labelled"] == 3 and metrics["trading"]["closed"] == 1
                    assert metrics["trading"]["currency"] == "EUR"
                    assert metrics["model_quality"]["return_distribution"]["directional_hit_rate"] is None
                    report = await (await client.get("/api/report")).text()
                    assert "MT5" in report and "EUR" in report
                    await client.post("/api/trading", json={"enabled": False})
                    overview = await (await client.get("/api/overview")).json()
                    assert overview["settings"]["trading_enabled"] is False
        finally:
            engine.db.conn.close()
    asyncio.run(run())


def test_e2e_readonly_mcp_rejects_auto_trade_and_preserves_broker(tmp_path, monkeypatch):
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)
    async def no_context(self):
        await asyncio.Event().wait()
    monkeypatch.setattr(engine_mod.ContextFeed, "loop", no_context)
    monkeypatch.setattr(engine_mod.CalendarFeed, "loop", no_context)
    settings = Settings(
        db_path=tmp_path/"readonly.db", kill_file=tmp_path/"KILL", venue="mt5", symbols=["EURUSD.pro"],
        mt5_command=sys.executable, mt5_args=[str(Path(__file__).parent/"fakes"/"mt5_e2e_server.py"), str(int(time.time()))],
        mt5_allow_trading=False, mt5_commission_bp=0.,
    )
    engine = engine_mod.Engine(settings)
    async def run():
        try:
            async with TestClient(TestServer(make_app(engine))) as client:
                response = await client.post("/api/trading", json={"enabled": True, "clear_halt": True})
                assert response.status == 409
                status = await (await client.get("/api/mt5")).json()
                assert status["connected"] and status["read_only"]
                assert "place_protected_order" not in status["capabilities"]
                assert not engine.s.trading_enabled
                audit = await engine.mcp.call("audit")
                assert audit == {"positions": 0, "submissions": []}
        finally:
            engine.db.conn.close()
    asyncio.run(run())
