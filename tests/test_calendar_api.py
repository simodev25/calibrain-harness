import asyncio
from types import SimpleNamespace as NS

from test_economic_calendar import NOW, calendar, row
from test_openrouter_api import serve


def test_calendar_api_distinguishes_unknown_clear_pause_and_stale(tmp_path, monkeypatch):
    from ctb import engine as mod
    clock = NS(now=NOW)
    monkeypatch.setattr(mod, "time", NS(time=lambda: clock.now))
    async def check(client, engine):
        engine.s.trading_enabled = True
        response = await client.get("/api/calendar")
        assert response.status == 200
        body = await response.json()
        risk = body["symbols"]["EURUSD.pro"]
        assert risk["status"] == "unavailable" and risk["blocked"]
        engine.calendar = calendar()
        overview = await (await client.get("/api/overview")).json()
        assert overview["data"]["economic_calendar"]["status"] == "healthy"
        market = await (await client.get("/api/market/EURUSD.pro")).json()
        risk = market["economic_calendar"]
        assert risk == engine.calendar_risk("EURUSD.pro")
        assert not risk["blocked"] and risk["actuals_available"] is False
        assert risk["events"][0]["actual"] is None
        assert risk["events"][0]["forecast"] == "0.3%"
        clock.now += 3600
        body = await (await client.get("/api/calendar")).json()
        assert body["symbols"]["EURUSD.pro"]["blocked"]
        clock.now += 3601
        body = await (await client.get("/api/calendar")).json()
        assert body["status"]["status"] == "stale"
        assert body["status"]["age_s"] == 7201
        assert body["symbols"]["EURUSD.pro"]["blocked"]
        assert engine.s.trading_enabled is True
        assert (await client.post("/api/calendar", json={"blocked": False})).status == 405
    asyncio.run(serve(tmp_path, monkeypatch, check))


def test_calendar_log_recovery_then_same_block_is_visible_again(tmp_path, monkeypatch):
    from ctb import engine as mod
    from ctb.market.economic_calendar import parse_weekly
    clock = NS(now=NOW+3600)
    monkeypatch.setattr(mod, "time", NS(time=lambda: clock.now))
    async def check(client, engine):
        engine.calendar = calendar(at=NOW+3600)
        engine._calendar_events()
        engine._calendar_events()
        rows = engine.db.query("SELECT * FROM events WHERE kind='calendar_risk'")
        assert len(rows) == 1
        engine.calendar.install(parse_weekly([row(country="JPY")], fetched_at=clock.now), now=clock.now)
        engine._calendar_events()
        engine.calendar.install(parse_weekly([row()], fetched_at=clock.now), now=clock.now)
        engine._calendar_events()
        rows = engine.db.query("SELECT * FROM events WHERE kind='calendar_risk' ORDER BY id")
        assert len(rows) == 3
        assert "pause" in rows[0]["message"] and "no relevant event" in rows[1]["message"]
        assert rows[0]["message"] == rows[2]["message"]
    asyncio.run(serve(tmp_path, monkeypatch, check))
