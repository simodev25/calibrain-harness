import asyncio
import hashlib
import time
from types import SimpleNamespace as NS

import pytest

from ctb.broker.mt5_bridge import Mt5Bridge
from ctb.broker.mt5_executor import Mt5Executor
from ctb.config import Settings
from ctb.db import DB
from test_mt5_bridge import SDK


class Client:
    def __init__(self):
        self.sdk = SDK()
        self.bridge = Mt5Bridge(self.sdk, allow_trading=True)
        self.connected = True
        self.calls = []
        self.fail_write = False
    async def call(self, name, args=None):
        self.calls.append((name, args or {}))
        if name == "place_protected_order" and self.fail_write:
            raise RuntimeError("write result uncertain")
        if name == "close_position":
            return self.bridge.close_position_result(**(args or {}))
        return getattr(self.bridge, name)(**(args or {}))


@pytest.fixture
def executor(tmp_path):
    client = Client()
    market = "mt5:"+hashlib.sha256(b"Broker-Demo:42").hexdigest()[:20]
    s = Settings(venue="mt5", symbols=["EURUSD.pro"], market_id=market, mt5_allow_trading=True,
                 mt5_commission_bp=1, dynamic_sizing=False)
    db = DB(tmp_path / "mt5.db")
    ex = Mt5Executor(s, db, client, lambda *args: None)
    ex.run_id_fn = lambda: 1
    yield ex
    db.conn.close()


async def entry(ex):
    return await ex.open(symbol="EURUSD.pro", side="long", sl_bp=20, tp_bp=30, decision_id=1,
                         ev_r=.4, exploration=False, decision_price=1.1001, horizon_min=120)


def test_observe_only_never_submits(executor):
    result = asyncio.run(entry(executor))
    assert result["ok"] is False
    assert not executor.client.sdk.sent


def test_demo_protected_entry_persists_lots_and_account_currency(executor):
    async def run():
        executor.s.trading_enabled = True
        result = await entry(executor)
        assert result["ok"]
        row = executor.db.one("SELECT * FROM trades")
        assert row["status"] == "open"
        assert row["broker_ticket"] == 101
        assert row["currency"] == "EUR" and row["market_id"] == executor.s.market_id
        assert row["risk_usd"] <= 50  # historical column name, now explicitly account currency
        assert row["qty"] == executor.client.sdk.sent[0]["volume"]
        assert executor.client.sdk.sent[0]["sl"] > 0 and executor.client.sdk.sent[0]["tp"] > 0
    asyncio.run(run())


@pytest.mark.parametrize("change", ["real", "netting", "read_only", "commission_unknown"])
def test_execution_guards_reject_before_any_write(executor, change):
    executor.s.trading_enabled = True
    if change == "real": executor.client.sdk.a.trade_mode = 2
    if change == "netting": executor.client.sdk.a.margin_mode = 0
    if change == "read_only": executor.client.bridge.allow_trading = False
    if change == "commission_unknown": executor.s.mt5_commission_bp = None
    result = asyncio.run(entry(executor))
    assert not result["ok"]
    assert not executor.client.sdk.sent


def test_ambiguous_write_is_not_retried_or_booked_as_success(executor):
    async def run():
        executor.s.trading_enabled = True
        executor.client.fail_write = True
        assert not (await entry(executor))["ok"]
        assert executor.db.one("SELECT status FROM trades")["status"] == "opening"
        assert executor.halted_reason
        assert not (await entry(executor))["ok"]
        assert sum(name == "place_protected_order" for name, _ in executor.client.calls) == 1
    asyncio.run(run())


def test_daily_loss_and_open_risk_caps(executor):
    executor.s.trading_enabled = True
    executor.db.insert("trades", {"symbol": "EURUSD.pro", "side": "long", "status": "closed",
                                  "market_id": executor.s.market_id, "venue": "mt5", "closed_ts": time.time(),
                                  "realized_pnl": -500})
    result = asyncio.run(entry(executor))
    assert not result["ok"] and "loss" in result["reason"]
    assert not executor.client.sdk.sent


def test_owned_only_kill_does_not_touch_manual_positions(executor):
    async def run():
        executor.s.trading_enabled = True
        assert (await entry(executor))["ok"]
        executor.client.sdk.pos.append(NS(ticket=700, identifier=700, magic=0, comment="manual",
                                          symbol="GOLD.pro", volume=.1, type=0, sl=0, tp=0,
                                          price_open=2500, profit=0, swap=0))
        await executor.sync()
        await executor.kill("test")
        closes = [args["ticket"] for name, args in executor.client.calls if name == "close_position"]
        assert closes == [101]
        assert executor.s.trading_enabled is False
    asyncio.run(run())


def test_closed_profit_comes_from_deals_not_a_guessed_mark(executor):
    async def run():
        executor.s.trading_enabled = True
        assert (await entry(executor))["ok"]
        volume = executor.db.one("SELECT qty FROM trades")["qty"]
        executor.client.sdk.pos = []
        executor.client.sdk.history_deals_get = lambda *a: (
            NS(position_id=101, entry=0, volume=volume, price=1.1002, profit=0., commission=-1., fee=0., swap=0., time=time.time()),
            NS(position_id=101, entry=1, volume=volume, price=1.103, profit=80., commission=-1., fee=0., swap=-.5, time=time.time()),
        )
        await executor.sync()
        row = executor.db.one("SELECT * FROM trades")
        assert row["status"] == "closed"
        assert row["realized_pnl"] == 77.5
        assert row["fees"] == 2
    asyncio.run(run())


def test_restart_recovers_opening_by_request_comment_without_resubmitting(executor):
    async def run():
        executor.s.trading_enabled = True
        assert (await entry(executor))["ok"]
        executor.db.conn.execute("UPDATE trades SET status='opening', broker_ticket=NULL, broker_position_id=NULL")
        other = Mt5Executor(executor.s, executor.db, executor.client, lambda *args: None)
        await other.start()
        assert executor.db.one("SELECT status,broker_ticket FROM trades") == {"status": "open", "broker_ticket": 101}
        assert len(executor.client.sdk.sent) == 1
    asyncio.run(run())


@pytest.mark.parametrize("cap", ["max_positions", "max_same_side", "max_open_risk_pct"])
def test_portfolio_limits_prevent_writes(executor, cap):
    executor.s.trading_enabled = True
    setattr(executor.s, cap, 0)
    result = asyncio.run(entry(executor))
    assert not result["ok"]
    assert not executor.client.sdk.sent


def test_uncertain_close_is_persistent_and_never_automatically_retried(executor):
    async def run():
        executor.s.trading_enabled = True
        assert (await entry(executor))["ok"]
        original = executor.client.call
        closes = []
        async def call(name, args=None):
            if name == "close_position":
                closes.append(args)
                raise RuntimeError("result uncertain")
            return await original(name, args)
        executor.client.call = call
        assert not await executor.close("EURUSD.pro", "time_stop")
        restarted = Mt5Executor(executor.s, executor.db, executor.client, lambda *args: None)
        assert not await restarted.close("EURUSD.pro", "time_stop")
        assert len(closes) == 1
    asyncio.run(run())


@pytest.mark.parametrize("stop", ["kill", "disable"])
def test_disable_or_kill_during_sizing_prevents_submission(executor, stop):
    async def run():
        executor.s.trading_enabled = True
        sized, resume = asyncio.Event(), asyncio.Event()
        original = executor.client.call
        async def call(name, args=None):
            result = await original(name, args)
            if name == "size_order":
                sized.set()
                await resume.wait()
            return result
        executor.client.call = call
        opening = asyncio.create_task(entry(executor))
        await sized.wait()
        killing = None
        if stop == "kill":
            killing = asyncio.create_task(executor.kill("test kill"))
            await asyncio.sleep(0)
        else:
            executor.s.trading_enabled = False
        resume.set()
        assert not (await opening)["ok"]
        if killing:
            assert (await killing)["ok"]
        assert not executor.client.sdk.sent
    asyncio.run(run())


def test_kill_waits_for_inflight_submission_before_reporting_result(executor):
    async def run():
        executor.s.trading_enabled = True
        reached, resume = asyncio.Event(), asyncio.Event()
        original = executor.client.call
        async def call(name, args=None):
            if name == "place_protected_order":
                reached.set()
                await resume.wait()
            return await original(name, args)
        executor.client.call = call
        opening = asyncio.create_task(entry(executor))
        await reached.wait()
        killing = asyncio.create_task(executor.kill("test"))
        await asyncio.sleep(0)
        assert not killing.done()
        resume.set()
        await opening
        result = await killing
        # Fake broker leaves the position open: KILL must not claim it was closed.
        assert not result["ok"] and result["unresolved"] == ["EURUSD.pro"]
        assert any(name == "close_position" for name, _ in executor.client.calls)
        assert not executor.s.trading_enabled
    asyncio.run(run())


def deal(position_id, entry_type, volume, **kw):
    return NS(position_id=position_id, entry=entry_type, volume=volume, price=1.1,
              profit=kw.pop("profit", 0.), commission=-1., fee=0., swap=0., time=time.time(), **kw)


def test_partial_close_waits_for_complete_original_fill_accounting(executor):
    async def run():
        executor.s.trading_enabled = True
        assert (await entry(executor))["ok"]
        original_qty = executor.db.one("SELECT qty FROM trades")["qty"]
        executor.client.sdk.pos[0].volume = original_qty / 2
        await executor.sync()
        assert not executor.s.trading_enabled  # do not ignore realized partial losses in daily risk
        executor.client.sdk.pos = []
        history = [deal(101, 0, original_qty), deal(101, 1, original_qty/2, profit=20.)]
        executor.client.sdk.history_deals_get = lambda *args: tuple(history)
        await executor.sync()
        row = executor.db.one("SELECT * FROM trades")
        assert row["qty"] == original_qty
        assert row["status"] != "closed" and row["realized_pnl"] is None
        history.append(deal(101, 1, original_qty/2, profit=-40.))
        await executor.sync()
        assert executor.db.one("SELECT realized_pnl FROM trades")["realized_pnl"] == -23.
    asyncio.run(run())


def test_lost_entry_response_recovers_already_closed_position_from_owned_deal(executor):
    async def run():
        executor.s.trading_enabled = True
        executor.client.fail_write = True
        assert not (await entry(executor))["ok"]
        trade = executor.db.one("SELECT * FROM trades")
        history = [deal(555, 0, trade["qty"], magic=executor.client.bridge.magic, comment=trade["entry_link_id"],
                        symbol=trade["symbol"]),
                   deal(555, 1, trade["qty"], profit=40., magic=executor.client.bridge.magic, comment="sl",
                        symbol=trade["symbol"])]
        executor.client.sdk.history_deals_get = lambda *args: tuple(history)
        restarted = Mt5Executor(executor.s, executor.db, executor.client, lambda *args: None)
        await restarted.start()
        recovered = executor.db.one("SELECT * FROM trades")
        assert recovered["status"] == "closed"
        assert recovered["broker_position_id"] == 555
        assert recovered["realized_pnl"] == 38.
        assert not executor.client.sdk.sent
    asyncio.run(run())


def test_definite_pre_send_close_rejection_allows_explicit_new_attempt(executor):
    async def run():
        executor.s.trading_enabled = True
        assert (await entry(executor))["ok"]
        executor.client.sdk.tick.time_msc = int((time.time()-120)*1000)
        assert not await executor.close("EURUSD.pro", "manual")
        assert len(executor.client.sdk.sent) == 1
        executor.client.sdk.tick.time_msc = int(time.time()*1000)
        assert await executor.close("EURUSD.pro", "manual")
        assert len(executor.client.sdk.sent) == 2
    asyncio.run(run())


def test_dynamic_sizing_accepts_actual_market_models_correlation_contract(executor):
    from ctb.analytics import MarketModels
    from ctb.market.store import MarketStore
    models = MarketModels(MarketStore(["EURUSD.pro", "GBPUSD.pro"]))
    models.corr = {("EURUSD.pro", "GBPUSD.pro"): .8}
    models.corr_at = time.time()
    # The real callback returns a mapping, even when there are no open positions.
    executor.corr_fn = models.corr_with
    executor.s.dynamic_sizing = True
    # Ensure nonempty same-side input without requiring a second broker symbol in this SDK double.
    executor.corr_fn = lambda symbol, others: models.corr_with(symbol, ["GBPUSD.pro"])
    executor.s.trading_enabled = True
    result = asyncio.run(entry(executor))
    assert result["ok"], result
