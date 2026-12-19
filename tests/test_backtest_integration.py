import asyncio
import sqlite3
from dataclasses import replace

import pytest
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


def test_old_backtest_archive_is_not_opened_by_the_app(tmp_path):
    from types import SimpleNamespace

    from ctb.config import Settings
    from ctb.server import make_app

    async def run():
        settings = Settings(venue="mt5")
        settings.db_path = tmp_path / "live.db"
        settings.db_path.touch()
        old = tmp_path / "live.db.backtests.sqlite3"
        old.write_text("not SQLite")

        async def idle():
            pass

        engine = SimpleNamespace(s=settings, start=idle, stop=idle, inflight=set())
        async with TestClient(TestServer(make_app(engine))) as client:
            response = await client.get("/api/backtests/catalog")
            assert response.status == 404
            response = await client.get("/api/qlib-backtests/catalog")
            assert response.status == 200
            assert (await response.json())["ready"] is False
            assert old.read_text() == "not SQLite"
    asyncio.run(run())


def test_malformed_backtest_schema_is_rejected_at_startup(tmp_path):
    import pytest

    path = tmp_path / "jobs.db"
    with sqlite3.connect(path) as db:
        db.execute("CREATE TABLE calls(run_id, ordinal, bound, outcome)")
    with pytest.raises(sqlite3.DatabaseError, match="input"):
        BacktestJournal(path)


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


def test_exploratory_run_spoils_later_control_but_resume_does_not_spoil_itself(tmp_path):
    from ctb.backtest.journal import Budget

    async def run():
        data = dataset()
        at, control = data.candidates
        path = tmp_path / "jobs.db"

        class Fake:
            available = True
            tariff = Tariff(MODEL, 10, "fixture")

            async def ask(self, p):
                return CallOutcome("invalid", charge_microusd=10)

        async def worker(svc, work):
            def context(_, stamp, s, **kwargs):
                return {"at": stamp}, {"sl_bp": 10., "tp_bp": 15., "horizon_min": 1, "price": 100.}
            await replay(svc, work, context_builder=context)

        def service():
            return BacktestService(BacktestJournal(path), lambda _: asyncio.sleep(0, result=data),
                                   Fake(), worker=worker, delay_s=0)

        svc = service()
        first = await svc.preview(data.request, manifest={"model": MODEL, "control_ms": control})
        original = await svc.launch(first["id"], "first", Budget(2, 20))
        svc.stop(original["id"])
        await svc.task
        await svc.close()
        svc = service()
        await svc.resume(original["id"])
        await svc.task
        assert svc.journal.get(original["id"])["report"]["pristine_control"] is True
        another = replace(data, request=replace(data.request, symbol="OTHER.pro")).sealed()
        svc.importer = lambda _: asyncio.sleep(0, result=another)
        exploratory = await svc.preview(another.request, manifest={"model": MODEL})
        await svc.launch(exploratory["id"], "exploratory", Budget(2, 20))
        await svc.task
        p = await svc.preview(another.request, manifest={"model": MODEL, "control_ms": control})
        r = await svc.launch(p["id"], "confirmation", Budget(2, 20))
        await svc.task
        report = svc.journal.get(r["id"])["report"]
        assert report["pristine_control"] is False
        assert report["segments"]["control"]["forecast"]["verdict"] == "previously_used_control"
        await svc.close()
    asyncio.run(run())


def test_stored_legacy_control_report_is_not_presented_as_pristine(tmp_path):
    from ctb.backtest.journal import Budget
    from ctb.backtest.replay import compare_rules

    data = dataset()
    at, control = data.candidates
    db = BacktestJournal(tmp_path / "jobs.db")
    p = db.save_preview(data, 10)
    first = db.admit(p["id"], "earlier", Budget(2, 20))
    with db.conn:
        db.conn.execute("DELETE FROM preview_summaries WHERE id=?", (p["id"],))
    db.step(first["id"], 0, {"at_ms": at, "mature_ms": control + 60_000, "model_status": "ok"})
    db.finish(first["id"], "completed")
    p = db.save_preview(data, 10, manifest={"control_ms": control})
    later = db.admit(p["id"], "later", Budget(2, 20))
    db.finish(later["id"], "budget_reached", {"partial": True, "pristine_control": True, "segments": {
        "control": {"forecast": {"verdict": "skill"}, "scenarios": {"original": {"net_r": 0}}}
    }})
    svc = BacktestService(db, None, None)
    shown = svc.describe(db.get(later["id"]))["report"]
    assert shown["pristine_control"] is False
    assert shown["segments"]["control"]["scenarios"]["original"]["net_r"] is None
    assert compare_rules(db, later["id"])["segments"]["control"]["forecast"]["verdict"] == "previously_used_control"
    db.close()


def test_resume_detects_intervening_exploration_but_legacy_display_is_historical(tmp_path):
    from ctb.backtest.journal import Budget

    data = dataset()
    _, control = data.candidates
    symbol, end = data.request.symbol, data.request.period.end_ms
    db = BacktestJournal(tmp_path / "jobs.db")
    p = db.save_preview(data, 10, manifest={"control_ms": control})
    a = db.admit(p["id"], "a", Budget(2, 20))
    assert db.run_control(a["id"], symbol, control, end) is True
    db.finish(a["id"], "stopped")
    legacy = db.admit(p["id"], "legacy", Budget(2, 20))
    db.finish(legacy["id"], "completed", {"partial": True, "pristine_control": True, "segments": {
        "control": {"forecast": {"verdict": "skill"}, "scenarios": {"original": {"net_r": 0}}}
    }})
    b = db.admit(p["id"], "b", Budget(2, 20))
    db.step(b["id"], 0, {"at_ms": control, "mature_ms": control + 60_000, "model_status": "ok"})
    db.finish(b["id"], "completed")
    assert BacktestService(db, None, None).describe(db.get(legacy["id"]))["report"]["pristine_control"] is True
    db.resume(a["id"])
    assert db.run_control(a["id"], symbol, control, end) is False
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
                                 manifest=lambda *_, **kw: {"model": MODEL, "profile": {
                                     "mt5_commission_bp": 0., "require_big_move": False, "exploration_mode": True,
                                     "trade_trigger": "every_bar", "explore_min_lean_r": .1}})
        async with TestClient(TestServer(app)) as c:
            assert (await (await c.get("/api/backtests/catalog")).json())["symbols"] == [
                "BTCUSD", "ETHUSD", "GOLD.pro", "OILWTI.pro", "SILVER.pro", "SOLUSD", "TEST.pro", "US100.pro", "US500.pro"]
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


def test_disabled_calendar_is_replay_only_and_other_gates_still_apply(tmp_path):
    from ctb.backtest.journal import Budget

    async def run():
        d = dataset()
        at = d.candidates[0]
        d = replace(d, candidates=(at,), ticks=((at+450, 100., 100.01), (at+1000, 100.3, 100.31)),
                    tick_coverage=((at, at+60_000),),
                    bars={"1": (Candle(at, at+60_000, 100., 100.3, 100., 100.2, 20, 1),)}).sealed()
        base = {"long_bracket": {"target_first": .6, "stop_first": .2, "neither": .2},
                "short_bracket": {"target_first": .2, "stop_first": .6, "neither": .2}}
        blocked = [{"symbol": d.request.symbol, "start_ms": at, "end_ms": at+1,
                    "published_ms": at, "blocked": True, "source": "fixture"}]

        class Fake:
            available = True
            tariff = Tariff(MODEL, 10, "fixture")

            async def ask(self, p):
                parsed = {k: {"probs": v} for k, v in base.items()} | {"setup_quality": {"score": 3.5}}
                return CallOutcome("ok", parsed=parsed, latency_ms=300, charge_microusd=7)

        def context(data, stamp, settings, *, calendar_risk, **kwargs):
            state = {"at": stamp}
            meta = {"sl_bp": 10., "tp_bp": 15., "horizon_min": 2, "price": 100.,
                    "base_rates": {**base, "moved_at_least_one_stop_either_way": .6}}
            if calendar_risk is not None:
                state["economic_calendar"] = meta["calendar_risk"] = calendar_risk
            return state, meta

        async def worker(svc, job):
            await replay(svc, job, context_builder=context)

        db = BacktestJournal(tmp_path / "jobs.db")
        svc = BacktestService(db, lambda _: asyncio.sleep(0, result=d), Fake(), worker=worker, delay_s=0)
        for key, mode, commission, require_validated, why in (
            ("legacy", None, 0., False, "historical economic calendar unavailable"),
            ("strict-blocked", "strict", 0., False, "historical economic calendar veto"),
            ("without", "disabled", 0., False, None),
            ("unknown-commission", "disabled", None, False, "broker commission estimate unknown"),
            ("unvalidated", "disabled", 0., True, "not validated: insufficient"),
        ):
            manifest = {"model": MODEL, "calendar": blocked if mode else [], "profile": {
                "mt5_commission_bp": commission, "require_big_move": False, "trade_trigger": "every_bar",
                "exploration_mode": False, "require_validated": require_validated,
                "direction_source": "model", "allowed_regimes": [], "slippage_bp": 0.}}
            if mode:
                manifest["calendar_mode"] = mode
            p = await svc.preview(d.request, manifest=manifest)
            job = await svc.launch(p["id"], key, Budget(1, 10))
            if key in ("legacy", "without"):
                svc.stop(job["id"])
                await svc.task
                assert db.steps(job["id"]) == []
                manifest["calendar_mode"] = "strict" if mode == "disabled" else "disabled"
                resumed = await svc.resume(job["id"])
                assert resumed["manifest"].get("calendar_mode") == mode
            await svc.task
            row, = db.steps(job["id"])
            assert row["action"] == ("flat" if why else "long"), row["reason"]
            if why:
                assert why in row["reason"]
            if mode == "disabled":
                assert "economic_calendar" not in db.call(job["id"], 0)["input"]["state"]
                assert "historical economic calendar" not in row["reason"]
            for scenario in ("original", "positive_explore", "reference"):
                expected = "no_trade" if why and (scenario != "reference" or key != "unvalidated") else "closed"
                assert row["outcomes"][scenario]["status"] == expected
        await svc.close()
    asyncio.run(run())


@pytest.mark.parametrize("entry_known,recovery_quote,legacy", [
    (True, True, False), (False, True, False), (True, False, False), (True, True, True),
])
def test_unknown_trade_only_releases_occupancy_at_verified_quote(tmp_path, entry_known, recovery_quote, legacy):
    from ctb.backtest.history import MINUTE
    from ctb.backtest.journal import Budget
    from ctb.backtest.replay import make_manifest
    from ctb.config import Settings

    async def run():
        d = dataset()
        at = d.candidates[0]
        before_deadline, no_spread, reopen = (at + v * MINUTE for v in (1, 3, 5))
        quotes = ((reopen+500, 100., 100.01), (reopen+1000, 100.3, 100.31)) if recovery_quote else ()
        verified = ((reopen, reopen+MINUTE),) if recovery_quote else ()
        if entry_known:
            quotes = ((at+500, 100., 100.01),) + quotes
            verified = ((at, at+MINUTE),) + verified
        candles = (Candle(before_deadline, before_deadline+MINUTE, 100, 100, 100, 100, 10, 1),
                   Candle(no_spread, no_spread+MINUTE, 100, 100, 100, 100, 10, None))
        if recovery_quote:
            candles += (Candle(reopen, reopen+MINUTE, 100, 100.3, 100, 100.2, 10, 1),)
        d = replace(d, candidates=(at, before_deadline, no_spread, reopen), ticks=quotes,
                    tick_coverage=verified, bars={"1": candles}).sealed()
        base = {"long_bracket": {"target_first": .6, "stop_first": .2, "neither": .2},
                "short_bracket": {"target_first": .2, "stop_first": .6, "neither": .2}}
        settings = Settings(model_id=MODEL, mt5_commission_bp=0., require_big_move=False,
                            trade_trigger="every_bar", exploration_mode=False, require_validated=False,
                            direction_source="model", allowed_regimes=[], slippage_bp=0.)

        class Fake:
            available = True
            tariff = Tariff(MODEL, 10, "fixture")

            async def ask(self, p):
                if p.state["at"] == at:
                    svc.stop(svc.journal.list()[0]["id"])
                parsed = {k: {"probs": v} for k, v in base.items()} | {"setup_quality": {"score": 3.5}}
                return CallOutcome("ok", parsed=parsed, latency_ms=300, charge_microusd=7)

        def context(data, stamp, settings, **kwargs):
            return {"at": stamp}, {"sl_bp": 10., "tp_bp": 15., "horizon_min": 2, "price": 100.,
                                    "base_rates": {**base, "moved_at_least_one_stop_either_way": .6}}

        async def worker(svc, job):
            await replay(svc, job, context_builder=context)

        db = BacktestJournal(tmp_path / "jobs.db")
        svc = BacktestService(db, lambda _: asyncio.sleep(0, result=d), Fake(), worker=worker, delay_s=0)
        try:
            manifest = make_manifest(settings, d.request.timeframe, calendar_mode="disabled")
            if legacy:
                manifest["policy_version"] = "mt5-replay-v1"
            p = await svc.preview(d.request, manifest=manifest)
            job = await svc.launch(p["id"], "once", Budget(4, 40))
            await svc.task
            assert db.get(job["id"])["status"] == "stopped"
            await svc.resume(job["id"])
            await svc.task
            rows = db.steps(job["id"])
            assert [r["action"] for r in rows] == ["long", "flat", "flat",
                                                    "long" if recovery_quote and not legacy else "flat"]
            assert all("already in a position" in r["reason"] for r in rows[1:3])
            for name in ("original", "positive_explore", "reference"):
                first = rows[0]["outcomes"][name]
                assert first["status"] == "indeterminate" and first["net_r"] is None and first["exit_ms"] is None
                assert first.get("release_ms") == (reopen if recovery_quote and not legacy else None)
                for r in rows[1:3]:
                    assert r["outcomes"][name]["status"] == "no_trade"
                assert rows[-1]["outcomes"][name]["status"] == ("closed" if recovery_quote and not legacy else "no_trade")
                report = db.get(job["id"])["report"]["segments"]["all"]["scenarios"][name]
                assert report["indeterminate"] == 1 and report["partial"]
        finally:
            await svc.close()
    asyncio.run(run())
