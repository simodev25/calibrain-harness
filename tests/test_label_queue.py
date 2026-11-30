"""Isolated SQLite evaluation queue regressions; no broker or model requests."""
import asyncio
from types import SimpleNamespace

import pytest

from ctb.db import DB
from ctb.evaluation import labeler as mod

NOW = 1_800_000_000
STAMP = NOW - 3600
FULL = [(STAMP * 1000, 100, 101, 99, 100.5)]


@pytest.fixture
def setup(tmp_path, monkeypatch):
    monkeypatch.setattr(mod, "time", SimpleNamespace(time=lambda: NOW))
    db = DB(tmp_path/"queue.db")
    def add(symbol="GAP", **fields):
        return db.insert("decisions", {"ts": STAMP, "symbol": symbol, "price": 100,
            "sl_bp": 50, "tp_bp": 100, "horizon_min": 1, "market_id": "mt5:A", **fields})
    try:
        yield db, add
    finally:
        db.conn.close()


def test_400_history_gaps_cannot_starve_a_later_complete_prediction(setup):
    db, add = setup
    blocked = [add() for _ in range(400)]
    later = add("GOOD")
    calls, events = [], []
    async def fetch(symbol, *_):
        calls.append(symbol)
        return FULL if symbol == "GOOD" else []
    worker = mod.Labeler(db, None, lambda *args: events.append(args), fetcher=fetch, market_id="mt5:A")
    async def run():
        assert await worker.run_once() == 0
        assert await worker.run_once() == 1
    asyncio.run(run())
    assert calls == ["GAP", "GOOD"]
    assert db.one("SELECT label_json FROM decisions WHERE id=?", (later,))["label_json"]["bars"] == 1
    assert all(r["label_json"] is None for r in db.query("SELECT label_json FROM decisions WHERE id<=?", (blocked[-1],)))
    assert any(kind == "labels" and data["count"] == 1 for kind, data in events)
    assert any(kind == "event" and data["kind"] == "label_progress" for kind, data in events)


def test_bounded_sweep_retries_an_old_gap_despite_continuous_arrivals(setup):
    db, add = setup
    first = [add() for _ in range(401)]
    recovered = False
    calls = []
    async def fetch(symbol, *_):
        calls.append(symbol)
        return FULL if recovered else []
    worker = mod.Labeler(db, None, lambda *_: None, fetcher=fetch, market_id="mt5:A")
    async def run():
        nonlocal recovered
        assert await worker.run_once() == 0  # first 400
        for _ in range(400):
            add("ARRIVAL")
        assert await worker.run_once() == 0  # remaining one from the original sweep
        assert calls == ["GAP", "GAP"]  # arrivals cannot extend the current sweep
        recovered = True
        assert await worker.run_once() == 400  # retries old records before arrivals
    asyncio.run(run())
    assert db.one("SELECT label_json FROM decisions WHERE id=?", (first[0],))["label_json"]
    assert db.one("SELECT label_json FROM decisions WHERE symbol='ARRIVAL' LIMIT 1")["label_json"] is None


def test_a_symbol_fetch_failure_does_not_block_other_symbols_and_is_retried(setup):
    db, add = setup
    bad, good = add("FAIL"), add("GOOD")
    failing = True
    async def fetch(symbol, *_):
        if symbol == "FAIL" and failing:
            raise RuntimeError("history transport down")
        return FULL
    events = []
    worker = mod.Labeler(db, None, lambda *args: events.append(args), fetcher=fetch, market_id="mt5:A")
    async def run():
        nonlocal failing
        assert await worker.run_once() == 1
        failing = False
        assert await worker.run_once() == 1
    asyncio.run(run())
    assert db.one("SELECT labeled_at FROM decisions WHERE id=?", (good,))["labeled_at"] == NOW
    assert db.one("SELECT labeled_at FROM decisions WHERE id=?", (bad,))["labeled_at"] == NOW
    assert any(k == "event" and d["kind"] == "label_progress" and "history errors=1" in d["message"] for k,d in events)


def test_queue_preserves_source_horizon_expiry_and_restart_rules(setup):
    db, add = setup
    foreign = add("FOREIGN", market_id="mt5:B")
    immature = add("FUTURE", ts=NOW)
    expired = add("OLD", ts=NOW-4*86400)
    fresh_gap = add("GAP")
    calls = []
    async def fetch(symbol, *_):
        calls.append(symbol)
        return []
    worker = mod.Labeler(db, None, lambda *_: None, fetcher=fetch, market_id="mt5:A")
    assert asyncio.run(worker.run_once()) == 0
    assert db.one("SELECT label_json FROM decisions WHERE id=?", (expired,))["label_json"] == {"unlabelable": True}
    for key in (foreign, immature, fresh_gap):
        assert db.one("SELECT label_json FROM decisions WHERE id=?", (key,))["label_json"] is None
    resumed = mod.Labeler(db, None, lambda *_: None, fetcher=fetch, market_id="mt5:A")
    assert asyncio.run(resumed.run_once()) == 0
    assert calls == ["OLD", "GAP", "GAP"]


def test_unchanged_gap_progress_is_not_logged_every_minute(setup):
    db, add = setup
    add()
    async def fetch(*_): return []
    events = []
    worker = mod.Labeler(db, None, lambda *args: events.append(args), fetcher=fetch, market_id="mt5:A")
    async def run():
        for _ in range(3):
            assert await worker.run_once() == 0
    asyncio.run(run())
    progress = [d for k,d in events if k == "event" and d["kind"] == "label_progress"]
    assert len(progress) == 1
    assert "gaps=1" in progress[0]["message"] and "mature pending=1" in progress[0]["message"]


def test_returned_partial_path_is_never_filled_to_fabricate_a_score(setup):
    db, add = setup
    item = add(horizon_min=2)
    async def fetch(*_): return FULL
    worker = mod.Labeler(db, None, lambda *_: None, fetcher=fetch, market_id="mt5:A")
    assert asyncio.run(worker.run_once()) == 0
    assert db.one("SELECT labeled_at FROM decisions WHERE id=?", (item,))["labeled_at"] is None


def test_walk_forward_availability_timestamp_is_after_history_arrives(setup, monkeypatch):
    db, add = setup
    item = add()
    async def delayed_history(*_):
        monkeypatch.setattr(mod, "time", SimpleNamespace(time=lambda: NOW + 80))
        return FULL
    worker = mod.Labeler(db, None, lambda *_: None, fetcher=delayed_history, market_id="mt5:A")
    assert asyncio.run(worker.run_once()) == 1
    assert db.one("SELECT labeled_at FROM decisions WHERE id=?", (item,))["labeled_at"] == NOW + 80


def test_lower_id_maturing_after_cursor_is_revisited_next_sweep(setup, monkeypatch):
    db, add = setup
    slow = add("SLOW", ts=NOW-30)
    for _ in range(401):
        add()
    calls = []
    async def fetch(symbol, *_):
        calls.append(symbol)
        return [(NOW*1000, 100, 101, 99, 100.5)] if symbol == "SLOW" else []
    worker = mod.Labeler(db, None, lambda *_: None, fetcher=fetch, market_id="mt5:A")
    async def run():
        assert await worker.run_once() == 0
        monkeypatch.setattr(mod, "time", SimpleNamespace(time=lambda: NOW+600))
        assert await worker.run_once() == 0  # finishes original higher-ID sweep
        assert "SLOW" not in calls
        assert await worker.run_once() == 1  # new sweep includes newly mature lower ID
    asyncio.run(run())
    assert db.one("SELECT labeled_at FROM decisions WHERE id=?", (slow,))["labeled_at"] == NOW+600


def test_restart_mid_sweep_rescans_without_losing_later_complete_rows(setup):
    db, add = setup
    for _ in range(400):
        add()
    target = add("GOOD")
    async def fetch(symbol, *_): return FULL if symbol == "GOOD" else []
    async def run():
        initial = mod.Labeler(db, None, lambda *_: None, fetcher=fetch, market_id="mt5:A")
        assert await initial.run_once() == 0
        restarted = mod.Labeler(db, None, lambda *_: None, fetcher=fetch, market_id="mt5:A")
        assert await restarted.run_once() == 0
        assert await restarted.run_once() == 1
    asyncio.run(run())
    assert db.one("SELECT labeled_at FROM decisions WHERE id=?", (target,))["labeled_at"] == NOW
