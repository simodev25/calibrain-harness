import asyncio
import hashlib
from pathlib import Path

import pytest
from types import SimpleNamespace

from ctb.eth_pilot_service import EthPilotExecutor, EthPilotService
from ctb.broker.mt5_bridge import MAGIC, owned_comment
from ctb.db import DB
from ctb.eth_pilot_journal import EthPilotJournal
from ctb.eth_pilot_signal import EntryGate, Intent

WATERMARK = 1_000_000
LEVEL, RISK = 750.0, 50.0
MARKET = "mt5:" + hashlib.sha256(b"OANDATMS-MT5:fixture").hexdigest()[:20]


class FakeMcp:
    """Records every RPC; refuses nothing unless told to."""

    def __init__(self, *, quote, mode="demo", read_only=False, submit=None):
        self.quote, self.mode, self.read_only = quote, mode, read_only
        self.submit = submit
        self.live = []
        self.history = []
        self.calls = []

    async def call(self, name, args=None):
        self.calls.append((name, args or {}))
        if name == "quote":
            return self.quote
        if name == "account":
            return {"mode": self.mode, "read_only": self.read_only, "account_id": "OANDATMS-MT5:fixture",
                    "server": "OANDATMS-MT5", "can_trade": self.mode == "demo" and not self.read_only,
                    "hedging": True, "currency": "EUR"}
        if name == "place_eth_v1_order":
            if isinstance(self.submit, Exception):
                raise self.submit
            if self.submit is not None:
                return self.submit
            self.live = [{"symbol": "ETHUSD", "owned": True, "comment": owned_comment(args["request_id"]),
                          "ticket": 555, "identifier": 777, "time_msc": args["ready_quote_ms"],
                          "volume": args["volume"], "type": 0, "sl": 700, "tp": 1250, "price_open": 750.6}]
            return {"status": "filled", "ticket": 555, "position": self.live[0], "risk_amount": 31, "currency": "EUR"}
        if name == "positions":
            return self.live
        if name == "deals":
            return self.history
        if name == "close_eth_v1_position":
            return {"submission": "submitted", "deal": 999}
        raise AssertionError(f"unexpected RPC {name}")


class OncePlanner:
    def __init__(self, intent):
        self.intent, self.armed = intent, False

    def live_intents(self, rows, ticks, quote):
        if self.armed:
            return []
        self.armed = True
        return [self.intent]

def settings(**over):
    base = dict(trading_enabled=True, mt5_commission_bp=0.0, market_id=MARKET, mt5_allow_trading=True,
                risk_per_trade_pct=.5, max_open_risk_pct=2., mt5_max_margin_pct=20., allow_short=True)
    return SimpleNamespace(**{**base, **over})


def quote(ms, bid, ask, stale=False):
    return {"symbol": "ETHUSD", "bid": bid, "ask": ask, "time_ms": ms, "stale": stale}


def service(mcp, *, execution=True, intent=None):
    gate = EntryGate(WATERMARK)
    planner = OncePlanner(intent or Intent("scraper-eth:1:1", WATERMARK, 1, LEVEL, RISK, 2.31))
    return EthPilotService(mcp, EthPilotJournal(DB(Path(":memory:"))), settings(), gate=gate, planner=planner,
                           rows_fn=lambda: {}, execution=execution)


def rpc_names(mcp):
    return [n for n, _ in mcp.calls]


def test_observe_mode_never_touches_the_broker():
    mcp = FakeMcp(quote=quote(1_000_100, 749.0, 750.5))
    result = asyncio.run(service(mcp, execution=False).cycle(1_000_100))
    assert result["mode"] == "observe"
    assert mcp.calls == []


def test_a_stale_quote_is_refused_before_any_order():
    mcp = FakeMcp(quote=quote(1_000_100, 750.2, 750.6, stale=True))
    result = asyncio.run(service(mcp).cycle(1_000_100))
    assert result["mode"] == "data_unavailable"
    assert "place_eth_v1_order" not in rpc_names(mcp)


def test_a_confirmed_signal_submits_one_protected_order_with_its_native_stop():
    mcp = FakeMcp(quote=quote(1_000_100, 749.0, 750.5))
    svc = service(mcp)
    asyncio.run(svc.cycle(1_000_100))                       # ask crosses, bid does not
    mcp.quote = quote(1_000_200, 750.2, 750.6)
    asyncio.run(svc.cycle(1_000_200))                       # both sides confirm
    mcp.quote = quote(1_000_700, 750.3, 750.6)
    result = asyncio.run(svc.cycle(1_000_700))              # 500 ms later: ready
    placed = [a for n, a in mcp.calls if n == "place_eth_v1_order"]
    assert len(placed) == 1
    assert placed[0]["side"] == "long" and placed[0]["volume"] == 2.31
    assert placed[0]["level"] == 750.0 and placed[0]["risk"] == 50.0
    assert (placed[0]["confirmed_ms"], placed[0]["ready_quote_ms"]) == (1_000_200, 1_000_700)
    assert placed[0]["market_id"] == MARKET
    assert placed[0]["request_id"] == "scraper-eth:1:1"
    assert result["applied"][0]["ticket"] == 555


def test_a_lost_reply_is_never_retried():
    mcp = FakeMcp(quote=quote(1_000_100, 749.0, 750.5), submit=RuntimeError("bridge dropped"))
    svc = service(mcp)
    asyncio.run(svc.cycle(1_000_100))
    mcp.quote = quote(1_000_200, 750.2, 750.6)
    asyncio.run(svc.cycle(1_000_200))
    mcp.quote = quote(1_000_700, 750.3, 750.6)
    first = asyncio.run(svc.cycle(1_000_700))
    assert first["applied"][0]["status"] == "uncertain"
    mcp.quote = quote(1_000_800, 750.4, 750.7)
    asyncio.run(svc.cycle(1_000_800))
    assert rpc_names(mcp).count("place_eth_v1_order") == 1


def test_a_non_demo_account_is_refused():
    mcp = FakeMcp(quote=quote(1_000_100, 749.0, 750.5), mode="real")
    svc = service(mcp)
    asyncio.run(svc.cycle(1_000_100))
    mcp.quote = quote(1_000_200, 750.2, 750.6)
    asyncio.run(svc.cycle(1_000_200))
    mcp.quote = quote(1_000_700, 750.3, 750.6)
    result = asyncio.run(svc.cycle(1_000_700))
    assert result["applied"][0]["status"] == "blocked"
    assert "place_eth_v1_order" not in rpc_names(mcp)


def test_an_old_confirmation_is_never_sent():
    mcp = FakeMcp(quote=quote(1_000_100, 749.0, 750.5))
    svc = service(mcp)
    asyncio.run(svc.cycle(1_000_100))
    mcp.quote = quote(1_000_200, 750.2, 750.6)
    asyncio.run(svc.cycle(1_000_200))                       # confirmed at 1_000_200
    mcp.quote = quote(1_004_000, 750.3, 750.6)
    result = asyncio.run(svc.cycle(1_004_000))              # 3.8 s later: too old
    assert result["applied"] == []
    assert "place_eth_v1_order" not in rpc_names(mcp)


def test_the_tick_buffer_is_trimmed_so_replays_stay_bounded():
    mcp = FakeMcp(quote=quote(9_000_000, 749.0, 750.5))
    svc = service(mcp)
    svc.ticks = [(-1_000_000 + i, 749, 751) for i in range(20_001)]
    asyncio.run(svc.cycle(9_000_000))
    assert len(svc.ticks) == 1                     # only the new tick survives the trim
    assert svc.ticks[0][0] == 9_000_000


def test_gap_cannot_reuse_pre_disconnect_ticks_for_new_intents():
    mcp = FakeMcp(quote=quote(1_000_100, 749.0, 750.5))
    svc = service(mcp)
    asyncio.run(svc.cycle(1_000_100))
    assert svc.gate.armed and svc.ticks
    mcp.quote = quote(1_031_000, 750.2, 750.6)
    asyncio.run(svc.cycle(1_031_000))
    assert not svc.gate.armed
    assert all(t[0] >= 1_031_000 for t in svc.ticks)


def test_text_reference_and_broker_ticket_survive_a_restart(tmp_path):
    from ctb.db import DB
    from ctb.eth_pilot_journal import EthPilotJournal

    path = tmp_path / "pilot.sqlite3"
    db = DB(path)
    mcp = FakeMcp(quote={})
    intent = Intent("scraper-eth:1800:1", WATERMARK, 1, LEVEL, RISK, 2.31)
    async def place(executor, signal=intent):
        return await executor.submit(signal, confirmed_ms=WATERMARK - 700, quote_ms=WATERMARK, at_ms=WATERMARK)

    executor = EthPilotExecutor(mcp, EthPilotJournal(db), settings())
    assert asyncio.run(place(executor))["ticket"] == 555
    assert db.one("SELECT ref,status,ticket FROM eth_pilot_requests") == {
        "ref": "scraper-eth:1800:1", "status": "filled", "ticket": 555}
    db.conn.close()
    db = DB(path)
    try:
        restarted = EthPilotExecutor(mcp, EthPilotJournal(db), settings())
        assert asyncio.run(place(restarted))["status"] == "duplicate"
        assert rpc_names(mcp).count("place_eth_v1_order") == 1
    finally:
        db.conn.close()


def test_lost_reply_is_reserved_before_rpc_and_blocks_new_entries_after_restart(tmp_path):
    from ctb.db import DB
    from ctb.eth_pilot_journal import EthPilotJournal

    db = DB(tmp_path / "pilot.sqlite3")

    class LostReply(FakeMcp):
        async def call(self, name, args=None):
            if name == "place_eth_v1_order":
                assert db.one("SELECT ref,status FROM eth_pilot_requests") == {
                    "ref": "scraper-eth:1800:1", "status": "sending"}
            return await super().call(name, args)

    mcp = LostReply(quote={}, submit=RuntimeError("bridge dropped"))
    async def place(executor, ref):
        return await executor.submit(Intent(ref, WATERMARK, 1, LEVEL, RISK, 2.31),
                                     confirmed_ms=WATERMARK - 700, quote_ms=WATERMARK, at_ms=WATERMARK)

    try:
        assert asyncio.run(place(EthPilotExecutor(mcp, EthPilotJournal(db), settings()),
                                 "scraper-eth:1800:1"))["status"] == "uncertain"
        assert db.one("SELECT status FROM eth_pilot_requests") == {"status": "uncertain"}
        fresh = EthPilotExecutor(mcp, EthPilotJournal(db), settings())
        assert asyncio.run(place(fresh, "scraper-eth:2700:1"))["status"] == "blocked"
        assert rpc_names(mcp).count("place_eth_v1_order") == 1
    finally:
        db.conn.close()


def test_restart_timed_close_is_sent_once_and_waits_for_matching_broker_deals(tmp_path):
    db = DB(tmp_path / "pilot.sqlite3")
    journal = EthPilotJournal(db)
    stamp = 1_800_000
    ref = "scraper-eth:1800:1"
    mcp = FakeMcp(quote={})
    async def scenario():
        executor = EthPilotExecutor(mcp, journal, settings())
        await executor.submit(Intent(ref, stamp - 1000, 1, LEVEL, RISK, 2.31),
                              confirmed_ms=stamp - 500, quote_ms=stamp, at_ms=stamp)
        executor = EthPilotExecutor(mcp, EthPilotJournal(db), settings())
        due = stamp + 900_000
        await executor.reconcile(due)
        assert db.one("SELECT status FROM eth_pilot_requests")["status"] == "close_submitted"
        await executor.reconcile(due + 5000)
        assert rpc_names(mcp).count("close_eth_v1_position") == 1
        mcp.live = []
        fields = {"position_id": 777, "symbol": "ETHUSD", "volume": 2.31, "magic": MAGIC,
                  "comment": owned_comment(ref), "fee": 0.0, "swap": 0.0}
        mcp.history = [{**fields, "entry": 0, "time": stamp / 1000, "profit": 0., "commission": -.3},
                       {**fields, "entry": 1, "time": due / 1000, "profit": 7.5, "commission": -.2}]
        await executor.reconcile(due + 10000)
        assert db.one("SELECT status,pnl,currency FROM eth_pilot_requests") == {
            "status": "closed", "pnl": 7., "currency": "EUR"}
    try:
        asyncio.run(scenario())
    finally:
        db.conn.close()


@pytest.mark.parametrize("change", [{"ticket": 771}, {"volume": .01}, {"type": 1}, {"identifier": 778}])
def test_reconcile_cannot_close_a_divergent_position(tmp_path, change):
    db = DB(tmp_path / "pilot.sqlite3")
    journal = EthPilotJournal(db)
    stamp = 1_800_000
    ref = "scraper-eth:1800:1"
    mcp = FakeMcp(quote={})
    async def scenario():
        executor = EthPilotExecutor(mcp, journal, settings())
        assert (await executor.submit(Intent(ref, stamp - 1000, 1, LEVEL, RISK, 2.31),
                                      confirmed_ms=stamp - 500, quote_ms=stamp, at_ms=stamp))["status"] == "filled"
        mcp.live[0].update(change)
        await executor.reconcile(stamp + 900_000)
        assert "close_eth_v1_position" not in rpc_names(mcp)
        assert db.one("SELECT ticket,position_id,position_type,position_volume FROM eth_pilot_requests") == {
            "ticket": 555, "position_id": 777, "position_type": 0, "position_volume": 2.31}
    try:
        asyncio.run(scenario())
    finally:
        db.conn.close()


def test_lost_emergency_close_ack_blocks_repeat_after_restart(tmp_path):
    class LostClose(FakeMcp):
        async def call(self, name, args=None):
            res = await super().call(name, args)
            if name == "place_eth_v1_order":
                self.live[0]["sl"] = 0
            if name == "close_eth_v1_position":
                raise TimeoutError("ack lost")
            return res
    db = DB(tmp_path / "pilot.sqlite3")
    mcp, at = LostClose(quote={}), 1_800_000
    async def scenario():
        executor = EthPilotExecutor(mcp, EthPilotJournal(db), settings())
        await executor.submit(Intent("scraper-eth:1800:1", at - 1000, 1, LEVEL, RISK, 2.31),
                              confirmed_ms=at - 500, quote_ms=at, at_ms=at)
        await executor.reconcile(at + 1)
        assert db.one("SELECT status FROM eth_pilot_requests")["status"] == "close_uncertain"
        await EthPilotExecutor(mcp, EthPilotJournal(db), settings()).reconcile(at + 900_000)
        assert rpc_names(mcp).count("close_eth_v1_position") == 1
    try:
        asyncio.run(scenario())
    finally:
        db.conn.close()
