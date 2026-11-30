"""Emergency exits through the real executor, SQLite and bridge, with a fake SDK only."""
import asyncio
import sqlite3
import time
from contextlib import closing, suppress
from pathlib import Path
from types import SimpleNamespace as NS

import pytest

from ctb.broker.mt5_bridge import Mt5Bridge
from ctb.broker.mt5_executor import Mt5Executor
from ctb.db import DB
from test_mt5_bridge import SDK, send as native_entry
from test_mt5_executor import deal, entry, executor  # noqa: F401 (isolated fixture)


def drop_fill_protection(sdk, missing, before_close=None):
    native_send = sdk.order_send

    def send(request):
        if "position" in request and before_close:
            before_close(request["position"])
        reply = native_send(request)
        if "position" not in request:
            setattr(sdk.pos[0], missing, 0.)
        return reply

    sdk.order_send = send


@pytest.mark.parametrize("missing", ["sl", "tp"])
def test_standalone_bridge_keeps_its_emergency_exit_by_default(missing):
    sdk = SDK()
    drop_fill_protection(sdk, missing)
    with pytest.raises(RuntimeError, match="submitted"):
        native_entry(Mt5Bridge(sdk, allow_trading=True))
    assert [r.get("position") for r in sdk.sent] == [None, 101]
    assert sdk.pos[0].ticket == 101  # submission did not prove the exit filled


@pytest.mark.parametrize("missing,lose_entry_ack,lose_close_ack", [
    ("sl", False, False), ("tp", False, True), ("tp", True, False), ("sl", True, True),
])
def test_unprotected_fill_reduces_once_through_durable_claim(
        executor, missing, lose_entry_ack, lose_close_ack):
    ex = executor
    sdk = ex.client.sdk
    db_path = Path(ex.db.conn.execute("PRAGMA database_list").fetchone()[2])
    claims_at_send = []

    def observe_claim(ticket):
        # A separate SQLite connection must see the claim *before* order_send.
        with closing(sqlite3.connect(db_path)) as reader:
            claims_at_send.append(reader.execute(
                "SELECT close_state FROM trades WHERE broker_ticket=?", (ticket,)
            ).fetchone())

    drop_fill_protection(sdk, missing, before_close=observe_claim)
    call = ex.client.call

    async def transport(name, args=None):
        result = await call(name, args)
        if (lose_entry_ack and name == "place_protected_order") or (lose_close_ack and name == "close_position"):
            raise RuntimeError("ACK lost after native write")
        return result

    ex.client.call = transport
    ex.s.trading_enabled = True

    async def run():
        result = await asyncio.wait_for(entry(ex), 2)
        assert not result["ok"] and not ex.s.trading_enabled
        if not lose_entry_ack:
            assert claims_at_send == [("submitting",)], "confirmed naked fill needs immediate claimed reduction"
            assert [p["ticket"] for p in ex.account_view()["positions"]] == [101]

        reopened = DB(db_path)
        try:
            restarted = Mt5Executor(ex.s, reopened, ex.client, lambda *args: None)
            await restarted.start()
            assert claims_at_send == [("submitting",)], "startup must reduce before KILL or a later sync"
            await restarted.sync()
            assert not (await restarted.kill("test"))["ok"]  # fake ticket is still visible
            assert claims_at_send == [("submitting",)]
            assert [r.get("position") for r in sdk.sent] == [None, 101]
            row = reopened.one("SELECT * FROM trades")
            assert row["status"] == "open" and row["protection"] == "MISSING"
            assert row["close_state"] and row["closed_ts"] is None and row["realized_pnl"] is None

            sdk.pos.clear()
            await restarted.sync()
            assert reopened.one("SELECT status,realized_pnl FROM trades") == {"status": "open", "realized_pnl": None}
            sdk.history_deals_get = lambda *a: (deal(101, 0, row["qty"]), deal(101, 1, row["qty"], profit=-3.))
            await restarted.sync()
            assert reopened.one("SELECT status,realized_pnl FROM trades") == {"status": "closed", "realized_pnl": -5.}
        finally:
            reopened.conn.close()

    asyncio.run(run())


def test_late_entry_ack_cannot_reopen_an_already_accounted_emergency_exit(executor):
    ex = executor
    sdk = ex.client.sdk
    drop_fill_protection(sdk, "sl")
    ex.s.trading_enabled = True

    async def run():
        filled, release_ack = asyncio.Event(), asyncio.Event()
        call = ex.client.call

        async def late(name, args=None):
            reply = await call(name, args)
            if name == "place_protected_order":
                filled.set()
                await release_ack.wait()
            return reply

        ex.client.call = late
        opening = asyncio.create_task(entry(ex))
        await asyncio.wait_for(filled.wait(), 2)
        try:
            await asyncio.wait_for(ex.sync(), 2)
            assert [r.get("position") for r in sdk.sent] == [None, 101]
            qty = sdk.pos.pop().volume
            sdk.history_deals_get = lambda *a: (deal(101, 0, qty), deal(101, 1, qty, profit=-3.))
            await ex.sync()
            assert ex.db.one("SELECT status FROM trades")["status"] == "closed"
        finally:
            release_ack.set()
            result = await opening
        assert not result["ok"]
        row = ex.db.one("SELECT status,realized_pnl,remaining_qty FROM trades")
        assert row == {"status": "closed", "realized_pnl": -5., "remaining_qty": 0.}
        assert [r.get("position") for r in sdk.sent] == [None, 101]

    asyncio.run(run())


@pytest.mark.parametrize("missing,expired", [(True, False), (False, True)])
def test_live_opening_intent_reduced_before_unrelated_broken_history(executor, missing, expired):
    ex = executor
    sdk = ex.client.sdk
    now = time.time()
    base = {"market_id": ex.s.market_id, "venue": "mt5", "side": "long", "qty": .1, "opened_ts": now-60}
    ex.db.insert("trades", {**base, "status": "open", "symbol": "OLD.pro", "broker_position_id": 55})
    # A hedging account can contain another owned, protected ticket on this symbol.
    ex.db.insert("trades", {**base, "status": "open", "symbol": "EURUSD.pro", "entry_link_id": "cb:sibling",
                            "broker_ticket": 432, "broker_position_id": 402, "deadline_ts": now+3600})
    rid = ex.db.insert("trades", {**base, "status": "opening", "symbol": "EURUSD.pro", "entry_link_id": "cb:lost",
                                  "deadline_ts": now-1 if expired else now+3600})
    sdk.pos.append(NS(ticket=431, identifier=401, magic=ex.client.bridge.magic, comment="cb:lost", symbol="EURUSD.pro",
                      type=0, volume=.1, price_open=1.1, profit=0, swap=0, sl=0 if missing else 1.09, tp=1.12))
    sdk.pos.append(NS(**{**vars(sdk.pos[0]), "ticket": 432, "identifier": 402, "comment": "cb:sibling", "sl": 1.09}))
    closes_at_history_read = []

    def broken_history(*a):
        closes_at_history_read.append([r.get("position") for r in sdk.sent])
        return (deal(55, 0, .1), deal(55, 1, .1, profit=float("nan"))) if expired else None

    sdk.history_deals_get = broken_history

    async def run_one_iteration():
        loop = asyncio.create_task(ex.reconcile_loop())
        await asyncio.sleep(0)  # all fake broker calls complete before the loop's first sleep
        loop.cancel()
        with suppress(asyncio.CancelledError):
            await loop

    asyncio.run(run_one_iteration())
    assert closes_at_history_read == [[431]]
    assert ex.sync_error and not ex.s.trading_enabled
    assert ex.db.one("SELECT realized_pnl FROM trades WHERE broker_position_id=55")["realized_pnl"] is None
    row = ex.db.one("SELECT * FROM trades WHERE id=?", (rid,))
    assert row["broker_position_id"] == 401 and row["status"] == "open"
    assert row["close_state"] == "submitted" and row["realized_pnl"] is None
    if expired:
        assert row["close_reason"] == "time_stop"
