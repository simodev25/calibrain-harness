"""Notifications must observe confirmation, never influence order certainty.

The SDK is fake; executor, bridge guards and SQLite writes are real.
"""
import asyncio
import time
from types import SimpleNamespace as NS

from ctb.broker.mt5_executor import Mt5Executor
from test_mt5_executor import executor, entry  # noqa: F401 (shared isolated fixture)


def record(ex):
    messages = []
    def emit(kind, payload):
        if kind == "trade":
            # Confirmation must already be durable when it is observable.
            assert ex.db.one("SELECT status FROM trades WHERE id=?", (payload["id"],))["status"] == "open"
            messages.append(payload)
    ex.emit = emit
    return messages


def test_confirmed_entry_emits_one_structured_event_before_sync(executor):
    async def run():
        ex = executor
        messages = record(ex)
        ex.s.trading_enabled = True
        before = time.time()
        result = await entry(ex)
        assert result["ok"]
        row = ex.db.one("SELECT * FROM trades")
        assert len(messages) == 1
        event = messages[0]
        assert event == {
            "action": "opened", "id": row["id"], "market_id": ex.s.market_id,
            "broker_ticket": 101, "symbol": "EURUSD.pro", "side": "long",
            "opened_ts": row["opened_ts"], "confirmed_ts": event["confirmed_ts"],
        }
        assert before <= event["opened_ts"] <= event["confirmed_ts"] <= time.time()
        await ex.sync()
        await ex.sync()
        assert len(messages) == 1
    asyncio.run(run())


def test_refused_and_unconfirmed_entries_are_silent(executor):
    async def run():
        ex = executor
        messages = record(ex)
        assert not (await entry(ex))["ok"]  # observe-only
        ex.s.trading_enabled = True
        ex.client.fail_write = True
        assert not (await entry(ex))["ok"]
        assert ex.db.one("SELECT status FROM trades")["status"] == "opening"
        assert messages == []
    asyncio.run(run())


def uncertain_then_recover(ex):
    original = ex.client.call
    async def call(name, args=None):
        result = await original(name, args)
        if name == "place_protected_order":
            raise RuntimeError("lost confirmation after actual fill")
        return result
    ex.client.call = call


def test_live_uncertain_confirmation_is_notified_once(executor):
    async def run():
        ex = executor
        messages = record(ex)
        ex.s.trading_enabled = True
        uncertain_then_recover(ex)
        assert not (await entry(ex))["ok"]
        assert messages == []
        await ex.sync()
        assert len(messages) == 1
        assert messages[0]["broker_ticket"] == 101
        await ex.sync()
        assert len(messages) == 1
        # Existing uncertain-write guard must not be cleared by notifications.
        assert ex.halted_reason and not ex.s.trading_enabled
    asyncio.run(run())


def test_restart_recovery_and_manual_positions_do_not_notify(executor):
    async def run():
        ex = executor
        ex.s.trading_enabled = True
        uncertain_then_recover(ex)
        assert not (await entry(ex))["ok"]
        events = []
        other = Mt5Executor(ex.s, ex.db, ex.client, lambda *a: events.append(a))
        await other.start()
        await other.sync()
        assert ex.db.one("SELECT status FROM trades")["status"] == "open"
        ex.client.sdk.pos.append(NS(ticket=700, identifier=700, magic=0, comment="manual",
                                  symbol="GOLD.pro", volume=.1, type=0, sl=0, tp=0,
                                  price_open=2500, profit=0, swap=0))
        await other.sync()
        assert not [x for x in events if x[0] == "trade"]
    asyncio.run(run())


def test_notification_exception_never_changes_confirmed_entry(executor):
    async def run():
        ex = executor
        attempts = []
        def broken(kind, payload):
            if kind == "trade":
                attempts.append(payload)
                raise RuntimeError("subscriber failed")
        ex.emit = broken
        ex.s.trading_enabled = True
        result = await entry(ex)
        assert result["ok"]
        assert len(attempts) == 1
        assert not ex.halted_reason and not ex.sync_error and ex.s.trading_enabled
        assert ex.db.one("SELECT status FROM trades")["status"] == "open"
        await ex.sync()
        assert len(attempts) == 1
    asyncio.run(run())


def test_confirmed_event_survives_later_account_sync_failure(executor):
    async def run():
        ex = executor
        messages = record(ex)
        ex.s.trading_enabled = True
        original = ex.client.call
        filled = False
        async def call(name, args=None):
            nonlocal filled
            if filled and name == "account":
                raise RuntimeError("account temporarily unavailable")
            result = await original(name, args)
            if name == "place_protected_order":
                filled = True
            return result
        ex.client.call = call
        assert (await entry(ex))["ok"]
        assert len(messages) == 1
        assert ex.db.one("SELECT status FROM trades")["status"] == "open"
        assert not ex.halted_reason  # sync failure is not an uncertain write
        assert ex.sync_error and not ex.s.trading_enabled  # existing safety behavior
    asyncio.run(run())
