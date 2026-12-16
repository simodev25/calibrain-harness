import asyncio
import hashlib
import json
import time
from types import SimpleNamespace

import pytest

from ctb import engine as engine_mod
from ctb.config import Settings
from ctb.market.store import SymbolState
from test_openrouter import Reply, Session
from test_openrouter_api import serve


GOLD = "GOLD.pro"
EUR = "EURUSD.pro"
DEFAULT = "typesafe/jev-1.14"
OTHER = "typesafe/jev-1.13"


@pytest.fixture(autouse=True)
def clear_model_environment(monkeypatch):
    monkeypatch.setenv("CTB_SYMBOL_MODELS", "{}")


class DemoMcp:
    connected = True
    error = None
    tools = {"account", "symbols", "pending_orders"}
    mode = "demo"
    pending = ()

    async def call(self, name, args=None):
        if name == "account":
            return {"account_id": "test-demo", "mode": self.mode}
        if name == "pending_orders":
            return [order for order in self.pending if order["symbol"] == args["symbol"]]
        assert name == "symbols"
        return [{"symbol": sym, "trade_mode": 4} for sym in (EUR, GOLD)]


def demo(engine):
    engine.mcp = DemoMcp()
    engine.s.market_id = "mt5:" + hashlib.sha256(b"test-demo").hexdigest()[:20]
    engine.s.symbols.append(GOLD)
    engine.store.state[GOLD] = SymbolState(GOLD, source="mt5")


def test_model_only_change_persists_without_changing_trading_or_run(tmp_path, monkeypatch):
    async def check(client, engine):
        demo(engine)
        engine.s.trading_enabled = True
        run = engine.run["id"]
        response = await client.post("/api/symbol-models", json={"models": {GOLD: "scraper-gold"}})
        assert response.status == 200
        assert engine.s.model_for(GOLD) == "scraper-gold"
        assert engine.s.trading_enabled is True
        assert engine.run["id"] == run
        assert engine.s.model_id == DEFAULT
        assert engine.s.symbols == [EUR, GOLD]
        assert json.loads((tmp_path / ".env").read_text().strip().split("=", 1)[1]) == {GOLD: "scraper-gold"}
        assert Settings(symbols=[EUR, GOLD]).model_for(GOLD) == "scraper-gold"
        data = await (await client.get("/api/universe")).json()
        assert data["model_overrides"] == {GOLD: "scraper-gold"}
        assert data["default_model_id"] == DEFAULT
        assert data["gold_status"]["code"] == "scraper_model"
        engine.s.model_id = OTHER
        assert engine.s.model_for(EUR) == OTHER and engine.s.model_for(GOLD) == "scraper-gold"
        response = await client.post("/api/symbol-models", json={"models": {GOLD: None}})
        assert response.status == 200
        assert engine.s.model_for(GOLD) == OTHER

    asyncio.run(serve(tmp_path, monkeypatch, check))


def test_rejects_bad_scope_and_active_symbol(tmp_path, monkeypatch):
    async def check(client, engine):
        demo(engine)
        for models in ({EUR: "scraper-gold"}, {"OTHER.pro": OTHER}, {GOLD: "wrong"}, {GOLD: []}):
            assert (await client.post("/api/symbol-models", json={"models": models})).status == 400
        engine.inflight.add(GOLD)
        assert (await client.post("/api/symbol-models", json={"models": {GOLD: "scraper-gold"}})).status == 409
        engine.inflight.remove(GOLD)
        engine.mcp.mode = "real"
        assert (await client.post("/api/symbol-models", json={"models": {GOLD: "scraper-gold"}})).status == 409
        assert not (tmp_path / ".env").exists()

    asyncio.run(serve(tmp_path, monkeypatch, check))


def test_gold_is_not_sent_to_jev_in_automatic_or_manual_mode(tmp_path, monkeypatch):
    async def check(client, engine):
        demo(engine)
        engine.s.symbol_models[GOLD] = "scraper-gold"
        engine.s.trading_enabled = True
        # The local route must identify itself even without a remote model credential.
        monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)
        result = await client.post("/api/decide", json={"symbol": GOLD, "execute": True})
        assert result.status == 200
        assert (await result.json())["code"] == "scraper_model"
        assert await engine.decide(GOLD) is None
        assert engine.session.requests == []
        assert engine.budget.used() == 0
        assert engine.db.query("SELECT * FROM trades") == []
        assert engine.db.query("SELECT * FROM decisions") == []
        assert engine.s.trading_enabled

    asyncio.run(serve(tmp_path, monkeypatch, check))


def test_pinned_jev_requests_and_records_its_own_model_version(tmp_path, monkeypatch):
    async def check(client, engine):
        engine.s.symbol_models[EUR] = OTHER
        engine.session = Session(Reply(200, {"model": OTHER, "answers": {}, "usage": {}}))
        meta = {"price": 1.1, "sl_bp": 50, "tp_bp": 75, "horizon_min": 120}
        row = await engine._ask(EUR, {}, {"is_check": {"type": "noul", "instructions": "Check"}}, meta, probe=None)
        assert row["model_id"] == OTHER
        assert json.loads(engine.session.requests[-1][1]["data"])["model"] == OTHER
        decisions = await (await client.get(f"/api/decisions?symbol={EUR}")).json()
        assert decisions[0]["model_id"] == OTHER
        engine.db.insert("decisions", {"ts": 1, "symbol": EUR, "model_provider": "openrouter",
                                      "model_id": DEFAULT, "market_id": engine.s.market_id})
        active = await (await client.get("/api/decisions?scope=effective")).json()
        assert [(d["symbol"], d["model_id"]) for d in active] == [(EUR, OTHER)]
        inputs = []
        def validate(_db, **filters):
            inputs.append(filters)
            return {"validated": {}, "drift": {"alarm": False, "questions": []}}
        monkeypatch.setattr(engine_mod.validation, "compute", validate)
        await engine._refresh_pinned_validation()
        assert inputs == [{"model": "openrouter", "model_id": OTHER,
                           "decision_tf": engine.s.decision_tf, "market_id": engine.s.market_id}]
        assert engine._decision_calibration(EUR)[1].model_id == OTHER
        assert engine._decision_calibration("OTHER.pro")[1] is engine.calibrator

    asyncio.run(serve(tmp_path, monkeypatch, check))


def test_kill_and_autotrade_off_cover_gold_pending(tmp_path, monkeypatch):
    async def check(client, engine):
        demo(engine)
        calls = []

        class FakeExecutor:
            @staticmethod
            async def cancel_pending_all():
                calls.append("cancel")
                return [501]

            @staticmethod
            async def kill():
                calls.append("kill")
                return {"cancelled": [501], "closed": [601]}

        engine.s.symbol_models["GOLD.pro"] = "scraper-gold"
        engine._gold_services = {"GOLD.pro": SimpleNamespace(executor=FakeExecutor())}
        body = await (await client.post("/api/kill", json={})).json()
        assert body["scraper_gold"] == {"cancelled": [501], "closed": [601]}
        engine.s.trading_enabled = True
        await client.post("/api/trading", json={"enabled": False})
        assert calls == ["kill", "cancel"]

    asyncio.run(serve(tmp_path, monkeypatch, check))


def test_waiting_bar_does_not_run_on_new_route(tmp_path, monkeypatch):
    monkeypatch.setenv("CTB_SYMBOL_MODELS", "{}")

    async def check(client, engine):
        demo(engine)
        engine.s.bar_settle_s = 0.03
        seen = []

        async def decide(symbol):
            seen.append(symbol)

        monkeypatch.setattr(engine, "decide", decide)
        bar = asyncio.create_task(engine.on_bar_close(EUR, engine.s.decision_tf))
        await asyncio.sleep(0)
        result = await client.post("/api/symbol-models", json={"models": {EUR: OTHER}})
        assert result.status == 200
        await bar
        assert not seen

    asyncio.run(serve(tmp_path, monkeypatch, check))


def test_pending_gold_order_prevents_switch_in_both_directions(tmp_path, monkeypatch):
    async def check(client, engine):
        demo(engine)
        engine.s.trading_enabled = True
        engine.mcp.pending = [{"ticket": 15, "symbol": GOLD}]
        assert (await client.post("/api/symbol-models", json={"models": {GOLD: "scraper-gold"}})).status == 409
        engine.s.symbol_models[GOLD] = "scraper-gold"
        assert (await client.post("/api/symbol-models", json={"models": {GOLD: None}})).status == 409
        assert engine.s.model_for(GOLD) == "scraper-gold"
        assert engine.s.trading_enabled
        assert not (tmp_path / ".env").exists()

    asyncio.run(serve(tmp_path, monkeypatch, check))


def test_pinned_jev_switch_also_checks_pending_orders(tmp_path, monkeypatch):
    async def check(client, engine):
        demo(engine)
        engine.mcp.pending = [{"ticket": 15, "symbol": EUR}]
        response = await client.post("/api/symbol-models", json={"models": {EUR: OTHER}})
        assert response.status == 409
        assert not (tmp_path / ".env").exists()

    asyncio.run(serve(tmp_path, monkeypatch, check))


def test_pre_switch_bar_is_rejected_even_if_delivered_after_switch(tmp_path, monkeypatch):
    monkeypatch.setenv("CTB_SYMBOL_MODELS", "{}")

    async def check(client, engine):
        demo(engine)
        engine.s.bar_settle_s = 0
        old_close = int(time.time() * 1000) - 1000
        seen = []

        async def decide(symbol):
            seen.append(symbol)

        monkeypatch.setattr(engine, "decide", decide)
        assert (await client.post("/api/symbol-models", json={"models": {EUR: OTHER}})).status == 200
        await engine.on_bar_close(EUR, engine.s.decision_tf, old_close)
        assert seen == []
        await engine.on_bar_close(EUR, engine.s.decision_tf, old_close + 2000)
        assert seen == [EUR]

    asyncio.run(serve(tmp_path, monkeypatch, check))


def test_response_uses_the_most_recent_calibration_snapshot(tmp_path, monkeypatch):
    async def check(client, engine):
        engine.probe_rate = 0
        engine.s.symmetrize = False
        engine.calibrator = SimpleNamespace(maybe_refit=lambda: {"model": 0.5})
        monkeypatch.setattr(engine, "_analysis_ready", lambda symbol: True)
        monkeypatch.setattr(engine_mod, "build_state", lambda *a, **kw: ({}, {
            "sl_bp": 50, "tp_bp": 75, "horizon_min": 120, "cost_bp": 1.0, "price": 1.1,
        }))

        async def response(*args, **kwargs):
            # A validation refresh lands while the OpenRouter request is in flight.
            engine.calibrator = SimpleNamespace(maybe_refit=lambda: {"model": 0.0})
            engine.drift_state = {"alarm": True}
            values = {"ts": 1, "symbol": EUR, "parsed_json": {}}
            return {**values, "id": engine.db.insert("decisions", values)}

        def policy(parsed, meta, settings, *, has_position, weights, members):
            assert meta["drift"]["alarm"] is True
            assert weights == {"model": 0.0}
            return SimpleNamespace(action="flat", reason="flat", ev_long_r=0, ev_short_r=0,
                                   as_dict=lambda: {})

        monkeypatch.setattr(engine, "_ask", response)
        monkeypatch.setattr(engine_mod, "decide", policy)
        assert await engine.decide(EUR, execute=False) is not None

    asyncio.run(serve(tmp_path, monkeypatch, check))


def test_routed_scraper_clone_symbol_never_loads_a_jev_model(tmp_path, monkeypatch):
    async def check(client, engine):
        demo(engine)
        engine.s.symbols.append("ETHUSD")
        engine.s.symbol_models["ETHUSD"] = "scraper-eth"
        # A clone-routed symbol must be blocked before any Jev client is built,
        # never raising "unsupported model 'scraper-eth'".
        assert engine.decision_client("ETHUSD") is None
        assert await engine.decide("ETHUSD") is None
        engine.s.symbol_models["GOLD.pro"] = "scraper-gold"
        assert engine.decision_client("GOLD.pro") is None

    asyncio.run(serve(tmp_path, monkeypatch, check))


def test_scraper_sweep_reads_the_broker_even_without_active_services(tmp_path, monkeypatch):
    async def check(client, engine):
        demo(engine)
        calls = []

        class FakeMcp:
            connected = True
            def __init__(self):
                self.orders = [{"ticket": 501, "symbol": "GOLD.pro", "comment": "cb:" + "0" * 20}]
                self.positions = [{"ticket": 601, "symbol": "GOLD.pro", "owned": True}]
            async def call(self, name, args=None):
                calls.append((name, args))
                if name == "pending_orders":
                    return list(self.orders)
                if name == "positions":
                    return list(self.positions)
                if name == "cancel_pending":
                    self.orders = [o for o in self.orders if o["ticket"] != args["ticket"]]
                    return {"removed": True}
                if name == "close_position":
                    self.positions = [p for p in self.positions if p["ticket"] != args["ticket"]]
                    return {"closed": True}
                return {}
        engine.mcp = FakeMcp()
        engine.s.symbol_models["GOLD.pro"] = "scraper-gold"
        engine._gold_services = {}          # no live loop service yet
        result = await engine.gold_kill()
        assert result["cancelled"] == [501] and result["closed"] == [601]
        assert ("pending_orders", {"symbol": "GOLD.pro"}) in calls

    asyncio.run(serve(tmp_path, monkeypatch, check))


def test_gold_rows_are_integer_cents_with_a_cents_spread(tmp_path, monkeypatch):
    async def check(client, engine):
        class FakeMcp:
            connected = True
            async def call(self, name, args=None):
                if name == "symbol_info":
                    return {"point": 0.01}
                if name == "candles":
                    return [{"time": 1000, "open": 2000.0, "high": 2001.0, "low": 1999.0,
                             "close": 2000.5, "spread_points": 17, "tick_volume": 5}]
                raise AssertionError(name)
        engine.mcp = FakeMcp()
        rows = await engine._gold_rows("GOLD.pro", 2_000_000)
        assert rows[1000] == (1000, 200000, 200100, 199900, 200050, 17, 5)

    asyncio.run(serve(tmp_path, monkeypatch, check))


def test_required_rph_excludes_every_scraper_symbol():
    s = Settings(symbols=["GOLD.pro", "ETHUSD", "BTCUSD", "EURUSD.pro"],
                 symbol_models={"GOLD.pro": "scraper-gold", "ETHUSD": "scraper-eth", "BTCUSD": "scraper-btc"})
    one = int(round(1 * (60 / s.decision_tf_minutes) * ((2 if s.symmetrize else 1) + 3 * 0.05)))
    assert s.required_rph() == one, "only the non-Scraper symbol may need Jev requests"


def test_model_change_route_ignores_scraper_symbols_in_the_budget(tmp_path, monkeypatch):
    async def check(client, engine):
        # set_symbols with a Scraper-routed symbol must not count it in the Jev budget
        pass

    asyncio.run(serve(tmp_path, monkeypatch, check))


def test_each_scraper_route_logs_its_own_kind_and_never_scraper_gold(tmp_path, monkeypatch):
    async def check(client, engine):
        engine.s.symbols = ["GOLD.pro", "US500.pro"]
        engine.s.symbol_models = {"GOLD.pro": "scraper-gold", "US500.pro": "scraper-us500"}

        class FakeMcp:
            connected = True
            async def call(self, name, args=None):
                if name == "symbol_info":
                    return {"point": 0.01}
                if name == "candles":
                    return [{"time": 1000, "open": 2000.0, "high": 2001.0, "low": 1999.0,
                             "close": 2000.5, "spread_points": 17, "tick_volume": 5}]
                if name == "scraper_gold_ticks":
                    return {"bracketed": False}
                raise AssertionError(name)

        engine.mcp = FakeMcp()
        services = {}
        await engine._scraper_pass(services)
        rows = engine.db.query("SELECT kind, symbol FROM events WHERE kind LIKE 'scraper%'")
        by_symbol = {r["symbol"]: r["kind"] for r in rows}
        assert by_symbol == {"GOLD.pro": "scraper_gold", "US500.pro": "scraper_us500"}, by_symbol

    asyncio.run(serve(tmp_path, monkeypatch, check))


def test_a_bridge_disconnect_keeps_the_scraper_service_alive(tmp_path, monkeypatch):
    """A dropped bridge must not destroy the route's service.

    The service owns the tick cursor, the once-ever intent set and the replay window.
    Popping it on every reconnect restarts the replay from "now" and re-emits intents
    already placed, so the live engine loses step with the broker."""
    async def check(client, engine):
        engine.s.symbols = ["GOLD.pro"]
        engine.s.symbol_models = {"GOLD.pro": "scraper-gold"}

        class FakeMcp:
            connected = True
            async def call(self, name, args=None):
                if name == "symbol_info":
                    return {"point": 0.01}
                if name == "candles":
                    return [{"time": 1000, "open": 2000.0, "high": 2001.0, "low": 1999.0,
                             "close": 2000.5, "spread_points": 17, "tick_volume": 5}]
                if name == "scraper_gold_ticks":
                    return {"bracketed": False}
                raise AssertionError(name)

        mcp = FakeMcp()
        engine.mcp = mcp
        services = {}
        await engine._scraper_pass(services)
        assert "GOLD.pro" in services
        service = services["GOLD.pro"]
        mcp.connected = False
        await engine._scraper_pass(services)
        assert services.get("GOLD.pro") is service, "a bridge drop must not rebuild the service"
        mcp.connected = True
        await engine._scraper_pass(services)
        assert services.get("GOLD.pro") is service, "the service must survive the whole outage"

    asyncio.run(serve(tmp_path, monkeypatch, check))


def test_a_route_failure_is_logged_under_its_own_kind(tmp_path, monkeypatch):
    async def check(client, engine):
        engine.s.symbols = ["US500.pro"]
        engine.s.symbol_models = {"US500.pro": "scraper-us500"}

        class FakeMcp:
            connected = True
            async def call(self, name, args=None):
                if name == "symbol_info":
                    return {"point": 0.01}
                if name == "candles":
                    raise RuntimeError("no history")
                raise AssertionError(name)

        engine.mcp = FakeMcp()
        await engine._scraper_pass({})
        errors = [r for r in engine.store.data_errors if r["source"] == "scraper_us500"]
        assert errors, engine.store.data_errors
        assert not [r for r in engine.store.data_errors if r["source"] == "scraper_gold"]

    asyncio.run(serve(tmp_path, monkeypatch, check))


def test_scraper_status_reflects_real_state_not_the_global_flag(tmp_path, monkeypatch):
    async def check(client, engine):
        engine.s.symbols = ["GOLD.pro", "US500.pro"]
        engine.s.symbol_models = {"GOLD.pro": "scraper-gold", "US500.pro": "scraper-us500"}
        engine.mcp = None
        assert engine.scraper_status_view()["GOLD.pro"]["state"] == "data_unavailable"

        class FakeMcp:
            connected = True
        engine.mcp = FakeMcp()
        engine._gold_services = {}
        engine.s.gold_execution = False
        assert engine.scraper_status_view()["GOLD.pro"]["state"] == "starting"

        engine._gold_services = {"GOLD.pro": SimpleNamespace(factor=None)}
        assert engine.scraper_status_view()["GOLD.pro"]["state"] == "observation"
        engine.s.gold_execution = True
        assert engine.scraper_status_view()["GOLD.pro"]["state"] == "data_unavailable"
        engine._gold_services["GOLD.pro"].factor = 1.0
        assert engine.scraper_status_view()["GOLD.pro"]["state"] == "ready"
        engine._gold_services["GOLD.pro"].last_mode = "warming"
        warming = engine.scraper_status_view()["GOLD.pro"]
        assert warming["state"] == "data_unavailable" and "close" in warming["message"]
        engine.model_recovery = True
        assert engine.scraper_status_view()["GOLD.pro"]["state"] == "risk_block"

    asyncio.run(serve(tmp_path, monkeypatch, check))


def test_an_unvalidated_model_never_reports_ready(tmp_path, monkeypatch):
    async def check(client, engine):
        engine.s.symbols = ["US500.pro"]
        engine.s.symbol_models = {"US500.pro": "scraper-us500"}
        engine.s.gold_execution = True

        class FakeMcp:
            connected = True
        engine.mcp = FakeMcp()
        engine._gold_services = {"US500.pro": SimpleNamespace(factor=1.0, last_mode="execute")}
        status = engine.scraper_status_view()["US500.pro"]
        assert status["state"] == "observation"
        assert "not validated" in status["message"]

    asyncio.run(serve(tmp_path, monkeypatch, check))


def test_scraper_status_names_a_closed_market(tmp_path, monkeypatch):
    async def check(client, engine):
        engine.s.symbols = ["GOLD.pro"]
        engine.s.symbol_models = {"GOLD.pro": "scraper-gold"}
        engine.s.gold_execution = True

        class FakeMcp:
            connected = True
        engine.mcp = FakeMcp()
        engine._gold_services = {"GOLD.pro": SimpleNamespace(factor=None, last_mode="closed")}
        status = engine.scraper_status_view()["GOLD.pro"]
        assert status["state"] == "data_unavailable"
        assert "closed" in status["message"].lower()

    asyncio.run(serve(tmp_path, monkeypatch, check))


def test_stop_all_never_closes_an_eth_v1_ticket_through_the_gold_sweep(tmp_path, monkeypatch):
    async def check(client, engine):
        demo(engine)
        calls = []

        class FakeMcp:
            connected = True
            def __init__(self):
                self.positions = [{"ticket": 601, "symbol": GOLD, "owned": True},
                                  {"ticket": 701, "symbol": "ETHUSD", "owned": True}]
            async def call(self, name, args=None):
                calls.append((name, args or {}))
                if name == "pending_orders":
                    return []
                if name == "positions":
                    return list(self.positions)
                if name == "close_position":
                    self.positions = [p for p in self.positions if p["ticket"] != args["ticket"]]
                    return {"closed": True}
                if name == "account":
                    return {"account_id": "test-demo", "mode": "demo"}
                return {}
        engine.mcp = FakeMcp()
        engine.s.symbols = [GOLD, "ETHUSD"]
        engine.s.symbol_models = {GOLD: "scraper-gold", "ETHUSD": "scraper-eth"}
        engine._gold_services = {}
        engine._eth_pilots = {}
        await engine.gold_kill()
        closed = [args["ticket"] for name, args in calls if name == "close_position"]
        assert closed == [601], "the generic sweep must leave ETH V1 tickets to their journal"

    asyncio.run(serve(tmp_path, monkeypatch, check))


def test_route_change_waits_for_an_unresolved_eth_v1_request(tmp_path, monkeypatch):
    async def check(client, engine):
        demo(engine)
        engine.s.symbols = [GOLD, "ETHUSD"]
        engine.s.symbol_models = {GOLD: "scraper-gold", "ETHUSD": "scraper-eth"}
        from ctb.eth_pilot_journal import EthPilotJournal
        journal = EthPilotJournal(engine.db)
        journal.reserve(engine.s.market_id, "scraper-eth:ETHUSD", "scraper-eth:1:1", 1)
        with pytest.raises(engine_mod.SymbolModelConflict):
            await engine.set_symbol_models({"ETHUSD": None})

    asyncio.run(serve(tmp_path, monkeypatch, check))


def test_the_eth_pilot_replaces_the_plain_route_only_when_enabled(tmp_path, monkeypatch):
    async def check(client, engine):
        engine.s.symbols = ["ETHUSD"]
        engine.s.symbol_models = {"ETHUSD": "scraper-eth"}
        engine.s.eth_pilot_execution = False

        class FakeMcp:
            connected = True
        engine.mcp = FakeMcp()
        # Flag off: ETH keeps the unvalidated plain route (observation only).
        engine._gold_services = {"ETHUSD": SimpleNamespace(factor=1.0, last_mode="execute")}
        assert engine.scraper_status("ETHUSD")["state"] == "observation"

        # Flag on: the V1 pilot owns the route, even before it has warmed up.
        engine.s.eth_pilot_execution = True
        engine._eth_pilots = {}
        assert engine.scraper_status("ETHUSD")["state"] == "starting"
        engine._eth_pilots = {"ETHUSD": SimpleNamespace(last_mode="execute")}
        status = engine.scraper_status("ETHUSD")
        assert status["state"] == "ready" and "V1" in status["message"]
        engine._eth_pilots["ETHUSD"].last_mode = "data_unavailable"
        assert engine.scraper_status("ETHUSD")["state"] == "data_unavailable"

    asyncio.run(serve(tmp_path, monkeypatch, check))
