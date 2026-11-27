"""HTTP regressions for the audit; isolated store/database, never a live broker."""
import asyncio
import json

import pytest

from ctb.market.store import Bar, SymbolState
from test_openrouter_api import serve


def test_markets_and_market_api_share_the_exact_map_return(tmp_path, monkeypatch):
    from ctb import server
    from types import SimpleNamespace

    end = 1795700400
    monkeypatch.setattr(server, "time", SimpleNamespace(time=lambda: end + 10))
    async def check(client, engine):
        st = engine.store["EURUSD.pro"]
        st.source = "mt5"
        st.ticker = {"price24hPcnt": 999, "quote_stale": False, "lastPrice": 100}
        st.bars["5"] = [Bar((t-300)*1000, c, c, c, c, 1, None)
                        for t, c in [(end-86400, 100), (end, 102)]]
        mon = await (await client.get("/api/monitor")).json()
        market = await (await client.get("/api/market/EURUSD.pro")).json()
        assert mon["rows"][0]["pct24h"] == mon["universe"][0]["pct24h"] == 2.0
        assert market["pct24h"] == 2.0
        st.bars["5"] = []
        mon = await (await client.get("/api/monitor")).json()
        assert mon["rows"][0]["pct24h"] is None
    asyncio.run(serve(tmp_path, monkeypatch, check))


@pytest.mark.parametrize("invalid", [0, float("nan"), float("inf"), -2])
def test_relative_performance_omits_bad_prices_without_crashing(tmp_path, monkeypatch, invalid):
    async def check(client, engine):
        engine.s.symbols[:] = ["A", "B", "C"]
        for symbol, start, price in [("A", 0, 100), ("B", 3, 200), ("C", 3, invalid)]:
            state = engine.store.state[symbol] = SymbolState(symbol, source="mt5")
            state.bars["5"] = [Bar((1795700400+i*300)*1000, 1, 1, 1, price, 1, None)
                               for i in range(start, start+2)]
        response = await client.get("/api/perf")
        assert response.status == 200
        perf = await response.json()
        assert perf == {"B": [[1795701300, 0.0], [1795701600, 0.0]]}
    asyncio.run(serve(tmp_path, monkeypatch, check))


def test_relative_performance_uses_common_timestamps_for_gapped_series(tmp_path, monkeypatch):
    async def check(client, engine):
        engine.s.symbols[:] = ["A", "B"]
        for sym, points in [("A", [(0, 100), (2, 110)]), ("B", [(1, 100), (2, 105)])]:
            state = engine.store.state[sym] = SymbolState(sym, source="mt5")
            state.bars["5"] = [Bar((1795700400+i*300)*1000, c, c, c, c, 1, None) for i,c in points]
        response = await client.get("/api/perf")
        assert response.status == 200
        perf = await response.json()
        assert perf == {"A": [[1795701000, 0.0]], "B": [[1795701000, 0.0]]}
    asyncio.run(serve(tmp_path, monkeypatch, check))


@pytest.mark.parametrize("probe", [False, True])
def test_manual_route_forbids_execution_even_if_body_requests_it(tmp_path, monkeypatch, probe):
    async def check(client, engine):
        seen = []
        async def decide(symbol, **kw):
            seen.append((symbol, kw))
            return None
        monkeypatch.setattr(engine, "decide", decide)
        response = await client.post("/api/decide", json={"symbol": "EURUSD.pro", "probe": probe, "execute": True})
        assert response.status == 200
        assert seen == [("EURUSD.pro", {"force_probe": probe, "execute": False})]
    asyncio.run(serve(tmp_path, monkeypatch, check))


@pytest.mark.parametrize("age,connected", [(3600, True), (0.1, False), (-3600, True)])
def test_quote_freshness_is_derived_from_timestamp_and_connection(tmp_path, monkeypatch, age, connected):
    from ctb import server
    from types import SimpleNamespace
    now = 1795700400
    monkeypatch.setattr(server, "time", SimpleNamespace(time=lambda: now))
    async def check(client, engine):
        state = engine.store["EURUSD.pro"]
        state.source = "mt5"
        state.last_update = now - age
        state.ticker = {"lastPrice": 1.1, "quote_stale": False, "quote_age_s": 0.1}
        engine.mcp = SimpleNamespace(connected=connected)
        engine.store.ws_connected = connected
        mon = await (await client.get("/api/monitor")).json()
        market = await (await client.get("/api/market/EURUSD.pro")).json()
        assert mon["rows"][0]["quote_stale"] is True
        assert mon["rows"][0]["quote_age_s"] == pytest.approx(age)
        assert market["ticker"]["quote_stale"] is True
        assert market["ticker"]["quote_time_s"] == state.last_update
    asyncio.run(serve(tmp_path, monkeypatch, check))


def test_legacy_unknown_fill_counts_do_not_become_zero_measurements():
    from ctb.evaluation.metrics import execution_quality
    unknown = {"qty": .1, "exit_fills": None, "r_mult": None}
    assert execution_quality([unknown])["multi_fill_exits"] is None
    some = execution_quality([unknown, {**unknown, "exit_fills": 2}])
    assert some["multi_fill_exits"] == 1
    assert some["exit_fill_count_measured"] == 1 and some["exit_fill_count_total"] == 2
    measured_zero = execution_quality([{**unknown, "exit_fills": 1}])
    assert measured_zero["multi_fill_exits"] == 0
