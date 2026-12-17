"""Native MT5 boundary, loaded only inside the Windows/Wine MCP process.

Every write independently checks the demo account, immutable account identity,
hedging mode, explicit permission, broker constraints and reserved ownership.
No credentials or account switching, no naked orders, no automatic write retries.
"""
from __future__ import annotations

import hashlib
import math
import threading
import time
from datetime import datetime, timezone
from decimal import Decimal, ROUND_DOWN, ROUND_HALF_UP
from functools import wraps
from typing import Any

from ..eth_pilot_signal import BACKUP_TP_R, ENTRY_END_MS, POSITION_HOLD_MS, EntryGate
from .mt5_clock import BrokerClock, ClockConversionError

MAGIC = 261124071


class WriteUncertain(RuntimeError):
    """The native submission boundary was entered; never automatically retry."""


class PortfolioRefused(ValueError):
    """Last portfolio check failed before entering the native submission boundary."""


def row(value: Any) -> dict:
    if hasattr(value, "_asdict"):
        return dict(value._asdict())
    return dict(vars(value))


def locked(fn):
    @wraps(fn)
    def call(self, *args, **kwargs):
        with self.lock:
            return fn(self, *args, **kwargs)
    return call


def positive(value: float, name: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value <= 0:
        raise ValueError(f"{name} must be finite and positive")
    return float(value)


def stepped(value: float, step: float, rounding=ROUND_DOWN) -> float:
    return float((Decimal(str(value))/Decimal(str(step))).to_integral_value(rounding=rounding)*Decimal(str(step)))


def owned_comment(request_id: str) -> str:
    """Deterministic bot ownership reference, with a short label for new Jev entries."""
    if not isinstance(request_id, str) or not request_id or len(request_id) > 100:
        raise ValueError("A bounded request_id is required")
    label = ":Jev" if request_id.startswith("jev:") else ""
    return "cb:"+hashlib.sha256(request_id.encode()).hexdigest()[:20]+label


class Mt5Bridge:
    magic = MAGIC

    def __init__(self, sdk, allow_trading: bool = False, *,
                 timezone_name: str = "UTC", timezone_server: str = ""):
        self.sdk = sdk
        self.clock = BrokerClock(timezone_name, timezone_server)
        self.allow_trading = allow_trading is True
        self.lock = threading.RLock()
        self.identity: tuple | None = None
        self._depth_symbol: str | None = None
        self._account()

    def _account(self, write: bool = False):
        a, terminal = self.sdk.account_info(), self.sdk.terminal_info()
        if a is None or terminal is None or not terminal.connected:
            raise RuntimeError("MT5 terminal/account is disconnected")
        self.clock.verify_server(a.server)
        identity = (a.server, a.login)
        if self.identity is None:
            self.identity = identity
        if identity != self.identity:
            raise RuntimeError("MT5 account changed; restart and re-verify the connection")
        if write:
            if not self.allow_trading:
                raise PermissionError("MT5 MCP is read-only")
            if a.trade_mode != self.sdk.ACCOUNT_TRADE_MODE_DEMO:
                raise PermissionError("Only a verified demo account can trade")
            if a.margin_mode != self.sdk.ACCOUNT_MARGIN_MODE_RETAIL_HEDGING:
                raise PermissionError("Automatic execution requires a demo hedging account")
            if not a.trade_allowed or not terminal.trade_allowed:
                raise PermissionError("MT5 terminal or account disallows trading")
        return a

    @locked
    def account(self) -> dict:
        a = self._account()
        mode = "demo" if a.trade_mode == self.sdk.ACCOUNT_TRADE_MODE_DEMO else "blocked"
        hedging = a.margin_mode == self.sdk.ACCOUNT_MARGIN_MODE_RETAIL_HEDGING
        terminal = self.sdk.terminal_info()
        return {"account_id": f"{a.server}:{a.login}", "server": a.server, "mode": mode,
                "hedging": hedging, "currency": a.currency, "balance": a.balance, "equity": a.equity,
                "profit": a.profit, "margin": a.margin, "free_margin": a.margin_free, "leverage": a.leverage,
                "can_trade": bool(self.allow_trading and mode == "demo" and hedging and a.trade_allowed and terminal.trade_allowed),
                "read_only": not self.allow_trading, "connected": True, "portfolio_risk_at_send": True,
                "protected_entry_deadline": True,
                "time_basis": {"timezone": self.clock.zone_name, "server": self.clock.expected_server}}

    @locked
    def symbols(self) -> list[dict]:
        self._account()
        values = self.sdk.symbols_get()
        if values is None:
            raise RuntimeError("MT5 symbol catalogue unavailable")
        return [{"symbol": x.name, "description": getattr(x, "description", ""),
                 "path": getattr(x, "path", ""), "trade_mode": x.trade_mode} for x in values]

    @locked
    def symbol_info(self, symbol: str) -> dict:
        self._account()
        info = self.sdk.symbol_info(symbol)
        if info is None:
            raise ValueError(f"Unknown exact broker symbol: {symbol}")
        if not info.visible:
            if not self.sdk.symbol_select(symbol, True):
                raise RuntimeError(f"Cannot select broker symbol: {symbol}")
        return self.clock.normalize_row(row(info))

    @locked
    def quote(self, symbol: str) -> dict:
        self.symbol_info(symbol)
        tick = self.sdk.symbol_info_tick(symbol)
        if tick is None:
            raise RuntimeError(f"No quote for {symbol}")
        bid, ask = positive(tick.bid, "bid"), positive(tick.ask, "ask")
        if ask < bid:
            raise ValueError("Crossed MT5 quote")
        raw_stamp = getattr(tick, "time_msc", 0) or tick.time*1000
        stamp = round(self.clock.to_utc(raw_stamp/1000)*1000)
        age = time.time()-stamp/1000
        return {"symbol": symbol, "bid": bid, "ask": ask, "last": (bid+ask)/2, "time_ms": stamp,
                "stale": age > 30 or age < -5, "age_s": age,
                "raw_time_ms": raw_stamp, "broker_timezone": self.clock.zone_name}

    @locked
    def release_depth(self) -> dict:
        if self._depth_symbol is None:
            return {"released": True}
        released = bool(self.sdk.market_book_release(self._depth_symbol))
        if released:
            self._depth_symbol = None
        return {"released": released}

    @locked
    def market_depth(self, symbol: str) -> dict:
        """Broker DOM snapshot; raw size is not the account's lot size or a notional."""
        unavailable = {"symbol": symbol, "available": False, "bids": [], "asks": [], "size_unit": "broker", "sampled_at": None}
        if self._account().trade_mode != self.sdk.ACCOUNT_TRADE_MODE_DEMO:
            return unavailable
        if self._depth_symbol is not None and self._depth_symbol != symbol and not self.release_depth()["released"]:
            return unavailable
        info = self.sdk.symbol_info(symbol)
        if info is None or not info.visible or getattr(info, "ticks_bookdepth", 0) <= 0:
            return unavailable
        if self._depth_symbol != symbol:
            if not self.sdk.market_book_add(symbol):
                return unavailable
            self._depth_symbol = symbol
        bids, asks = [], []
        for level in self.sdk.market_book_get(symbol) or ():
            if level.type not in (self.sdk.BOOK_TYPE_BUY, self.sdk.BOOK_TYPE_SELL):
                continue  # market orders are not priced depth
            try:
                price = positive(level.price, "level price")
                size = positive(getattr(level, "volume_dbl", getattr(level, "volume", None)), "broker size")
            except (AttributeError, ValueError):
                return unavailable
            (bids if level.type == self.sdk.BOOK_TYPE_BUY else asks).append([price, size])
        bids.sort(key=lambda p: -p[0])
        asks.sort(key=lambda p: p[0])
        if not bids or not asks or bids[0][0] >= asks[0][0]:
            return unavailable
        self._account()  # identity must still match the subscription after reading it
        return {**unavailable, "available": True, "bids": bids[:15], "asks": asks[:15], "sampled_at": time.time()}

    def _map_session_reference(self, symbol: str) -> dict | None:
        """Previous completed D1 close and the current broker-day bounds, in UTC."""
        try:
            bars = self.sdk.copy_rates_from_pos(symbol, self.sdk.TIMEFRAME_D1, 0, 2)
            if bars is None or len(bars) != 2:
                return None
            previous, current = bars
            start = int(current['time'])
            price = float(previous['close'])
            if int(previous['time']) < start and math.isfinite(price) and price > 0:
                return {'close': price, 'start': self.clock.to_utc(start),
                        'end': self.clock.to_utc(start + 86400)}
        except (AttributeError, KeyError, TypeError, ValueError, OverflowError, RuntimeError, OSError):
            # Optional display data; an unavailable/ambiguous day must not break M5 polling.
            pass
        return None

    @locked
    def candles(self, symbol: str, timeframe: str, count: int = 1000,
                start_ms: int | None = None, end_ms: int | None = None) -> list[dict]:
        self.symbol_info(symbol)
        frames = {"1": "TIMEFRAME_M1", "5": "TIMEFRAME_M5", "15": "TIMEFRAME_M15",
                  "60": "TIMEFRAME_H1", "240": "TIMEFRAME_H4"}
        if timeframe not in frames or not 1 <= count <= 10000:
            raise ValueError("Unsupported timeframe or candle count")
        tf = getattr(self.sdk, frames[timeframe])
        if start_ms is not None and end_ms is not None:
            values = self.sdk.copy_rates_range(symbol, tf,
                datetime.fromtimestamp(self.clock.from_utc(start_ms/1000), timezone.utc),
                datetime.fromtimestamp(self.clock.from_utc(end_ms/1000), timezone.utc))
        else:
            values = self.sdk.copy_rates_from_pos(symbol, tf, 0, count)
        if values is None:
            raise RuntimeError(f"MT5 history unavailable for {symbol}")
        result, warning, cutoff = [], None, None
        for x in values:
            native = {"time": int(x["time"]), "open": float(x["open"]), "high": float(x["high"]),
                      "low": float(x["low"]), "close": float(x["close"]), "tick_volume": int(x["tick_volume"]),
                      "real_volume": int(x["real_volume"]), "spread_points": int(x["spread"])}
            try:
                normalized = self.clock.normalize_row(native)
                normalized["close_time"] = round(self.clock.to_utc(native["time"]+int(timeframe)*60))
                result.append(normalized)
            except ClockConversionError as exc:
                # Retain only the unambiguous suffix. Never invent a fold or bridge
                # an uncertain historical hour into a model's feature window.
                result, warning, cutoff = [], str(exc), native["time"]
        if warning and not result:
            raise ClockConversionError(warning)
        if start_ms is not None and end_ms is not None:
            result = [x for x in result if start_ms <= x["time"]*1000 <= end_ms]
        if warning and result:
            result[0].update(clock_warning=warning, clock_history_truncated_before_raw_time=cutoff)
        if result and timeframe == '5' and start_ms is None and end_ms is None:
            result[-1]['map_session'] = self._map_session_reference(symbol)
        return result

    @locked
    def quote_history(self, symbol: str, start_ms: int, end_ms: int) -> dict:
        """Read timestamped executable quotes, never infer coverage from an empty reply."""
        if self._account().trade_mode != self.sdk.ACCOUNT_TRADE_MODE_DEMO:
            raise PermissionError("Historical quote replay requires a demo account")
        if type(start_ms) is not int or type(end_ms) is not int or not 0 < end_ms - start_ms <= 600_000:
            raise ValueError("Historical quote requests must span at most ten minutes")
        self.symbol_info(symbol)
        # Bracket both boundaries with real quotes. A successful response confined
        # to only the middle of the requested interval can be a truncated history.
        first, last = (datetime.fromtimestamp(self.clock.from_utc(ms / 1000), timezone.utc)
                       for ms in (start_ms - 60_000, end_ms + 60_000))
        raw = self.sdk.copy_ticks_range(symbol, first, last, self.sdk.COPY_TICKS_INFO)
        if raw is None:
            raise RuntimeError(f"MT5 quote history unavailable for {symbol}")
        ticks = []
        valid, before, after = True, False, False
        for tick in raw:
            stamp = round(self.clock.to_utc(int(tick["time_msc"]) / 1000) * 1000)
            bid, ask = float(tick["bid"]), float(tick["ask"])
            if not (math.isfinite(bid) and math.isfinite(ask) and 0 < bid <= ask):
                valid = False
                continue
            before |= stamp <= start_ms
            after |= stamp >= end_ms
            if start_ms <= stamp <= end_ms:
                ticks.append([stamp, bid, ask])
        ticks.sort(key=lambda t: t[0])
        if self._account().trade_mode != self.sdk.ACCOUNT_TRADE_MODE_DEMO:
            raise PermissionError("Demo account no longer verified")
        return {"ticks": ticks, "covered": valid and before and after and len(raw) < 100_000}

    def _demo_read(self) -> None:
        if self._account().trade_mode != self.sdk.ACCOUNT_TRADE_MODE_DEMO:
            raise PermissionError("This read requires a verified MT5 demo account")

    @locked
    def scraper_gold_ticks(self, start_ms: int, end_ms: int, symbol: str = "GOLD.pro") -> dict:
        """Bounded raw sample for qualification, not a continuity guarantee."""
        self._demo_read()
        if not symbol or any(char in symbol for char in ("*", "?", ",")):
            raise ValueError("An exact MT5 symbol is required")
        if type(start_ms) is not int or type(end_ms) is not int or start_ms < 10_000 or not 0 < end_ms - start_ms <= 60_000:
            raise ValueError("Tick samples must span at most one minute")
        # A query after a reconnect or session gap must not silently claim
        # continuous coverage. Request witnesses on either side of the window.
        first, last = (datetime.fromtimestamp(self.clock.from_utc(ms / 1000), timezone.utc)
                       for ms in (start_ms - 10_000, end_ms + 10_000))
        raw = self.sdk.copy_ticks_range(symbol, first, last, self.sdk.COPY_TICKS_ALL)
        if raw is None:
            raise RuntimeError(f"MT5 {symbol} tick history unavailable")
        if len(raw) >= 100_000:
            raise RuntimeError(f"MT5 {symbol} tick sample hit the safety cap; shorten the interval")
        ticks = []
        prior, before, after = 0, False, False
        for item in raw:
            stamp_raw = int(item["time_msc"])
            stamp = round(self.clock.to_utc(stamp_raw / 1000) * 1000)
            if stamp <= 0 or stamp < prior:
                raise ValueError("MT5 Gold ticks are out of SDK order")
            prior = stamp
            bid, ask = float(item["bid"]), float(item["ask"])
            last_price, volume_real = float(item["last"]), float(item["volume_real"])
            if not (all(math.isfinite(x) for x in (bid, ask, last_price, volume_real))
                    and 0 < bid <= ask and last_price >= 0 and volume_real >= 0):
                raise ValueError("Invalid MT5 Gold tick")
            before |= stamp <= start_ms
            after |= stamp >= end_ms
            if start_ms <= stamp < end_ms:
                ticks.append({"time_msc": stamp, "raw_time_msc": stamp_raw, "bid": bid, "ask": ask,
                              "last": last_price, "flags": int(item["flags"]), "volume": int(item["volume"]),
                              "volume_real": volume_real})
        self._demo_read()
        return {"symbol": symbol, "start_ms": start_ms, "end_ms": end_ms,
                "bracketed": before and after, "ticks": ticks}

    @locked
    def pending_orders(self, symbol: str) -> list[dict]:
        """Read raw broker orders with normalized timestamps, not reconciliation evidence."""
        self._demo_read()
        if not symbol or any(char in symbol for char in ("*", "?", ",")):
            raise ValueError("An exact MT5 symbol is required")
        items = self.sdk.orders_get(symbol=symbol)
        if items is None:
            raise RuntimeError("MT5 pending order snapshot unavailable")
        snapshot = []
        tickets = set()
        for item in items:
            if item.symbol != symbol or item.ticket <= 0 or item.ticket in tickets:
                raise ValueError("Inconsistent MT5 pending order snapshot")
            tickets.add(item.ticket)
            snapshot.append(self.clock.normalize_row(row(item)))
        self._demo_read()
        return snapshot

    @locked
    def positions(self, include_stop_risk: bool = False) -> list[dict]:
        account = self._account()
        values = self.sdk.positions_get()
        if values is None:
            raise RuntimeError("MT5 positions unavailable")
        positions = [{**self.clock.normalize_row(row(x)), "owned": x.magic == self.magic and str(getattr(x, "comment", "")).startswith("cb:")} for x in values]
        if include_stop_risk:
            for p in positions:
                if p["owned"]:
                    p["stop_risk_amount"] = self._stop_risk(p)
                    p["stop_risk_currency"] = account.currency
            self._account()  # re-check pinned identity after the valuation reads
        return positions

    def _stop_risk(self, p: dict) -> float:
        """Larger of loss from fill and remaining equity downside to the native stop."""
        volume = positive(p["volume"], "position volume")
        fill, stop = positive(p["price_open"], "entry price"), positive(p["sl"], "native stop")
        quote = self.quote(p["symbol"])
        if quote["stale"]:
            raise ValueError("Cannot value open stop risk with a stale quote")
        if p["type"] == self.sdk.ORDER_TYPE_BUY and stop < quote["bid"]:
            start = max(fill, quote["bid"])
        elif p["type"] == self.sdk.ORDER_TYPE_SELL and stop > quote["ask"]:
            start = min(fill, quote["ask"])
        else:
            raise ValueError("Open stop risk unknown: invalid side or stop already crossed")
        pnl = self.sdk.order_calc_profit(p["type"], p["symbol"], volume, start, stop)
        if isinstance(pnl, bool) or not isinstance(pnl, (int, float)) or not math.isfinite(pnl) or pnl >= 0:
            raise ValueError("Broker cannot value open stop risk in account currency")
        return -pnl

    @locked
    def deals(self, since: float) -> list[dict]:
        self._account()
        end = time.time()+5
        values = self.sdk.history_deals_get(
            datetime.fromtimestamp(self.clock.from_utc(since), timezone.utc),
            datetime.fromtimestamp(self.clock.from_utc(end), timezone.utc))
        if values is None:
            raise RuntimeError("MT5 deals unavailable")
        result = [self.clock.normalize_row(row(x)) for x in values]
        return [x for x in result if since <= x["time"] <= end]

    def _entry(self, symbol: str, side: str):
        if side not in ("long", "short"):
            raise ValueError("side must be long or short")
        info, tick = self.symbol_info(symbol), self.quote(symbol)
        if tick["stale"]:
            raise ValueError("MT5 quote is stale or market is closed")
        if info["trade_mode"] not in (4, 1 if side == "long" else 2):
            raise PermissionError("Broker does not allow this direction")
        return info, tick["ask"] if side == "long" else tick["bid"]

    @locked
    def size_order(self, symbol: str, side: str, stop_loss: float, risk_amount: float) -> dict:
        account = self._account()
        risk_amount = positive(risk_amount, "risk_amount")
        info, entry = self._entry(symbol, side)
        stop_loss = positive(stop_loss, "stop_loss")
        if (side == "long" and stop_loss >= entry) or (side == "short" and stop_loss <= entry):
            raise ValueError("Stop is on the wrong side")
        minimum, step = positive(info["volume_min"], "minimum lot"), positive(info["volume_step"], "lot step")
        typ = self.sdk.ORDER_TYPE_BUY if side == "long" else self.sdk.ORDER_TYPE_SELL
        loss = self.sdk.order_calc_profit(typ, symbol, minimum, entry, stop_loss)
        if loss is None or not math.isfinite(loss) or loss >= 0:
            raise ValueError("Broker cannot calculate stop risk in account currency")
        volume = stepped(min(risk_amount/(-loss/minimum), positive(info["volume_max"], "maximum lot")), step)
        if volume < minimum:
            raise ValueError("Risk budget is below the minimum broker lot")
        margin = self.sdk.order_calc_margin(typ, symbol, volume, entry)
        if margin is None or not math.isfinite(margin) or margin < 0 or margin > account.margin_free*0.9:
            raise ValueError("Insufficient or unknown broker margin")
        return {"volume": volume, "risk_amount": volume*(-loss/minimum), "margin": margin,
                "currency": account.currency, "entry": entry}

    def _checked_send(self, request: dict, *, before_send=None):
        from .exunu_mt5 import has_exunu_exposure

        check = self.sdk.order_check(request)
        if check is None or check.retcode != 0:
            raise ValueError(f"MT5 order_check refused: {getattr(check, 'comment', 'no result')}")
        if ("position" not in request and request["action"] in
                (self.sdk.TRADE_ACTION_DEAL, getattr(self.sdk, "TRADE_ACTION_PENDING", -1))
                and has_exunu_exposure(self)):
            raise ValueError("Existing EXUNU exposure reserves Calibrain's portfolio risk")
        if before_send is not None:
            before_send()
        try:
            result = self.sdk.order_send(request)
        except Exception as exc:
            raise WriteUncertain(f"Native MT5 submission uncertain: {exc}") from exc
        if result is None:
            raise WriteUncertain("Ambiguous MT5 order result; reconcile before any retry")
        code = getattr(result, "retcode", None)
        if code not in (self.sdk.TRADE_RETCODE_DONE, self.sdk.TRADE_RETCODE_DONE_PARTIAL):
            raise WriteUncertain(f"MT5 order refused/uncertain: {code} {getattr(result, 'comment', '')}")
        return result

    def _check_portfolio(self, expected_lots, risk_currency, budget, cap_pct, expected_eth_owners=None):
        try:
            positions = self.positions(include_stop_risk=True)
            account = self._account(write=True)
            if (account.currency != risk_currency or any(not p['owned'] or not p.get('tp') for p in positions)
                    or {str(p['ticket']): p['volume'] for p in positions} != expected_lots):
                raise ValueError("Portfolio changed before submission; open risk unknown")
            for ticket, owner in (expected_eth_owners or {}).items():
                matching = [p for p in positions if str(p["ticket"]) == ticket and p["symbol"] == "ETHUSD"
                            and p.get("comment") == owner["comment"] and p.get("identifier") == owner["identifier"]]
                if len(matching) != 1:
                    raise ValueError("ETH V1 ownership changed before submission")
            total = sum(p['stop_risk_amount'] for p in positions) + positive(budget, 'new risk budget')
            if total > positive(account.equity, 'equity') * positive(cap_pct, 'open risk cap') / 100:
                raise ValueError("Portfolio risk cap exceeded at broker")
        except Exception as exc:
            # Scoped to this read-only preflight. Never classify order_send errors as safe to retry.
            raise PortfolioRefused(str(exc)) from exc

    @locked
    def place_protected_order(self, symbol: str, side: str, volume: float, stop_loss: float,
                              take_profit: float, request_id: str, max_risk_amount: float | None = None,
                              max_open_risk_pct: float | None = None, expected_lots: dict[str, float] | None = None,
                              risk_currency: str | None = None, executor_manages_emergency_close: bool = False,
                              expected_eth_owners: dict[str, dict] | None = None,
                              signal_expires_at: float | None = None) -> dict:
        """Submit with native SL/TP. Standalone callers get an immediate native emergency
        close submission if the broker strips a leg. Only a journaled executor should
        opt in to managing that close: it receives the actual fill, claims the ticket
        in SQLite and recovers a lost reply from positions before reading deal history.
        """
        return self._place_protected_order(
            symbol, side, volume, stop_loss, take_profit, request_id, max_risk_amount,
            max_open_risk_pct, expected_lots, risk_currency, executor_manages_emergency_close,
            expected_eth_owners=expected_eth_owners, signal_expires_at=signal_expires_at)

    def _place_protected_order(self, symbol, side, volume, stop_loss, take_profit, request_id,
                               max_risk_amount=None, max_open_risk_pct=None, expected_lots=None,
                               risk_currency=None, executor_manages_emergency_close=False, *, native_guard=None,
                               expected_eth_owners=None, signal_expires_at=None):
        self._account(write=True)
        if not isinstance(request_id, str) or not request_id or len(request_id) > 100:
            raise ValueError("A bounded request_id is required")
        comment = owned_comment(request_id)
        matches = [p for p in self.positions() if p["owned"] and p["comment"] == comment]
        if matches:
            if native_guard is not None:
                raise ValueError("ETH V1 request already exists; reconcile instead")
            return {"status": "filled", "ticket": matches[0]["ticket"], "position": matches[0], "duplicate": True}
        now = time.time()
        past = self.sdk.history_orders_get(
            datetime.fromtimestamp(self.clock.from_utc(now-7*86400), timezone.utc),
            datetime.fromtimestamp(self.clock.from_utc(now+5), timezone.utc))
        if past is None:
            raise RuntimeError("Cannot verify request history; refusing possible duplicate")
        if any(x.magic == self.magic and x.comment == comment for x in past):
            raise RuntimeError("Request already exists in broker history; reconcile, do not resubmit")
        if any(p["symbol"] == symbol for p in self.positions()):
            raise PermissionError("Existing position on symbol; manual positions are not touched")
        info, entry = self._entry(symbol, side)
        volume = positive(volume, "volume")
        step = positive(info["volume_step"], "volume step")
        if not info["volume_min"] <= volume <= info["volume_max"] or abs(stepped(volume, step)-volume) > 1e-9:
            raise ValueError("Volume violates broker lot limits/step")
        tick_size = positive(info["trade_tick_size"], "tick size")
        sl = stepped(positive(stop_loss, "stop_loss"), tick_size, ROUND_HALF_UP)
        tp = stepped(positive(take_profit, "take_profit"), tick_size, ROUND_HALF_UP)
        minimum = max(info["trade_stops_level"], info["trade_freeze_level"])*info["point"]
        if (side == "long" and not sl < entry < tp) or (side == "short" and not tp < entry < sl):
            raise ValueError("Invalid protected stop/target geometry")
        if min(abs(entry-sl), abs(entry-tp)) < minimum:
            raise ValueError("Stops are too close for this broker")
        typ = self.sdk.ORDER_TYPE_BUY if side == "long" else self.sdk.ORDER_TYPE_SELL
        account = self._account(write=True)
        margin = self.sdk.order_calc_margin(typ, symbol, volume, entry)
        if margin is None or not math.isfinite(margin) or margin < 0 or margin > account.margin_free*.9:
            raise ValueError("Insufficient/unknown broker margin")
        if max_risk_amount is not None:
            budget = positive(max_risk_amount, "max_risk_amount")
            worst = entry + (1 if side == "long" else -1)*10*info["point"]
            loss = self.sdk.order_calc_profit(typ, symbol, volume, worst, sl)
            if loss is None or not math.isfinite(loss) or loss >= 0 or -loss > budget:
                raise ValueError("Worst permitted entry exceeds the account-currency risk budget")
        filling = self.sdk.ORDER_FILLING_FOK if info["filling_mode"] & 1 else self.sdk.ORDER_FILLING_IOC
        request = {"action": self.sdk.TRADE_ACTION_DEAL, "symbol": symbol, "volume": volume, "type": typ,
                   "price": entry, "sl": sl, "tp": tp, "deviation": 10, "magic": self.magic,
                   "comment": comment, "type_time": self.sdk.ORDER_TIME_GTC, "type_filling": filling}
        def check_portfolio():
            if max_open_risk_pct is not None:
                self._check_portfolio(expected_lots, risk_currency, max_risk_amount, max_open_risk_pct,
                                      expected_eth_owners)
            if native_guard is not None:
                native_guard(request, info)
            if signal_expires_at is not None and not (
                    type(signal_expires_at) in (float, int) and time.time() <= signal_expires_at < math.inf):
                raise PortfolioRefused("decision bar expired at native submission")
        try:
            result = self._checked_send(request, before_send=check_portfolio)
        except PortfolioRefused as exc:
            return {"status": "not_submitted", "reason": str(exc)}
        try:
            found = [p for p in self.positions() if p["owned"] and p["comment"] == comment
                     and (native_guard is None or p["symbol"] == symbol)]
            if (executor_manages_emergency_close is not True and native_guard is None and found
                    and (not found[0].get("sl") or not found[0].get("tp"))):
                # Standalone callers get an immediate close. An ETH V1 owner does not:
                # its journal must record the fill and own exactly one close, so a lost
                # reply here can never trigger a second one.
                self.close_position(found[0]["ticket"])
                raise RuntimeError("Broker did not retain protection; emergency close submitted, reconciliation required")
            return {"status": "filled" if found else "submitted", "ticket": found[0]["ticket"] if found else None,
                    "position": found[0] if found else None, "order": result.order, "deal": result.deal,
                    "volume": result.volume, "price": result.price, "request_comment": comment}
        except Exception as exc:
            if native_guard is not None:
                raise WriteUncertain(f"ETH V1 sent; post-send verification failed: {exc}") from exc
            raise

    def _eth_v1_account(self, market_id: str, request_id: str):
        a = self._account(write=True)
        digest = hashlib.sha256(f"{a.server}:{a.login}".encode()).hexdigest()[:20]
        if a.server != "OANDATMS-MT5" or market_id != f"mt5:{digest}":
            raise PermissionError("ETH V1 demo identity does not match")
        if not isinstance(request_id, str) or not request_id.startswith("scraper-eth:"):
            raise ValueError("ETH V1 request reference required")
        return a

    @locked
    def place_eth_v1_order(self, symbol: str, side: str, volume: float, request_id: str,
                           market_id: str, confirmed_ms: int, ready_quote_ms: int, level: float,
                           risk: float, risk_pct: float, portfolio_pct: float, margin_pct: float) -> dict:
        """ETH V1 entry with a final native proof after order_check, not a resubmission."""
        try:
            self._eth_v1_account(market_id, request_id)
            if symbol != "ETHUSD" or side not in ("long", "short"):
                raise ValueError("ETHUSD V1 exact route required")
            sign = 1 if side == "long" else -1
            if (type(confirmed_ms) is not int or type(ready_quote_ms) is not int
                    or not EntryGate.LATENCY_MS <= ready_quote_ms - confirmed_ms <= EntryGate.SIGNAL_STALE_MS):
                raise ValueError("Invalid ETH V1 confirmation times")
            level, risk = positive(level, "ETH level"), positive(risk, "ETH stop distance")
            risk_pct = positive(risk_pct, "per-trade risk")
            portfolio_pct = positive(portfolio_pct, "open risk cap")
            margin_pct = positive(margin_pct, "margin cap")
            if risk_pct > 5 or portfolio_pct > 20 or margin_pct > 100:
                raise ValueError("ETH V1 risk bounds exceed settings limits")
            if int(time.time() * 1000) >= ENTRY_END_MS:
                raise ValueError("ETH V1 pilot entry window ended")

            risk_result = {}

            def last_check(req, info):
                # All reads below precede the final timestamp/price validation.
                positions = self.positions(include_stop_risk=True)
                if self.pending_orders(symbol) or any(p["symbol"] == symbol for p in positions):
                    raise ValueError("Existing ETHUSD order or position; pilot leaves it untouched")
                if any(not p["owned"] or not p.get("tp") for p in positions):
                    raise ValueError("Open portfolio stop risk is not fully protected/known")
                a = self._eth_v1_account(market_id, request_id)
                worst = req["price"] + sign * req["deviation"] * info["point"]
                loss = self.sdk.order_calc_profit(req["type"], symbol, req["volume"], worst, req["sl"])
                if isinstance(loss, bool) or not isinstance(loss, (int, float)) or not math.isfinite(loss) or loss >= 0:
                    raise ValueError("Broker cannot value the ETH stop in account currency")
                margin = self.sdk.order_calc_margin(req["type"], symbol, req["volume"], worst)
                if (not isinstance(margin, (int, float)) or not math.isfinite(margin)
                        or margin <= 0):
                    raise ValueError("Broker cannot value ETH margin")
                quote = self.quote(symbol)
                final = self._eth_v1_account(market_id, request_id)
                if final.currency != a.currency or any(p["stop_risk_currency"] != final.currency for p in positions):
                    raise ValueError("Broker risk currency changed")
                equity = positive(final.equity, "equity")
                free, used = final.margin_free, final.margin
                if any(isinstance(x, bool) or not isinstance(x, (int, float)) or not math.isfinite(x) or x < 0
                       for x in (free, used)):
                    raise ValueError("Broker margin figures are unknown")
                if -loss > equity * risk_pct / 100:
                    raise ValueError("ETH stop exceeds per-trade risk budget")
                if sum(p["stop_risk_amount"] for p in positions) - loss > equity * portfolio_pct / 100:
                    raise ValueError("ETH stop exceeds portfolio risk budget")
                if margin > free * .9 or used + margin > equity * margin_pct / 100:
                    raise ValueError("ETH margin exceeds configured budget")
                bid, ask = quote["bid"], quote["ask"]
                if (sign * ((bid if sign == 1 else ask) - level) <= 0
                        or ask - bid > EntryGate.SPREAD_R * risk + 1e-10):
                    raise ValueError("ETH confirmation or spread no longer qualifies")
                if (ask if sign == 1 else bid) != req["price"]:
                    raise ValueError("ETH order_check price changed")
                now = int(time.time() * 1000)
                if (now >= ENTRY_END_MS or not 0 <= now - confirmed_ms <= EntryGate.SIGNAL_STALE_MS
                        or not 0 <= now - ready_quote_ms <= EntryGate.QUOTE_STALE_MS
                        or not ready_quote_ms <= quote["time_ms"] <= now
                        or now - quote["time_ms"] > EntryGate.QUOTE_STALE_MS):
                    raise ValueError("ETH signal, ready quote or final bid/ask expired")
                risk_result.update(risk_amount=-loss, currency=final.currency, sent_ms=now,
                                   spread=ask - bid, entry_ref_price=req["price"])

            result = self._place_protected_order(
                symbol, side, volume, level - sign * risk, level + sign * BACKUP_TP_R * risk,
                request_id, native_guard=last_check)
            return {**result, **risk_result}
        except WriteUncertain as exc:
            return {"status": "uncertain", "reason": str(exc)}
        except Exception as exc:
            # The post-send path is wrapped as WriteUncertain above.
            return {"status": "not_submitted", "reason": str(exc)}

    def _owned_comment(self, request_id: str) -> str:
        return owned_comment(request_id)

    @locked
    def place_exunu_pending(self, market_id: str, symbol: str, close_ms: int, direction: str,
                            entry: float, stop_loss: float, take_profit: float, limits: dict) -> dict:
        from .exunu_mt5 import place_pending
        from ctb.smc.execution import ExunuIntent

        return place_pending(self, ExunuIntent(market_id, symbol, close_ms, direction, entry, stop_loss, take_profit),
                             limits)

    @locked
    def exunu_order_state(self, market_id: str, symbol: str, close_ms: int, direction: str, action: str) -> dict:
        from .exunu_mt5 import order_state
        from ctb.smc.execution import ExunuIntent

        return order_state(self, ExunuIntent(market_id, symbol, close_ms, direction, 0., 0., 0.), action)

    @locked
    def place_pending(self, symbol: str, side: str, volume: float, price: float, stop_loss: float,
                      take_profit: float, request_id: str) -> dict:
        """Submit a native stop entry with SL/TP. Gold only ever uses stop orders."""
        self._account(write=True)
        comment = self._owned_comment(request_id)
        existing = [o for o in self.pending_orders(symbol) if o.get("comment") == comment]
        if existing:
            return {"status": "duplicate", "ticket": existing[0]["ticket"], "request_comment": comment}
        now = time.time()
        past = self.sdk.history_orders_get(
            datetime.fromtimestamp(self.clock.from_utc(now-7*86400), timezone.utc),
            datetime.fromtimestamp(self.clock.from_utc(now+5), timezone.utc))
        if past is None:
            raise RuntimeError("Cannot verify request history; refusing possible duplicate")
        if any(x.magic == self.magic and x.comment == comment for x in past):
            raise RuntimeError("Request already exists in broker history; reconcile, do not resubmit")
        if side not in ("long", "short"):
            raise ValueError("side must be long or short")
        info, tick = self.symbol_info(symbol), self.quote(symbol)
        if tick["stale"]:
            raise ValueError("MT5 quote is stale or market is closed")
        if info["trade_mode"] not in (4, 1 if side == "long" else 2):
            raise PermissionError("Broker does not allow this direction")
        volume = positive(volume, "volume")
        step = positive(info["volume_step"], "volume step")
        if not info["volume_min"] <= volume <= info["volume_max"] or abs(stepped(volume, step)-volume) > 1e-9:
            raise ValueError("Volume violates broker lot limits/step")
        tick_size = positive(info["trade_tick_size"], "tick size")
        entry = stepped(positive(price, "price"), tick_size, ROUND_HALF_UP)
        sl = stepped(positive(stop_loss, "stop_loss"), tick_size, ROUND_HALF_UP)
        tp = stepped(positive(take_profit, "take_profit"), tick_size, ROUND_HALF_UP)
        deal_type = self.sdk.ORDER_TYPE_BUY if side == "long" else self.sdk.ORDER_TYPE_SELL
        if side == "long":
            typ = self.sdk.ORDER_TYPE_BUY_STOP
            if not entry > tick["ask"]:
                raise ValueError("A long stop must be above the market")
            if not sl < entry < tp:
                raise ValueError("Invalid protected stop/target geometry")
        else:
            typ = self.sdk.ORDER_TYPE_SELL_STOP
            if not entry < tick["bid"]:
                raise ValueError("A short stop must be below the market")
            if not tp < entry < sl:
                raise ValueError("Invalid protected stop/target geometry")
        minimum = max(info["trade_stops_level"], info["trade_freeze_level"])*info["point"]
        if min(abs(entry-sl), abs(entry-tp)) < minimum:
            raise ValueError("Stops are too close for this broker")
        account = self._account(write=True)
        margin = self.sdk.order_calc_margin(deal_type, symbol, volume, entry)
        if margin is None or not math.isfinite(margin) or margin < 0 or margin > account.margin_free*.9:
            raise ValueError("Insufficient/unknown broker margin")
        filling = self.sdk.ORDER_FILLING_FOK if info["filling_mode"] & 1 else self.sdk.ORDER_FILLING_IOC
        request = {"action": self.sdk.TRADE_ACTION_PENDING, "symbol": symbol, "volume": volume, "type": typ,
                   "price": entry, "sl": sl, "tp": tp, "magic": self.magic, "comment": comment,
                   "type_time": self.sdk.ORDER_TIME_GTC, "type_filling": filling}
        result = self._checked_send(request)
        return {"status": "submitted", "ticket": result.order, "order": result.order, "price": entry,
                "request_comment": comment}

    @locked
    def cancel_pending(self, ticket: int) -> dict:
        """Remove one owned pending order; never touches an order the bot does not own."""
        self._account(write=True)
        if isinstance(ticket, bool) or not isinstance(ticket, int) or ticket <= 0:
            raise ValueError("A positive integer ticket is required")
        values = self.sdk.orders_get(ticket=ticket)
        if values is None:
            raise RuntimeError("MT5 order lookup unavailable")
        matches = [o for o in values if o.ticket == ticket]
        if (len(matches) != 1 or matches[0].magic != self.magic
                or not str(getattr(matches[0], "comment", "")).startswith("cb:")):
            raise PermissionError("Order is not owned by this bot")
        result = self._checked_send({"action": self.sdk.TRADE_ACTION_REMOVE, "order": ticket})
        return {"removed": True, "ticket": ticket, "order": result.order}

    @locked
    def modify_position_stop(self, ticket: int, stop_loss: float) -> dict:
        """Move the native stop of one owned position, keeping its target."""
        self._account(write=True)
        if isinstance(ticket, bool) or not isinstance(ticket, int) or ticket <= 0:
            raise ValueError("A positive integer ticket is required")
        matches = [p for p in self.positions() if p["ticket"] == ticket]
        if len(matches) != 1 or not matches[0]["owned"]:
            raise PermissionError("Position is not owned by this bot")
        p = matches[0]
        info = self.symbol_info(p["symbol"])
        sl = stepped(positive(stop_loss, "stop_loss"), positive(info["trade_tick_size"], "tick size"), ROUND_HALF_UP)
        result = self._checked_send({"action": self.sdk.TRADE_ACTION_SLTP, "position": ticket,
                                     "symbol": p["symbol"], "sl": sl, "tp": p["tp"]})
        return {"stop_loss": sl, "ticket": ticket, "order": result.order}

    @locked
    def close_position(self, ticket: int) -> dict:
        return self._close_position(ticket)

    def _close_position(self, ticket: int, *, guarded=None) -> dict:
        self._account(write=True)
        positions = [p for p in self.positions() if p["ticket"] == ticket]
        if not positions or not positions[0]["owned"]:
            raise PermissionError("Position is not owned by this bot")
        p = positions[0]
        if guarded is not None:
            guarded(p)
        side = "short" if p["type"] == self.sdk.ORDER_TYPE_BUY else "long"
        # Ticket-specific reductions are allowed on close-only / long-only / short-only symbols.
        # Entry direction restrictions must never prevent reducing existing exposure.
        info, tick = self.symbol_info(p["symbol"]), self.quote(p["symbol"])
        if tick["stale"]:
            raise ValueError("MT5 quote is stale or market is closed")
        if info["trade_mode"] not in (1, 2, 3, 4):
            raise PermissionError("Broker disabled symbol trading")
        price = tick["ask"] if side == "long" else tick["bid"]
        request = {"action": self.sdk.TRADE_ACTION_DEAL, "position": ticket, "symbol": p["symbol"],
                   "volume": p["volume"], "type": self.sdk.ORDER_TYPE_SELL if side == "short" else self.sdk.ORDER_TYPE_BUY,
                   "price": price, "deviation": 10, "magic": self.magic, "comment": p["comment"],
                   "type_time": self.sdk.ORDER_TIME_GTC,
                   "type_filling": self.sdk.ORDER_FILLING_FOK if info["filling_mode"] & 1 else self.sdk.ORDER_FILLING_IOC}
        def recheck():
            matches = [x for x in self.positions() if x["ticket"] == ticket]
            if len(matches) != 1 or matches[0]["volume"] != p["volume"] or matches[0]["type"] != p["type"]:
                raise ValueError("ETH position changed before close")
            guarded(matches[0])

        result = self._checked_send(request, before_send=recheck if guarded is not None else None)
        return {"order": getattr(result, "order", None), "deal": getattr(result, "deal", None), "status": "submitted"}

    @locked
    def close_eth_v1_position(self, ticket: int, market_id: str, request_id: str,
                              position_id: int | None = None, position_type: int | None = None,
                              volume: float | None = None, force: bool = False) -> dict:
        def guarded(position):
            self._eth_v1_account(market_id, request_id)
            if (position["symbol"] != "ETHUSD" or not position["owned"]
                    or position["comment"] != owned_comment(request_id)):
                raise PermissionError("Position is not the exact ETH V1 request")
            if ((position_id is not None and position.get("identifier") != position_id)
                    or (position_type is not None and position["type"] != position_type)
                    or (volume is not None and position["volume"] != volume)):
                raise PermissionError("ETH V1 native identity changed; reconcile before closing")
            if not force and position.get("sl") and position.get("tp"):
                opened = position.get("time_msc") or int(positive(position.get("time"), "fill time") * 1000)
                if int(time.time() * 1000) - opened < POSITION_HOLD_MS:
                    raise ValueError("ETH V1 position is not due")

        try:
            return {**self._close_position(ticket, guarded=guarded), "submission": "submitted"}
        except WriteUncertain as exc:
            return {"submission": "uncertain", "error": str(exc)}
        except Exception as exc:
            return {"submission": "not_submitted", "error": str(exc)}

    @locked
    def close_position_result(self, ticket: int) -> dict:
        """Structured RPC boundary: only a proven pre-send refusal permits another attempt."""
        try:
            return {**self.close_position(ticket), "submission": "submitted"}
        except WriteUncertain as exc:
            return {"submission": "uncertain", "error": str(exc)}
        except (ValueError, PermissionError, RuntimeError) as exc:
            return {"submission": "not_submitted", "error": str(exc)}
