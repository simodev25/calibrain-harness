import asyncio
import hashlib
import time
from types import SimpleNamespace as NS

import pytest

from ctb.broker.mt5_bridge import MAGIC, Mt5Bridge, owned_comment
from ctb.broker.mt5_executor import Mt5Executor
from ctb.config import Settings
from ctb.db import DB
from ctb.eth_pilot_journal import EthPilotJournal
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
    ex.entry_guard = lambda _: {"blocked": False}  # explicit isolated clear calendar
    ex.run_id_fn = lambda: 1
    yield ex
    db.conn.close()


async def entry(ex, side="long"):
    return await ex.open(symbol="EURUSD.pro", side=side, sl_bp=20, tp_bp=30, decision_id=1,
                         ev_r=.4, exploration=False, decision_price=1.1001, horizon_min=120)


def v1_claim(ex, *, status="filled", **changes):
    sdk = ex.client.sdk
    symbol_info = sdk.symbol_info
    sdk.symbol_info = lambda symbol: symbol_info("EURUSD.pro" if symbol == "ETHUSD" else symbol)
    ref = "scraper-eth:1797379200:7"
    scope = "scraper-eth:ETHUSD"
    journal = EthPilotJournal(ex.db)
    ex.eth_v1_portfolio = journal
    opened = int(time.time() * 1000)
    exact = dict(ticket=701, identifier=707, symbol="ETHUSD", magic=MAGIC, comment=owned_comment(ref),
                 volume=.1, type=0, sl=1.098, tp=1.103, price_open=1.1, profit=0, time_msc=opened)
    journal.reserve(ex.s.market_id, scope, ref, opened)
    journal.finish(ex.s.market_id, scope, ref, status,
                   {"ticket": 701, "position": exact, "currency": "EUR"})
    sdk.pos.append(NS(**{**exact, **changes}))
    ex.s.trading_enabled = True
    ex.s.max_positions = 5
    ex.s.max_same_side = 3


def test_jev_entry_comment_recovers_the_demo_fill_after_lost_reply(executor):
    ex = executor
    ex.s.trading_enabled = True
    call = ex.client.call

    async def lost_reply(name, args=None):
        result = await call(name, args)
        if name == "place_protected_order":
            raise RuntimeError("entry reply lost")
        return result

    ex.client.call = lost_reply

    async def run():
        result = await ex.open(symbol="EURUSD.pro", side="long", sl_bp=20, tp_bp=30, decision_id=1,
                               ev_r=.4, exploration=False, decision_price=1.1001, horizon_min=240, jev_entry=True)
        assert not result["ok"]
        row = ex.db.one("SELECT * FROM trades")
        assert row["request_id"].startswith("jev:")
        [native] = ex.client.sdk.sent
        assert native["comment"] == row["entry_link_id"]
        assert native["comment"].startswith("cb:") and native["comment"].endswith(":Jev")
        restarted = Mt5Executor(ex.s, ex.db, ex.client, lambda *args: None)
        await restarted.start()
        row = ex.db.one("SELECT * FROM trades")
        assert row["status"] == "open" and row["broker_ticket"] == 101
        assert len(ex.client.sdk.sent) == 1

    asyncio.run(run())


def test_confirmed_eth_counts_as_risk_but_is_never_a_jev_managed_trade(executor):
    v1_claim(executor)
    async def run():
        result = await entry(executor)
        assert result["ok"]
        requests = [args for name, args in executor.client.calls if name == "place_protected_order"]
        assert requests[0]["expected_lots"] == {"701": .1}
        assert [x["symbol"] for x in executor.active()] == ["EURUSD.pro"]
        assert not await executor.close("ETHUSD", "manual")
        await executor.kill("test")
        assert [r["position"] for r in executor.client.sdk.sent if "position" in r] == [101]
    asyncio.run(run())


@pytest.mark.parametrize("changes", [
    {"comment": "cb:unknown"}, {"identifier": 777}, {"volume": .09}, {"type": 1},
    {"tp": 0.}, {"status": "uncertain"},
])
def test_unrecognized_or_unprotected_eth_still_blocks_jev_before_sending(executor, changes):
    v1_claim(executor, **changes)
    result = asyncio.run(entry(executor))
    assert not result["ok"] and not executor.client.sdk.sent


def test_jev_limit_includes_eth_v1_open_stop_risk(executor):
    v1_claim(executor)
    executor.s.max_open_risk_pct = .6
    result = asyncio.run(entry(executor))
    assert not result["ok"] and result["reason"] == "portfolio risk cap"
    assert not executor.client.sdk.sent


def test_native_jev_final_check_rejects_an_eth_owner_change_after_order_check(executor):
    v1_claim(executor)
    sdk = executor.client.sdk
    check = sdk.order_check
    def replace_comment(req):
        response = check(req)
        sdk.pos[0].comment = "cb:unexpected"
        return response
    sdk.order_check = replace_comment
    result = asyncio.run(entry(executor))
    assert not result["ok"] and len(sdk.checked) == 1 and not sdk.sent


@pytest.mark.parametrize("status", ["sending", "uncertain", "closing", "close_uncertain"])
def test_jev_never_enters_while_an_eth_write_is_unresolved(executor, status):
    journal = EthPilotJournal(executor.db)
    executor.eth_v1_portfolio = journal
    ref = "scraper-eth:1797379200:9"
    journal.reserve(executor.s.market_id, "scraper-eth:ETHUSD", ref, int(time.time() * 1000))
    with executor.db.lock:
        executor.db.conn.execute("UPDATE eth_pilot_requests SET status=? WHERE ref=?", (status, ref))
    executor.s.trading_enabled = True
    result = asyncio.run(entry(executor))
    assert not result["ok"] and "ETH" in result["reason"] and not executor.client.sdk.sent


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


def test_kill_reduces_verified_ticket_before_reading_unrelated_broken_history(executor):
    async def run():
        sdk = executor.client.sdk
        executor.s.trading_enabled = True
        assert (await entry(executor))["ok"]
        executor.db.insert("trades", {"market_id": executor.s.market_id, "venue": "mt5",
            "symbol": "OLD.pro", "side": "short", "status": "open", "broker_ticket": 809,
            "qty": .1, "opened_ts": time.time()-3600})
        submission_at_history_read = []
        def broken_history(*args):
            submission_at_history_read.append(any(r.get('position') == 101 for r in sdk.sent))
            return None
        sdk.history_deals_get = broken_history
        result = await executor.kill("test")
        assert [r['position'] for r in sdk.sent if 'position' in r] == [101]
        assert submission_at_history_read and all(submission_at_history_read)
        assert not result['ok'] and 'OLD.pro' in result['unresolved']
        assert not executor.s.trading_enabled
        assert executor.db.one("SELECT realized_pnl FROM trades WHERE broker_ticket=809")["realized_pnl"] is None
    asyncio.run(run())


@pytest.mark.parametrize("change", ["account", "missing_positions", "read_only", "impostor"])
def test_targeted_close_still_requires_fresh_account_and_owned_position(executor, change):
    async def run():
        executor.s.trading_enabled = True
        assert (await entry(executor))["ok"]
        sdk = executor.client.sdk
        if change == 'account': sdk.a.login += 1
        if change == 'missing_positions': sdk.positions_get = lambda: None
        if change == 'read_only': executor.s.mt5_allow_trading = False
        if change == 'impostor':
            sdk.pos[0].identifier += 1
            sdk.pos[0].comment = 'cb:untracked'
        assert not await executor.close('EURUSD.pro', 'manual')
        assert not any('position' in r for r in sdk.sent)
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


def portfolio(executor, side="long", fill=1.1000, stop=1.0980):
    sdk = executor.client.sdk
    # One existing 0.10 lot position whose original allocation in SQLite was 20 EUR.
    symbol = "GBPUSD.pro"
    comment = "cb:old_request"
    sdk.pos.append(NS(ticket=501, identifier=500, magic=executor.client.bridge.magic, comment=comment,
                      symbol=symbol, volume=.1, type=0 if side == "long" else 1, sl=stop,
                      tp=1.15 if side == "long" else 1.05, price_open=fill, profit=0, swap=0))
    sdk.symbol_info = lambda sym: sdk.info if sym in {symbol, "EURUSD.pro"} else None
    executor.db.insert("trades", {"market_id": executor.s.market_id, "venue": "mt5", "status": "open",
        "symbol": symbol, "side": side, "broker_ticket": 501, "broker_position_id": 500,
        "entry_link_id": comment, "qty": .1, "risk_usd": 20., "opened_ts": time.time()-120})
    executor.s.max_open_risk_pct = 1.
    executor.s.trading_enabled = True
    return sdk


@pytest.mark.parametrize("side,fill,stop,valuation,allowed", [
    ("long", 1.1000, 1.0800, "native", False),    # 200 EUR to stop + 50 EUR new budget > 100
    ("short", 1.1002, 1.1202, "native", False),   # same exposure on the opposite side
    ("long", 1.0800, 1.0900, "native", False),    # stop locks in profit but risks 100 of current equity
    ("long", 1.1000, 1.0980, "native", True),     # 20 EUR to stop + 50 EUR <= 100
    ("short", 1.1002, 1.1022, None, False),       # broker cannot value the existing ticket
    ("short", 1.1002, 1.1022, 0., False),         # an adverse move returned an unusable zero estimate
])
def test_entry_caps_live_portfolio_loss_in_account_currency(executor, side, fill, stop, valuation, allowed):
    sdk = portfolio(executor, side, fill, stop)
    calc_profit = sdk.order_calc_profit
    sdk.order_calc_profit = lambda typ, sym, vol, start, end: (
        valuation if sym == "GBPUSD.pro" and valuation != "native" else calc_profit(typ, sym, vol, start, end))
    result = asyncio.run(entry(executor))
    assert result["ok"] is allowed, result
    assert len(sdk.sent) == int(allowed)
    assert executor.db.one("SELECT risk_usd FROM trades WHERE broker_ticket=501")["risk_usd"] == 20.


def test_broker_rechecks_widened_stop_immediately_before_send(executor):
    sdk = portfolio(executor)
    order_check = sdk.order_check
    def widen_before_send(request):
        sdk.pos[0].sl = 1.0800
        return order_check(request)
    sdk.order_check = widen_before_send
    result = asyncio.run(entry(executor))
    assert not result["ok"] and "risk" in result["reason"].lower()
    assert not sdk.sent
    assert [t['symbol'] for t in executor.active()] == ['GBPUSD.pro']
    assert executor.s.trading_enabled  # a known pre-send risk refusal needs no reconciliation


def test_close_in_progress_during_sizing_blocks_new_intent(executor):
    async def run():
        sdk = portfolio(executor)
        original = executor.client.call
        sizing, submitting, finish = asyncio.Event(), asyncio.Event(), asyncio.Event()
        async def call(name, args=None):
            if name == 'size_order':
                sizing.set()
                await submitting.wait()
            if name == 'close_position':
                submitting.set()
                await finish.wait()
            return await original(name, args)
        executor.client.call = call
        opening = asyncio.create_task(entry(executor))
        await sizing.wait()
        close = asyncio.create_task(executor.close('GBPUSD.pro', 'manual'))
        try:
            result = await opening
            assert not result['ok']
            assert executor.db.one('SELECT count(*) n FROM trades')['n'] == 1
        finally:
            finish.set()
            await close
        assert [r.get('position') for r in sdk.sent] == [501]
    asyncio.run(run())


def test_missing_valued_snapshot_is_not_an_empty_portfolio(executor):
    original = executor.client.call
    async def call(name, args=None):
        if name == "positions" and args and args.get("include_stop_risk"):
            return {}  # malformed MCP result, distinct from a verified []
        return await original(name, args)
    executor.client.call = call
    executor.s.trading_enabled = True
    assert not asyncio.run(entry(executor))["ok"]
    assert not executor.client.sdk.sent


def test_older_external_bridge_can_reduce_but_cannot_admit_an_unchecked_entry(executor):
    sdk = portfolio(executor)
    original = executor.client.call
    async def older_bridge(name, args=None):
        value = await original(name, args)
        if name == 'account':
            value.pop('portfolio_risk_at_send', None)
        return value
    executor.client.call = older_bridge
    async def run():
        result = await entry(executor)
        assert not result['ok'] and 'bridge' in result['reason'].lower()
        assert not sdk.sent
        assert await executor.close('GBPUSD.pro', 'manual')
        assert [r['position'] for r in sdk.sent] == [501]
    asyncio.run(run())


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


def test_missing_close_ack_remains_unresolved_across_restart(executor):
    async def run():
        executor.s.trading_enabled = True
        assert (await entry(executor))["ok"]
        call = executor.client.call
        async def lost_ack(name, args=None):
            reply = await call(name, args)
            return {} if name == "close_position" else reply
        executor.client.call = lost_ack
        assert not await executor.close("EURUSD.pro", "manual")
        restarted = Mt5Executor(executor.s, executor.db, executor.client, lambda *args: None)
        assert not await restarted.close("EURUSD.pro", "manual")
        assert [r['position'] for r in executor.client.sdk.sent if 'position' in r] == [101]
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
        assert row["exit_price"] is None and row["exit_fills"] is None and row["exit_slip_bp"] is None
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


@pytest.mark.parametrize("side,fill,slip", [
    ("long", 1.10031002, 1.), ("long", 1.10008998, -1.),
    ("short", 1.09989, 1.), ("short", 1.10011, -1.),
])
def test_entry_measures_requested_lots_quote_signed_slip_and_rpc_latency(executor, monkeypatch, side, fill, slip):
    # Moving the wall clock during RPC must not affect confirmation latency.
    clock = NS(monotonic=100., wall=time.time())
    monkeypatch.setattr("ctb.broker.mt5_executor.time", NS(time=lambda: clock.wall))
    monkeypatch.setattr("ctb.broker.mt5_executor.monotonic", lambda: clock.monotonic)
    original = executor.client.call

    async def call(name, args=None):
        if name == "size_order":
            clock.monotonic += 20  # sizing is not entry RPC confirmation time
        result = await original(name, args)
        if name == "place_protected_order":
            clock.monotonic += .125
            clock.wall -= 3600
            executor.client.sdk.pos[0].price_open = fill
            result["position"]["price_open"] = fill
        if name == "account" and executor.client.sdk.sent:
            clock.monotonic += 10  # follow-up sync is not part of the RPC
        return result

    executor.client.call = call
    executor.s.trading_enabled = True
    assert asyncio.run(entry(executor, side))["ok"]
    row = executor.db.one("SELECT * FROM trades")
    assert row["requested_qty"] == executor.client.sdk.sent[0]["volume"]
    assert row["ref_price"] == (1.1002 if side == "long" else 1.1)
    assert row["entry_price"] == fill
    assert row["entry_slip_bp"] == pytest.approx(slip)
    assert row["entry_latency_ms"] == pytest.approx(125.)


@pytest.mark.parametrize("missing_position", [False, True])
def test_uncertain_entry_keeps_request_measurements_but_not_confirmed_metrics(executor, missing_position):
    original = executor.client.call

    async def call(name, args=None):
        if name == "place_protected_order":
            if missing_position:
                return {"ticket": None, "position": None}
            raise RuntimeError("response lost")
        return await original(name, args)

    executor.client.call = call
    executor.s.trading_enabled = True
    assert not asyncio.run(entry(executor))["ok"]
    row = executor.db.one("SELECT * FROM trades")
    assert row["requested_qty"] == row["qty"] > 0
    assert row["ref_price"] == 1.1002
    assert row["status"] == "opening"
    assert row["entry_latency_ms"] is None
    assert row["entry_slip_bp"] is None
    assert executor.halted_reason and not executor.s.trading_enabled
    assert not asyncio.run(entry(executor))["ok"]


@pytest.mark.parametrize("side,reason,trigger,exit_prices,slip", [
    ("long", 4, 1., (.9997, .9999), 2.),
    ("short", 4, 1., (1.0003, 1.0001), 2.),
    ("long", 5, 1., (1.0003, 1.0001), -2.),
    ("short", 5, 1., (.9997, .9999), -2.),
])
def test_complete_deals_supply_entry_and_exit_vwap_native_reason_and_signed_slip(
        executor, side, reason, trigger, exit_prices, slip):
    executor.db.insert("trades", {
        "symbol": "EURUSD.pro", "side": side, "status": "open", "market_id": executor.s.market_id,
        "venue": "mt5", "broker_ticket": 101, "broker_position_id": 101, "qty": .4,
        "entry_price": 9., "risk_usd": 10.,
        "sl_price": trigger if reason == 4 else 1.2,
        "tp_price": trigger if reason == 5 else .9,
        "opened_ts": time.time()-60, "close_reason": "time_stop",
    })
    history = [
        NS(position_id=101, entry=0, volume=.1, price=1.1, profit=0., commission=-1., fee=-.2, swap=0., time=time.time()),
        NS(position_id=101, entry=0, volume=.3, price=1.2, profit=0., commission=-1., fee=0., swap=0., time=time.time()),
        NS(position_id=101, entry=1, volume=.2, price=exit_prices[0], profit=20., commission=-1., fee=0., swap=-.5, time=time.time(), reason=reason),
        NS(position_id=101, entry=1, volume=.2, price=exit_prices[1], profit=30., commission=-1., fee=0., swap=0., time=time.time(), reason=reason),
    ]
    # An unrelated position must not enter the VWAP or the P&L.
    history.append(NS(**{**vars(history[-1]), "position_id": 999, "volume": 100., "profit": 999.}))
    executor.client.sdk.history_deals_get = lambda *args: tuple(history)
    asyncio.run(executor.sync())
    row = executor.db.one("SELECT * FROM trades")
    assert row["status"] == "closed"
    assert row["qty"] == pytest.approx(.4) and row["remaining_qty"] == 0
    assert row["entry_price"] == pytest.approx(1.175)
    assert row["exit_price"] == pytest.approx(1.0002 if exit_prices[0] > 1 else .9998)
    assert row["close_reason"] == ("stop_loss" if reason == 4 else "take_profit")
    assert row["exit_slip_bp"] == pytest.approx(slip)
    assert row["exit_fills"] == 2
    assert row["realized_pnl"] == pytest.approx(45.3)
    assert row["fees"] == pytest.approx(4.2)
    assert row["r_mult"] == pytest.approx(4.53)
    for key in ("requested_qty", "ref_price", "entry_slip_bp", "entry_latency_ms"):
        assert row[key] is None  # broker history cannot reconstruct old request measurements


@pytest.mark.parametrize("reasons", [(None, None), (4, 5), (4, 0)])
def test_exit_reason_is_not_guessed_from_prices_or_mixed_native_reasons(executor, reasons):
    executor.db.insert("trades", {
        "symbol": "EURUSD.pro", "side": "long", "status": "open", "market_id": executor.s.market_id,
        "venue": "mt5", "broker_position_id": 101, "qty": .2, "risk_usd": 10.,
        "sl_price": 1.1, "tp_price": 1.2, "opened_ts": time.time()-60,
    })
    history = [deal(101, 0, .2), deal(101, 1, .1, reason=reasons[0]),
               deal(101, 1, .1, reason=reasons[1])]
    executor.client.sdk.history_deals_get = lambda *args: tuple(history)
    asyncio.run(executor.sync())
    row = executor.db.one("SELECT * FROM trades")
    assert row["status"] == "closed"
    assert row["close_reason"] == "broker_close"
    assert row["exit_slip_bp"] is None
    assert row["exit_fills"] == 2


def test_legacy_live_position_does_not_backfill_request_measurements(executor):
    executor.s.trading_enabled = True
    assert asyncio.run(entry(executor))["ok"]
    executor.db.conn.execute("UPDATE trades SET requested_qty=NULL,ref_price=NULL,entry_slip_bp=NULL,entry_latency_ms=NULL")
    asyncio.run(executor.sync())
    row = executor.db.one("SELECT * FROM trades")
    assert row["entry_price"] == 1.1002
    for key in ("requested_qty", "ref_price", "entry_slip_bp", "entry_latency_ms"):
        assert row[key] is None


def test_lost_response_recovery_derives_slippage_without_inventing_latency(executor):
    executor.s.trading_enabled = True
    executor.client.fail_write = True
    assert not asyncio.run(entry(executor))["ok"]
    row = executor.db.one("SELECT * FROM trades")
    history = [deal(555, 0, row["qty"], magic=executor.client.bridge.magic,
                    comment=row["entry_link_id"], symbol=row["symbol"]),
               deal(555, 1, row["qty"], profit=20., reason=4)]
    history[0].price = 1.10031002
    executor.client.sdk.history_deals_get = lambda *args: tuple(history)
    asyncio.run(executor.sync())
    recovered = executor.db.one("SELECT * FROM trades")
    assert recovered["status"] == "closed"
    assert recovered["entry_price"] == 1.10031002
    assert recovered["entry_slip_bp"] == pytest.approx(1.)
    assert recovered["entry_latency_ms"] is None
    assert recovered["requested_qty"] == row["qty"]
    assert not executor.s.trading_enabled


def test_account_view_distinguishes_local_intents_from_unknown_broker_orders(executor):
    executor.db.insert("trades", {"symbol": "EURUSD.pro", "side": "long", "status": "opening",
                                 "market_id": executor.s.market_id, "venue": "mt5"})
    view = executor.account_view()
    assert view.get("opening_intents") == 1
    assert view["pending_orders"] == 0            # no owned pending orders synchronized yet
    assert view.get("open_orders") == []
    assert not executor.client.calls


def test_requested_lots_remain_distinct_from_confirmed_partial_fill(executor):
    original = executor.client.call

    async def call(name, args=None):
        result = await original(name, args)
        if name == "place_protected_order":
            result["volume"] /= 2
            result["position"]["volume"] /= 2
            executor.client.sdk.pos[0].volume /= 2
        return result

    executor.client.call = call
    executor.s.trading_enabled = True
    assert asyncio.run(entry(executor))["ok"]
    row = executor.db.one("SELECT * FROM trades")
    assert row["requested_qty"] == .18
    assert row["qty"] == .09 and row["remaining_qty"] == .09
    from ctb.evaluation.metrics import execution_quality
    assert execution_quality([row])["fill_ratio_mean"] == .5


def test_recovered_position_uses_saved_quote_without_backfilling_latency(executor):
    executor.s.trading_enabled = True
    assert asyncio.run(entry(executor))["ok"]
    executor.db.conn.execute("UPDATE trades SET status='opening',broker_ticket=NULL,broker_position_id=NULL,entry_latency_ms=NULL")
    executor.client.sdk.pos[0].price_open = 1.10031002
    asyncio.run(executor.sync())
    row = executor.db.one("SELECT * FROM trades")
    assert row["status"] == "open"
    assert row["entry_slip_bp"] == pytest.approx(1.)
    assert row["entry_latency_ms"] is None
    assert len(executor.client.sdk.sent) == 1


def test_pending_snapshot_only_sweeps_scraper_routes_and_owned_orders(tmp_path):
    async def check():
        calls = []

        class C:
            async def call(self, name, args=None):
                calls.append((name, args or {}))
                if name == "pending_orders":
                    sym = args["symbol"]
                    return [{"ticket": 1, "symbol": sym, "comment": "cb:x", "type": 4,
                             "volume_current": 0.4, "price_open": 100, "sl": 90, "tp": 110},
                            {"ticket": 2, "symbol": sym, "comment": "manual", "type": 4}]
                return {}

        s = Settings(venue="mt5", symbols=["BTCUSD", "EURUSD.pro"], market_id="mt5:" + "0" * 20)
        s.symbol_models = {"BTCUSD": "scraper-btc"}
        ex = Mt5Executor(s, DB(tmp_path / "e.db"), C(), lambda *a: None)
        orders = await ex._pending_snapshot()
        assert [o["ticket"] for o in orders] == [1]                 # only the owned cb: order
        assert [a for n, a in calls] == [{"symbol": "BTCUSD"}]      # only the Scraper-routed symbol

    asyncio.run(check())


def test_account_view_exposes_pending_orders(tmp_path):
    s = Settings(venue="mt5", symbols=["BTCUSD"], market_id="mt5:" + "0" * 20)
    s.symbol_models = {"BTCUSD": "scraper-btc"}
    ex = Mt5Executor(s, DB(tmp_path / "e.db"), Client(), lambda *a: None)
    ex.open_orders = [{"ticket": 1, "symbol": "BTCUSD", "type": 4, "volume_current": 0.4,
                       "price_open": 48604.79, "sl": 48361.91, "tp": 49243.95}]
    view = ex.account_view()
    assert view["pending_orders"] == 1
    assert view["open_orders"] == [{"ticket": 1, "symbol": "BTCUSD", "side": "buy", "kind": "stop",
                                    "volume": 0.4, "price": 48604.79, "sl": 48361.91, "tp": 49243.95}]
