import asyncio
import math

import pytest
from aiohttp import web
from aiohttp.test_utils import TestClient, TestServer

from ctb.market.store import Bar, SymbolState
from ctb.smc.journal import SmcJournal
from ctb.smc.narrate import NarrationUnavailable
from ctb.smc.routes import register_smc_routes
from ctb.smc.service import SmcService
from ctb.smc.tracker import step

T0 = 1_800_000_000
FIRST_CLOSE = T0 + 260 * 900


def _bars(n, step_s, seed=100.0):
    out = []
    for i in range(n):
        base = seed + 8 * math.sin(i / 7) + 3 * math.sin(i / 2.3) + i * 0.01
        o, c = base, base + math.sin(i * 1.7)
        out.append(Bar((T0 + i * step_s) * 1000, o, max(o, c) + 0.4, min(o, c) - 0.4, c, 1.0, None))
    return out


class Store:
    """Raises on any attribute other than the market-state API."""

    def __init__(self, n15=260, n240=700):
        self.ws_connected = True
        st = SymbolState("XAUUSD")
        st.bars["15"], st.bars["240"] = _bars(n15, 900), _bars(n240, 14400)
        px = st.bars["15"][-1].c
        st.ticker = {"lastPrice": px, "bid1Price": px, "ask1Price": px + 0.02, "quote_stale": False}
        st.instrument = {"digits": 2, "point": 0.01}
        st.last_update = T0 + 260 * 900
        self.state = {"XAUUSD": st}

    def __getitem__(self, symbol):
        return self.state[symbol]

    def __getattr__(self, name):
        raise AssertionError(f"unexpected store attribute {name}")


class Narrator:
    def __init__(self, gate=None, fail=False, texts=None):
        self.gate, self.fail, self.calls, self.texts = gate, fail, 0, texts

    async def narrate(self, result):
        self.calls += 1
        if self.gate:
            await self.gate.wait()
        if self.fail:
            raise NarrationUnavailable("x")
        if self.texts is not None:
            return self.texts
        return {"setupName": "S", "headline": f"H-{result['id']}", "insights": ["i"],
                "recommendationDetail": "d",
                "marketStatus": {"title": "t", "headline": "h", "detail": "d", "waitingFor": "w"}}


def make(tmp_path, narrator=None, store=None, now=T0 + 260 * 900):
    svc = SmcService(store or Store(), SmcJournal(tmp_path / "smc.db"), narrator, clock=lambda: now)
    app = web.Application()
    register_smc_routes(app, lambda: svc)
    return svc, app


def run(coro):
    return asyncio.run(coro)


async def settle(svc):
    await asyncio.gather(*list(svc._tasks), return_exceptions=True)


@pytest.mark.parametrize("commission,stale,expected", [(0., False, True), (None, False, False), (.0, True, False)])
@pytest.mark.parametrize("symbol,path", [("GBPCHF.pro", r"PRO\FX\GBPCHF.pro"),
                         ("GOLD.pro", r"PRO\Noble\GOLD.pro"), ("SILVER.pro", r"PRO\Noble\SILVER.pro"),
                         ("OILWTI.pro", "")])
def test_watchlist_projection_needs_current_costs_in_service(tmp_path, monkeypatch, commission, stale, expected, symbol, path):
    from dataclasses import replace
    from ctb.smc import engine
    from tests.test_smc_plan import sell_scenario

    real_stage = engine.stage
    monkeypatch.setattr(engine, "stage", lambda ctx: real_stage(replace(
        sell_scenario("awaiting_retrace"), entry_costs=ctx.entry_costs)))

    async def go():
        store = Store()
        st = store.state.pop("XAUUSD")
        store.state[symbol] = st
        st.instrument = {"digits": 2, "point": .01, "trade_tick_size": .01, "path": path}
        st.ticker.update(bid1Price=95.49, ask1Price=95.51, lastPrice=95.50, quote_stale=stale)
        svc = SmcService(store, SmcJournal(tmp_path / "smc.db"), None, clock=lambda: FIRST_CLOSE,
                         commission_bp=lambda: commission)
        try:
            result = await svc.analyze(symbol, "15")
            assert result["marketStatus"]["stage"] == "awaiting_retrace"
            assert result["plan"] is None
            assert (result["plannedLevels"] is not None) is expected
            assert result.get("riskRewardBasis") == ("tp1_net" if expected else None)
        finally:
            await svc.close()
    run(go())


@pytest.mark.parametrize("category", ["FX", "Noble"])
def test_manual_stale_analysis_does_not_invalidate_a_working_limit(tmp_path, monkeypatch, category):
    from dataclasses import replace
    from ctb.smc import engine
    from tests.test_smc_plan import sell_scenario

    real_stage = engine.stage
    monkeypatch.setattr(engine, "stage", lambda ctx: real_stage(replace(
        sell_scenario("awaiting_retrace"), entry_costs=ctx.entry_costs)))

    async def go():
        store = Store()
        st = store.state.pop("XAUUSD")
        symbol = "GBPCHF.pro" if category == "FX" else "GOLD.pro"
        store.state[symbol] = st
        st.instrument = {"digits": 2, "point": .01, "trade_tick_size": .01, "path": f"PRO\\{category}\\{symbol}"}
        st.ticker.update(bid1Price=95.49, ask1Price=95.51, lastPrice=95.50)
        journal = SmcJournal(tmp_path / "smc.db")
        confirmed = []

        async def submit(intent):
            confirmed.append(intent)
            assert journal.reserve_exunu(intent)
            assert journal.update_exunu(intent.request_id, "submitted", ticket=83)

        svc = SmcService(store, journal, None, clock=lambda: FIRST_CLOSE, commission_bp=lambda: 0.,
                         trade_market=lambda: "mt5:demo", on_trade_intent=submit)
        try:
            await svc.on_bar_close(symbol, "15", FIRST_CLOSE * 1000)
            await settle(svc)
            (intent,) = confirmed
            st.ticker.update(quote_stale=True)
            result = await svc.analyze(symbol, "15")
            assert svc.current_intent(intent)
            assert svc.execution_status(result, "mt5:demo")["ticket"] == 83
            assert confirmed == [intent]
        finally:
            await svc.close()
    run(go())


def test_analyze_returns_record_then_narration_applies(tmp_path):
    async def go():
        svc, app = make(tmp_path, Narrator())
        async with TestClient(TestServer(app)) as c:
            r = await c.post("/api/smc/analyze", json={"symbol": "XAUUSD", "tf": "15"})
            assert r.status == 200
            rec = await r.json()
            assert rec["narration"] == "pending" and rec["symbol"] == "XAUUSD"
            await settle(svc)
            got = await (await c.get("/api/smc/XAUUSD")).json()
            assert set(got) == {"symbol", "tf", "result", "narration", "plan", "updatedAt", "execution"}
            assert got["execution"] is None
            res = got["result"]
            assert got["narration"] == "done" and res["headlineFrom"] == "model"
            assert res["marketStatus"]["headlineFrom"] == "model"
            assert res["headline"] == f"H-{rec['result']['id']}"
            assert not {"plan", "narration", "updatedAt"} & set(res)
            assert got["tf"] == "15" and res["id"] == rec["result"]["id"]
            assert rec["tf"] == "15" and rec["result"]["symbol"] == "XAUUSD"
        await svc.close()
    run(go())


@pytest.mark.parametrize("legacy", [False, True])
def test_order_status_belongs_to_the_plan_and_account_after_a_carried_close(tmp_path, monkeypatch, legacy):
    from ctb.smc import engine
    from ctb.smc.execution import ExunuIntent
    from tests.test_smc_plan import sell_scenario

    real_stage = engine.stage
    monkeypatch.setattr(engine, "stage", lambda _: real_stage(sell_scenario("ready")))

    async def go():
        now = [FIRST_CLOSE]
        store = Store()
        market = ["mt5:test"]
        path = tmp_path / "smc.db"
        async def submit(_):
            pass
        async def attach():
            svc = SmcService(store, SmcJournal(path), None, clock=lambda: now[0],
                             trade_market=lambda: market[0], on_trade_intent=submit)
            app = web.Application()
            register_smc_routes(app, lambda: svc, market_id=lambda: market[0])
            return svc, app

        svc, _ = await attach()
        await svc.on_bar_close("XAUUSD", "15", now[0] * 1000)
        await settle(svc)
        first = svc.get("XAUUSD")
        if legacy:
            first.pop("_planCloseMs", None)
            first.pop("_entryOrder", None)
            with svc.journal.conn:
                svc.journal.conn.execute("UPDATE smc_history SET record_json=json_remove(record_json,'$._planCloseMs','$._entryOrder')")
        p = first["plan"]
        intent = ExunuIntent(market[0], "XAUUSD", now[0] * 1000, "SELL", p["entry"], p["stopLoss"], p["takeProfit1"])
        assert svc.journal.reserve_exunu(intent)
        assert svc.journal.update_exunu(intent.request_id, "not_submitted", reason="Entry already reached")
        now[0] += 900
        store["XAUUSD"].last_update = now[0]
        store["XAUUSD"].bars["15"] = _bars(261, 900)
        await svc.on_bar_close("XAUUSD", "15", now[0] * 1000)
        await svc.close()

        svc, app = await attach()
        try:
            async with TestClient(TestServer(app)) as c:
                got = await (await c.get("/api/smc/XAUUSD")).json()
                assert got["plan"]["issuedAt"] == p["issuedAt"]
                assert got["execution"] == {"status": "not_submitted", "ticket": None, "reason": "Entry already reached"}
                assert "_planCloseMs" not in got["result"]
                market[0] = "mt5:other"
                assert (await (await c.get("/api/smc/XAUUSD")).json())["execution"] is None
        finally:
            await svc.close()
    run(go())


def test_new_manual_plan_does_not_inherit_a_prior_order_with_identical_levels(tmp_path, monkeypatch):
    from ctb.smc import engine
    from ctb.smc.execution import ExunuIntent
    from tests.test_smc_plan import sell_scenario

    real_stage = engine.stage
    monkeypatch.setattr(engine, "stage", lambda _: real_stage(sell_scenario("ready")))

    async def go():
        now = [FIRST_CLOSE]
        svc, _ = make(tmp_path)
        svc.clock = lambda: now[0]
        app = web.Application()
        register_smc_routes(app, lambda: svc, market_id=lambda: "mt5:test")
        try:
            await svc.on_bar_close("XAUUSD", "15", now[0] * 1000)
            p = svc.get("XAUUSD")["plan"]
            intent = ExunuIntent("mt5:test", "XAUUSD", now[0] * 1000, "SELL", p["entry"], p["stopLoss"], p["takeProfit1"])
            assert svc.journal.reserve_exunu(intent)
            assert svc.journal.update_exunu(intent.request_id, "filled", ticket=42)
            svc.clear("XAUUSD")
            now[0] += 1
            async with TestClient(TestServer(app)) as c:
                got = await (await c.post("/api/smc/analyze", json={"symbol": "XAUUSD", "tf": "15"})).json()
                assert got["plan"]["entry"] == p["entry"]
                assert got["execution"] is None
        finally:
            await svc.close()
    run(go())


def test_narration_failure_marks_fallback(tmp_path):
    async def go():
        svc, _ = make(tmp_path, Narrator(fail=True))
        await svc.analyze("XAUUSD", "15")
        await settle(svc)
        assert svc.get("XAUUSD")["narration"] == "fallback"
        await svc.close()
    run(go())


def test_unsupported_tf_409(tmp_path):
    async def go():
        _, app = make(tmp_path)
        async with TestClient(TestServer(app)) as c:
            r = await c.post("/api/smc/analyze", json={"symbol": "XAUUSD", "tf": "5"})
            assert r.status == 409
            assert (await r.json())["error"] == "Available on 15m, 1H and 4H"
    run(go())


def test_insufficient_bars_409_message(tmp_path):
    async def go():
        _, app = make(tmp_path, store=Store(n15=10))
        async with TestClient(TestServer(app)) as c:
            r = await c.post("/api/smc/analyze", json={"symbol": "XAUUSD", "tf": "15"})
            assert r.status == 409
            assert (await r.json())["error"] == "Not enough bars yet (need 200 on chart, 100 on HTF)"
            assert (await c.get("/api/smc/XAUUSD")).status == 404
    run(go())


def test_unknown_symbol_404_bad_body_400_no_service_503(tmp_path):
    async def go():
        _, app = make(tmp_path)
        async with TestClient(TestServer(app)) as c:
            assert (await c.post("/api/smc/analyze", json={"symbol": "NOPE", "tf": "15"})).status == 404
            assert (await c.post("/api/smc/analyze", data="{bad")).status == 400
            assert (await c.post("/api/smc/analyze", json={"symbol": "XAUUSD"})).status == 400
            assert (await c.get("/api/smc/NOPE")).status == 404
        bare = web.Application()
        register_smc_routes(bare, lambda: None)
        async with TestClient(TestServer(bare)) as c:
            assert (await c.post("/api/smc/analyze", json={"symbol": "X", "tf": "15"})).status == 503
            assert (await c.get("/api/smc/X")).status == 503
    run(go())


def test_stale_narration_ignored_after_rerun(tmp_path):
    async def go():
        gate = asyncio.Event()
        svc, _ = make(tmp_path, Narrator(gate))
        first = await svc.analyze("XAUUSD", "15")
        second = await svc.analyze("XAUUSD", "15")
        assert first["id"] != second["id"]
        gate.set()
        await settle(svc)
        rec = svc.get("XAUUSD")
        assert rec["id"] == second["id"] and rec["headline"] == f"H-{second['id']}"
        await svc.close()
    run(go())


def test_stale_narration_ignored_after_clear(tmp_path):
    async def go():
        gate = asyncio.Event()
        svc, _ = make(tmp_path, Narrator(gate))
        await svc.analyze("XAUUSD", "15")
        svc.clear("XAUUSD")
        gate.set()
        await settle(svc)
        assert svc.get("XAUUSD") is None
        await svc.close()
    run(go())


def test_bar_close_keeps_running_plan_levels(tmp_path):
    async def go():
        svc, _ = make(tmp_path)
        rec = await svc.analyze("XAUUSD", "15")
        levels = [{"kind": "entry", "price": 1.5, "label": "Entry"}]
        rec["levels"] = levels
        rec["entryZone"] = {"top": 2, "bottom": 1}
        rec["plan"] = {"state": "running", "direction": "BUY", "entry": 1.5, "stopLoss": 1.0,
                       "takeProfit1": 3.0, "takeProfit2": 4.0, "pips": 0.0}
        await svc.on_bar_close("XAUUSD", "15", FIRST_CLOSE * 1000)
        after = svc.get("XAUUSD")
        assert after["levels"] == levels and after["plan"]["state"] == "running"
        assert after["entryZone"] == {"top": 2, "bottom": 1}
        await svc.on_bar_close("XAUUSD", "60", T0 * 1000)  # other tf: ignored
        await svc.on_bar_close("OTHER", "15", T0 * 1000)
        await svc.close()
    run(go())


def test_bar_close_withdraws_pending_when_direction_flips(tmp_path):
    async def go():
        svc, _ = make(tmp_path)
        rec = await svc.analyze("XAUUSD", "15")
        flipped = "SELL" if rec["marketStatus"]["direction"] == "BUY" else "BUY"
        rec["marketStatus"]["direction"] = flipped
        rec["plan"] = {"state": "pending", "direction": flipped, "entry": 1.5, "stopLoss": 1.0,
                       "takeProfit1": 3.0, "takeProfit2": 4.0, "pips": 0.0}
        await svc.on_bar_close("XAUUSD", "15", FIRST_CLOSE * 1000)
        assert svc.get("XAUUSD")["plan"]["state"] == "withdrawn"
        await svc.close()
    run(go())


def test_delete_clears(tmp_path):
    async def go():
        svc, app = make(tmp_path)
        async with TestClient(TestServer(app)) as c:
            await c.post("/api/smc/analyze", json={"symbol": "XAUUSD", "tf": "15"})
            r = await c.delete("/api/smc/XAUUSD")
            assert await r.json() == {"cleared": True}
            assert (await c.get("/api/smc/XAUUSD")).status == 404
        assert svc.journal.active("XAUUSD") is None
    run(go())


def test_tick_persists_on_state_change_or_30s_only(tmp_path):
    async def go():
        now = [T0 + 260 * 900]
        store = Store()
        svc = SmcService(store, SmcJournal(tmp_path / "smc.db"), None, clock=lambda: now[0])
        rec = await svc.analyze("XAUUSD", "15")
        rec["plan"] = {"state": "running", "direction": "BUY", "entry": 100.0, "stopLoss": 50.0,
                       "takeProfit1": 200.0, "takeProfit2": 300.0, "pips": 0.0, "entryReached": True}
        svc._save(rec)
        st = store["XAUUSD"]
        saves = []
        orig = svc.journal.save
        svc.journal.save = lambda r: (saves.append(r["plan"]["state"]), orig(r))
        st.ticker.update(bid1Price=101.0, ask1Price=101.1)
        st.last_update = now[0]
        svc.tick()
        assert saves == [] and svc.get("XAUUSD")["plan"]["pips"] != 0.0
        now[0] += 31
        st.ticker.update(bid1Price=102.0, ask1Price=102.1)
        st.last_update = now[0]
        svc.tick()
        assert saves == ["running"]
        st.ticker.update(bid1Price=250.0, ask1Price=250.1)
        st.last_update = now[0]
        svc.tick()
        assert saves == ["running", "tp1"]
        await svc.close()
    run(go())


def test_no_executor_calls(tmp_path):
    async def go():
        svc, _ = make(tmp_path, Narrator())
        await svc.analyze("XAUUSD", "15")
        await settle(svc)
        svc.tick()
        await svc.on_bar_close("XAUUSD", "15", T0 * 1000)
        svc.clear("XAUUSD")
        await svc.close()
    run(go())


def test_tracker_pips_never_negative_zero():
    plan = {"state": "running", "direction": "SELL", "entry": 100.0, "stopLoss": 110.0,
            "takeProfit1": 90.0, "takeProfit2": 80.0, "pips": 0.0, "entryReached": True}
    out = step(plan, 100.0, 100.0, 1000, 1000, 0.1, 0)
    assert math.copysign(1, out["pips"]) == 1.0


def test_journal_lock_and_close(tmp_path):
    j = SmcJournal(tmp_path / "j.db")
    j.save({"symbol": "A", "updatedAt": 1})
    j.close()
    j.close()


def test_running_plan_survives_second_post(tmp_path):
    async def go():
        svc, app = make(tmp_path)
        async with TestClient(TestServer(app)) as c:
            await c.post("/api/smc/analyze", json={"symbol": "XAUUSD", "tf": "15"})
            rec = svc.get("XAUUSD")
            levels = [{"kind": "entry", "price": 1.5, "label": "Entry"}]
            plan = {"state": "tp1", "direction": "BUY", "entry": 1.5, "stopLoss": 1.5,
                    "takeProfit1": 3.0, "takeProfit2": 4.0, "pips": 15.0,
                    "breakeven": {"movedAt": 1}}
            rec["levels"], rec["plan"] = levels, plan
            r = await c.post("/api/smc/analyze", json={"symbol": "XAUUSD", "tf": "15"})
            out = await r.json()
            assert out["plan"] == plan and out["result"]["levels"] == levels
            assert out["result"]["id"] != rec["id"]
        await svc.close()
    run(go())


def test_closed_service_does_nothing(tmp_path):
    async def go():
        svc, _ = make(tmp_path, Narrator())
        await svc.analyze("XAUUSD", "15")
        await settle(svc)
        saves = []
        await svc.close()
        svc.journal.save = lambda r: saves.append(r)
        svc.tick()
        await svc.on_bar_close("XAUUSD", "15", T0 * 1000)
        assert saves == [] and not svc._tasks
    run(go())


def _live(rec, state="running"):
    rec["plan"] = {"state": state, "direction": "BUY", "entry": 1.5, "stopLoss": 1.0,
                   "takeProfit1": 3.0, "takeProfit2": 4.0, "pips": 0.0}


def test_carried_live_plan_keeps_header_texts(tmp_path):
    async def go():
        svc, _ = make(tmp_path)
        rec = await svc.analyze("XAUUSD", "15")
        rec["levels"] = [{"kind": "entry", "price": 1.5, "label": "Entry"}]
        rec["headline"], rec["verdictLabel"] = "BUY live", "BUY"
        rec["marketStatus"].update(stage="active", direction="BUY")
        _live(rec)
        real = svc._run

        def neutral(*a):
            r = real(*a)
            r["headline"], r["verdictLabel"] = "WAIT", "WAIT"
            r["marketStatus"].update(stage="waiting", direction=None)
            return r
        svc._run = neutral
        await svc.on_bar_close("XAUUSD", "15", FIRST_CLOSE * 1000)
        after = svc.get("XAUUSD")
        assert after["headline"] == "BUY live" and after["verdictLabel"] == "BUY"
        assert after["marketStatus"]["stage"] == "active"
        assert after["levels"] == rec["levels"] and after["plan"]["state"] == "running"
        await svc.close()
    run(go())


def test_active_plan_cannot_be_relabelled_on_another_timeframe(tmp_path):
    async def go():
        svc, app = make(tmp_path)
        svc.store["XAUUSD"].bars["60"] = _bars(260, 3600)
        rec = await svc.analyze("XAUUSD", "15")
        _live(rec)
        async with TestClient(TestServer(app)) as client:
            response = await client.post("/api/smc/analyze", json={"symbol": "XAUUSD", "tf": "60"})
            assert response.status == 409 and "15m" in (await response.json())["error"]
            assert svc.get("XAUUSD")["id"] == rec["id"]
        await svc.close()
    run(go())


def test_pending_kept_when_new_direction_none_withdrawn_when_opposite(tmp_path):
    async def go():
        now = [FIRST_CLOSE]
        svc, _ = make(tmp_path)
        svc.clock = lambda: now[0]
        rec = await svc.analyze("XAUUSD", "15")
        rec["marketStatus"]["direction"] = "BUY"
        _live(rec, "pending")
        real = svc._run

        def with_dir(d):
            def f(*a):
                r = real(*a)
                r["marketStatus"]["direction"] = d
                return r
            return f
        svc._run = with_dir(None)
        await svc.on_bar_close("XAUUSD", "15", now[0] * 1000)
        assert svc.get("XAUUSD")["plan"]["state"] == "pending"
        svc._run = with_dir("SELL")
        now[0] += 900
        svc.store["XAUUSD"].last_update = now[0]
        svc.store["XAUUSD"].bars["15"] = _bars(261, 900)
        await svc.on_bar_close("XAUUSD", "15", now[0] * 1000)
        assert svc.get("XAUUSD")["plan"]["state"] == "withdrawn"
        await svc.close()
    run(go())


def test_bar_close_engine_error_is_logged_not_raised(tmp_path):
    async def go():
        svc, _ = make(tmp_path)
        await svc.analyze("XAUUSD", "15")

        def boom(*a):
            raise RuntimeError("x")
        svc._run = boom
        await svc.on_bar_close("XAUUSD", "15", FIRST_CLOSE * 1000)
        await svc.close()
    run(go())


def test_merge_zones_at_most_one_primary():
    from ctb.smc.merge import _merge_zones
    z = lambda t, p: {"type": "ob", "bias": "bull", "top": t, "bottom": t - 1, "primary": p}
    out = _merge_zones([z(10, True)], [z(50, True)], 20.0)
    assert len(out) == 2 and sum(1 for x in out if x["primary"]) == 1


def test_partial_narration_keeps_templates_for_missing_fields(tmp_path):
    async def go():
        svc, _ = make(tmp_path, Narrator(texts={"setupName": "Bearish FVG Retracement",
                                                "headline": "", "insights": ["  "],
                                                "marketStatus": {"title": "Sellers in control", "detail": " "}}))
        rec = await svc.analyze("XAUUSD", "15")
        template = {k: rec[k] for k in ("headline", "insights", "recommendationDetail")}
        detail = rec["marketStatus"]["detail"]
        await settle(svc)
        got = svc.get("XAUUSD")
        assert got["narration"] == "partial" and got["setupName"] == "Bearish FVG Retracement"
        assert {k: got[k] for k in template} == template and got["marketStatus"]["detail"] == detail
        assert got["marketStatus"]["title"] == "Sellers in control"
        assert got["headlineFrom"] == got["marketStatus"]["headlineFrom"] == "model"
        await svc.close()
    run(go())


def test_all_empty_narration_is_fallback(tmp_path):
    async def go():
        svc, _ = make(tmp_path, Narrator(texts={"headline": "", "marketStatus": {}}))
        rec = await svc.analyze("XAUUSD", "15")
        await settle(svc)
        got = svc.get("XAUUSD")
        assert got["narration"] == "fallback" and got["headline"] == rec["headline"]
        assert got["headlineFrom"] == "engine"
        await svc.close()
    run(go())


def test_automatic_close_preserves_inflight_manual_narration_without_repeating_it(tmp_path):
    async def go():
        gate = asyncio.Event()
        narrator = Narrator(gate)
        svc, _ = make(tmp_path, narrator)
        rec = await svc.analyze("XAUUSD", "15")
        rec["plan"] = {"state": "running", "direction": "BUY", "entry": 1.5, "stopLoss": 1.0,
                       "takeProfit1": 3.0, "takeProfit2": 4.0, "pips": 0.0}
        await svc.on_bar_close("XAUUSD", "15", FIRST_CLOSE * 1000)
        new = svc.get("XAUUSD")
        assert new["id"] != rec["id"]
        gate.set()
        await settle(svc)
        got = svc.get("XAUUSD")
        assert got["narration"] == "done" and got["headline"] == f"H-{rec['id']}"
        assert narrator.calls == 1
        await svc.close()
    run(go())


def test_rerun_never_resurrects_invalid_fvg_from_previous_record(tmp_path):
    async def go():
        svc, _ = make(tmp_path)
        rec = await svc.analyze("XAUUSD", "15")

        bars = [b for b in svc.store["XAUUSD"].bars["15"] if b.closed]
        price = bars[-1].c
        ghost = {"type": "fvg", "bias": "bull", "top": price - 0.5, "bottom": price - 60.0,
                 "time": bars[-50].t // 1000, "timeframe": "15m", "primary": False}
        rec["zones"] = [ghost]
        again = await svc.analyze("XAUUSD", "15")
        assert ghost not in again["zones"]
        await svc.close()
    run(go())


def test_m15_creates_unrequested_analysis_without_narration_and_deduplicates_after_restart(tmp_path):
    async def go():
        narrator = Narrator()
        svc, app = make(tmp_path, narrator)
        async with TestClient(TestServer(app)) as client:
            await svc.on_bar_close("XAUUSD", "15", FIRST_CLOSE * 1000)
            response = await client.get("/api/smc/XAUUSD")
            assert response.status == 200
            result = await response.json()
            assert result["tf"] == "15" and result["plan"] is None
            assert result["narration"] == "fallback"
            assert not any(key.startswith("_") for key in result["result"])
        await settle(svc)
        assert narrator.calls == 0
        rid = svc.get("XAUUSD")["id"]
        await svc.on_bar_close("XAUUSD", "15", FIRST_CLOSE * 1000)
        assert svc.get("XAUUSD")["id"] == rid
        await svc.close()
        svc, _ = make(tmp_path, narrator)
        try:
            await svc.on_bar_close("XAUUSD", "15", FIRST_CLOSE * 1000)
            assert svc.get("XAUUSD")["id"] == rid
        finally:
            await svc.close()
    run(go())


@pytest.mark.parametrize("when,history", [(FIRST_CLOSE - 900, 260), (FIRST_CLOSE, 150), (FIRST_CLOSE + 900, 260)])
def test_auto_scan_ignores_stale_future_and_insufficient_data(tmp_path, when, history):
    async def go():
        svc, _ = make(tmp_path, store=Store(n15=history))
        try:
            await svc.on_bar_close("XAUUSD", "15", when * 1000)
            assert svc.get("XAUUSD") is None
            assert svc.journal.all_active() == []
        finally:
            await svc.close()
    run(go())


def test_m15_does_not_replace_active_h1_plan(tmp_path):
    async def go():
        svc, _ = make(tmp_path)
        try:
            svc.store["XAUUSD"].bars["60"] = _bars(260, 3600)
            rec = await svc.analyze("XAUUSD", "60")
            _live(rec)
            await svc.on_bar_close("XAUUSD", "15", FIRST_CLOSE * 1000)
            assert svc.get("XAUUSD") is rec
            assert svc.get("XAUUSD")["timeframe"] == "1H"
        finally:
            await svc.close()
    run(go())


def test_auto_narrates_new_plan_only_once_even_when_carried_before_reply(tmp_path, monkeypatch):
    from ctb.smc import engine
    from tests.test_smc_plan import sell_scenario
    real_stage = engine.stage
    monkeypatch.setattr(engine, "stage", lambda _: real_stage(sell_scenario("ready")))

    async def go():
        gate = asyncio.Event()
        narrator = Narrator(gate=gate)
        svc, _ = make(tmp_path, narrator)
        now = [FIRST_CLOSE]
        svc.clock = lambda: now[0]
        try:
            await svc.on_bar_close("XAUUSD", "15", now[0] * 1000)
            await asyncio.sleep(0)
            rec = svc.get("XAUUSD")
            assert rec["plan"]["state"] == "pending" and narrator.calls == 1
            now[0] += 900
            svc.store["XAUUSD"].last_update = now[0]
            svc.store["XAUUSD"].bars["15"] = _bars(261, 900)
            await svc.on_bar_close("XAUUSD", "15", now[0] * 1000)
            gate.set()
            await settle(svc)
            carried = svc.get("XAUUSD")
            assert carried["plan"]["issuedAt"] == rec["plan"]["issuedAt"]
            assert carried["narration"] == "done" and carried["headline"] == f"H-{rec['id']}"
            assert narrator.calls == 1
        finally:
            await svc.close()
    run(go())


@pytest.mark.parametrize("side,entry,stop,tp1,tp2,state,target", [
    ("BUY", 100, 98, 102, 104, "pending", 102),
    ("SELL", 100, 102, 98, 96, "running", 98),
    ("SELL", 100, 100, 98, 96, "tp1", 96),
    ("BUY", 100, 98, 97, 96, "pending", None),
    ("BUY", 100, 101, 102, 104, "running", None),
    ("BUY", 100, 98, 102, 104, "stopped", None),
    ("BUY", 100, 98, math.nan, math.inf, "pending", None),
])
def test_watchlist_alert_requires_an_active_plan_with_valid_levels(tmp_path, side, entry, stop, tp1, tp2, state, target):
    async def go():
        svc, _ = make(tmp_path)
        try:
            rec = await svc.analyze("XAUUSD", "15")
            rec["direction"] = "NEUTRAL"
            rec["plannedLevels"] = {"entry": entry, "stopLoss": stop, "takeProfit1": tp1}
            assert svc.alert("XAUUSD") is None
            rec["direction"] = side
            rec["marketStatus"]["stage"] = "ready"
            rec["plan"] = {"state": state, "direction": side, "entry": entry, "stopLoss": stop,
                           "takeProfit1": tp1, "takeProfit2": tp2, "issuedAt": FIRST_CLOSE * 1000}
            alert = svc.alert("XAUUSD")
            assert alert == ({"direction": side, "entry": entry, "target": target,
                              "issuedAt": FIRST_CLOSE * 1000} if target is not None else None)
        finally:
            await svc.close()
    run(go())


@pytest.mark.parametrize("age,stale,connected", [(40, False, True), (0, True, True), (0, False, False)])
def test_auto_scan_and_tracking_do_not_use_stale_or_disconnected_quotes(tmp_path, monkeypatch, age, stale, connected):
    from ctb.smc import engine
    from tests.test_smc_plan import sell_scenario
    real_stage = engine.stage
    monkeypatch.setattr(engine, "stage", lambda _: real_stage(sell_scenario("ready")))

    async def go():
        narrator = Narrator()
        svc, _ = make(tmp_path, narrator)
        try:
            st = svc.store["XAUUSD"]
            st.last_update -= age
            st.ticker["quote_stale"] = stale
            svc.store.ws_connected = connected
            await svc.on_bar_close("XAUUSD", "15", FIRST_CLOSE * 1000)
            await settle(svc)
            assert svc.get("XAUUSD") is None
            assert narrator.calls == 0

            rec = await svc.analyze("XAUUSD", "15")
            plan = rec["plan"]
            st.ticker.update(bid1Price=plan["entry"], ask1Price=plan["entry"])
            svc.tick()
            assert rec["plan"] == plan and plan["state"] == "pending"
            st.last_update = FIRST_CLOSE
            st.ticker["quote_stale"] = False
            svc.store.ws_connected = True
            svc.tick()
            assert rec["plan"]["state"] == "running"
        finally:
            await svc.close()
    run(go())


@pytest.mark.parametrize("kind", ["automatic", "manual", "invalid_projection", "off", "carried"])
def test_only_new_automatic_plan_while_armed_generates_intent(tmp_path, monkeypatch, kind):
    from ctb.smc import engine
    from tests.test_smc_plan import sell_scenario
    real_stage = engine.stage
    def signal(_):
        out = real_stage(sell_scenario("awaiting_retrace" if kind == "invalid_projection" else "ready"))
        if kind == "invalid_projection":
            out.plan = None
        return out
    monkeypatch.setattr(engine, "stage", signal)

    async def go():
        intents, market = [], ["mt5:demo" if kind != "off" else None]

        async def submit(intent):
            intents.append(intent)

        svc = SmcService(Store(), SmcJournal(tmp_path / "smc.db"), None, clock=lambda: FIRST_CLOSE,
                         trade_market=lambda: market[0], on_trade_intent=submit)
        try:
            if kind in {"manual", "carried"}:
                await svc.analyze("XAUUSD", "15")
            if kind != "manual":
                await svc.on_bar_close("XAUUSD", "15", FIRST_CLOSE * 1000)
                market[0] = "mt5:demo"  # OFF → ON does not replay the same close.
                await svc.on_bar_close("XAUUSD", "15", FIRST_CLOSE * 1000)
            await settle(svc)
            if kind == "automatic":
                assert len(intents) == 1
                intent = intents[0]
                plan = svc.get("XAUUSD")["plan"]
                assert (intent.market_id, intent.symbol, intent.close_ms, intent.direction) == (
                    "mt5:demo", "XAUUSD", FIRST_CLOSE * 1000, "SELL")
                assert (intent.entry, intent.stop_loss, intent.take_profit) == (
                    plan["entry"], plan["stopLoss"], plan["takeProfit1"])
            else:
                assert intents == []
        finally:
            await svc.close()
    run(go())


def test_projected_retrace_prepares_one_order_before_a_ready_plan(tmp_path, monkeypatch):
    from ctb.smc import engine
    from tests.test_smc_plan import sell_scenario

    real_stage = engine.stage
    stage = ["awaiting_retrace"]
    monkeypatch.setattr(engine, "stage", lambda _: real_stage(sell_scenario(stage[0])))

    async def go():
        now = [FIRST_CLOSE]
        market = ["mt5:demo"]
        journal = SmcJournal(tmp_path / "smc.db")
        observed = []

        async def submit(intent):
            observed.append(intent)
            assert svc.current_intent(intent)
            assert journal.reserve_exunu(intent)
            assert journal.update_exunu(intent.request_id, "submitted", ticket=731)

        store = Store()
        st = store["XAUUSD"]
        st.ticker.update(lastPrice=95.55, bid1Price=95.5, ask1Price=95.6)
        svc = SmcService(store, journal, None, clock=lambda: now[0],
                         trade_market=lambda: market[0], on_trade_intent=submit)
        app = web.Application()
        register_smc_routes(app, lambda: svc, market_id=lambda: market[0])
        try:
            async with TestClient(TestServer(app)) as c:
                await svc.on_bar_close("XAUUSD", "15", now[0] * 1000)
                await settle(svc)
                (order,) = observed
                record = await (await c.get("/api/smc/XAUUSD")).json()
                assert record["plan"] is None and record["result"]["direction"] == "NEUTRAL"
                assert record["execution"]["ticket"] == 731
                assert (order.direction, order.entry, order.take_profit) == ("SELL", 96.7, 69.8)
                assert svc.alert("XAUUSD") is None
                market[0] = "mt5:other"
                assert (await (await c.get("/api/smc/XAUUSD")).json())["execution"] is None
                market[0] = "mt5:demo"

                st.ticker.update(bid1Price=96.7, ask1Price=96.8)
                assert svc.current_intent(order)  # the broker owns the fill, not the chart
                st.last_update -= 31
                assert svc.current_intent(order)  # missing quote evidence is not a stop or target hit
                st.last_update = now[0]
                st.ticker.update(bid1Price=69.6, ask1Price=69.7)
                assert not svc.current_intent(order)  # target hit without broker confirmation: reconcile/cancel

                now[0] += 900
                st.last_update = now[0]
                st.ticker.update(lastPrice=96.75, bid1Price=96.7, ask1Price=96.8)
                st.bars["15"] = _bars(261, 900)
                stage[0] = "ready"
                await svc.on_bar_close("XAUUSD", "15", now[0] * 1000)
                await settle(svc)
                assert observed == [order]
                assert not svc.current_intent(order)  # expiry at next M15
                confirmed = await (await c.get("/api/smc/XAUUSD")).json()
                assert confirmed["execution"]["ticket"] == 731

                now[0] += 900
                st.last_update = now[0]
                st.bars["15"] = _bars(262, 900)
                stage[0] = "awaiting_shift"
                await svc.on_bar_close("XAUUSD", "15", now[0] * 1000)
                await settle(svc)
                assert journal.update_exunu(order.request_id, "filled", ticket=732)
                confirmed = await (await c.get("/api/smc/XAUUSD")).json()
                assert confirmed["plan"]["direction"] == "SELL"
                assert confirmed["execution"] == {"status": "filled", "ticket": 732, "reason": None}
        finally:
            await svc.close()
    run(go())


@pytest.mark.parametrize("policy", ["off", "crossed", "already_visible"])
def test_projection_seen_while_off_is_not_replayed_after_restart(tmp_path, monkeypatch, policy):
    from ctb.smc import engine
    from tests.test_smc_plan import sell_scenario

    real_stage = engine.stage
    monkeypatch.setattr(engine, "stage", lambda _: real_stage(sell_scenario("awaiting_retrace")))

    async def go():
        now = [FIRST_CLOSE]
        store = Store()
        st = store["XAUUSD"]
        st.ticker.update(lastPrice=95.55, bid1Price=95.5, ask1Price=95.6)
        seen = []
        path = tmp_path / "smc.db"

        async def submit(intent):
            seen.append(intent)

        market = ["mt5:demo" if policy == "crossed" else None]
        svc = SmcService(store, SmcJournal(path), None, clock=lambda: now[0],
                         trade_market=lambda: market[0], on_trade_intent=submit)
        if policy == "crossed":
            st.ticker.update(bid1Price=96.7, ask1Price=96.8)
        if policy == "already_visible":
            await svc.analyze("XAUUSD", "15")
        else:
            await svc.on_bar_close("XAUUSD", "15", now[0] * 1000)
        await settle(svc)
        assert seen == []
        if policy != "already_visible":
            svc.clear("XAUUSD")  # identity is durable even when the visible plan is cleared
        await svc.close()

        market[0] = "mt5:demo"
        now[0] += 900
        st.last_update = now[0]
        st.ticker.update(bid1Price=95.5, ask1Price=95.6)
        st.bars["15"] = _bars(261, 900)
        svc = SmcService(store, SmcJournal(path), None, clock=lambda: now[0],
                         trade_market=lambda: market[0], on_trade_intent=submit)
        try:
            await svc.on_bar_close("XAUUSD", "15", now[0] * 1000)
            await settle(svc)
            assert svc.get("XAUUSD")["plannedLevels"] is not None
            assert seen == []
        finally:
            await svc.close()
    run(go())


@pytest.mark.parametrize("source", ["manual", "off_without_levels", "cleared_legacy"])
def test_exunu_requires_a_new_zone_not_just_new_levels_or_auto_trade(tmp_path, monkeypatch, source):
    from ctb.smc import engine
    from ctb.smc.execution import ExunuIntent
    from tests.test_smc_plan import sell_scenario

    real_stage = engine.stage
    state = {"zone": "awaiting_retrace", "priced": source != "off_without_levels"}

    def signal(_):
        out = real_stage(sell_scenario(state["zone"]))
        if not state["priced"]:
            out.plan = None
        return out

    monkeypatch.setattr(engine, "stage", signal)

    async def go():
        now = [FIRST_CLOSE]
        market = [None]
        calls = []
        store = Store()
        st = store["XAUUSD"]
        st.ticker.update(lastPrice=95.55, bid1Price=95.5, ask1Price=95.6)
        path = tmp_path / "smc.db"

        async def submit(i):
            calls.append(i)

        def attach():
            return SmcService(store, SmcJournal(path), None, clock=lambda: now[0],
                              trade_market=lambda: market[0], on_trade_intent=submit)

        svc = attach()
        if source == "manual":
            await svc.analyze("XAUUSD", "15")
        elif source == "off_without_levels":
            await svc.on_bar_close("XAUUSD", "15", now[0] * 1000)
            assert svc.get("XAUUSD")["plannedLevels"] is None
            svc.clear("XAUUSD")
        else:
            # A pre-upgrade ready plan already attempted a broker order. Only history remains.
            state["zone"] = "ready"
            original = await svc.analyze("XAUUSD", "15")
            original["_autoCloseMs"] = now[0] * 1000
            original.pop("_entryOrder", None)
            svc.journal.save(original)
            plan = original["plan"]
            i = ExunuIntent("mt5:demo", "XAUUSD", now[0] * 1000, "SELL", plan["entry"],
                            plan["stopLoss"], plan["takeProfit1"])
            assert svc.journal.reserve_exunu(i)
            assert svc.journal.update_exunu(i.request_id, "expired")
            svc.clear("XAUUSD")
            await svc.close()
            svc = attach()

        market[0] = "mt5:demo"
        now[0] += 900
        st.last_update = now[0]
        st.bars["15"] = _bars(261, 900)
        state.update(zone="awaiting_retrace", priced=True)
        try:
            await svc.on_bar_close("XAUUSD", "15", now[0] * 1000)
            await settle(svc)
            assert svc.get("XAUUSD")["plannedLevels"] is not None
            assert calls == []
        finally:
            await svc.close()
    run(go())


def test_manual_same_close_cannot_reactivate_a_cancelled_exunu_intent(tmp_path, monkeypatch):
    from ctb.smc import engine
    from tests.test_smc_plan import sell_scenario

    real_stage = engine.stage
    monkeypatch.setattr(engine, "stage", lambda _: real_stage(sell_scenario("ready")))

    async def go():
        seen = []

        async def submit(intent):
            seen.append(intent)

        svc = SmcService(Store(), SmcJournal(tmp_path / "smc.db"), None,
                         clock=lambda: FIRST_CLOSE, trade_market=lambda: "mt5:demo", on_trade_intent=submit)
        try:
            await svc.on_bar_close("XAUUSD", "15", FIRST_CLOSE * 1000)
            await settle(svc)
            (intent,) = seen
            svc.clear("XAUUSD")
            await svc.analyze("XAUUSD", "15")
            assert not svc.current_intent(intent)
        finally:
            await svc.close()
    run(go())


def test_a_same_close_scan_after_clear_and_restart_cannot_reactivate_an_order(tmp_path, monkeypatch):
    from ctb.smc import engine
    from tests.test_smc_plan import sell_scenario

    real_stage = engine.stage
    monkeypatch.setattr(engine, "stage", lambda _: real_stage(sell_scenario("ready")))

    async def go():
        seen = []
        path = tmp_path / "smc.db"
        store = Store()

        async def submit(intent):
            seen.append(intent)

        def attach():
            return SmcService(store, SmcJournal(path), None, clock=lambda: FIRST_CLOSE,
                              trade_market=lambda: "mt5:demo", on_trade_intent=submit)

        svc = attach()
        await svc.on_bar_close("XAUUSD", "15", FIRST_CLOSE * 1000)
        await settle(svc)
        (intent,) = seen
        assert svc.journal.reserve_exunu(intent)
        assert svc.journal.update_exunu(intent.request_id, "submitted", ticket=731)
        svc.clear("XAUUSD")
        await svc.close()
        svc = attach()
        try:
            await svc.on_bar_close("XAUUSD", "15", FIRST_CLOSE * 1000)
            await settle(svc)
            assert seen == [intent]
            assert not svc.current_intent(intent)
            assert svc.execution_status(svc.get("XAUUSD"), intent.market_id) is None
        finally:
            await svc.close()
    run(go())
