"""Native SDK doubles only: these tests can never contact MT5 or trade."""
import hashlib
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


class DepthSDK(SDK):
    BOOK_TYPE_SELL, BOOK_TYPE_BUY, BOOK_TYPE_BUY_MARKET = 1, 2, 4

    def __init__(self):
        super().__init__()
        self.info.ticks_bookdepth = 5
        self.depth_calls = []
        self.levels = []

    def symbol_info(self, symbol):
        return self.info if symbol in {"EURUSD.pro", "GOLD.pro"} else None

    def market_book_add(self, symbol):
        self.depth_calls.append(("add", symbol))
        return True

    def market_book_get(self, symbol):
        self.depth_calls.append(("get", symbol))
        return self.levels

    def market_book_release(self, symbol):
        self.depth_calls.append(("release", symbol))
        return True


def test_mt5_depth_preserves_real_sizes_and_owns_one_subscription():
    sdk = DepthSDK()
    sdk.levels = [NS(type=1, price=1.101, volume=1, volume_dbl=1.25),
                  NS(type=2, price=1.098, volume=2, volume_dbl=2.5),
                  NS(type=4, price=0, volume=100, volume_dbl=100),
                  NS(type=2, price=1.099, volume=3, volume_dbl=3.75),
                  NS(type=1, price=1.100, volume=4)]
    bridge = Mt5Bridge(sdk)
    book = bridge.market_depth("EURUSD.pro")
    assert book["available"] and book["symbol"] == "EURUSD.pro"
    assert book["bids"] == [[1.099, 3.75], [1.098, 2.5]]
    assert book["asks"] == [[1.100, 4.0], [1.101, 1.25]]
    assert book["size_unit"] == "broker" and book["sampled_at"] > 0
    bridge.market_depth("EURUSD.pro")
    bridge.market_depth("GOLD.pro")
    bridge.release_depth()
    assert sdk.depth_calls == [("add", "EURUSD.pro"), ("get", "EURUSD.pro"), ("get", "EURUSD.pro"),
                               ("release", "EURUSD.pro"), ("add", "GOLD.pro"), ("get", "GOLD.pro"), ("release", "GOLD.pro")]
    assert not sdk.sent and not sdk.checked


@pytest.mark.parametrize("bids,asks", [([], [1.10]), ([1.11], [1.10]), ([1.09], [float("nan")])])
def test_unusable_mt5_depth_contains_no_levels(bids, asks):
    sdk = DepthSDK()
    sdk.levels = [NS(type=t, price=p, volume_dbl=2) for t, side in ((1, asks), (2, bids)) for p in side]
    result = Mt5Bridge(sdk).market_depth("EURUSD.pro")
    assert not result["available"] and result["bids"] == result["asks"] == []


def test_protected_order_is_atomic_owned_and_not_duplicated():
    sdk = SDK()
    bridge = Mt5Bridge(sdk, allow_trading=True)
    result = send(bridge)
    assert result["ticket"] == 101
    assert sdk.sent[0]["sl"] == 1.0990 and sdk.sent[0]["tp"] == 1.1020
    assert sdk.sent[0]["magic"] == bridge.magic
    assert sdk.sent[0]["comment"] == "cb:" + hashlib.sha256(b"request-1").hexdigest()[:20]
    assert sdk.checked[0] == sdk.sent[0]
    # Repeated RPC after a client timeout must find the already recorded broker request.
    assert send(bridge)["ticket"] == 101
    assert len(sdk.sent) == 1


def test_jev_comment_is_visible_and_does_not_break_duplicate_protection():
    sdk = SDK()
    bridge = Mt5Bridge(sdk, allow_trading=True)
    first = send(bridge, request_id="jev:request-1")
    comment = sdk.sent[0]["comment"]
    assert comment == "cb:" + hashlib.sha256(b"jev:request-1").hexdigest()[:20] + ":Jev"
    assert len(comment.encode("ascii")) == 27
    assert first["position"]["owned"] is True
    assert send(bridge, request_id="jev:request-1")["position"]["comment"] == comment
    assert len(sdk.sent) == 1


def test_protected_order_declines_when_deadline_passes_during_native_check(monkeypatch):
    sdk = SDK()
    now = [time.time()]
    check = sdk.order_check

    def slow_check(req):
        now[0] += 2
        return check(req)

    bridge = Mt5Bridge(sdk, allow_trading=True)
    sdk.order_check = slow_check
    stop_at = now[0] + 1
    monkeypatch.setattr("ctb.broker.mt5_bridge.time.time", lambda: now[0])
    result = send(bridge, signal_expires_at=stop_at)
    assert result["status"] == "not_submitted" and "expired" in result["reason"]
    assert sdk.checked and not sdk.sent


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


class ExunuSDK(SDK):
    TRADE_ACTION_PENDING = 5
    ORDER_TYPE_BUY_LIMIT, ORDER_TYPE_SELL_LIMIT = 2, 3
    ORDER_TIME_SPECIFIED, ORDER_FILLING_RETURN = 2, 2
    TRADE_RETCODE_PLACED = 10008

    def __init__(self):
        super().__init__()
        self.info.expiration_mode = 4
        self.orders = []

    def orders_get(self, **filters):
        return tuple(o for o in self.orders if all(getattr(o, k) == v for k, v in filters.items()))

    def order_send(self, req):
        self.sent.append(req.copy())
        self.orders.append(NS(ticket=100 + len(self.sent), symbol=req["symbol"], magic=req["magic"],
                              comment=req["comment"], volume_current=req["volume"], type=req["type"],
                              sl=req["sl"], tp=req["tp"], price_open=req["price"]))
        return NS(retcode=self.TRADE_RETCODE_PLACED, order=self.orders[-1].ticket)


def send_exunu(bridge, **override):
    import hashlib
    market_id = "mt5:" + hashlib.sha256(b"Broker-Demo:42").hexdigest()[:20]
    limits = {"risk_pct": 0.507, "portfolio_pct": 2.0, "margin_pct": 50, "spread_bp": 6,
              "daily_loss_pct": 3, "max_positions": 20, "max_same_side": 5, "allow_short": True}
    limits.update(override.pop("limits", {}))
    limits.setdefault("commission_bp", 0.)
    return bridge.place_exunu_pending(**{
        "market_id": market_id, "symbol": "EURUSD.pro", "direction": "BUY",
        "close_ms": int(time.time()) * 1000, "entry": 1.0995, "stop_loss": 1.0985,
        "take_profit": 1.1022, "limits": limits,
        **override})


@pytest.mark.parametrize("direction,entry,sl,tp,typ", [
    ("BUY", 1.0995, 1.0985, 1.1022, 2), ("SELL", 1.1010, 1.1020, 1.0980, 3)])
def test_sizes_at_native_limit_and_reads_current_settings(direction, entry, sl, tp, typ):
    sdk = ExunuSDK()
    bridge = Mt5Bridge(sdk, allow_trading=True)
    closed = int(time.time()) * 1000
    result = send_exunu(bridge, direction=direction, entry=entry, stop_loss=sl, take_profit=tp, close_ms=closed)
    assert result["status"] == "submitted" and result["ticket"] == 101
    req, = sdk.sent
    assert req["type"] == typ and req["action"] == sdk.TRADE_ACTION_PENDING
    assert (req["price"], req["sl"], req["tp"], req["volume"]) == (entry, sl, tp, .5)
    assert (req["type_time"], req["expiration"]) == (sdk.ORDER_TIME_SPECIFIED, closed // 1000 + 900)
    assert req["comment"].startswith("cb:EXUNU SMC:") and len(req["comment"]) == 29
    assert send_exunu(bridge, direction=direction, entry=entry, stop_loss=sl, take_profit=tp,
                      close_ms=closed)["status"] == "not_submitted"
    assert len(sdk.sent) == 1


def test_exunu_sizes_down_when_broker_currency_rounding_at_minimum_understates_risk():
    sdk = ExunuSDK()
    sdk.a.equity = 48432.68  # 242.1634 EUR at 0.5%
    sdk.info.volume_min = sdk.info.volume_step = .001
    sdk.order_calc_profit = lambda _side, _symbol, volume, _entry, _stop: -round(1132.08 * volume, 2)
    bridge = Mt5Bridge(sdk, allow_trading=True)
    result = send_exunu(bridge, limits={"risk_pct": .5, "portfolio_pct": 2., "margin_pct": 50,
                                      "spread_bp": 6, "daily_loss_pct": 3, "max_positions": 20,
                                      "max_same_side": 5, "allow_short": True})
    assert result["status"] == "submitted", result
    req, = sdk.sent
    assert req["volume"] == .213  # .213 = €241.13; .214 = €242.27
    assert sdk.checked == sdk.sent


@pytest.mark.parametrize("used_volume,expected", [(.28, .02), (.30, None)])
def test_exunu_sizes_to_remaining_portfolio_risk_or_refuses_below_minimum(used_volume, expected):
    sdk = ExunuSDK()
    sdk.order_calc_profit = lambda _side, _symbol, volume, _entry, _stop: -round(100 * volume, 2)
    bridge = Mt5Bridge(sdk, allow_trading=True)
    sdk.orders.append(NS(ticket=90, symbol="GBPUSD.pro", magic=bridge.magic, comment="cb:another",
                         volume_current=used_volume, type=2, sl=1.09, tp=1.12, price_open=1.1))
    result = send_exunu(bridge, limits={"risk_pct": .5, "portfolio_pct": .3, "margin_pct": 50,
                                      "spread_bp": 6, "daily_loss_pct": 3, "max_positions": 20,
                                      "max_same_side": 5, "allow_short": True})
    if expected is None:
        assert result["status"] == "not_submitted" and "portfolio" in result["reason"]
        assert not sdk.checked and not sdk.sent
    else:
        assert result["status"] == "submitted", result
        req, = sdk.sent
        assert req["volume"] == expected  # budget €30 − €28 = €2


@pytest.mark.parametrize("used,free,pending,expected", [
    (1700, 8300, .07, .23),  # €2,000 cap minus €1,700 used and €70 pending
    (1921, 8079, .07, None),  # €9 remains; the minimum lot needs €10
    (1000, 85, .02, .05),  # €76.50 free-margin allowance minus €20 pending
], ids=["configured-cap", "below-minimum", "free-margin-reserve"])
def test_exunu_sizes_to_remaining_margin(used, free, pending, expected):
    sdk = ExunuSDK()
    sdk.a.margin, sdk.a.margin_free = used, free
    bridge = Mt5Bridge(sdk, allow_trading=True)
    sdk.orders.append(NS(ticket=90, symbol="GBPUSD.pro", magic=bridge.magic, comment="cb:another",
                         volume_current=pending, type=2, sl=1.09, tp=1.12, price_open=1.1))
    result = send_exunu(bridge, direction="SELL", entry=1.1010, stop_loss=1.1020, take_profit=1.0980,
                        limits={"risk_pct": .5, "portfolio_pct": 2., "margin_pct": 20,
                                "spread_bp": 6, "daily_loss_pct": 3, "max_positions": 20,
                                "max_same_side": 5, "allow_short": True})
    if expected is None:
        assert result["status"] == "not_submitted" and "Calibrain margin cap" in result["reason"]
        assert "10.0000 EUR" in result["reason"] and "9.0000 EUR" in result["reason"]
        assert not sdk.checked and not sdk.sent
    else:
        assert result["status"] == "submitted", result
        req, = sdk.sent
        assert (req["type"], req["volume"]) == (sdk.ORDER_TYPE_SELL_LIMIT, expected)
        assert sdk.checked == sdk.sent


def test_exunu_rejects_unknown_remaining_margin():
    sdk = ExunuSDK()
    sdk.order_calc_margin = lambda *_: None
    result = send_exunu(Mt5Bridge(sdk, allow_trading=True))
    assert result["status"] == "not_submitted" and "order margin" in result["reason"]
    assert not sdk.checked and not sdk.sent


def test_exunu_does_not_send_if_margin_shrinks_after_order_check():
    sdk = ExunuSDK()
    sdk.a.margin = 1700
    check = sdk.order_check

    def consume_margin(req):
        response = check(req)
        sdk.a.margin = 1800
        return response

    sdk.order_check = consume_margin
    result = send_exunu(Mt5Bridge(sdk, allow_trading=True),
                        limits={"risk_pct": .5, "portfolio_pct": 2., "margin_pct": 20,
                                "spread_bp": 6, "daily_loss_pct": 3, "max_positions": 20,
                                "max_same_side": 5, "allow_short": True})
    assert result["status"] == "not_submitted" and "Calibrain margin cap" in result["reason"]
    req, = sdk.checked
    assert req["volume"] == .30
    assert not sdk.sent


def test_exunu_does_not_send_if_last_account_read_shows_less_margin():
    sdk = ExunuSDK()
    sdk.a.margin = 1700
    calc_margin = sdk.order_calc_margin

    def consume_margin_during_final_snapshot(*args):
        if sdk.checked:
            sdk.a.margin = 1800
        return calc_margin(*args)

    sdk.order_calc_margin = consume_margin_during_final_snapshot
    result = send_exunu(Mt5Bridge(sdk, allow_trading=True),
                        limits={"risk_pct": .5, "portfolio_pct": 2., "margin_pct": 20,
                                "spread_bp": 6, "daily_loss_pct": 3, "max_positions": 20,
                                "max_same_side": 5, "allow_short": True})
    req, = sdk.checked
    assert req["volume"] == .30
    assert result["status"] == "not_submitted" and "Calibrain margin cap" in result["reason"]
    assert not sdk.sent


def test_exunu_refuses_if_another_order_consumes_budget_after_order_check():
    sdk = ExunuSDK()
    bridge = Mt5Bridge(sdk, allow_trading=True)
    check = sdk.order_check

    def consume_risk(req):
        sdk.orders.append(NS(ticket=90, symbol="GBPUSD.pro", magic=bridge.magic, comment="cb:another",
                             volume_current=1.8, type=2, sl=1.0985, tp=1.1020, price_open=1.0995))
        return check(req)

    sdk.order_check = consume_risk
    result = send_exunu(bridge)
    assert result["status"] == "not_submitted" and "portfolio" in result["reason"]
    assert len(sdk.checked) == 1 and not sdk.sent


@pytest.mark.parametrize("field,value", [
    ("expiration_mode", 1), ("trade_mode", 1), ("volume_min", 2.)])
def test_broker_cannot_place_order_never_sends(field, value):
    sdk = ExunuSDK()
    if field == "trade_mode":
        sdk.a.trade_mode = value
    else:
        setattr(sdk.info, field, value)
    assert send_exunu(Mt5Bridge(sdk, allow_trading=True))["status"] == "not_submitted"
    assert not sdk.sent


def test_exunu_revalidates_limit_side_after_order_check():
    sdk = ExunuSDK()
    check = sdk.order_check

    def crossed(req):
        result = check(req)
        sdk.tick.ask, sdk.tick.bid = 1.0994, 1.0993
        return result

    sdk.order_check = crossed
    result = send_exunu(Mt5Bridge(sdk, allow_trading=True))
    assert result["status"] == "not_submitted" and "Entry already reached" in result["reason"]
    assert not sdk.sent


@pytest.mark.parametrize("commission,spread_widens,expected", [(0., False, "submitted"),
                         (None, False, "not_submitted"), (0., True, "not_submitted")])
def test_exunu_forex_tp1_rechecked_at_native_quote(commission, spread_widens, expected):
    sdk = ExunuSDK()
    sdk.info.path = r"PRO\FX\Major\EURUSD.pro"
    check = sdk.order_check

    def check_and_move(req):
        result = check(req)
        if spread_widens:
            sdk.tick.ask = 1.1003
        return result

    sdk.order_check = check_and_move
    result = send_exunu(Mt5Bridge(sdk, allow_trading=True), take_profit=1.1021,
                        limits={"risk_pct": .5, "portfolio_pct": 2., "margin_pct": 20,
                                "spread_bp": 6, "daily_loss_pct": 3, "max_positions": 20,
                                "max_same_side": 5, "allow_short": True, "commission_bp": commission})
    assert result["status"] == expected, result
    assert len(sdk.checked) == int(commission is not None)
    assert len(sdk.sent) == int(expected == "submitted")
    if expected == "not_submitted":
        assert "TP1" in result["reason"]


@pytest.mark.parametrize("symbol,tick,bid,ask,wider,entry,stop,tp", [
    ("GOLD.pro", .01, 3638.00, 3638.50, 3638.60, 3637.00, 3636.00, 3640.60),
    ("SILVER.pro", .001, 42.37, 42.42, 42.43, 42.3504, 42.25, 42.71),
])
@pytest.mark.parametrize("fee,widened,expected", [(0., False, "submitted"), (None, False, "not_submitted"),
                         (0., True, "not_submitted")])
def test_exunu_watchlist_metals_validate_rounded_tp1_at_actual_spread(symbol, tick, bid, ask, wider, entry, stop, tp,
                                                                      fee, widened, expected):
    sdk = ExunuSDK()
    sdk.info.name, sdk.info.path = symbol, f"PRO\\Noble\\{symbol}"
    sdk.info.trade_tick_size = sdk.info.point = tick
    sdk.tick.bid, sdk.tick.ask = bid, ask
    sdk.symbol_info = lambda name: sdk.info if name == symbol else None
    sdk.order_calc_profit = lambda _side, _symbol, volume, a, b: -abs(a-b)*100*volume
    checked = sdk.order_check

    def check_and_reprice(req):
        result = checked(req)
        if widened:
            sdk.tick.ask = wider
        return result

    sdk.order_check = check_and_reprice
    result = send_exunu(Mt5Bridge(sdk, allow_trading=True), symbol=symbol, entry=entry, stop_loss=stop, take_profit=tp,
                        limits={"risk_pct": .5, "portfolio_pct": 2., "margin_pct": 20,
                                "spread_bp": 30, "daily_loss_pct": 3, "max_positions": 20,
                                "max_same_side": 5, "allow_short": True, "commission_bp": fee})
    assert result["status"] == expected, result
    assert len(sdk.checked) == int(fee is not None)
    if fee is not None:
        assert sdk.checked[0]["price"] == (3637. if symbol == "GOLD.pro" else 42.35)
    assert len(sdk.sent) == int(expected == "submitted")
    if expected == "not_submitted":
        assert "TP1" in result["reason"]


def test_exunu_does_not_send_if_price_crosses_during_final_risk_reads():
    sdk = ExunuSDK()
    margin = sdk.order_calc_margin

    def crossed(*args):
        if sdk.checked:
            sdk.tick.bid, sdk.tick.ask = 1.0993, 1.0994
        return margin(*args)

    sdk.order_calc_margin = crossed
    assert send_exunu(Mt5Bridge(sdk, allow_trading=True))["status"] == "not_submitted"
    assert not sdk.sent


def test_exunu_refuses_when_an_existing_order_fills_during_risk_snapshot():
    sdk = ExunuSDK()
    get_orders = sdk.orders_get
    bridge = Mt5Bridge(sdk, allow_trading=True)

    def fill(**filters):
        if sdk.checked and not sdk.pos:
            sdk.pos.append(NS(ticket=99, identifier=99, symbol="GBPUSD.pro", magic=bridge.magic,
                              comment="cb:another", volume=10., type=0, sl=1.09, tp=1.12,
                              price_open=1.1))
        return get_orders(**filters)

    sdk.orders_get = fill
    assert send_exunu(bridge)["status"] == "not_submitted"
    assert not sdk.sent


def test_exunu_calls_no_second_send_after_ambiguous_request():
    sdk = ExunuSDK()
    send_native = sdk.order_send
    sdk.order_send = lambda req: (send_native(req), None)[1]
    assert send_exunu(Mt5Bridge(sdk, allow_trading=True))["status"] == "uncertain"
    assert len(sdk.sent) == 1


def test_second_intent_sees_reserved_pending_risk():
    sdk = ExunuSDK()
    original = sdk.symbol_info
    sdk.symbol_info = lambda sym: original("EURUSD.pro")
    bridge = Mt5Bridge(sdk, allow_trading=True)
    limits = {"risk_pct": .5, "portfolio_pct": .75, "margin_pct": 50, "spread_bp": 6, "daily_loss_pct": 3,
              "max_positions": 20, "max_same_side": 5, "allow_short": True}
    sdk.order_calc_profit = lambda _side, _symbol, volume, _entry, _stop: -round(100 * volume, 2)
    assert send_exunu(bridge, limits=limits)["status"] == "submitted"
    assert send_exunu(bridge, limits=limits, symbol="GBPUSD.pro")["status"] == "submitted"
    assert [r["volume"] for r in sdk.sent] == [.5, .25]
    assert send_exunu(bridge, limits=limits, symbol="USDJPY.pro")["status"] == "not_submitted"
    with pytest.raises(ValueError, match="EXUNU"):
        send(bridge)
    assert len(sdk.sent) == 2


def test_exunu_off_removes_only_the_exact_pending_request():
    import hashlib
    sdk = ExunuSDK()
    sdk.TRADE_ACTION_REMOVE = 8
    sdk.ORDER_STATE_CANCELED = 2
    bridge = Mt5Bridge(sdk, allow_trading=True)
    closed = int(time.time()) * 1000
    placed = send_exunu(bridge, close_ms=closed)
    foreign = NS(**{**vars(sdk.orders[0]), "ticket": 88, "comment": "cb:scraper"})
    sdk.orders.append(foreign)
    saved = sdk.order_send
    history = []

    def remove(req):
        if req["action"] != sdk.TRADE_ACTION_REMOVE:
            return saved(req)
        sdk.sent.append(req.copy())
        o, = sdk.orders_get(ticket=req["order"])
        sdk.orders.remove(o)
        history.append(NS(**vars(o), state=sdk.ORDER_STATE_CANCELED))
        return NS(retcode=sdk.TRADE_RETCODE_DONE, order=o.ticket)

    sdk.order_send = remove
    sdk.history_orders_get = lambda *_a, **_kw: history
    market_id = "mt5:" + hashlib.sha256(b"Broker-Demo:42").hexdigest()[:20]
    reply = bridge.exunu_order_state(market_id, "EURUSD.pro", closed, "BUY", "cancel")
    assert reply == {"status": "cancelled", "ticket": placed["ticket"], "request_comment": placed["request_comment"]}
    assert sdk.orders == [foreign] and sdk.sent[-1] == {"action": 8, "order": 101}


@pytest.mark.parametrize("mode,position_type", [(3, 0), (1, 0), (2, 1)])
def test_owned_reductions_allow_close_only_and_direction_restricted_symbols(mode, position_type):
    sdk = SDK()
    bridge = Mt5Bridge(sdk, allow_trading=True)
    send(bridge)
    sdk.info.trade_mode = mode
    sdk.pos[0].type = position_type
    bridge.close_position(101)
    assert sdk.sent[-1]["position"] == 101
