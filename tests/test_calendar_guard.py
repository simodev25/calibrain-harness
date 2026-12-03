import asyncio
from types import SimpleNamespace as NS

import pytest

from test_mt5_executor import executor, entry
from test_economic_calendar import NOW, calendar, row


@pytest.mark.parametrize("explore", [False, True])
def test_policy_calendar_is_a_hard_gate(explore):
    from ctb.config import Settings
    from ctb.policy import decide
    from test_v3 import _meta, _parsed
    risk = calendar().risk("EURUSD.pro", now=NOW+3600)
    result = decide(_parsed(.8, .1, .1, .8), _meta(calendar_risk=risk),
                    Settings(exploration_mode=explore), has_position=False)
    assert result.action == "flat"
    assert any("calendar" in r for r in result.gate_kinds["hard"])


@pytest.mark.parametrize("guard", [None, lambda _: None, lambda _: {}, lambda _: {"blocked": 0},
                                   lambda _: {"blocked": True, "reason": "calendar pause"}])
def test_invalid_or_blocked_entry_guard_cannot_create_intent(executor, guard):
    executor.s.trading_enabled = True
    executor.entry_guard = guard
    result = asyncio.run(entry(executor))
    assert not result["ok"] and "calendar" in result["reason"]
    assert not executor.db.query("SELECT * FROM trades")
    assert not executor.client.sdk.sent


def test_raising_guard_is_unknown_risk_not_a_crash_or_trade(executor):
    def guard(_): raise RuntimeError("unavailable")
    executor.entry_guard = guard
    executor.s.trading_enabled = True
    result = asyncio.run(entry(executor))
    assert not result["ok"] and "calendar" in result["reason"]
    assert not executor.client.sdk.sent


@pytest.mark.parametrize("boundary", ["event", "expiry"])
def test_sizing_crosses_calendar_boundary_without_order_intent(executor, boundary):
    clock = NS(now=NOW+2699 if boundary == "event" else NOW+7199)
    cal = calendar([row(country="USD" if boundary == "event" else "JPY")])
    executor.entry_guard = lambda s: cal.risk(s, now=clock.now)
    executor.s.trading_enabled = True
    original = executor.client.call
    async def call(name, args=None):
        result = await original(name, args)
        if name == "size_order":
            clock.now += 2
        return result
    executor.client.call = call
    result = asyncio.run(entry(executor))
    assert not result["ok"] and "calendar" in result["reason"]
    assert not executor.db.query("SELECT * FROM trades")
    assert not executor.client.sdk.sent
    assert executor.s.trading_enabled is True


def test_entry_waiting_for_lock_rechecks_current_calendar(executor):
    clock = NS(now=NOW+2699)
    cal = calendar()
    executor.entry_guard = lambda s: cal.risk(s, now=clock.now)
    executor.s.trading_enabled = True
    async def run():
        await executor._entry_lock.acquire()
        opening = asyncio.create_task(entry(executor))
        await asyncio.sleep(0)
        clock.now += 2
        executor._entry_lock.release()
        assert not (await opening)["ok"]
        assert not executor.client.sdk.sent
    asyncio.run(run())


def test_calendar_outage_does_not_stop_closes_or_reconciliation(executor):
    async def run():
        executor.s.trading_enabled = True
        executor.entry_guard = lambda _: {"blocked": False}
        assert (await entry(executor))["ok"]
        protected = executor.client.sdk.pos[0]
        assert protected.sl and protected.tp
        executor.entry_guard = lambda _: {"blocked": True, "reason": "calendar unavailable"}
        assert await executor.close("EURUSD.pro", "time_stop")
        assert any(n == "close_position" for n, _ in executor.client.calls)
        from test_mt5_executor import deal
        qty = protected.volume
        executor.client.sdk.pos = []
        executor.client.sdk.history_deals_get = lambda *args: (deal(101, 0, qty), deal(101, 1, qty))
        await executor.sync()
        assert executor.db.one("SELECT status FROM trades")["status"] == "closed"
        assert executor.s.trading_enabled is True
    asyncio.run(run())


def test_features_keep_schedule_metadata_but_never_mirror_economic_text():
    from ctb.config import Settings
    from ctb.features import build_state, mirror_state
    from ctb.market.mt5 import Mt5Feed
    from ctb.market.store import MarketStore
    from test_mt5_market import FeedClient
    async def run():
        store = MarketStore(["EURUSD.pro"])
        feed = Mt5Feed(store, FeedClient())
        await feed.warmup()
        risk = calendar().risk("EURUSD.pro", now=NOW)
        state, meta = build_state(store, "EURUSD.pro", Settings(symbols=["EURUSD.pro"]), calendar_risk=risk)
        assert state["economic_calendar"]["actuals_available"] is False
        assert meta["calendar_risk"] == risk
        assert meta["context_version"] == "instrument-news-calendar-v1"
        assert "economic_calendar" not in mirror_state(state)
        feed.stop()
    asyncio.run(run())


def test_model_response_crossing_into_pause_records_current_hard_gate(tmp_path, monkeypatch):
    from ctb import engine as mod, runs
    from ctb.config import Settings
    from ctb.kairos.client import KairosResult
    from ctb.market.mt5 import Mt5Feed
    from test_mt5_market import FeedClient
    monkeypatch.setenv("OPENROUTER_API_KEY", "offline-only")
    clock = NS(now=NOW+2709)
    monkeypatch.setattr(mod, "time", NS(time=lambda: clock.now))
    from ctb.market import mt5 as feed_mod
    monkeypatch.setattr(feed_mod, "time", NS(time=lambda: clock.now))
    async def run():
        e = mod.Engine(Settings(db_path=tmp_path/"cross.db", symbols=["EURUSD.pro"], venue="mt5",
            decision_tf="1", horizon_bars=2, bracket_mode="atr", symmetrize=False, mt5_commission_bp=0.,
            exploration_mode=True, require_validated=False, require_big_move=False, trade_trigger="every_bar"))
        client = FeedClient()
        client.now = int(clock.now)//60*60
        feed = Mt5Feed(e.store, client)
        try:
            await feed.warmup()
            e.s.market_id = e.store.context["market_id"]
            e.run = runs.ensure(e.db, e.s)
            await e._refresh_validation()
            e.mcp = NS(connected=True)
            e.kairos = e._model_client()
            e.probe_rate = 0
            e.calendar = calendar([row(date="2026-11-27T13:00:10+00:00")])
            async def ask(state, questions):
                assert state["economic_calendar"]["blocked"] is False
                clock.now += 2
                answers = {}
                for name, q in questions.items():
                    if q["type"] == "noul":
                        answers[name] = {"type": "noul", "noul": .95}
                    elif q["type"] == "score":
                        answers[name] = {"type": "score", "score": 4, "probabilities": [0, 0, 0, 0, 1]}
                    else:
                        options = list(q["criteria"])
                        probs = ({ "target_first": .95, "stop_first": .02, "neither": .03} if name == "long_bracket"
                                 else {"target_first": .02, "stop_first": .95, "neither": .03} if name == "short_bracket"
                                 else {k: 1/len(options) for k in options})
                        answers[name] = {"type": q["type"], "choice": max(probs, key=probs.get), "probabilities": probs}
                return KairosResult(answers=answers, usage={}, metadata={}, latency_ms=1, attempts=1, request_bytes=10)
            monkeypatch.setattr(e.kairos, "ask", ask)
            result = await e.decide("EURUSD.pro")
            assert result["action"] == "flat"
            assert result["decision_json"]["meta"]["calendar_risk"]["blocked"] is True
            assert any("calendar" in reason for reason in result["decision_json"]["gate_kinds"]["hard"])
            assert not e.db.query("SELECT * FROM trades")
        finally:
            feed.stop()
            e.db.conn.close()
    asyncio.run(run())
