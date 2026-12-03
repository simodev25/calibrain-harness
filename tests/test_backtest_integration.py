import asyncio
import sqlite3
from dataclasses import replace

from aiohttp import web
from aiohttp.test_utils import TestClient, TestServer

from ctb.backtest.journal import BacktestJournal
from ctb.backtest.history import Candle
from ctb.backtest.provider import CallOutcome, Tariff
from ctb.backtest.replay import calendar_at, replay
from ctb.backtest.routes import register_backtest_routes
from ctb.backtest.service import BacktestService
from test_backtest_jobs import dataset


MODEL = "typesafe/jev-1.14"


def test_calendar_cannot_use_an_archive_published_after_the_decision():
    rows = [{"symbol": "TEST.pro", "start_ms": 100, "end_ms": 900, "published_ms": 200,
             "blocked": False, "source": "historical fixture"},
            {"symbol": "TEST.pro", "start_ms": 100, "end_ms": 900, "published_ms": 500,
             "blocked": True, "source": "historical fixture update"}]
    assert calendar_at(rows, "TEST.pro", 199)["blocked"]
    assert not calendar_at(rows, "TEST.pro", 499)["blocked"]
    assert calendar_at(rows, "TEST.pro", 500)["blocked"]
    assert calendar_at(rows, "TEST.pro", 900)["status"] == "unavailable"
    assert calendar_at(rows, "OTHER", 499)["status"] == "unavailable"


def test_control_calendar_cutoff_is_strict_and_consumed_ranges_are_detected(tmp_path):
    from ctb.backtest.replay import in_tuning_window
    assert not in_tuning_window(900, 1000, 1000)
    assert in_tuning_window(900, 999, 1000)
    assert in_tuning_window(1000, 1100, 1000)
    db = BacktestJournal(tmp_path / "jobs.db")
    assert db.claim_control("TEST.pro", "5", 100, 200) is True
    assert db.claim_control("TEST.pro", "5", 150, 300) is False
    assert db.claim_control("TEST.pro", "5", 300, 400) is True
    db.close()


def test_paid_shape_fixture_remains_separate_from_live_journal(tmp_path):
    async def run():
        live = tmp_path / "ctb.db"
        with sqlite3.connect(live) as db:
            db.execute("CREATE TABLE live_settings(trading_enabled INTEGER)")
            db.execute("INSERT INTO live_settings VALUES (1)")
        before = live.read_bytes()
        path = tmp_path / "sim.db"
        data = dataset()
        at = data.candidates[0]
        fixture = replace(data, ticks=((at+450, 100., 100.01), (at+1000, 100.3, 100.31)),
                          tick_coverage=((at, at+60_000),),
                          bars={"1": (Candle(at, at+60_000, 100., 100.3, 100., 100.2, 20, 1),)}).sealed()

        class Fake:
            available = True
            tariff = Tariff(MODEL, 10, "test fixture")
            count = 0

            async def ask(self, p):
                self.count += 1
                assert p.state["at"] in fixture.candidates
                parsed = {"long_bracket": {"probs": {"target_first": .6,"stop_first": .2,"neither": .2}},
                          "short_bracket": {"probs": {"target_first": .2,"stop_first": .6,"neither": .2}},
                          "setup_quality": {"score": 3.5}}
                return CallOutcome("ok", parsed=parsed, latency_ms=300, charge_microusd=7)

        model = Fake()

        def context(data, at, s, **kwargs):
            return {"at": at}, {"sl_bp": 10., "tp_bp": 15., "horizon_min": 2, "price": 100.,
                                "calendar_risk": {"blocked": False}}

        async def worker(svc, job):
            await replay(svc, job, context_builder=context)

        db = BacktestJournal(path)
        svc = BacktestService(db, lambda _: asyncio.sleep(0, result=fixture), model, worker=worker, delay_s=0)
        app = web.Application()
        register_backtest_routes(app, lambda: svc, catalogue=lambda: ["TEST.pro"], clock=lambda: 1796342400,
                                 manifest=lambda *_: {"model": MODEL, "profile": {
                                     "mt5_commission_bp": 0., "require_big_move": False, "exploration_mode": True,
                                     "trade_trigger": "every_bar", "explore_min_lean_r": .1}})
        async with TestClient(TestServer(app)) as c:
            assert (await (await c.get("/api/backtests/catalog")).json())["symbols"] == ["TEST.pro"]
            info = await (await c.post("/api/backtests/preview", json={
                "symbol": "TEST.pro", "start": "2026-12-03", "end": "2026-12-03", "timeframe": "5"})).json()
            assert info["launchable"] and model.count == 0
            p = {"preview_id": info["id"], "idempotency_key": "test", "max_calls": 2, "max_cost_microusd": 20}
            j = await (await c.post("/api/backtests/runs", json=p)).json()
            await svc.task
            dest = "/api/backtests/runs/" + j["id"]
            complete = await (await c.get(dest)).json()
            assert complete["status"] == "completed" and complete["report"]["processed"] == 2
            assert complete["usage"]["confirmed_microusd"] == 14
            assert complete["report"]["segments"]["all"]["scenarios"]["original"]["closed"] == 1
            detail = await (await c.get(dest + "/journal/0")).json()
            assert detail["request"]["input"]["state"]["at"] == 1796292000000
            assert (await (await c.post(dest + "/compare", json={"variant": "positive_explore"})).json())["new_calls"] == 0
            assert model.count == 2
            assert (await c.post("/api/backtests/runs", json={**p, "max_calls":1})).status == 409
        await svc.close()
        db = BacktestJournal(path)
        assert db.get(j["id"])["report"] == complete["report"]
        db.close()
        assert live.read_bytes() == before
    asyncio.run(run())
