import asyncio
from types import SimpleNamespace as NS

from ctb.market.store import Bar, SymbolState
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


def test_mt5_market_map_uses_exact_24h_closed_bar_returns_in_watchlist_order(tmp_path, monkeypatch):
    from ctb import server

    end = 1795700400
    now = end + 20
    # The bar's timestamp describes its opening, not its closing.
    def candle(close_time, price, *, closed=True, end_t=None):
        return Bar((close_time - 300)*1000, price, price, price, price, 900, None, closed, end_t)

    async def check(client, engine):
        monkeypatch.setattr(server, "time", NS(time=lambda: now))
        anchor = end - 86400
        fixture = {
            "EURUSD.pro": [candle(anchor, 100), candle(end, 102), candle(end+300, 120, closed=False)],
            "GOLD.pro": [candle(anchor, 200), candle(end, 196), candle(end+300, 250)],
            "GBPJPY.pro": [candle(anchor, 100), candle(end, 100)],
            "BTCUSD": [candle(anchor-300, 100), candle(end, 110)],  # missing exact anchor
            "DE30.pro": [candle(anchor-600, 100), candle(end-600, 110)],  # 620s-old last close
            "SILVER.pro": [candle(anchor, 0), candle(end, 110)],  # invalid denominator
            "ADAUSD": [],
            "XPTEST.pro": [candle(anchor-3600, 100, end_t=anchor*1000), candle(end, 105)],
        }
        engine.s.symbols[:] = fixture
        for symbol, bars in fixture.items():
            engine.store.state[symbol] = SymbolState(symbol, source="mt5")
            engine.store[symbol].bars["5"] = bars
        engine.store.context["universe"] = [{"symbol": "OLDUSDT", "turnover24h": 123}]

        expected = [("EURUSD.pro", 2.0), ("GOLD.pro", -2.0), ("GBPJPY.pro", 0.0),
                    ("BTCUSD", None), ("DE30.pro", None), ("SILVER.pro", None), ("ADAUSD", None), ("XPTEST.pro", 5.0)]
        monitor = await (await client.get("/api/monitor")).json()
        full = await (await client.get("/api/market-map?n=0")).json()
        subset = await (await client.get("/api/market-map?n=2")).json()
        rows = monitor["universe"]
        assert [r["symbol"] for r in rows] == list(fixture)
        assert [(r["symbol"], r["pct24h"]) for r in rows] == expected
        assert [r["as_of"] for r in rows] == [end, end, end, None, None, None, None, end]
        assert all("turnover24h" not in r for r in rows)
        assert full["total"] == subset["total"] == len(expected)
        assert full["universe"] == rows and subset["universe"] == rows[:2]
    asyncio.run(serve(tmp_path, monkeypatch, check))


def test_mt5_activity_uses_only_recent_contiguous_closed_broker_bars(tmp_path, monkeypatch):
    from ctb import server

    end = 1795700400
    def candle(ts, price=100, ticks=20, spread=4, closed=True):
        return Bar((ts-60)*1000, price, price, price, price, ticks, None, closed=closed,
                   end_t=ts*1000, spread_points=spread)

    async def check(client, engine):
        monkeypatch.setattr(server, "time", NS(time=lambda: end+10))
        prior = [candle(end - i*60) for i in range(20, 0, -1)]
        fixtures = {
            "EURUSD.pro": ("mt5", [*prior, candle(end, 100.1, 50, 7), candle(end+60, 102, 80, 12, closed=False)]),
            "GOLD.pro": ("mt5", [*prior, candle(end, 99.9, 20, 0), candle(end+60, 101, 80, 7)]),
            "SILVER.pro": ("mt5", [*prior[:-1], candle(end, 101, 60, 9)]),
            "ADAUSD": ("mt5", [*prior[:10], *prior[11:], candle(end, 100, 50, 4)]),
            "GB100.pro": ("mt5", [candle(end-3660), candle(end-3600, 101, 60, 9)]),
            "GBPJPY.pro": ("mt5", [*(candle(end-i*60, ticks=0, spread=0) for i in range(20, 0, -1)), candle(end, 100, 20, 6)]),
            "OLDUSDT": ("bybit", [*prior, candle(end, 102, 70, 14)]),
        }
        engine.s.symbols[:] = fixtures
        for sym, (source, bars) in fixtures.items():
            state = engine.store.state[sym] = SymbolState(sym, source=source)
            state.bars["1"] = bars
        engine.store["EURUSD.pro"].liquidations.append((end*1000, "Buy", 10000))
        monitor = await (await client.get("/api/monitor")).json()
        assert monitor["tape"] == []
        activity = monitor["activity"]
        assert activity["source"] == "mt5" and activity["window_min"] == 60
        assert activity["available"] is True
        items = {(e["symbol"], e["kind"]): e for e in activity["events"]}
        assert len(items) == len(activity["events"]) == 4
        assert items["EURUSD.pro", "price_move"]["value"] == 10.0
        assert items["GOLD.pro", "price_move"]["value"] == -10.0
        assert items["EURUSD.pro", "spread_widening"]["value"] == 7
        assert items["EURUSD.pro", "spread_widening"]["baseline"] == 4
        assert items["EURUSD.pro", "tick_spike"]["value"] == 50
        assert items["EURUSD.pro", "tick_spike"]["baseline"] == 20
        assert all(e["ts"] == end and "notional" not in e for e in items.values())

        engine.s.symbols[:] = ["EURUSD.pro"]
        engine.store["EURUSD.pro"].bars["1"] = prior
        quiet = (await (await client.get("/api/monitor")).json())["activity"]
        assert quiet["available"] is True and quiet["events"] == []
        engine.store["EURUSD.pro"].bars["1"] = [candle(end)]
        missing = (await (await client.get("/api/monitor")).json())["activity"]
        assert missing["available"] is False and missing["events"] == []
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


def test_order_book_uses_a_separate_read_only_client_and_never_feeds_model_book(tmp_path, monkeypatch):
    from ctb.market import mt5_depth

    async def check(client, engine):
        account = {"mode": "demo", "account_id": "Broker-Demo:42", "server": "Broker-Demo", "read_only": True}
        RPC = []

        class DisplayClient:
            connected = False
            tools = {"account", "market_depth", "release_depth"}
            def __init__(self, command, args, allow_trading, **kwargs):
                assert not allow_trading
            async def start(self):
                self.connected = True
            async def stop(self):
                self.connected = False
            async def call(self, name, args=None, **kwargs):
                RPC.append(name)
                if name == "account":
                    return account
                if name == "release_depth":
                    return {"released": True}
                assert name == "market_depth" and args == {"symbol": "EURUSD.pro"}
                return {"symbol": "EURUSD.pro", "available": True,
                        "bids": [[1.099, 100000]], "asks": [[1.100, 200000]],
                        "size_unit": "broker", "sampled_at": 1795700400}

        monkeypatch.setattr(mt5_depth, "Mt5McpClient", DisplayClient)
        engine.mcp = NS(connected=True)  # deliberately no API for native tool calls
        engine.store.context["broker_account"] = account
        assert (await client.get("/api/order-book/UNKNOWN")).status == 404
        assert RPC == []
        response = await client.get("/api/order-book/EURUSD.pro")
        assert response.status == 200
        book = await response.json()
        assert book["available"] and book["bids"] == [[1.099, 100000]]
        assert book["market_id"] == "mt5:test" and book["broker"] == "Broker-Demo"
        market = await (await client.get("/api/market/EURUSD.pro")).json()
        assert market["book"]["available"] is False
        assert engine.store["EURUSD.pro"].bids == engine.store["EURUSD.pro"].asks == []
        assert RPC == ["account", "market_depth"]
        engine.store.context["broker_account"] = {**account, "account_id": "Broker-Demo:99"}
        mismatched = await (await client.get("/api/order-book/EURUSD.pro")).json()
        assert not mismatched["available"] and mismatched["asks"] == []
        assert RPC == ["account", "market_depth", "release_depth", "account", "release_depth"]
        engine.mcp.connected = False
        fallback = await (await client.get("/api/order-book/EURUSD.pro")).json()
        assert not fallback["available"] and not fallback["bids"]
        assert RPC == ["account", "market_depth", "release_depth", "account", "release_depth"]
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
