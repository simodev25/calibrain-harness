"""V1 gateway qualification with a native SDK double; never connects to MT5."""
import asyncio
import hashlib
from datetime import datetime, timezone
from types import SimpleNamespace as NS

import pytest

from ctb.broker.mt5_bridge import MAGIC, Mt5Bridge, owned_comment
from test_mt5_bridge import SDK


NOW = int(datetime(2026, 12, 16, tzinfo=timezone.utc).timestamp() * 1000)
REF = "scraper-eth:1797379200:7"
MARKET = "mt5:" + hashlib.sha256(b"OANDATMS-MT5:42").hexdigest()[:20]


class EthSDK(SDK):
    def __init__(self):
        super().__init__()
        self.a.server = "OANDATMS-MT5"
        self.info.name = "ETHUSD"
        self.info.point = self.info.trade_tick_size = .01
        self.tick.bid, self.tick.ask, self.tick.time_msc = 1401., 1401.10, NOW
        self.pending = []
        self.deals = []
        self.after_check = lambda: None
        self.loss = 15.

    def symbol_info(self, symbol):
        return self.info if symbol == "ETHUSD" else super().symbol_info(symbol)

    def orders_get(self, *, symbol=None):
        return tuple(o for o in self.pending if symbol is None or o.symbol == symbol)

    def history_deals_get(self, *args, **kwargs):
        return tuple(self.deals)

    def order_calc_profit(self, *args):
        return -self.loss

    def order_check(self, req):
        result = super().order_check(req)
        self.after_check()
        return result

    def order_send(self, req):
        flags = super().order_send(req)
        if "position" not in req:
            self.pos[-1].time_msc = self.tick.time_msc
        else:
            self.pos = [p for p in self.pos if p.ticket != req["position"]]
        return flags


@pytest.fixture
def native(monkeypatch):
    from ctb.broker import mt5_bridge
    clock = [NOW]
    monkeypatch.setattr(mt5_bridge.time, "time", lambda: clock[0] / 1000)
    sdk = EthSDK()
    return sdk, Mt5Bridge(sdk, allow_trading=True), clock


def send_eth(bridge, **kw):
    return bridge.place_eth_v1_order(**{
        "symbol": "ETHUSD", "side": "long", "volume": .25, "request_id": REF,
        "market_id": MARKET, "confirmed_ms": NOW - 700, "ready_quote_ms": NOW - 100,
        "level": 1400., "risk": 3., "risk_pct": .5, "portfolio_pct": 2., "margin_pct": 20., **kw})


def test_v1_gateway_sends_only_one_atomic_protected_deal(native):
    sdk, bridge, _ = native
    result = send_eth(bridge)
    assert result["status"] == "filled" and result["position"]["time_msc"] == NOW
    assert sdk.checked == sdk.sent
    assert (sdk.sent[0]["sl"], sdk.sent[0]["tp"]) == (1397., 1430.)
    assert sdk.sent[0]["comment"] == owned_comment(REF)
    assert send_eth(bridge)["status"] != "filled"
    assert len(sdk.sent) == 1


@pytest.mark.parametrize("failure", ("stale_signal", "stale_quote", "spread", "price", "equity", "pending", "account", "margin"))
def test_v1_last_native_gate_prevents_changed_requests_after_order_check(native, failure):
    sdk, bridge, clock = native
    def change():
        if failure == "stale_signal":
            clock[0] += 1400
            sdk.tick.time_msc = clock[0]
        elif failure == "stale_quote":
            clock[0] += 1001
        elif failure == "spread":
            sdk.tick.bid = 1400.5
        elif failure == "price":
            sdk.tick.ask += .01
        elif failure == "equity":
            sdk.a.equity = 100
        elif failure == "margin":
            sdk.a.margin_free = float("nan")
        elif failure == "pending":
            sdk.pending.append(NS(symbol="ETHUSD", ticket=555))
        else:
            sdk.a.login = 43
    sdk.after_check = change
    result = send_eth(bridge)
    assert result["status"] == "not_submitted" and result["reason"]
    assert len(sdk.checked) == 1 and not sdk.sent


@pytest.mark.parametrize("params", ({"symbol": "EURUSD.pro"}, {"market_id": "mt5:other"},
                                    {"request_id": "not-v1"}, {"risk_pct": float("nan")}))
def test_v1_scope_validation_never_sends(native, params):
    sdk, bridge, _ = native
    assert send_eth(bridge, **params)["status"] == "not_submitted"
    assert not sdk.sent


def test_v1_never_closes_a_foreign_reference_or_closes_early(native):
    sdk, bridge, clock = native
    assert send_eth(bridge)["status"] == "filled"
    close = lambda ref=REF: bridge.close_eth_v1_position(ticket=101, market_id=MARKET, request_id=ref)
    assert close()["submission"] == "not_submitted"
    clock[0] += 15 * 60_000
    sdk.tick.time_msc = clock[0]
    assert close("scraper-eth:1797379200:8")["submission"] == "not_submitted"
    assert close()["submission"] == "submitted"
    assert len(sdk.sent) == 2 and sdk.sent[-1]["position"] == 101


def test_v1_an_incomplete_native_reply_is_uncertain_not_a_pretrade_refusal(native):
    sdk, bridge, _ = native

    def broken_ack(req):
        sdk.sent.append(req)
        return NS()

    sdk.order_send = broken_ack
    result = send_eth(bridge)
    assert result["status"] == "uncertain" and len(sdk.sent) == 1


def test_v1_rejects_an_order_at_the_end_of_the_pilot(native):
    from ctb.eth_pilot_signal import ENTRY_END_MS
    sdk, bridge, clock = native
    clock[0] = sdk.tick.time_msc = ENTRY_END_MS
    result = send_eth(bridge, confirmed_ms=ENTRY_END_MS-700, ready_quote_ms=ENTRY_END_MS)
    assert result["status"] == "not_submitted" and not sdk.sent


def test_missing_stop_is_returned_to_journal_owner_without_a_native_auto_close(native):
    sdk, bridge, _ = native
    send = sdk.order_send
    def loses_stop(req):
        if "position" in req:
            sdk.sent.append(req)
            return None
        ack = send(req)
        sdk.pos[-1].sl = 0.
        return ack
    sdk.order_send = loses_stop
    result = send_eth(bridge)
    assert result["status"] == "filled" and result["position"]["sl"] == 0
    assert len(sdk.sent) == 1 and "position" not in sdk.sent[0]


def test_native_close_refuses_identifier_change_after_order_check(native):
    sdk, bridge, clock = native
    assert send_eth(bridge)["status"] == "filled"
    clock[0] += 15 * 60_000
    sdk.tick.time_msc = clock[0]
    sdk.after_check = lambda: setattr(sdk.pos[0], "identifier", 1002)
    result = bridge.close_eth_v1_position(ticket=101, market_id=MARKET, request_id=REF,
                                          position_id=101, position_type=0, volume=.25)
    assert result["submission"] == "not_submitted" and len(sdk.sent) == 1


def test_v1_end_to_end_from_gate_through_sdk_to_settled_timed_exit(native, tmp_path):
    from ctb.db import DB
    from ctb.eth_pilot_journal import EthPilotJournal
    from ctb.eth_pilot_service import EthPilotService
    from ctb.eth_pilot_signal import EntryGate, Intent, POSITION_HOLD_MS
    from test_eth_pilot_service import OncePlanner, settings

    sdk, bridge, clock = native
    db = DB(tmp_path / "pilot.sqlite3")

    class InProcessRPC:
        async def call(self, name, args=None):
            return getattr(bridge, name)(**(args or {}))

    pilot = EthPilotService(
        InProcessRPC(), EthPilotJournal(db), settings(market_id=MARKET), gate=EntryGate(NOW - 1),
        planner=OncePlanner(Intent(REF, NOW, 1, 1400., 3., .25)), rows_fn=lambda: {},
        execution=True, clock_ms=lambda: clock[0])

    async def tick(offset, bid, ask):
        clock[0] = sdk.tick.time_msc = NOW + offset
        sdk.tick.bid, sdk.tick.ask = bid, ask
        return await pilot.cycle(clock[0])

    async def scenario():
        await tick(0, 1399.7, 1399.8)
        await tick(200, 1401.0, 1401.1)
        assert not sdk.sent
        result = await tick(700, 1401.0, 1401.1)
        assert result["applied"][0]["status"] == "filled"
        assert db.one("SELECT status,opened_ms,risk_amount FROM eth_pilot_requests") == {
            "status": "filled", "opened_ms": NOW+700, "risk_amount": 15.}
        due = 700 + POSITION_HOLD_MS
        await tick(due, 1402.0, 1402.1)
        assert db.one("SELECT status FROM eth_pilot_requests")["status"] == "close_submitted"
        common = dict(symbol="ETHUSD", position_id=101, volume=.25, magic=MAGIC,
                      comment=owned_comment(REF), commission=-.1, fee=0., swap=0.)
        sdk.deals = [NS(**common, entry=0, time=(NOW+700)//1000, profit=0),
                     NS(**common, entry=1, time=(NOW+due)//1000, profit=2.2)]
        await tick(due+5000, 1402.0, 1402.1)
        assert db.one("SELECT status,pnl FROM eth_pilot_requests") == {"status": "closed", "pnl": 2.}
        assert len(sdk.sent) == 2
        assert sdk.sent[0]["sl"] == 1397 and sdk.sent[1]["position"] == 101

    try:
        asyncio.run(scenario())
    finally:
        db.conn.close()
