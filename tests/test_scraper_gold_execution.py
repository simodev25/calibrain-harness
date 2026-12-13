"""Gold pending-order and stop primitives. SDK doubles only: no MT5, no orders."""
import time
from types import SimpleNamespace as NS

import pytest

from ctb.broker.mt5_bridge import Mt5Bridge, WriteUncertain


class Sdk:
    ACCOUNT_TRADE_MODE_DEMO = 0
    ACCOUNT_MARGIN_MODE_RETAIL_HEDGING = 2
    TRADE_ACTION_DEAL, TRADE_ACTION_PENDING, TRADE_ACTION_REMOVE, TRADE_ACTION_SLTP = 1, 5, 8, 6
    ORDER_TYPE_BUY, ORDER_TYPE_SELL, ORDER_TYPE_BUY_STOP, ORDER_TYPE_SELL_STOP = 0, 1, 4, 5
    ORDER_TIME_GTC, ORDER_FILLING_FOK, ORDER_FILLING_IOC = 0, 0, 1
    TRADE_RETCODE_DONE, TRADE_RETCODE_DONE_PARTIAL = 10009, 10010
    COPY_TICKS_ALL = 0

    def __init__(self):
        self.a = NS(login=42, server="Broker-Demo", trade_mode=0, margin_mode=2, currency="USD",
                    balance=10000, equity=10000, margin_free=9000, margin=1000, leverage=100,
                    profit=0, trade_allowed=True)
        self.info = NS(name="GOLD.pro", visible=True, digits=2, point=0.01, trade_tick_size=0.01,
                       volume_min=0.01, volume_max=10., volume_step=0.01, trade_stops_level=10,
                       trade_freeze_level=0, trade_contract_size=100, currency_profit="USD",
                       currency_base="USD", trade_mode=4, filling_mode=3)
        self.tick = NS(bid=3790.00, ask=3790.20, last=3790.1, time=int(time.time()), time_msc=int(time.time()*1000))
        self.orders, self.pos = [], []
        self.sent, self.checked = [], []
        self.next_ticket = 501
        self.result_code = 10009

    def account_info(self): return self.a
    def terminal_info(self): return NS(connected=True, trade_allowed=True)
    def symbol_info(self, symbol): return self.info if symbol == "GOLD.pro" else None
    def symbol_info_tick(self, symbol): return self.tick
    def symbols_get(self): return (self.info,)
    def positions_get(self, **kwargs): return tuple(self.pos)
    def orders_get(self, *, symbol=None, ticket=None):
        return tuple(o for o in self.orders if (symbol is None or o.symbol == symbol) and (ticket is None or o.ticket == ticket))
    def history_orders_get(self, *args, **kwargs): return ()
    def order_calc_margin(self, side, symbol, volume, price): return volume*100
    def order_calc_profit(self, side, symbol, volume, entry, stop): return -abs(entry-stop)*100*volume
    def order_check(self, req):
        self.checked.append(req.copy())
        return NS(retcode=0, comment="Done")
    def order_send(self, req):
        self.sent.append(req.copy())
        if req["action"] == self.TRADE_ACTION_PENDING:
            self.orders.append(NS(ticket=self.next_ticket, symbol=req["symbol"], magic=req["magic"], comment=req["comment"],
                                  volume=req["volume"], type=req["type"], sl=req["sl"], tp=req["tp"], price_open=req["price"]))
            ticket = self.next_ticket
            self.next_ticket += 1
        elif req["action"] == self.TRADE_ACTION_REMOVE:
            ticket = req["order"]
            self.orders = [o for o in self.orders if o.ticket != req["order"]]
        elif req["action"] == self.TRADE_ACTION_SLTP:
            ticket = req["position"]
            for p in self.pos:
                if p.ticket == req["position"]:
                    p.sl = req["sl"]
        return NS(retcode=self.result_code, order=ticket, deal=0, volume=req.get("volume", 0), price=req.get("price", 0), comment="done")
    def last_error(self): return (0, "ok")


def pending(bridge, **overrides):
    return bridge.place_pending(**{"symbol": "GOLD.pro", "side": "long", "volume": 0.01, "price": 3800.00,
                                   "stop_loss": 3780.00, "take_profit": 3850.00, "request_id": "gold-1", **overrides})


def test_pending_stop_carries_native_protection_and_owned_comment():
    sdk = Sdk()
    bridge = Mt5Bridge(sdk, allow_trading=True)
    result = pending(bridge)
    assert result["status"] == "submitted" and result["ticket"] == 501
    request, = sdk.sent
    assert request["action"] == sdk.TRADE_ACTION_PENDING and request["type"] == sdk.ORDER_TYPE_BUY_STOP
    assert request["sl"] == 3780.00 and request["tp"] == 3850.00 and request["magic"] == bridge.magic
    assert request["comment"].startswith("cb:") and request["type_time"] == sdk.ORDER_TIME_GTC
    short = pending(bridge, side="short", price=3700.00, stop_loss=3720.00, take_profit=3650.00, request_id="gold-2")
    assert short["status"] == "submitted" and sdk.sent[-1]["type"] == sdk.ORDER_TYPE_SELL_STOP


@pytest.mark.parametrize("overrides,error", [
    ({"price": 3780.00}, "stop"),  # a long entry below the market is not a stop order
    ({"stop_loss": 3810.00}, "geometry"),
    ({"volume": 0.015}, "lot"),
    ({"request_id": ""}, "request_id"),
])
def test_pending_rejects_unsafe_requests_without_sending(overrides, error):
    sdk = Sdk()
    bridge = Mt5Bridge(sdk, allow_trading=True)
    with pytest.raises((ValueError, PermissionError), match=error):
        pending(bridge, **overrides)
    assert sdk.sent == []


@pytest.mark.parametrize("mutate,permission", [
    (lambda s: None, False),                     # read-only bridge
    (lambda s: setattr(s.a, "trade_mode", 2), True),   # real account
    (lambda s: setattr(s.a, "margin_mode", 0), True),  # netting
])
def test_pending_never_writes_on_read_only_real_or_changed_account(mutate, permission):
    sdk = Sdk()
    mutate(sdk)
    bridge = Mt5Bridge(sdk, allow_trading=permission)
    with pytest.raises((PermissionError, RuntimeError)):
        pending(bridge)
    assert sdk.sent == []


def test_pending_reports_uncertain_submission_and_duplicate():
    sdk = Sdk()
    bridge = Mt5Bridge(sdk, allow_trading=True)
    sdk.result_code = 10030
    with pytest.raises(WriteUncertain):
        pending(bridge)
    sdk.result_code = 10009
    first = pending(bridge, request_id="dup")
    sdk.orders[0].comment = first["request_comment"]
    again = pending(bridge, request_id="dup")
    assert again["status"] == "duplicate" and again["ticket"] == 501 and len(sdk.sent) == 2


def test_cancel_pending_only_touches_owned_orders():
    sdk = Sdk()
    bridge = Mt5Bridge(sdk, allow_trading=True)
    result = pending(bridge)
    owned, = sdk.orders
    assert bridge.cancel_pending(owned.ticket)["removed"] is True and sdk.orders == []
    sdk.orders.append(NS(ticket=9, symbol="GOLD.pro", magic=0, comment="manual", volume=0.01,
                         type=sdk.ORDER_TYPE_BUY_STOP, sl=0, tp=0, price_open=1))
    with pytest.raises(PermissionError, match="owned"):
        bridge.cancel_pending(9)
    assert len(sdk.orders) == 1


def test_modify_position_stop_only_touches_owned_positions():
    sdk = Sdk()
    bridge = Mt5Bridge(sdk, allow_trading=True)
    sdk.pos.append(NS(ticket=77, identifier=77, symbol="GOLD.pro", magic=bridge.magic, comment="cb:owned",
                      volume=0.01, type=sdk.ORDER_TYPE_BUY, sl=3780.0, tp=3850.0, price_open=3800.0, profit=0, swap=0))
    assert bridge.modify_position_stop(77, 3795.0)["stop_loss"] == 3795.0 and sdk.pos[0].sl == 3795.0
    sdk.pos.append(NS(ticket=78, identifier=78, symbol="GOLD.pro", magic=0, comment="manual",
                      volume=0.01, type=sdk.ORDER_TYPE_BUY, sl=1, tp=2, price_open=1, profit=0, swap=0))
    with pytest.raises(PermissionError, match="owned"):
        bridge.modify_position_stop(78, 1.0)
