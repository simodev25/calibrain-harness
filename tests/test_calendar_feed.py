import asyncio
import json
from datetime import datetime, timezone
from email.utils import format_datetime

import aiohttp
from aiohttp import web
from aiohttp.test_utils import TestServer
import pytest

from test_economic_calendar import NOW, row


def test_http_refresh_cache_restart_and_failure_age(tmp_path, monkeypatch):
    from ctb.market import calendar_feed as mod
    from ctb.market.economic_calendar import EconomicCalendar
    async def run():
        state = {"status": 200, "text": json.dumps([row()]), "headers": {}}
        calls = []
        async def serve(request):
            calls.append(request.path)
            return web.Response(status=state["status"], text=state["text"], headers=state["headers"])
        app = web.Application()
        app.router.add_get("/calendar", serve)
        async with TestServer(app) as server, aiohttp.ClientSession() as session:
            monkeypatch.setattr(mod, "SOURCE_URL", str(server.make_url("/calendar")))
            cal = EconomicCalendar()
            feed = mod.CalendarFeed(cal, session, tmp_path/"cache.json", lambda: None)
            assert await feed.refresh(now=NOW)
            assert not await feed.refresh(now=NOW+3599)
            assert len(calls) == 1
            other = EconomicCalendar()
            restarted = mod.CalendarFeed(other, session, feed.cache_path, lambda: None)
            assert restarted.load_cache(now=NOW+60)
            assert other.status(now=NOW+60)["age_s"] == 60
            assert not await restarted.refresh(now=NOW+60)
            state.update(status=503, text="temporarily unavailable")
            assert not await feed.refresh(now=NOW+3600)
            assert cal.status(now=NOW+3600)["fetched_at"] == NOW
            assert cal.last_error
            assert cal.risk("EURUSD.pro", now=NOW+7201)["blocked"]
    asyncio.run(run())


def test_global_opep_rows_do_not_poison_weekly_cache_or_release_oil_guard(tmp_path, monkeypatch):
    from ctb.market import calendar_feed as mod
    from ctb.market.economic_calendar import EconomicCalendar

    async def run():
        async def serve(request):
            return web.json_response([
                row(title="OPEC Meetings", country="All", impact="Medium", date="2026-11-27T00:00:00-05:00"),
                row(),
            ])
        app = web.Application()
        app.router.add_get("/calendar", serve)
        async with TestServer(app) as server, aiohttp.ClientSession() as session:
            monkeypatch.setattr(mod, "SOURCE_URL", str(server.make_url("/calendar")))
            cal = EconomicCalendar()
            feed = mod.CalendarFeed(cal, session, tmp_path/"cache.json", lambda: None)
            assert await feed.refresh(now=NOW)
            recovered = EconomicCalendar()
            assert mod.CalendarFeed(recovered, session, feed.cache_path, lambda: None).load_cache(now=NOW)
            assert recovered.risk("OILWTI.pro", now=NOW)["blocked"]
            assert not recovered.risk("US2000.pro", now=NOW)["blocked"]
            assert recovered.risk("US2000.pro", now=NOW+3600)["blocked"]
            assert recovered.risk("PL20.pro", now=NOW+3600)["status"] == "uncovered"
    asyncio.run(run())


@pytest.mark.parametrize("text", ["<!doctype html>Request denied", "{broken", "[]", json.dumps([row(date="2026-11-20T13:00:00+00:00")]), "x"*(1024*1024+1)])
def test_rejected_http_body_never_installs_or_refreshes_cache(text, tmp_path, monkeypatch):
    from ctb.market import calendar_feed as mod
    from ctb.market.economic_calendar import EconomicCalendar
    async def run():
        app = web.Application()
        async def serve(request): return web.Response(text=text)
        app.router.add_get("/", serve)
        async with TestServer(app) as server, aiohttp.ClientSession() as session:
            monkeypatch.setattr(mod, "SOURCE_URL", str(server.make_url("/")))
            cal = EconomicCalendar()
            feed = mod.CalendarFeed(cal, session, tmp_path/"cache.json", lambda: None)
            assert not await feed.refresh(now=NOW)
            assert cal.snapshot is None and cal.last_error
            assert not feed.cache_path.exists()
    asyncio.run(run())


@pytest.mark.parametrize("header", ["9000", format_datetime(datetime.fromtimestamp(NOW+9000, timezone.utc))])
def test_retry_after_blocks_earlier_request(header, tmp_path, monkeypatch):
    from ctb.market import calendar_feed as mod
    from ctb.market.economic_calendar import EconomicCalendar
    async def run():
        calls = []
        async def serve(request):
            calls.append(1)
            return web.Response(status=429, headers={"Retry-After": header})
        app = web.Application()
        app.router.add_get("/", serve)
        async with TestServer(app) as server, aiohttp.ClientSession() as session:
            monkeypatch.setattr(mod, "SOURCE_URL", str(server.make_url("/")))
            feed = mod.CalendarFeed(EconomicCalendar(), session, tmp_path/"c.json", lambda: None)
            assert not await feed.refresh(now=NOW)
            assert not await feed.refresh(now=NOW+8999)
            assert len(calls) == 1
    asyncio.run(run())


@pytest.mark.parametrize("kind", ["corrupt", "future", "stale", "wrong_week"])
def test_untrusted_cache_is_not_loaded(kind, tmp_path):
    from ctb.market.calendar_feed import CalendarFeed
    from ctb.market.economic_calendar import EconomicCalendar, parse_weekly
    path = tmp_path/"cache.json"
    snap = parse_weekly([row()], fetched_at=NOW)
    if kind == "future": snap["fetched_at"] = NOW+100
    at = NOW+7201 if kind == "stale" else NOW
    if kind == "wrong_week": at = NOW+7*86400
    path.write_text("garbage" if kind == "corrupt" else json.dumps(snap))
    cal = EconomicCalendar()
    assert not CalendarFeed(cal, None, path, lambda: None).load_cache(now=at)
    assert cal.snapshot is None and cal.last_error


def test_timeout_deadline_disk_error_and_stop(tmp_path, monkeypatch):
    from ctb.market import calendar_feed as mod
    from ctb.market.economic_calendar import EconomicCalendar
    class TimeoutSession:
        def get(self, url, *, timeout, **kwargs):
            assert timeout.total == 15
            raise asyncio.TimeoutError("deadline")
    async def run():
        changes = []
        feed = mod.CalendarFeed(EconomicCalendar(), TimeoutSession(), tmp_path/"cache.json", lambda: changes.append(1))
        assert not await feed.refresh(now=NOW)
        assert feed.calendar.last_error and changes
        task = asyncio.create_task(feed.loop())
        feed.stop()
        await asyncio.wait_for(task, 1)
        app = web.Application()
        async def serve(request): return web.json_response([row()])
        app.router.add_get("/", serve)
        async with TestServer(app) as server, aiohttp.ClientSession() as session:
            monkeypatch.setattr(mod, "SOURCE_URL", str(server.make_url("/")))
            # A directory where a file belongs makes the atomic cache replacement fail.
            feed = mod.CalendarFeed(EconomicCalendar(), session, tmp_path, lambda: None)
            assert await feed.refresh(now=NOW)
            assert feed.calendar.cache_error
            assert feed.calendar.status(now=NOW)["available"]
    asyncio.run(run())


def test_engine_calendar_transition_logs_deduplicate_without_toggling(tmp_path, monkeypatch):
    from types import SimpleNamespace
    from ctb import engine as mod
    from ctb.config import Settings
    from ctb.market.economic_calendar import parse_weekly
    clock = SimpleNamespace(value=NOW)
    monkeypatch.setattr(mod, "time", SimpleNamespace(time=lambda: clock.value))
    engine = mod.Engine(Settings(db_path=tmp_path/"engine.db", symbols=["EURUSD.pro", "GBPJPY.pro"]))
    engine.s.trading_enabled = True
    try:
        engine._calendar_events()
        count = len(engine.db.query("SELECT * FROM events"))
        engine._calendar_events()
        assert len(engine.db.query("SELECT * FROM events")) == count
        engine.calendar.install(parse_weekly([row()], fetched_at=NOW), now=NOW)
        engine._calendar_events()
        assert engine.calendar_status()["available"]
        assert not engine.calendar_risk("EURUSD.pro")["blocked"]
        clock.value += 3600
        engine._calendar_events()
        assert engine.calendar_risk("EURUSD.pro")["blocked"]
        assert not engine.calendar_risk("GBPJPY.pro")["blocked"]
        assert engine.s.trading_enabled is True
        assert any(e["kind"] == "calendar_risk" for e in engine.db.query("SELECT * FROM events"))
    finally:
        engine.db.conn.close()


@pytest.mark.parametrize("status", [200, 429])
def test_restart_preserves_attempt_spacing_and_retry_after(status, tmp_path, monkeypatch):
    from ctb.market import calendar_feed as mod
    from ctb.market.economic_calendar import EconomicCalendar
    async def run():
        state = {"status": 200, "retry": None}
        calls = []
        async def serve(request):
            calls.append(1)
            return web.json_response([row()], status=state["status"],
                headers={"Retry-After": state["retry"]} if state["retry"] else {})
        app = web.Application()
        app.router.add_get("/", serve)
        async with TestServer(app) as server, aiohttp.ClientSession() as session:
            monkeypatch.setattr(mod, "SOURCE_URL", str(server.make_url("/")))
            path = tmp_path/"cache.json"
            feed = mod.CalendarFeed(EconomicCalendar(), session, path, lambda: None)
            assert await feed.refresh(now=NOW)
            state.update(status=status, retry="9000")
            assert bool(await feed.refresh(now=NOW+3600)) is (status == 200)
            restarted = mod.CalendarFeed(EconomicCalendar(), session, path, lambda: None)
            restarted.load_cache(now=NOW+3601)
            assert not await restarted.refresh(now=NOW+3601)
            assert not await restarted.refresh(now=NOW+12599)
            assert len(calls) == 2
            diagnostics = restarted.diagnostics()
            assert diagnostics['last_attempt_at']==NOW+3600 and diagnostics['next_refresh_at']>=NOW+12600
            assert diagnostics['last_result']==('ok' if status==200 else 'http_429')
    asyncio.run(run())


def test_failed_initial_attempt_keeps_hourly_spacing_after_restart(tmp_path, monkeypatch):
    from ctb.market import calendar_feed as mod
    from ctb.market.economic_calendar import EconomicCalendar
    async def run():
        calls = []
        async def serve(request):
            calls.append(1)
            return web.Response(status=503)
        app = web.Application()
        app.router.add_get("/", serve)
        async with TestServer(app) as server, aiohttp.ClientSession() as session:
            monkeypatch.setattr(mod, "SOURCE_URL", str(server.make_url("/")))
            path = tmp_path/"c.json"
            feed = mod.CalendarFeed(EconomicCalendar(), session, path, lambda: None)
            assert not await feed.refresh(now=NOW)
            restarted = mod.CalendarFeed(EconomicCalendar(), session, path, lambda: None)
            restarted.load_cache(now=NOW+1)
            assert not await restarted.refresh(now=NOW+3599)
            assert len(calls) == 1
    asyncio.run(run())


def test_loop_rechecks_wall_deadline_after_suspend_without_early_http(tmp_path, monkeypatch):
    from types import SimpleNamespace
    from ctb.market import calendar_feed as mod
    from ctb.market.economic_calendar import EconomicCalendar
    clock = SimpleNamespace(value=NOW)
    async def run():
        calls = []
        async def serve(request):
            calls.append(clock.value)
            if len(calls) == 2:
                feed.stop()
            return web.json_response([row()])
        app = web.Application()
        app.router.add_get("/", serve)
        async with TestServer(app) as server, aiohttp.ClientSession() as session:
            monkeypatch.setattr(mod, "SOURCE_URL", str(server.make_url("/")))
            monkeypatch.setattr(mod, "time", SimpleNamespace(time=lambda: clock.value))
            feed = mod.CalendarFeed(EconomicCalendar(), session, tmp_path/"c.json", lambda: None)
            async def simulated_wait(awaitable, timeout):
                if len(calls) == 1:
                    awaitable.close()
                    assert timeout <= 60, "a wall-clock deadline must not hide behind an hour-long monotonic sleep"
                    clock.value += 7201
                    raise asyncio.TimeoutError
                return await awaitable
            monkeypatch.setattr(mod, "asyncio", SimpleNamespace(wait_for=simulated_wait, TimeoutError=asyncio.TimeoutError))
            await feed.loop()
            assert calls == [NOW, NOW+7201]
            assert feed.calendar.status(now=clock.value)["age_s"] == 0
    asyncio.run(run())
