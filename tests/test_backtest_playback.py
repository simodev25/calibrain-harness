import asyncio
from dataclasses import replace

import pytest
from aiohttp import web
from aiohttp.test_utils import TestClient, TestServer

from ctb.backtest.history import Candle, MINUTE
from ctb.backtest.journal import BacktestJournal, Budget
from ctb.backtest.routes import register_backtest_routes
from test_backtest_jobs import dataset


@pytest.fixture
def archive(tmp_path):
    base = dataset()
    first, second = base.candidates
    end = base.request.period.end_ms

    def candle(start, length):
        return Candle(start, start + length, 100, 103, 99, 102, 10, 1)

    data = replace(base, bars={
        "5": (candle(first - 5 * MINUTE, 5 * MINUTE), candle(first, 5 * MINUTE)),
        "1": tuple(candle(end + i * MINUTE, MINUTE) for i in range(10)),
    }).sealed()
    db = BacktestJournal(tmp_path / "replay.db")
    p = db.save_preview(data, 10)
    r = db.admit(p["id"], "one", Budget(2, 20))
    yield db, p["id"], r["id"], first, second, end
    db.close()


def original(at, exit_at):
    return {"at_ms": at, "action": "long", "model_status": "ok", "forecast": {"sl_bp": 100, "tp_bp": 200},
            "outcomes": {"original": {"status": "closed", "entry": {"status": "filled", "at_ms": at + 500,
                                                                  "price": 100},
                                      "exit_ms": exit_at, "reason": "target", "price": 102, "net_r": 2}}}


def all_events(page):
    return [e for frame in page["frames"] for e in frame["events"]]


def test_active_replay_hides_future_execution(archive):
    from ctb.backtest.playback import playback_page

    db, _, run, first, second, _ = archive
    db.step(run, 0, original(first, second + MINUTE))
    before = playback_page(db, run_id=run)
    assert before["available_to_ms"] == first
    assert [e["kind"] for e in all_events(before)] == ["decision"]
    assert "net_r" not in str(before)
    db.step(run, 1, {"at_ms": second, "action": "flat", "model_status": "ok", "reason": "calendar veto"})
    after = playback_page(db, run_id=run, after_ms=first)
    assert [(e["kind"], e.get("sl"), e.get("tp")) for e in all_events(after)] == [
        ("entry", 99, 102), ("decision", None, None)]
    assert all_events(after)[1]["reason"] == "calendar veto"


@pytest.mark.parametrize("status", ["stopped", "interrupted", "budget_reached", "completed"])
def test_missing_steps_keep_playback_bounded(archive, status):
    from ctb.backtest.playback import playback_page

    db, _, run, first, second, _ = archive
    db.step(run, 0, original(first, second + MINUTE))
    db.finish(run, status)
    assert playback_page(db, run_id=run)["available_to_ms"] == first


def test_complete_replay_exposes_exact_exit_without_open_candle(archive):
    from ctb.backtest.playback import playback_page

    db, _, run, first, second, end = archive
    exit_at = end + 6 * MINUTE + 200
    db.step(run, 0, original(first, exit_at))
    db.step(run, 1, {"at_ms": second, "action": "flat", "model_status": "ok"})
    db.finish(run, "completed")
    page = playback_page(db, run_id=run)
    assert page["available_to_ms"] == exit_at
    assert [f["at_ms"] for f in page["frames"] if f.get("candle")] == [first, second, end + 5 * MINUTE]
    assert all_events(page)[-1]["net_r"] == 2
    assert all_events(page)[-1]["at_ms"] == exit_at


def test_replay_route_pagination_and_missing_original_snapshot(archive):
    db, preview, run, first, _, _ = archive
    db.step(run, 0, {"at_ms": first, "action": "flat", "model_status": "ok"})

    async def verify():
        from types import SimpleNamespace

        app = web.Application()
        # Intentionally no provider, importer or execution capabilities.
        register_backtest_routes(app, lambda: SimpleNamespace(journal=db), catalogue=lambda: [])
        async with TestClient(TestServer(app)) as c:
            path = f"/api/backtests/previews/{preview}/replay"
            r = await c.get(path + "?limit=1")
            assert r.status == 200
            p = await r.json()
            assert p["next_after_ms"] == first
            p = await (await c.get(path + f"?limit=1&after_ms={first}")).json()
            assert len(p["frames"]) == 1 and p["frames"][0]["at_ms"] > first
            assert (await c.get(path + "?limit=501")).status == 400
            with db.conn:
                db.conn.execute("UPDATE previews SET data=? WHERE id=?", (b"unreadable", preview))
                db.conn.execute("DELETE FROM preview_summaries WHERE id=?", (preview,))
            p = await (await c.get(f"/api/backtests/runs/{run}/replay")).json()
            assert p["price_available"] is False
            assert [e["kind"] for e in all_events(p)] == ["decision"]
            from ctb.backtest.service import BacktestService
            assert BacktestService(db, None, None).describe(db.get(run))["symbol"] == "Unknown instrument"

    asyncio.run(verify())


def test_completed_replay_can_resolve_unknown_exit_without_faking_a_close(archive):
    from ctb.backtest.playback import playback_page

    db, _, run, first, second, end = archive
    r = original(first, end + MINUTE)
    r["mature_ms"] = end + MINUTE
    r["outcomes"]["original"].update(status="indeterminate", exit_ms=None, price=None, net_r=None, reason="missing_exit")
    db.step(run, 0, r)
    db.step(run, 1, {"at_ms": second, "action": "flat", "model_status": "ok"})
    db.finish(run, "completed")
    events = all_events(playback_page(db, run_id=run))
    assert events[-1]["kind"] == "execution_status"
    assert events[-1]["at_ms"] == end + 2 * MINUTE
    assert not any(e["kind"] == "exit" for e in events)


def test_replay_waits_for_release_of_indeterminate_position(archive):
    from ctb.backtest.playback import playback_page

    db, _, run, first, second, _ = archive
    r = original(first, second)
    r["mature_ms"] = first + MINUTE
    r["outcomes"]["original"].update(status="indeterminate", exit_ms=None, price=None, net_r=None,
                                     reason="missing_exit_candle_or_spread", release_ms=second)
    db.step(run, 0, r)
    db.step(run, 1, {"at_ms": second, "action": "flat", "model_status": "ok"})
    page = playback_page(db, run_id=run)
    assert [(e["at_ms"], e["kind"]) for e in all_events(page)] == [
        (first, "decision"), (first+500, "entry"), (second, "execution_status"), (second, "decision")]


def test_next_replay_page_does_not_reload_old_steps(archive, monkeypatch):
    from ctb.backtest.playback import playback_page

    db, _, run, first, second, _ = archive
    db.step(run, 0, original(first, second + MINUTE))
    db.step(run, 1, {"at_ms": second, "action": "flat", "model_status": "ok"})
    assert playback_page(db, run_id=run, limit=1)["next_after_ms"] == first

    def unexpected(*args, **kwargs):
        pytest.fail("immutable steps were read again")

    monkeypatch.setattr(db, "steps", unexpected)
    assert playback_page(db, run_id=run, after_ms=first)["frames"][0]["at_ms"] == first + 500


@pytest.mark.parametrize("timeframe", ["1", "60"])
def test_new_cadences_replay_native_m1_and_only_closed_h1(timeframe):
    from ctb.backtest.playback import playback_page

    base = dataset()
    first, second = base.candidates
    end = base.request.period.end_ms
    candles = tuple(Candle(end+i*MINUTE, end+(i+1)*MINUTE, 100, 103, 99, 102, 10, 1)
                    for i in range(30))
    data = replace(base, request=replace(base.request, timeframe=timeframe),
                   bars={"1": candles, "60": (Candle(end-60*MINUTE, end, 100, 103, 99, 102, 10, 1),)})
    db = BacktestJournal(":memory:")
    p = db.save_preview(data, 10)
    r = db.admit(p["id"], "one", Budget(2, 20))
    exit_at = end + 30*MINUTE
    db.step(r["id"], 0, original(first, exit_at))
    db.step(r["id"], 1, {"at_ms": second, "action": "flat", "model_status": "ok"})
    db.finish(r["id"], "completed")
    page = playback_page(db, run_id=r["id"])
    assert all_events(page)[-1]["at_ms"] == exit_at
    bars = [f["at_ms"] for f in page["frames"] if f.get("candle")]
    assert bars == ([end+i*MINUTE for i in range(1, 31)] if timeframe == "1" else [end])
    db.close()


def test_h1_exit_tail_uses_broker_half_hour_alignment():
    from ctb.backtest.playback import playback_page

    base = dataset()
    first, second = base.candidates
    end = base.request.period.end_ms
    native_start = end - 90 * MINUTE
    fine = tuple(Candle(end+i*MINUTE, end+(i+1)*MINUTE, 100+i/100, 103, 99, 102, 10, 1)
                 for i in range(-30, 90))
    data = replace(base, request=replace(base.request, timeframe="60"), timezone="Asia/Kolkata",
                   bars={"1": fine, "60": (Candle(native_start, native_start+60*MINUTE, 100, 103, 99, 102, 10, 1),)})
    db = BacktestJournal(":memory:")
    p = db.save_preview(data, 10)
    work = db.admit(p["id"], "one", Budget(2, 20))
    db.step(work["id"], 0, original(first, end + 61*MINUTE))
    db.step(work["id"], 1, {"at_ms": second, "action": "flat", "model_status": "ok"})
    db.finish(work["id"], "completed")
    candles = [f["candle"] for f in playback_page(db, run_id=work["id"])["frames"] if f.get("candle")]
    assert [b[:2] for b in candles] == [(native_start, end-30*MINUTE), (end-30*MINUTE, end+30*MINUTE)]
    db.close()
