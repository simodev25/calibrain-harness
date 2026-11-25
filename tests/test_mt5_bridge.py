"""Native SDK doubles only: these tests can never contact MT5 or trade."""
import time
from types import SimpleNamespace as NS

import pytest

from ctb.broker.mt5_bridge import Mt5Bridge


class SDK:
    ACCOUNT_TRADE_MODE_DEMO = 0
    ACCOUNT_MARGIN_MODE_RETAIL_HEDGING = 2
    TRADE_ACTION_DEAL = 1
    ORDER_TYPE_BUY, ORDER_TYPE_SELL = 0, 1
    ORDER_TIME_GTC, ORDER_FILLING_FOK, ORDER_FILLING_IOC = 0, 0, 1
    TRADE_RETCODE_DONE, TRADE_RETCODE_DONE_PARTIAL = 10009, 10010
    TIMEFRAME_M1, TIMEFRAME_M5, TIMEFRAME_M15, TIMEFRAME_H1, TIMEFRAME_H4 = 1, 5, 15, 60, 240

    def __init__(self):
        self.a = NS(login=42, server="Broker-Demo", trade_mode=0, margin_mode=2, currency="EUR",
                    balance=10000, equity=10000, margin_free=9000, margin=1000, leverage=100,
                    profit=0, trade_allowed=True)
        self.info = NS(name="EURUSD.pro", visible=True, digits=5, point=0.00001, trade_tick_size=0.00001,
                       volume_min=0.01, volume_max=10., volume_step=0.01, trade_stops_level=10,
                       trade_freeze_level=0, trade_contract_size=100000, currency_profit="USD",
                       currency_base="EUR", trade_mode=4, filling_mode=3)
        self.tick = NS(bid=1.1000, ask=1.1002, last=0., time=int(time.time()), time_msc=int(time.time()*1000))
        self.pos = []
        self.sent = []
        self.checked = []
        self.result_code = 10009

    def account_info(self): return self.a
    def terminal_info(self): return NS(connected=True, trade_allowed=True)
    def symbol_info(self, symbol): return self.info if symbol == "EURUSD.pro" else None
    def symbol_info_tick(self, symbol): return self.tick
    def positions_get(self, **kwargs): return tuple(self.pos)
    def symbols_get(self): return (self.info,)
    def history_orders_get(self, *args, **kwargs): return ()
    def history_deals_get(self, *args, **kwargs): return ()
    def order_calc_profit(self, side, symbol, volume, entry, stop):
        return -abs(entry-stop)*100000*volume
    def order_calc_margin(self, side, symbol, volume, price): return volume*1000
    def order_check(self, req):
        self.checked.append(req.copy())
        return NS(retcode=0, comment="Done")
    def order_send(self, req):
        self.sent.append(req.copy())
        if "position" not in req:
            self.pos.append(NS(ticket=101, identifier=101, symbol=req["symbol"], magic=req["magic"],
                               comment=req["comment"], volume=req["volume"], type=req["type"],
                               sl=req["sl"], tp=req["tp"], price_open=req["price"], profit=0, swap=0))
        return NS(retcode=self.result_code, order=101, deal=102, volume=req["volume"], price=req["price"], comment="done")
    def last_error(self): return (0, "ok")


def send(bridge, **overrides):
    return bridge.place_protected_order(**{
        "symbol": "EURUSD.pro", "side": "long", "volume": 0.1, "stop_loss": 1.0990,
        "take_profit": 1.1020, "request_id": "request-1", **overrides})


@pytest.mark.parametrize("field,value", [("trade_mode", 2), ("trade_mode", 1), ("trade_mode", 99),
                                        ("margin_mode", 0), ("trade_allowed", False)])
def test_unsafe_accounts_never_send(field, value):
    sdk = SDK()
    setattr(sdk.a, field, value)
    with pytest.raises((ValueError, PermissionError, RuntimeError)):
        send(Mt5Bridge(sdk, allow_trading=True))
    assert sdk.sent == []


def test_read_only_and_changed_accounts_are_blocked():
    sdk = SDK()
    bridge = Mt5Bridge(sdk)
    assert bridge.account()["can_trade"] is False
    with pytest.raises(PermissionError):
        send(bridge)
    sdk.a.login = 43
    with pytest.raises(RuntimeError, match="account"):
        bridge.quote("EURUSD.pro")
    assert not sdk.sent


def test_protected_order_is_atomic_owned_and_not_duplicated():
    sdk = SDK()
    bridge = Mt5Bridge(sdk, allow_trading=True)
    result = send(bridge)
    assert result["ticket"] == 101
    assert sdk.sent[0]["sl"] == 1.0990 and sdk.sent[0]["tp"] == 1.1020
    assert sdk.sent[0]["magic"] == bridge.magic
    assert sdk.checked[0] == sdk.sent[0]
    # Repeated RPC after a client timeout must find the already recorded broker request.
    assert send(bridge)["ticket"] == 101
    assert len(sdk.sent) == 1


@pytest.mark.parametrize("override", [{"stop_loss": 0}, {"take_profit": 0}, {"stop_loss": 1.2},
                                     {"volume": 0.001}, {"volume": 0.015}, {"volume": float("nan")},
                                     {"side": "hold"}, {"request_id": ""}])
def test_invalid_trade_parameters_never_send(override):
    sdk = SDK()
    with pytest.raises((ValueError, PermissionError, RuntimeError)):
        send(Mt5Bridge(sdk, allow_trading=True), **override)
    assert not sdk.sent


def test_stale_tick_and_foreign_position_are_blocked():
    sdk = SDK()
    bridge = Mt5Bridge(sdk, allow_trading=True)
    sdk.tick.time_msc = int((time.time()-120)*1000)
    with pytest.raises(ValueError, match="stale"):
        send(bridge)
    sdk.pos = [NS(ticket=77, magic=0, symbol="EURUSD.pro")]
    with pytest.raises(PermissionError, match="owned"):
        bridge.close_position(77)
    assert not sdk.sent


def test_risk_sizing_is_rounded_down_in_account_currency():
    bridge = Mt5Bridge(SDK(), allow_trading=True)
    result = bridge.size_order("EURUSD.pro", "long", 1.0990, 25.)
    assert result["volume"] == 0.2  # 120 EUR/lot -> floor(25/120, .01) = .20 lots
    assert result["risk_amount"] == pytest.approx(24)
    assert result["currency"] == "EUR"
    assert result["margin"] == 200


def test_below_minimum_risk_is_rejected_not_rounded_up():
    with pytest.raises(ValueError, match="minimum"):
        Mt5Bridge(SDK(), allow_trading=True).size_order("EURUSD.pro", "long", 1.0990, .1)


@pytest.mark.parametrize("mode,position_type", [(3, 0), (1, 0), (2, 1)])
def test_owned_reductions_allow_close_only_and_direction_restricted_symbols(mode, position_type):
    sdk = SDK()
    bridge = Mt5Bridge(sdk, allow_trading=True)
    send(bridge)
    sdk.info.trade_mode = mode
    sdk.pos[0].type = position_type
    bridge.close_position(101)
    assert sdk.sent[-1]["position"] == 101
