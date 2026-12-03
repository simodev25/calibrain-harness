import asyncio
from dataclasses import replace
import hashlib
from types import SimpleNamespace
from unittest.mock import patch

import pytest

from ctb.config import Settings
from ctb.broker import mt5_executor
from ctb.db import DB
from ctb.engine import Engine
from ctb.supervisor.context import build_dossier
from ctb.supervisor.journal import SupervisorJournal
from ctb.supervisor.worker import ModelReply, ModelUnavailable, PositionSupervisor, SupervisorConfig
from test_supervisor_contract import raw, snapshot


class Model:
    def __init__(self):
        self.calls = []
        self.release = asyncio.Event()

    async def analyze(self, model_id, payload):
        self.calls.append((model_id, payload))
        await self.release.wait()
        return ModelReply(raw(), 1, 12, .001)


def worker(db, *, client, world):
    return PositionSupervisor(
        journal=SupervisorJournal(db), snapshots=lambda now: world["positions"], client=client,
        scope=lambda now: world["market"], entry_busy=lambda: world.get("busy", False),
        observation_quotes=lambda p, now: world.get("quote"),
        dossier=lambda p, now: build_dossier(p, now=now, decision=None, bars=[], events=[], headlines=[], calendar=None),
        clock=lambda: world["now"],
    )


def world():
    return {"market": "mt5:fixture", "positions": [snapshot()], "now": 1101}


def open_db(tmp_path):
    return DB(tmp_path / "supervisor.sqlite")


async def dispatch(w):
    await w.step()
    await asyncio.sleep(0)


def test_live_and_historical_supervisor_clocks_use_different_as_of_times(tmp_path):
    async def run():
        db = open_db(tmp_path)
        state, client = world(), Model()
        w = worker(db, client=client, world=state)
        try:
            state['positions'] = [snapshot(deadline_ts=6790)]  # 94m49s at capture
            w.configure(SupervisorConfig(True, 'fixture/a'))
            await dispatch(w)
            client.release.set()
            await w._task
            state.update(now=1161, positions=[snapshot(deadline_ts=6790, quote_ts=1161)])
            row = w.view()['positions'][0]
            assert row.get('minutes_remaining') == 94
            assert w.journal.history('mt5:fixture', 8)[0].get('minutes_remaining_at_capture') == 95
        finally:
            await w.stop()
            db.conn.close()
    asyncio.run(run())


@pytest.mark.parametrize('urgency', ['stop_long', 'stop_short', 'deadline', 'giveback_long', 'giveback_short',
                                     'ordinary', 'foreign_peak', 'tiny_peak', 'aged_waiter'])
def test_review_prioritizes_urgent_positions_with_bounded_wait(tmp_path, urgency):
    async def run():
        db = open_db(tmp_path)
        state, client = world(), Model()
        w = worker(db, client=client, world=state)
        try:
            now = 10000
            quiet = snapshot(opened_ts=now-(4000 if urgency=='aged_waiter' else 600), deadline_ts=now+7200,
                             entry=100, sl=90, tp=115, bid=100, ask=101, quote_ts=now)
            candidate = replace(quiet, trade_id=9, ticket=9, symbol='OTHER', opened_ts=now-300)
            if urgency in ('stop_long', 'aged_waiter'):
                candidate = replace(candidate, bid=91, ask=94)
            elif urgency=='stop_short':
                candidate = replace(candidate, side='short', sl=110, tp=85, bid=106, ask=109)
            elif urgency=='deadline':
                candidate = replace(candidate, deadline_ts=now+180)
            elif urgency in ('giveback_long', 'giveback_short', 'foreign_peak', 'tiny_peak'):
                short = urgency=='giveback_short'
                candidate = (replace(candidate, side='short', sl=110, tp=85, bid=97, ask=98) if short
                             else replace(candidate, bid=102, ask=103))
                bid, ask = (90,91) if short else (104,105) if urgency=='tiny_peak' else (109,110)
                w.journal.append_quotes([dict(market_id='other' if urgency=='foreign_peak' else state['market'],
                    trade_id=9, observed_at=now-60, quote_ts=now-61, bid=bid, ask=ask)], now=now)
            state.update(now=now, positions=[quiet,candidate])
            w.configure(SupervisorConfig(True, 'fixture/a'))
            await dispatch(w)
            expect_urgent = urgency in ('stop_long','stop_short','deadline','giveback_long','giveback_short')
            assert [v['position']['symbol'] for _,v in client.calls] == ['OTHER' if expect_urgent else 'TEST']
        finally:
            await w.stop()
            db.conn.close()
    asyncio.run(run())


@pytest.mark.parametrize("change", ["closed", "stop", "disable", "toggle", "model", "account", "desync",
                                     "quote", "sl", "tp", "size", "deadline"])
def test_slow_result_invalidated(tmp_path, change):
    async def run():
        db = open_db(tmp_path)
        state, client = world(), Model()
        w = worker(db, client=client, world=state)
        w.configure(SupervisorConfig(True, "fixture/a"))
        await dispatch(w)
        assert len(client.calls) == 1
        if change == "stop":
            await w.stop()
        elif change in ("disable", "toggle", "model"):
            w.configure(SupervisorConfig(change == "model", "fixture/b" if change == "model" else "fixture/a"))
            if change == "toggle":
                w.configure(SupervisorConfig(True, "fixture/a"))
        elif change == "closed":
            state["positions"] = []
        elif change in ("account", "desync"):
            state["market"] = "mt5:foreign" if change == "account" else None
        else:
            p = state["positions"][0]
            state["positions"] = [replace(p, **{
                "quote": {"quote_ts":1000}, "sl":{"sl":103}, "tp":{"tp":121},
                "size":{"qty":.2}, "deadline":{"deadline_ts":1550},
            }[change])]
        client.release.set()
        await asyncio.sleep(0)
        assert SupervisorJournal(db).history("mt5:fixture", 8)[0]["status"] in {"stale", "cancelled"}
        assert not any(row["latest"] and row["latest"]["current"] for row in w.view()["positions"])
        await w.stop()
        db.conn.close()
    asyncio.run(run())


def test_results_expire_and_worker_defers_to_entry_without_duplicate_calls(tmp_path):
    async def run():
        db = open_db(tmp_path)
        state, client = world(), Model()
        w = worker(db, client=client, world=state)
        await dispatch(w)
        assert not client.calls
        w.configure(SupervisorConfig(True, "fixture/a"))
        state["busy"] = True
        await dispatch(w)
        assert not client.calls
        state["busy"] = False
        await dispatch(w)
        await dispatch(w)
        assert len(client.calls) == 1
        client.release.set()
        await asyncio.sleep(0)
        assert w.view()["positions"][0]["latest"]["current"] is True
        state["now"] = 1240
        state["positions"] = [snapshot(quote_ts=1240)]
        assert w.view()["positions"][0]["latest"]["current"] is False
        await w.stop()
        db.conn.close()
    asyncio.run(run())


def test_paid_truncation_is_recorded_as_one_failed_attempt_not_an_active_review(tmp_path):
    class Truncated:
        async def analyze(self, *_):
            raise ModelUnavailable("provider_output_truncated", latency_ms=51, cost_usd=.0007)

    async def run():
        db = open_db(tmp_path)
        w = worker(db, client=Truncated(), world=world())
        try:
            w.configure(SupervisorConfig(True, "fixture/a"))
            await dispatch(w)
            await w._task
            row = w.view()["positions"][0]["latest"]
            assert (row["status"], row["current"], row["reason"]) == ("error", False, "provider_output_truncated")
            assert (row["attempts"], row["latency_ms"], row["cost_usd"]) == (1, 51, .0007)
        finally:
            await w.stop()
            db.conn.close()
    asyncio.run(run())


def test_persisted_global_budget_survives_restart_and_retains_six_claims(tmp_path):
    db = open_db(tmp_path)
    journal = SupervisorJournal(db)
    for i in range(6):
        assert journal.claim(f"account-{i}", "fixture/a", i, 1000+i, 1) is not None
    db.conn.close()
    db = open_db(tmp_path)
    journal = SupervisorJournal(db)
    assert journal.used_since(1000) == 6
    assert journal.claim("other", "fixture/b", 9, 1006, 1) is None
    journal.append_quotes([{"market_id":"other","trade_id":9,"observed_at":1000,"quote_ts":999,"bid":1,"ask":2}], now=1006)
    assert len(journal.quote_path("other", 9)) == 1
    journal.append_quotes([], now=700000)
    assert journal.quote_path("other", 9) == []
    assert journal.claim("other", "fixture/b", 9, 700000, 1) is not None
    db.conn.close()


def test_open_positions_are_revisited_fairly_and_observed_after_actual_close(tmp_path):
    async def run():
        db = open_db(tmp_path)
        state, client = world(), Model()
        state["positions"].append(snapshot(trade_id=9, ticket=987654322, symbol="OTHER"))
        w = worker(db, client=client, world=state)
        w.configure(SupervisorConfig(True, "fixture/a"))
        await dispatch(w)
        client.release.set()
        await asyncio.sleep(0)
        state["positions"].pop(0)
        state.update(now=1106, quote=(1105, 110, 111))
        await dispatch(w)
        assert [x[1]["position"]["symbol"] for x in client.calls] == ["TEST", "OTHER"]
        assert [p["observed_at"] for p in SupervisorJournal(db).quote_path("mt5:fixture", 8)] == [1106]
        await w.stop()
        db.conn.close()
    asyncio.run(run())


def engine_fixture(tmp_path):
    market = "mt5:"+hashlib.sha256(b"Demo:9").hexdigest()[:20]
    engine = Engine(Settings(db_path=tmp_path / "engine.sqlite", symbols=["TEST"], market_id=market,
                             kill_file=tmp_path/"KILL"))
    trade_id = engine.db.insert("trades", {
        "market_id": market, "venue":"mt5", "symbol":"TEST", "side":"long", "qty": .1,
        "broker_ticket":7, "broker_position_id":7, "status":"open", "opened_ts":1000,
        "deadline_ts":1600, "entry_price":100, "sl_price":104, "tp_price":120,
    })
    native = {"owned":True, "ticket":7, "identifier":7, "volume":.1, "type":0, "symbol":"TEST",
              "price_open":100, "sl":104, "tp":120, "profit":10}
    account = {"mode":"demo", "account_id":"Demo:9", "currency":"EUR"}
    engine.executor = SimpleNamespace(account=account, positions=[native], position_revisions={7: 1},
                                      sync_error=None, halted_reason=None, last_sync=1100)
    engine.mcp = SimpleNamespace(connected=True)
    engine.store.context.update(market_id=market, broker_account=account)
    engine.store.ws_connected = True
    st = engine.store["TEST"]
    st.source, st.last_update = "mt5", 1100
    st.ticker = {"bid1Price":110, "ask1Price":111, "quote_stale":False}
    st.instrument = {"trade_tick_size":1, "point":1, "trade_stops_level":1, "trade_freeze_level":2}
    return engine, trade_id, native


def test_worker_reads_confirmed_owned_demo_only(tmp_path):
    engine, trade_id, native = engine_fixture(tmp_path)
    assert [p.ticket for p in engine._supervisor_positions(1101)] == [7]
    for patch in ({"owned":False}, {"ticket":8}, {"symbol":"OTHER"}, {"identifier":10},
                  {"type":1}, {"volume":.2}):
        engine.executor.positions = [{**native, **patch}]
        assert not engine._supervisor_positions(1101)
    engine.executor.positions = [native]
    for record in ({"status":"opening"}, {"close_state":"submitted"}, {"market_id":"mt5:foreign"}):
        engine.db.update("trades", trade_id, record)
        assert not engine._supervisor_positions(1101)
        engine.db.update("trades", trade_id, {"status":"open","close_state":None,"market_id":engine.s.market_id})
    engine.executor.account["mode"] = "real"
    assert not engine._supervisor_positions(1101)
    engine.db.conn.close()


def test_delayed_model_does_not_delay_entry_or_reconciliation(tmp_path):
    async def run():
        engine, trade_id, _ = engine_fixture(tmp_path)
        calls = []
        async def rpc(*args, **kwargs):
            calls.append(args)
            raise AssertionError("supervisor never calls broker")
        engine.mcp.call = rpc
        async def decide(symbol):
            calls.append(("entry-loop", symbol))
        engine.decide = decide
        engine.s.bar_settle_s = 0
        client = Model()
        w = engine.supervisor
        w.client, w.clock = client, lambda: 1101
        w.configure(SupervisorConfig(True, "fixture/a"))
        await dispatch(w)
        assert len(client.calls) == 1
        await engine.on_bar_close("TEST", engine.s.decision_tf)
        # Simulate a completed external reconciliation while the model is waiting.
        engine.db.update("trades", trade_id, {"status":"closed"})
        client.release.set()
        await asyncio.sleep(0)
        assert w.journal.history(engine.s.market_id, trade_id)[0]["status"] == "stale"
        assert calls == [("entry-loop", "TEST")]
        await w.stop()
        engine.db.conn.close()
    asyncio.run(run())


@pytest.mark.parametrize("change", ["sl", "disappear"])
def test_observed_position_change_cannot_uninvalidate_a_late_reply(tmp_path, change):
    async def run():
        db = open_db(tmp_path)
        state, client = world(), Model()
        w = worker(db, client=client, world=state)
        w.configure(SupervisorConfig(True, "fixture/a"))
        await dispatch(w)
        original = state["positions"][0]
        state["positions"] = [replace(original, sl=102)] if change == "sl" else []
        await w.step()
        state["positions"] = [original]
        client.release.set()
        await asyncio.sleep(0)
        latest = w.view()["positions"][0]["latest"]
        assert latest["status"] == "stale" and latest["current"] is False
        await w.stop()
        db.conn.close()
    asyncio.run(run())


@pytest.mark.parametrize("change", ["close", "busy"])
def test_dispatch_rechecks_before_persisting_claim_or_accessing_provider(tmp_path, change):
    async def run():
        db = open_db(tmp_path)
        state, client = world(), Model()
        w = worker(db, client=client, world=state)
        w.configure(SupervisorConfig(True, "fixture/a"))
        await w.step()  # dispatch coroutine is queued but not yet running
        if change == "close":
            state["positions"] = []
        else:
            state["busy"] = True
        await asyncio.sleep(0)
        assert not client.calls and w.journal.used_since(0) == 0
        await w.stop()
        db.conn.close()
    asyncio.run(run())


def test_worker_restart_favors_unreviewed_position_over_recent_unfinished_claim(tmp_path):
    async def run():
        db = open_db(tmp_path)
        state, client = world(), Model()
        state["positions"].append(snapshot(trade_id=9, ticket=987654322, symbol="OTHER"))
        journal = SupervisorJournal(db)
        for t in (-2601, -2497, -2496, -2495, -2494, 1099):
            assert journal.claim(state["market"], "fixture/a", 8, t, 1)
        db.conn.close()
        db = open_db(tmp_path)
        w = worker(db, client=client, world=state)
        w.configure(SupervisorConfig(True, "fixture/a"))
        await dispatch(w)
        assert [payload["position"]["symbol"] for _, payload in client.calls] == ["OTHER"]
        assert w.journal.used_since(state["now"]-3600) == 6
        await w.stop()
        db.conn.close()
    asyncio.run(run())


def test_worker_captures_one_bounded_terminal_quote_after_deadline(tmp_path):
    async def run():
        db = open_db(tmp_path)
        state, client = world(), Model()
        state["positions"] = [snapshot(deadline_ts=1103)]
        state["quote"] = (1100, 110, 111)
        w = worker(db, client=client, world=state)
        w.configure(SupervisorConfig(True, "fixture/a"))
        await dispatch(w)
        state.update(positions=[], now=1106, quote=(1105, 111, 112))
        await dispatch(w)
        state.update(now=1111, quote=(1110, 112, 113))
        await dispatch(w)
        assert [q["quote_ts"] for q in w.journal.quote_path("mt5:fixture", 8)] == [1100, 1105]
        await w.stop()
        db.conn.close()
    asyncio.run(run())


def test_terminal_grace_keeps_late_observation_of_predeadline_stop(tmp_path):
    async def run():
        db = open_db(tmp_path)
        state = world()
        state["positions"] = [snapshot(opened_ts=1098, deadline_ts=1109.8)]
        w = worker(db, client=None, world=state)
        try:
            w.configure(SupervisorConfig(True, "fixture/a"))
            for now, quote in ((1100,(1100,100,101)), (1105,(1105,104,105)),
                               (1110,(1109.7,94,95)), (1115,(1114,104,105))):
                state.update(now=now, quote=quote)
                await w.step()
            rows = w.journal.quote_path("mt5:fixture", 8)
            assert [(r["quote_ts"], r["bid"]) for r in rows] == [(1100,100), (1105,104), (1109.7,94), (1114,104)]
        finally:
            await w.stop()
            db.conn.close()
    asyncio.run(run())


@pytest.mark.parametrize("sl_during,expected", [(105, "stale"), (104, "accepted")])
def test_review_observes_broker_reconciliation_cycle_between_worker_reads(tmp_path, sl_during, expected):
    async def run():
        engine, trade_id, native = engine_fixture(tmp_path)
        calls = []
        snapshots = iter([{"sl":104,"profit":10}, {"sl":sl_during,"profit":9}, {"sl":104,"profit":8}])
        class FakeBroker:
            connected = True
            async def call(self, method, *_):
                calls.append(method)
                if method == "account":
                    return {"mode":"demo","account_id":"Demo:9","currency":"EUR",
                            "equity":1000,"balance":990,"free_margin":900,"profit":10,"margin":100}
                assert method == "positions", "Only fake read operations permitted"
                return [{**native, **next(snapshots)}]
        broker = FakeBroker()
        engine.mcp = broker
        ex = engine.executor = mt5_executor.Mt5Executor(engine.s, engine.db, broker, engine.emit)
        w = engine.supervisor
        w.client, w.clock = Model(), lambda: 1101
        try:
            with patch.object(mt5_executor, "time", SimpleNamespace(time=lambda:1101)):
                await ex.sync()
                w.configure(SupervisorConfig(True, "fixture/a"))
                await dispatch(w)
                assert len(w.client.calls) == 1
                await ex.sync()
                assert ex.positions[0]["sl"] == sl_during
                await ex.sync()
                assert ex.positions[0]["sl"] == 104 and not ex.sync_error
                w.client.release.set()
                await w._task
                row = w.view()["positions"][0]["latest"]
                assert row["status"] == expected and row["current"] is (expected == "accepted")
                assert calls == ["account","positions"]*3
        finally:
            await w.stop()
            engine.db.conn.close()
    asyncio.run(run())
