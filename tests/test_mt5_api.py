import asyncio
from types import SimpleNamespace as NS

from test_openrouter_api import serve


def test_mt5_metadata_and_retired_venue_cannot_write_or_save_credentials(tmp_path, monkeypatch):
    async def check(client, engine):
        status = await (await client.get("/api/mt5")).json()
        assert status["connected"] is False and status["read_only"]
        assert "error" in status
        for path, body in [("/api/keys/bybit", {"api_key": "never-save", "api_secret": "secret"}),
                           ("/api/config", {"venue": "demo"})]:
            resp = await client.post(path, json=body)
            assert resp.status in (400, 409, 410)
        assert not (tmp_path / ".env").exists()
        assert engine.s.venue == "mt5"
    asyncio.run(serve(tmp_path, monkeypatch, check))


def test_exact_broker_symbols_and_unavailable_market_data(tmp_path, monkeypatch):
    async def check(client, engine):
        class MCP:
            connected = True
            error = None
            tools = {"symbols", "account"}
            async def call(self, name, args=None):
                assert name == "symbols"
                return [{"symbol": "EURUSD.pro", "trade_mode": 4, "description": "Euro Dollar"}]
        engine.mcp = MCP()
        st = engine.store["EURUSD.pro"]
        st.source = "mt5"
        m = await (await client.get("/api/market/EURUSD.pro")).json()
        assert m["volume_unit"] == "ticks"
        for kind in ("book", "flow", "liquidations"):
            assert m[kind]["available"] is False
        universe = await (await client.get("/api/universe")).json()
        assert universe["candidates"][0]["symbol"] == "EURUSD.pro"
        resp = await client.post("/api/symbols", json={"symbols": ["EURUSD.PRO"]})
        assert resp.status == 400
        assert not (tmp_path / ".env").exists()
    asyncio.run(serve(tmp_path, monkeypatch, check))


def test_clock_skew_and_stale_market_are_visible_in_monitor(tmp_path, monkeypatch):
    async def check(client, engine):
        st = engine.store["EURUSD.pro"]
        st.ticker = {"lastPrice": 1.1, "bid1Price": 1.0999, "ask1Price": 1.1001,
                     "quote_stale": True, "quote_age_s": -3599}
        mon = await (await client.get("/api/monitor")).json()
        row = mon["rows"][0]
        assert row["quote_stale"] is True
        assert row["quote_age_s"] == -3599
    asyncio.run(serve(tmp_path, monkeypatch, check))


def test_auto_trade_cannot_clear_safety_halts(tmp_path, monkeypatch):
    async def check(client, engine):
        async def sync(): pass
        engine.executor = NS(sync=sync, execution_blocker=lambda: "unresolved broker order", halted_reason="uncertain")
        resp = await client.post("/api/trading", json={"enabled": True, "clear_halt": True})
        assert resp.status == 409
        assert not engine.s.trading_enabled
        assert engine.executor.halted_reason == "uncertain"
    asyncio.run(serve(tmp_path, monkeypatch, check))


def test_live_history_and_monitor_do_not_mix_account_sources(tmp_path, monkeypatch):
    async def check(client, engine):
        for source in ("mt5:test", "mt5:other", None):
            engine.db.insert("decisions", {"ts": 1, "symbol": "EURUSD.pro", "model_provider": "openrouter",
                                           "model_id": engine.s.model_id, "market_id": source, "action": source,
                                           "decision_json": {}, "request_bytes": 10})
        rows = await (await client.get("/api/decisions")).json()
        assert len(rows) == 1 and rows[0]["market_id"] == "mt5:test"
        mon = await (await client.get("/api/monitor")).json()
        assert mon["rows"][0]["decision"]["action"] == "mt5:test"
        m = await (await client.get("/api/metrics")).json()
        assert m["ops"]["requests"] == 1
    asyncio.run(serve(tmp_path, monkeypatch, check))


def test_mt5_configuration_does_not_offer_or_accept_unsupported_execution(tmp_path, monkeypatch):
    async def check(client, engine):
        cfg = await (await client.get("/api/config")).json()
        names = {f["k"] for f in cfg["fields"]}
        assert {"venue", "exit_mode", "max_notional_usdt", "cost_realism", "max_leverage"}.isdisjoint(names)
        assert "mt5_commission_bp" in names
        for body in ({"entry_mode": "maker"}, {"direction_source": "flow"}, {"be_trigger_r": 1}):
            resp = await client.post("/api/strategy", json=body)
            assert resp.status == 409
    asyncio.run(serve(tmp_path, monkeypatch, check))


def test_old_execution_smoke_is_retired_without_network():
    import subprocess
    import sys
    result = subprocess.run([sys.executable, "scripts/testnet_smoke.py"], capture_output=True, text=True, timeout=5)
    assert result.returncode != 0
    assert "retired" in result.stderr.lower()


def test_runs_and_export_keep_broker_currency_and_historical_source(tmp_path, monkeypatch):
    from ctb import runs
    async def check(client, engine):
        engine.s.account_currency = "EUR"
        engine.run = runs.start(engine.db, engine.s)
        decision_id = engine.db.insert("decisions", {"ts": 1, "symbol": "EURUSD.pro", "model_provider": "openrouter",
            "model_id": engine.s.model_id, "market_id": engine.s.market_id, "run_id": engine.run["id"], "request_bytes": 10})
        engine.db.insert("trades", {"symbol": "EURUSD.pro", "side": "long", "status": "closed", "realized_pnl": 10,
            "fees": 1, "ev_r": .2, "currency": "EUR", "venue": "mt5", "market_id": engine.s.market_id,
            "run_id": engine.run["id"], "decision_id": decision_id})
        results = await (await client.get("/api/runs")).json()
        current = next(r for r in results["runs"] if r["id"] == engine.run["id"])
        assert current["currency"] == "EUR"
        report = await (await client.get("/api/report")).text()
        assert "EUR" in report and "MT5" in report
        prose = report.split("## Raw metrics")[0]
        assert "Bybit" not in prose and "USDT" not in prose and "testnet" not in prose.lower()
        historical = runs.start(engine.db, engine.s)
        engine.db.update("runs", historical["id"], {"config_json": {"venue": "demo", "symbols": ["OLDUSDT"],
            "decision_tf": "5", "model_provider": "openrouter", "model_id": engine.s.model_id}})
        report = await (await client.get(f"/api/report?run={historical['id']}")).text()
        assert "OLDUSDT" in report and "Bybit" in report
        assert "EURUSD.pro" not in report
    asyncio.run(serve(tmp_path, monkeypatch, check))
