import asyncio
import json
import sqlite3
import subprocess
import sys
from pathlib import Path

from ctb.backtest.history import DAY, HistoryRequest, Period
from ctb.backtest.journal import BacktestJournal
from ctb.backtest.replay import calendar_at
from ctb.backtest.service import BacktestService
from ctb.market.economic_calendar import CONTEXT_VERSION, SOURCE
from test_backtest_jobs import dataset

T = 1796256000
MARKET = "mt5:fixture"
SYMBOL = "EURUSD.pro"


def observation(ts, **kwargs):
    return {"symbol": SYMBOL, "status": "healthy", "available": True, "blocked": False,
            "fetched_at": ts - 600, "age_s": 600, "coverage_start": T - 86_400, "coverage_end": T + 172_800,
            "events": [], "active_events": [], "source": SOURCE, "context_version": CONTEXT_VERSION, **kwargs}


def source(tmp_path, rows):
    path = tmp_path / "source.db"
    with sqlite3.connect(path) as db:
        db.execute("CREATE TABLE decisions(ts REAL, symbol TEXT, market_id TEXT, probe TEXT, decision_json TEXT, state_json TEXT)")
        db.executemany("INSERT INTO decisions VALUES (?,?,?,?,?,?)", (
            (ts, sym, market, probe, json.dumps({"meta": {"calendar_risk": risk}}), None)
            for ts, sym, market, probe, risk in rows
        ))
    return path


def test_local_archive_has_no_lookahead_and_stops_at_new_invalid_control(tmp_path):
    from ctb.backtest.calendar_archive import export_calendar

    start = T + 43_200
    before = start - 898
    failed = start + 75
    path = source(tmp_path, [
        (before, SYMBOL, MARKET, None, observation(before)),
        (start, SYMBOL, "mt5:other", None, observation(start, blocked=True)),
        (start, "GBPUSD.pro", MARKET, None, observation(start, blocked=True)),
        (start, SYMBOL, MARKET, "repeat", observation(start, blocked=True)),
        (start + 3, SYMBOL, MARKET, None, observation(start + 3, age_s=602)),
        (failed, SYMBOL, MARKET, None, observation(failed, status="stale", available=False)),
    ])
    original = path.read_bytes()
    rows = export_calendar(path, symbol=SYMBOL, market_id=MARKET, period=Period(T*1000, T*1000+DAY))
    assert calendar_at(rows, SYMBOL, start*1000)["published_ms"] == before*1000
    assert calendar_at(rows, SYMBOL, (start+4)*1000)["available"] is False
    assert calendar_at(rows, SYMBOL, (start+5)*1000)["blocked"] is False
    assert calendar_at(rows, SYMBOL, failed*1000)["available"] is False
    assert path.read_bytes() == original


def test_archive_caps_freshness_coverage_and_event_boundaries(tmp_path):
    from ctb.backtest.calendar_archive import export_calendar

    before = T + 3600
    pause = before + 1200
    next_check = before + 2400
    risk = {"time": pause, "title": "CPI"}
    path = source(tmp_path, [
        (before, SYMBOL, MARKET, None, observation(before, events=[risk])),
        (pause, SYMBOL, MARKET, None, observation(pause, blocked=True, active_events=[risk], resume_after=pause+180)),
        (next_check, SYMBOL, MARKET, None, observation(next_check, fetched_at=next_check-7100,
                                                       age_s=7100, coverage_end=next_check+950)),
        (next_check+1000, SYMBOL, MARKET, None, observation(next_check+1000, fetched_at=next_check-6100, age_s=7100)),
    ])
    rows = export_calendar(path, market_id=MARKET, symbol=SYMBOL, period=Period(T*1000,T*1000+DAY))
    assert [r["end_ms"]//1000 for r in rows] == [pause-900,pause+180,next_check+50,next_check+1100]
    assert calendar_at(rows, SYMBOL, (pause+200)*1000)["available"] is False
    assert calendar_at(rows, SYMBOL, pause*1000)["blocked"] is True


def test_calendar_export_cli_never_overwrites(tmp_path):
    path = source(tmp_path, [])
    output = tmp_path / "existing.json"
    output.write_text("untouched")
    cmd = [sys.executable, str(Path("scripts/backtest_calendar_export.py").resolve()), "--db", str(path),
           "--market-id", MARKET, "--symbol", SYMBOL, "--from", "2026-12-03", "--to", "2026-12-03",
           "--output", str(output)]
    result = subprocess.run(cmd, capture_output=True, text=True)
    assert result.returncode != 0 and "exists" in result.stderr
    assert output.read_text() == "untouched"


def test_failed_model_call_uses_invalid_state_check_as_barrier(tmp_path):
    from ctb.backtest.calendar_archive import export_calendar

    start = T + 3600
    fail = start + 300
    path = source(tmp_path, [(start, SYMBOL, MARKET, None, observation(start))])
    with sqlite3.connect(path) as db:
        db.execute("INSERT INTO decisions VALUES (?,?,?,?,?,?)", (fail, SYMBOL, MARKET, None, None,
                   json.dumps({"economic_calendar": observation(fail, status="stale", available=False, blocked=True)})))
    rows = export_calendar(path, symbol=SYMBOL, market_id=MARKET, period=Period(T*1000,T*1000+DAY))
    assert calendar_at(rows, SYMBOL, (fail-1)*1000)["blocked"] is False
    assert not calendar_at(rows, SYMBOL, (fail+1)*1000)["available"]


def test_observation_arriving_late_can_cover_start_of_export(tmp_path):
    from ctb.backtest.calendar_archive import export_calendar

    path = source(tmp_path, [(T-901, SYMBOL, MARKET, None, observation(T-3))])
    rows = export_calendar(path, symbol=SYMBOL, market_id=MARKET, period=Period(T*1000,T*1000+DAY))
    result = calendar_at(rows, SYMBOL, T*1000)
    assert result["blocked"] is False and result["published_ms"] == (T-3)*1000


def test_preview_counts_calendar_coverage_at_candidate_time_and_freezes_archive(tmp_path, monkeypatch):
    from dataclasses import replace

    from ctb.backtest.provider import Tariff
    from ctb.backtest.runtime import runtime_manifest
    from ctb.config import Settings

    d = dataset()
    a, b = d.candidates
    c = b + 60_000
    d = replace(d, candidates=(a, b, c)).sealed()
    rows = [{"symbol": d.request.symbol, "start_ms": t, "end_ms": t+50, "published_ms": t+offset,
             "blocked": veto, "source": "fixture"} for t, offset, veto in [(a, 0, False), (b, 0, True), (c, 1, False)]]
    path = tmp_path / "calendar.json"
    path.write_text(json.dumps(rows))
    monkeypatch.setenv("CTB_BACKTEST_CALENDAR_ARCHIVE", str(path))

    class Fake:
        available = True
        tariff = Tariff("typesafe/jev-1.14", 10, "fixture")

        async def ask(self, payload):
            raise AssertionError("preview must not call Jev")

    async def verify():
        db = BacktestJournal(tmp_path / "replay.db")
        svc = BacktestService(db, lambda _: asyncio.sleep(0, result=d), Fake())
        settings = Settings(model_id=Fake.tariff.model)
        p = await svc.preview(d.request, manifest=runtime_manifest(settings,d.request,None))
        assert p["calendar_coverage"] == {"clear": 1, "blocked": 1, "unknown": 1}
        path.write_text("[]")
        assert calendar_at(db.preview(p["id"])[1]["calendar"], d.request.symbol, a)["blocked"] is False
        await svc.close()
    asyncio.run(verify())


def test_preview_only_uses_scoped_archive_for_verified_historical_market(tmp_path, monkeypatch):
    from dataclasses import replace

    from ctb.backtest.runtime import runtime_manifest
    from ctb.config import Settings

    d = dataset()
    a, b = d.candidates
    rows = [{"symbol": d.request.symbol, "start_ms": t, "end_ms": t+50, "published_ms": t,
             "blocked": False, "source": "fixture", "market_id": market}
            for t, market in [(a, MARKET), (b, "mt5:other")]]
    path = tmp_path / "calendar.json"
    path.write_text(json.dumps(rows))
    monkeypatch.setenv("CTB_BACKTEST_CALENDAR_ARCHIVE", str(path))

    async def verify():
        db = BacktestJournal(tmp_path / "replay.db")
        svc = BacktestService(db, lambda _: asyncio.sleep(0, result=replace(d, market_id=MARKET).sealed()), None)
        p = await svc.preview(d.request, manifest=runtime_manifest(Settings(), d.request, None))
        assert p["calendar_coverage"] == {"clear": 1, "blocked": 0, "unknown": 1}
        assert len(db.preview(p["id"])[1]["calendar"]) == 1
        await svc.close()
    asyncio.run(verify())
