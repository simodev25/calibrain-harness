import asyncio

from aiohttp import web
from aiohttp.test_utils import TestClient, TestServer

from ctb.backtest.journal import BacktestJournal
from ctb.backtest.routes import register_backtest_routes
from ctb.backtest.service import BacktestService
from test_backtest_jobs import dataset


def test_preview_validates_calendar_mode_and_disabled_does_not_read_archive(tmp_path, monkeypatch):
    from ctb.backtest.runtime import runtime_manifest
    from ctb.config import Settings

    async def run():
        db = BacktestJournal(tmp_path / "jobs.db")
        d = dataset()
        imported = []

        async def importer(request):
            imported.append(request)
            return d

        svc = BacktestService(db, importer, None)
        settings = Settings()
        app = web.Application()
        register_backtest_routes(app, lambda: svc, catalogue=lambda: ["TEST.pro"], clock=lambda: 1796342400,
                                 manifest=lambda r, c, **kw: runtime_manifest(settings, r, c, **kw))
        p = {"symbol": "TEST.pro", "start": "2026-12-03", "end": "2026-12-03", "timeframe": "5"}
        async with TestClient(TestServer(app)) as c:
            for bad in (None, True, [], "ignore"):
                assert (await c.post("/api/backtests/preview", json={**p, "calendar_mode": bad})).status == 400
            assert imported == []
            monkeypatch.delenv("CTB_BACKTEST_CALENDAR_ARCHIVE", raising=False)
            strict = await (await c.post("/api/backtests/preview", json=p)).json()
            assert strict["calendar_mode"] == "strict"
            assert strict["calendar_coverage"] == {"clear": 0, "blocked": 0, "unknown": 2}
            assert any("veto" in w for w in strict["warnings"])
            archive = tmp_path / "broken.json"
            archive.write_text("invalid json")
            monkeypatch.setenv("CTB_BACKTEST_CALENDAR_ARCHIVE", str(archive))
            response = await c.post("/api/backtests/preview", json={**p, "calendar_mode": "disabled"})
            assert response.status == 200
            preview = await response.json()
            assert preview["calendar_mode"] == "disabled"
            assert preview["calendar_coverage"] is None and preview["calendar_sources"] == []
            assert not any("calendar" in w.lower() and "veto" in w for w in preview["warnings"])
            saved = db.preview(preview["id"])[1]
            assert saved["calendar_mode"] == "disabled" and saved["calendar"] == []
            assert (await (await c.get("/api/backtests/runs")).json()) == []
        await svc.close()
    asyncio.run(run())


def test_preview_is_read_only_and_invalid_scope_or_budget_do_not_start_jobs(tmp_path):
    async def run():
        db = BacktestJournal(tmp_path / "jobs.db")
        svc = BacktestService(db, lambda _: asyncio.sleep(0, result=dataset()), None)
        app = web.Application()
        register_backtest_routes(app, lambda: svc, catalogue=lambda: ["TEST.pro"], clock=lambda: 1796342400)
        async with TestClient(TestServer(app)) as c:
            p = {"symbol": "TEST.pro", "start": "2026-12-03", "end": "2026-12-03", "timeframe": "5"}
            assert (await c.post("/api/backtests/preview", json={**p, "symbol": "TEST"})).status == 400
            assert (await c.post("/api/backtests/preview", json={**p, "timeframe": "240"})).status == 400
            info = await (await c.post("/api/backtests/preview", json=p)).json()
            assert info["symbol"] == "TEST.pro" and not info["launchable"]
            payload = {"preview_id": info["id"], "idempotency_key": "test", "max_calls": 1}
            assert (await c.post("/api/backtests/runs", json=payload)).status == 400
            res = await c.post("/api/backtests/runs", json={**payload, "max_cost_microusd": 100})
            assert (res.status, (await res.json())["error"]) == (409, "price_unavailable")
            assert (await c.get("/api/backtests/runs/no/journal?limit=5000")).status == 400
            assert await (await c.get("/api/backtests/runs")).json() == []
        await svc.close()
    asyncio.run(run())


def test_catalogue_matches_monitor_and_m1_limit_applies_before_import(tmp_path):
    async def run():
        from ctb.backtest.replay import make_manifest
        from ctb.config import Settings

        calls = []
        settings = Settings(venue="mt5", decision_tf="15", horizon_bars=16, atr_tf="60")

        async def import_history(request):
            calls.append(request)
            from dataclasses import replace
            return replace(dataset(), request=request).sealed()

        db = BacktestJournal(tmp_path / "jobs.db")
        svc = BacktestService(db, import_history, None)
        app = web.Application()
        register_backtest_routes(app, lambda: svc, catalogue=lambda: ["TEST.pro"], clock=lambda: 1796342400,
                                 manifest=lambda r, c, **kw: make_manifest(settings, r.timeframe, control_ms=c, **kw))
        async with TestClient(TestServer(app)) as c:
            cat = await (await c.get("/api/backtests/catalog")).json()
            assert cat["timeframes"] == ["1", "5", "15", "60"]
            assert cat["max_days_by_timeframe"] == {"1": 7, "5": 366, "15": 366, "60": 366}
            assert cat["horizon_minutes_by_timeframe"] == {"1": 30, "5": 120, "15": 240, "60": 720}
            p = {"symbol": "TEST.pro", "start": "2026-11-26", "end": "2026-12-03", "timeframe": "1"}
            refused = await c.post("/api/backtests/preview", json=p)
            assert refused.status == 400 and "7" in (await refused.json())["detail"]
            assert calls == []
            for frame, start, horizon, atr in (("1", "2026-11-27", 30, "5"), ("60", "2026-09-02", 12, "240")):
                res = await c.post("/api/backtests/preview", json={**p, "start": start, "timeframe": frame})
                assert res.status == 200
                _, manifest, _ = db.preview((await res.json())["id"])
                assert (manifest["profile"]["horizon_bars"], manifest["profile"]["atr_tf"]) == (horizon, atr)
            assert (settings.decision_tf, settings.horizon_bars, settings.atr_tf) == ("15", 16, "60")
        await svc.close()
    asyncio.run(run())


def test_runtime_freezes_optional_h1_extension_and_next_time_stop_open(tmp_path, monkeypatch):
    from aiohttp import ClientSession
    from ctb.backtest import runtime
    from ctb.backtest.history import DAY, MINUTE, HistoryRequest, Period
    from ctb.config import Settings

    class Bridge:
        def __init__(self, *args, **kwargs):
            assert kwargs["allow_trading"] is False

        async def start(self):
            pass

        async def stop(self):
            pass

        async def call(self, name, args=None):
            if name == "account":
                return {"mode": "demo", "read_only": True, "account_id": "TEST", "server": "Demo"}
            if name == "symbols":
                return [{"symbol": "TEST.pro"}]
            if name == "symbol_info":
                return {"point": 0.01}
            assert name == "candles"
            return []

    async def run():
        settings = Settings(venue="mt5", decision_tf="15", bracket_mode="vol", auto_horizon=True,
                            max_horizon_mult=6, db_path=tmp_path / "live.db")
        first = 1796000000000 // DAY * DAY
        request = HistoryRequest("TEST.pro", Period(first, first + DAY), "60")
        monkeypatch.setattr(runtime, "Mt5McpClient", Bridge)
        async with ClientSession() as session:
            svc = runtime.open_backtests(settings, session)
            manifest = runtime.runtime_manifest(settings, request, None)
            # The frozen manifest, not mutable settings at import time, controls coverage.
            settings.max_horizon_mult = 1
            preview = await svc.preview(request, manifest=manifest)
            assert preview["tail_end_ms"] == request.period.end_ms + (72*60+2) * MINUTE
            await svc.close()

    asyncio.run(run())
