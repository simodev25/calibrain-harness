"""Observable model idleness: actual engine behavior, no terminal/model requests."""
import asyncio
import json
from types import SimpleNamespace as NS

import pytest

from ctb import engine as mod
from ctb.config import Settings
from ctb.market.store import Bar


@pytest.mark.parametrize("age,reason", [(-3600, "future_quote"), (120, "stale_quote")])
def test_quote_block_is_logged_once_without_model_budget_or_requests(tmp_path, monkeypatch, age, reason):
    e = mod.Engine(Settings(db_path=tmp_path/"activity.db", venue="mt5", symbols=["EURUSD.pro"], decision_tf="1"))
    e.mcp = NS(connected=True)
    e.kairos = NS(configured=True)
    e.store.ws_connected = True
    e.store["EURUSD.pro"].ticker = {"quote_stale": True, "quote_age_s": age}
    async def run():
        q = asyncio.Queue()
        e.subscribers.add(q)
        assert await e.decide("EURUSD.pro") is None
        assert await e.decide("EURUSD.pro") is None
        events = e.db.query("SELECT * FROM events WHERE kind='model_blocked'")
        assert len(events) == 1
        assert reason in events[0]["message"]
        assert events[0]["symbol"] == "EURUSD.pro"
        assert e.budget.used() == 0
        assert q.qsize() == 1  # Log refreshes through real event pub/sub
    try:
        asyncio.run(run())
    finally:
        e.db.conn.close()


def test_waiting_for_a_new_bar_is_visible_and_recovery_is_not_a_fake_analysis(tmp_path, monkeypatch):
    e = mod.Engine(Settings(db_path=tmp_path/"waiting.db", venue="mt5", symbols=["EURUSD.pro"], decision_tf="1"))
    now = 1795698001
    monkeypatch.setattr(mod, "time", NS(time=lambda: now))
    # close_is_recent uses its own module clock; pass the engine's explicit now.
    e.mcp, e.kairos = NS(connected=True), NS(configured=True)
    e.store.ws_connected = True
    st = e.store["EURUSD.pro"]
    st.ticker = {"quote_stale": False}
    st.bars["1"] = [Bar((now-601)*1000, 1, 1, 1, 1, 1, None)]
    try:
        asyncio.run(e._refresh_validation())
        assert not e._analysis_ready("EURUSD.pro")
        assert not e._analysis_ready("EURUSD.pro")
        events = e.db.query("SELECT * FROM events WHERE kind='model_waiting'")
        assert len(events) == 1
        st.bars["1"] = [Bar((now-61)*1000, 1, 1, 1, 1, 1, None)]
        assert e._analysis_ready("EURUSD.pro")
        assert e._analysis_ready("EURUSD.pro")
        assert e.db.one("SELECT count(*) n FROM events WHERE kind='model_ready'")["n"] == 1
        assert not e.db.query("SELECT * FROM events WHERE kind='model_request'")
        assert e.budget.used() == 0
    finally:
        e.db.conn.close()


def test_block_dedup_does_not_hide_a_new_account_or_model(tmp_path):
    e = mod.Engine(Settings(db_path=tmp_path/"identity.db", venue="mt5", symbols=["EURUSD.pro"]))
    e.mcp, e.kairos = NS(connected=True), NS(configured=True)
    e.store.ws_connected = True
    e.store["EURUSD.pro"].ticker = {"quote_stale": True, "quote_age_s": -3600}
    try:
        assert not e._analysis_ready("EURUSD.pro")
        e.s.market_id = "mt5:new"
        assert not e._analysis_ready("EURUSD.pro")
        e.s.model_id = "typesafe/jev-1.13"
        assert not e._analysis_ready("EURUSD.pro")
        assert e.db.one("SELECT count(*) n FROM events WHERE kind='model_blocked'")["n"] == 3
    finally:
        e.db.conn.close()


def test_insufficient_history_does_not_emit_false_recovery_or_consume_more_budget(tmp_path, monkeypatch):
    e = mod.Engine(Settings(db_path=tmp_path/"history.db", venue="mt5", symbols=["EURUSD.pro"], decision_tf="1"))
    now = 1795698001
    monkeypatch.setattr(mod, "time", NS(time=lambda: now))
    e.mcp, e.kairos = NS(connected=True), NS(configured=True)
    e.store.ws_connected = True
    st = e.store["EURUSD.pro"]
    st.ticker = {"quote_stale": False, "lastPrice": 1.1}
    st.bars["1"] = [Bar((now-61)*1000, 1., 1., 1., 1., 1, None)]
    async def run():
        await e._refresh_validation()
        assert await e.decide("EURUSD.pro") is None
        used = e.budget.used()
        assert not e._analysis_ready("EURUSD.pro")
        assert await e.decide("EURUSD.pro") is None
        assert e.budget.used() == used
        assert e.db.one("SELECT count(*) n FROM events WHERE kind='model_blocked'")["n"] == 1
        assert e.db.one("SELECT count(*) n FROM events WHERE kind='model_ready'")["n"] == 0
    try:
        asyncio.run(run())
    finally:
        e.db.conn.close()


def test_flapping_quote_groups_log_transitions_without_unblocking_decisions(tmp_path, monkeypatch):
    symbol = "ADAUSD"
    e = mod.Engine(Settings(db_path=tmp_path/"flap.db", venue="mt5", symbols=[symbol], decision_tf="15"))
    now = 1795699830
    clock = NS(elapsed=0)
    monkeypatch.setattr(mod, "time", NS(time=lambda: now + clock.elapsed))
    monkeypatch.setattr(mod, "monotonic", lambda: clock.elapsed, raising=False)
    e.mcp, e.kairos = NS(connected=True), NS(configured=True)
    e.store.ws_connected = True
    st = e.store[symbol]
    old = Bar((now-1800)*1000, 1, 1, 1, 1, 1, None)

    async def run():
        q = asyncio.Queue()
        e.subscribers.add(q)
        async def check(elapsed, stale):
            clock.elapsed = elapsed
            st.ticker = {"quote_stale": stale, "quote_age_s": 34 if stale else 0.5}
            # Stale quotes must still refuse a real decision attempt even at a fresh close.
            st.bars["15"] = [Bar((now+elapsed-901)*1000, 1, 1, 1, 1, 1, None) if stale else old]
            assert await e.decide(symbol) is None

        for elapsed, stale in [(0, True), (5, False), (30, True), (31, True),
                               (40, False), (60, True), (70, False), (119, True), (119, False)]:
            await check(elapsed, stale)
        rows = e.db.query("SELECT * FROM events ORDER BY id")
        assert [r["kind"] for r in rows] == ["model_blocked", "model_waiting"]
        assert q.qsize() == 2
        assert "grouped" not in rows[0]["message"]

        await check(120, True)
        await check(125, False)
        rows = e.db.query("SELECT * FROM events ORDER BY id")
        assert [r["kind"] for r in rows] == ["model_blocked", "model_waiting", "model_blocked", "model_waiting"]
        assert "3 repeated transitions grouped" in rows[2]["message"]
        assert "3 repeated transitions grouped" in rows[3]["message"]
        assert [json.loads(q.get_nowait())["data"] for _ in range(q.qsize())] == [
            {k: r[k] for k in ("ts", "level", "kind", "symbol", "message")} for r in rows
        ]
        assert e.budget.used() == 0
    try:
        asyncio.run(run())
    finally:
        e.db.conn.close()


@pytest.mark.parametrize("changed,value", [
    ("market_id", "mt5:new"), ("model_id", "typesafe/jev-1.13"), ("decision_tf", "5"), (None, None),
])
def test_first_repeated_reason_in_new_context_or_symbol_is_visible(tmp_path, changed, value):
    e = mod.Engine(Settings(db_path=tmp_path/"scope.db", venue="mt5", symbols=["ADAUSD", "BCHUSD"], decision_tf="15"))
    e.mcp, e.kairos = NS(connected=True), NS(configured=True)
    e.store.ws_connected = True
    for symbol in e.s.symbols:
        e.store[symbol].ticker = {"quote_stale": True, "quote_age_s": 34}
    try:
        assert not e._analysis_ready("ADAUSD")
        symbol = "ADAUSD" if changed else "BCHUSD"
        if changed:
            setattr(e.s, changed, value)
        assert not e._analysis_ready(symbol)
        rows = e.db.query("SELECT * FROM events WHERE kind='model_blocked' ORDER BY id")
        assert [r["symbol"] for r in rows] == ["ADAUSD", symbol]
        assert all("[stale_quote]" in r["message"] for r in rows)
    finally:
        e.db.conn.close()


@pytest.mark.parametrize("changed,temporary", [
    ("market_id", "mt5:temporary"), ("model_id", "typesafe/jev-1.13"), ("decision_tf", "5"),
])
def test_ready_check_in_another_context_resets_repeat_window(tmp_path, monkeypatch, changed, temporary):
    symbol = "ADAUSD"
    e = mod.Engine(Settings(db_path=tmp_path/"round-trip.db", venue="mt5", symbols=[symbol], decision_tf="15"))
    now = 1795699801
    clock = NS(elapsed=0)
    monkeypatch.setattr(mod, "time", NS(time=lambda: now+clock.elapsed))
    monkeypatch.setattr(mod, "monotonic", lambda: clock.elapsed)
    e.mcp, e.kairos = NS(connected=True), NS(configured=True)
    e.store.ws_connected = True
    st = e.store[symbol]
    original = getattr(e.s, changed)
    try:
        st.ticker = {"quote_stale": True, "quote_age_s": 34}
        assert not e._analysis_ready(symbol)

        clock.elapsed = 5
        setattr(e.s, changed, temporary)
        asyncio.run(e._refresh_validation())
        st.ticker = {"quote_stale": False, "quote_age_s": 0.5}
        tf = e.s.decision_tf
        st.bars[tf] = [Bar((now-1-60*int(tf))*1000, 1, 1, 1, 1, 1, None)]
        assert e._analysis_ready(symbol)

        clock.elapsed = 10
        setattr(e.s, changed, original)
        st.ticker = {"quote_stale": True, "quote_age_s": 35}
        assert not e._analysis_ready(symbol)
        rows = e.db.query("SELECT kind, message FROM events ORDER BY id")
        assert [r["kind"] for r in rows] == ["model_blocked", "model_ready", "model_blocked"]
        assert "[stale_quote]" in rows[-1]["message"]
        assert e.budget.used() == 0
    finally:
        e.db.conn.close()


def test_future_quotes_and_disconnects_are_not_grouped(tmp_path):
    symbol = "ADAUSD"
    e = mod.Engine(Settings(db_path=tmp_path/"other-blockers.db", venue="mt5", symbols=[symbol]))
    e.mcp, e.kairos = NS(connected=True), NS(configured=True)
    e.store[symbol].ticker = {"quote_stale": True, "quote_age_s": -3600}
    try:
        for connected in (True, False, True, False):
            e.store.ws_connected = connected
            assert not e._analysis_ready(symbol)
        rows = e.db.query("SELECT message FROM events WHERE kind='model_blocked' ORDER BY id")
        assert [r["message"].split("[")[1].split("]")[0] for r in rows] == [
            "future_quote", "mt5_disconnected", "future_quote", "mt5_disconnected",
        ]
    finally:
        e.db.conn.close()
