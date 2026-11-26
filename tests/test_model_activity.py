"""Observable model idleness: actual engine behavior, no terminal/model requests."""
import asyncio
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
