"""Native, protected LIMIT order path for EXUNU. Called under the bridge lock."""
from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal, ROUND_CEILING, ROUND_FLOOR, ROUND_HALF_UP
import hashlib
import math
import time

from ctb.smc.execution import ExunuIntent
from ctb.smc.forex import is_fx_instrument, quote_spread, tp1_net_rr
from ctb.smc.plan import MIN_RR


EXUNU_PREFIX = "cb:EXUNU SMC:"


def has_exunu_exposure(bridge) -> bool:
    """Other routes cannot increase exposure until they can price EXUNU reservations."""
    sdk = bridge.sdk
    if not callable(getattr(sdk, "orders_get", None)):  # a bridge without pending orders cannot offer EXUNU
        return False
    orders, positions = sdk.orders_get(), sdk.positions_get()
    if orders is None or positions is None:
        raise ValueError("Cannot verify outstanding MT5 order risk")
    return any(x.magic == bridge.magic and str(getattr(x, "comment", "")).startswith(EXUNU_PREFIX)
               for x in (*orders, *positions))


def verify_market(bridge, market_id: str):
    a = bridge._account(write=True)
    if "mt5:" + hashlib.sha256(f"{a.server}:{a.login}".encode()).hexdigest()[:20] != market_id:
        raise PermissionError("EXUNU MT5 account identity changed")
    return a


def order_state(bridge, intent: ExunuIntent, action: str) -> dict:
    """Reconcile, remove only the named pending order, or flatten it on KILL."""
    sdk = bridge.sdk
    own = {"request_comment": intent.comment}
    buy = intent.direction == "BUY"
    if action not in ("read", "cancel", "kill") or intent.direction not in ("BUY", "SELL"):
        raise ValueError("Invalid EXUNU management action")

    def matching():
        verify_market(bridge, intent.market_id)
        orders = sdk.orders_get(symbol=intent.symbol)
        if orders is None:
            raise RuntimeError("Cannot verify EXUNU open orders")
        exposed = [
            p for p in bridge.positions() if p["owned"] and p["symbol"] == intent.symbol
            and p["comment"] == intent.comment and p["type"] == (0 if buy else 1)]
        pending = [
            o for o in orders if o.magic == bridge.magic and o.symbol == intent.symbol and o.comment == intent.comment
            and o.type == (sdk.ORDER_TYPE_BUY_LIMIT if buy else sdk.ORDER_TYPE_SELL_LIMIT)]
        if len(pending) > 1 or len(exposed) > 1:
            raise ValueError("Multiple native objects claim the EXUNU request")
        return pending, exposed

    try:
        orders, positions = matching()
        if orders and action != "read":
            ticket = orders[0].ticket

            def recheck_order():
                found, _ = matching()
                if len(found) != 1 or found[0].ticket != ticket:
                    raise ValueError("EXUNU pending order changed before cancellation")

            bridge._checked_send({"action": sdk.TRADE_ACTION_REMOVE, "order": ticket}, before_send=recheck_order)
            orders, positions = matching()
        if orders:
            return {**own, "status": "submitted", "ticket": orders[0].ticket}
        if positions and action == "kill":
            p = positions[0]
            ticket = p["ticket"]
            info, quote = bridge.symbol_info(intent.symbol), bridge.quote(intent.symbol)
            if quote["stale"] or info["trade_mode"] not in (1, 2, 3, 4):
                raise ValueError("EXUNU KILL cannot verify an executable closure")

            def recheck_position():
                _, found = matching()
                fields = ("ticket", "identifier", "volume")
                if len(found) != 1 or any(found[0].get(k) != p.get(k) for k in fields):
                    raise ValueError("EXUNU position changed before KILL close")

            bridge._checked_send({
                "action": sdk.TRADE_ACTION_DEAL, "position": ticket, "symbol": intent.symbol,
                "volume": p["volume"], "type": sdk.ORDER_TYPE_SELL if buy else sdk.ORDER_TYPE_BUY,
                "price": quote["bid"] if buy else quote["ask"], "deviation": 10, "magic": bridge.magic,
                "comment": intent.comment, "type_time": sdk.ORDER_TIME_GTC,
                "type_filling": sdk.ORDER_FILLING_FOK if info["filling_mode"] & 1 else sdk.ORDER_FILLING_IOC,
            }, before_send=recheck_position)
            _, positions = matching()
            if not positions:
                return {**own, "status": "closed", "ticket": ticket}
        if positions:
            if not all(isinstance(positions[0].get(k), (int, float)) and math.isfinite(positions[0][k])
                       and positions[0][k] > 0 for k in ("sl", "tp")):
                return {**own, "status": "uncertain", "reason": "EXUNU fill lacks native SL or TP; check MT5"}
            return {**own, "status": "filled", "ticket": positions[0]["ticket"]}
        history = sdk.history_orders_get(
            datetime.fromtimestamp(bridge.clock.from_utc(intent.close_ms / 1000 - 900), timezone.utc),
            datetime.fromtimestamp(bridge.clock.from_utc(time.time() + 5), timezone.utc))
        verify_market(bridge, intent.market_id)
        rows = [o for o in history or () if o.magic == bridge.magic and o.comment == intent.comment
                and o.symbol == intent.symbol]
        if len(rows) == 1:
            o = rows[0]
            status_by_state = {2: "cancelled", 5: "cancelled", 6: "expired"}  # MT5 ORDER_STATE_*
            if o.state in status_by_state:
                return {**own, "status": status_by_state[o.state], "ticket": o.ticket}
            if o.state == 4 and getattr(o, "position_id", 0):
                deals = sdk.history_deals_get(position=o.position_id)
                if deals is not None:
                    volume_in = sum(d.volume for d in deals if d.entry == 0)
                    volume_out = sum(d.volume for d in deals if d.entry in (1, 3))
                    if volume_in > 0 and math.isclose(volume_in, volume_out, abs_tol=1e-8):
                        verify_market(bridge, intent.market_id)
                        return {**own, "status": "closed", "ticket": o.ticket}
        return {**own, "status": "uncertain", "reason": "No conclusive native EXUNU order evidence"}
    except Exception as exc:
        return {**own, "status": "uncertain", "reason": str(exc)}


def place_pending(bridge, intent: ExunuIntent, limits: dict) -> dict:
    from .mt5_bridge import positive, stepped

    sdk = bridge.sdk
    try:
        account = verify_market(bridge, intent.market_id)
        if intent.direction not in ("BUY", "SELL"):
            raise ValueError("Invalid EXUNU direction")
        buy = intent.direction == "BUY"
        if not buy and limits.get("allow_short") is not True:
            raise PermissionError("Short entries disabled")
        risk = positive(limits["risk_pct"], "risk per trade")
        portfolio = positive(limits["portfolio_pct"], "portfolio risk")
        margin_cap = positive(limits["margin_pct"], "margin allocation")
        if risk > 5 or portfolio > 20 or margin_cap > 100:
            raise ValueError("Unsafe risk policy")
        for key in ("max_positions", "max_same_side"):
            if type(limits[key]) is not int or limits[key] < 1:
                raise ValueError(f"Invalid {key}")
        info = bridge.symbol_info(intent.symbol)
        forex = is_fx_instrument(info)
        raw_info = sdk.symbol_info(intent.symbol)
        if not raw_info or not (getattr(raw_info, "expiration_mode", 0) & 4):
            raise ValueError("Broker does not support specified expiration")
        if info["trade_mode"] not in (4, 1 if buy else 2):
            raise ValueError("Broker does not allow this direction")
        step = positive(info["trade_tick_size"], "price tick")
        entry, sl, tp = (stepped(positive(value, "bracket price"), step, ROUND_HALF_UP)
                         for value in (intent.entry, intent.stop_loss, intent.take_profit))
        minimum_distance = max(info["trade_stops_level"], info["trade_freeze_level"]) * info["point"]
        if (not (sl < entry < tp if buy else tp < entry < sl)
                or min(abs(entry - sl), abs(tp - entry)) < minimum_distance):
            raise ValueError("Invalid protected EXUNU bracket")
        typ = sdk.ORDER_TYPE_BUY if buy else sdk.ORDER_TYPE_SELL
        limits_on_side = {0: True, 1: False, 2: True, 3: False, 4: True, 5: False, 6: True, 7: False}
        day_start = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0).timestamp()

        def loss_at(side: int, symbol: str, volume: float, start: float, stop: float) -> float:
            loss = sdk.order_calc_profit(side, symbol, volume, start, stop)
            if not isinstance(loss, (int, float)) or not math.isfinite(loss) or loss >= 0:
                raise ValueError("Cannot price native stop risk")
            return -loss

        def verify_quote() -> None:
            now = time.time()
            if type(intent.close_ms) is not int or not 0 <= now - intent.close_ms / 1000 <= 30:
                raise ValueError("M15 confirmation expired")
            quote = bridge.quote(intent.symbol)
            bid, ask = positive(quote["bid"], "bid"), positive(quote["ask"], "ask")
            spread = 20_000 * (ask - bid) / (ask + bid)
            distance = ask - entry if buy else entry - bid
            if quote["stale"]:
                raise ValueError("EXUNU quote is stale or market is closed")
            if not 0 <= spread <= positive(limits["spread_bp"], "spread cap"):
                raise ValueError("EXUNU spread exceeds the configured limit")
            if distance <= 0:
                side, price = ("Ask", ask) if buy else ("Bid", bid)
                raise ValueError(f"Entry already reached: {side} {price:g}, entry {entry:g}")
            if distance < minimum_distance:
                raise ValueError("EXUNU limit is too close to the current quote")
            if not sl < bid < tp if buy else not tp < ask < sl:
                raise ValueError("EXUNU stop or target reached before entry")
            if forex:
                rr = tp1_net_rr(intent.direction, entry, sl, tp, quote_spread(bid, ask), limits.get("commission_bp"))
                if rr is None:
                    raise ValueError("EXUNU Forex TP1 net ratio unavailable: unknown spread or commission")
                if rr < MIN_RR:
                    raise ValueError(f"EXUNU Forex TP1 net ratio {rr:.3f} below {MIN_RR:g}:1")

        def pos_key(position):
            return tuple(position[k] for k in ("ticket", "symbol", "volume", "sl", "tp", "type", "comment"))

        def order_key(order):
            return tuple(getattr(order, k) for k in
                         ("ticket", "symbol", "volume_current", "sl", "tp", "type", "comment", "price_open"))

        def candidate_loss(volume: float) -> Decimal:
            return Decimal(str(loss_at(typ, intent.symbol, volume, entry, sl)))

        def candidate_margin(volume: float) -> Decimal:
            return Decimal(str(positive(sdk.order_calc_margin(typ, intent.symbol, volume, entry), "order margin")))

        def require_margin(volume: float, needed: Decimal, budget: Decimal, *, minimum: bool = False) -> None:
            if needed > budget:
                lots = f"minimum lot ({volume:g})" if minimum else f"{volume:g} lots"
                raise ValueError(f"Calibrain margin cap: {lots} needs {needed:.4f} {account.currency}, "
                                 f"available {max(Decimal(0), budget):.4f} {account.currency}")

        def choose_volume(trade_budget: Decimal, portfolio_budget: Decimal, margin_budget: Decimal) -> float:
            lot_step = Decimal(str(positive(info["volume_step"], "volume step")))
            minimum = Decimal(str(positive(info["volume_min"], "minimum lot")))
            maximum = Decimal(str(positive(info["volume_max"], "maximum lot")))
            low = int((minimum / lot_step).to_integral_value(rounding=ROUND_CEILING))
            high = int((maximum / lot_step).to_integral_value(rounding=ROUND_FLOOR))
            if low > high:
                raise ValueError("Invalid broker volume limits")
            floor_volume = float(low * lot_step)
            floor_loss = candidate_loss(floor_volume)
            budget = min(trade_budget, portfolio_budget)
            if floor_loss > budget:
                cap = "portfolio" if portfolio_budget < trade_budget else "per-trade"
                raise ValueError(f"Calibrain {cap} risk cap: minimum lot risks {floor_loss:.4f} {account.currency}, "
                                 f"available {max(Decimal(0), budget):.4f} {account.currency}")
            require_margin(floor_volume, candidate_margin(floor_volume), margin_budget, minimum=True)
            # At fixed prices, native stop loss and standalone order margin are
            # non-decreasing with volume; do not extrapolate rounded quotes.
            while low < high:
                mid = (low + high + 1) // 2
                candidate = float(mid * lot_step)
                if candidate_loss(candidate) <= budget and candidate_margin(candidate) <= margin_budget:
                    low = mid
                else:
                    high = mid - 1
            return float(low * lot_step)

        def snapshot(volume: float | None = None) -> float:
            current = verify_market(bridge, intent.market_id)
            verify_quote()
            if current.currency != account.currency:
                raise ValueError("MT5 account currency changed")
            equity = positive(current.equity, "equity")
            deals = bridge.deals(day_start)
            realized = sum(float(d.get(k, 0)) for d in deals if d.get("type") in (0, 1)
                           for k in ("profit", "swap", "commission", "fee"))
            if (not math.isfinite(realized)
                    or realized + min(0., current.profit) <= -equity * positive(limits["daily_loss_pct"], "daily loss cap") / 100):
                raise ValueError("Calibrain daily loss limit")
            positions = bridge.positions(include_stop_risk=True)
            orders = sdk.orders_get()
            if orders is None:
                raise ValueError("MT5 pending risk is unknown")
            if len(positions) + len(orders) >= limits["max_positions"]:
                raise ValueError("Calibrain exposure count cap")
            if any(p["symbol"] == intent.symbol for p in positions) or any(o.symbol == intent.symbol for o in orders):
                raise ValueError("An exposure already exists for this symbol")
            if (any(not p["owned"] or not p.get("tp") for p in positions)
                    or any(o.magic != bridge.magic or not str(o.comment).startswith("cb:") for o in orders)):
                raise ValueError("Untracked exposure; aggregate risk unavailable")
            if sum(limits_on_side[p["type"]] == buy for p in positions) + sum(
                    limits_on_side[o.type] == buy for o in orders) >= limits["max_same_side"]:
                raise ValueError("Calibrain same-direction cap")
            total = sum((Decimal(str(p["stop_risk_amount"])) for p in positions), Decimal(0))
            pending_margin = Decimal(0)
            for order in orders:
                order_buy = limits_on_side[order.type]
                otyp = sdk.ORDER_TYPE_BUY if order_buy else sdk.ORDER_TYPE_SELL
                price, stop, target = (positive(getattr(order, k), k) for k in ("price_open", "sl", "tp"))
                if not (stop < price < target if order_buy else target < price < stop):
                    raise ValueError("Unknown protection on an existing pending order")
                lots = positive(order.volume_current, "outstanding volume")
                total += Decimal(str(loss_at(otyp, order.symbol, lots, price, stop)))
                pending_margin += Decimal(str(positive(
                    sdk.order_calc_margin(otyp, order.symbol, lots, price), "pending margin")))

            def budgets(account_state) -> tuple[Decimal, Decimal, Decimal]:
                if account_state.currency != account.currency:
                    raise ValueError("MT5 account currency changed")
                free, used = account_state.margin_free, account_state.margin
                if any(type(x) not in (int, float) or not math.isfinite(x) for x in (free, used)) or used < 0:
                    raise ValueError("Broker margin figures are unknown")
                capital = Decimal(str(positive(account_state.equity, "equity")))
                trade_budget = capital * Decimal(str(risk)) / 100
                portfolio_budget = capital * Decimal(str(portfolio)) / 100 - total
                margin_budget = min(Decimal(str(free)) * Decimal("0.9"),
                                    capital * Decimal(str(margin_cap)) / 100 - Decimal(str(used))) - pending_margin
                return trade_budget, portfolio_budget, margin_budget

            if volume is None:
                volume = choose_volume(*budgets(current))
            native_risk = candidate_loss(volume)
            native_margin = candidate_margin(volume)
            # A pending order can fill between the two snapshot reads. Reject
            # changed tickets, sizes and native protection before using this risk.
            if (sorted(map(order_key, sdk.orders_get())) != sorted(map(order_key, orders))
                    or sorted(map(pos_key, bridge.positions())) != sorted(map(pos_key, positions))):
                raise ValueError("MT5 exposure changed during the EXUNU risk check")
            verify_quote()
            # Use the last account read rather than discarding margin/equity
            # changes that happened while MT5 was pricing the exact volume.
            trade_budget, portfolio_budget, margin_budget = budgets(verify_market(bridge, intent.market_id))
            if native_risk > min(trade_budget, portfolio_budget):
                cap = "portfolio" if portfolio_budget < trade_budget else "per-trade"
                budget = max(Decimal(0), min(trade_budget, portfolio_budget))
                raise ValueError(f"Calibrain {cap} risk cap: {volume:g} lots risk {native_risk:.4f} {account.currency}, "
                                 f"available {budget:.4f} {account.currency}")
            require_margin(volume, native_margin, margin_budget)
            return volume

        past = sdk.history_orders_get(
            datetime.fromtimestamp(bridge.clock.from_utc(intent.close_ms / 1000 - 900), timezone.utc),
            datetime.fromtimestamp(bridge.clock.from_utc(time.time() + 5), timezone.utc))
        if past is None or any(o.magic == bridge.magic and o.comment == intent.comment for o in past):
            raise ValueError("EXUNU request exists in history or history is unavailable")
        volume = snapshot()
        request = {
            "action": sdk.TRADE_ACTION_PENDING, "symbol": intent.symbol, "volume": volume,
            "type": sdk.ORDER_TYPE_BUY_LIMIT if buy else sdk.ORDER_TYPE_SELL_LIMIT,
            "price": entry, "sl": sl, "tp": tp, "magic": bridge.magic, "comment": intent.comment,
            "type_time": sdk.ORDER_TIME_SPECIFIED, "type_filling": sdk.ORDER_FILLING_RETURN,
            "expiration": int(bridge.clock.from_utc(intent.close_ms / 1000 + 900)),
        }
        check = sdk.order_check(request)
        if check is None or check.retcode != 0:
            raise ValueError(f"MT5 order_check refused: {getattr(check, 'comment', 'no result')}")
        snapshot(volume)
    except Exception as exc:
        return {"status": "not_submitted", "reason": str(exc)}
    try:
        result = sdk.order_send(request)
        if (result is None or getattr(result, "retcode", None) not in
                (sdk.TRADE_RETCODE_PLACED, sdk.TRADE_RETCODE_DONE) or not getattr(result, "order", 0)):
            raise RuntimeError("MT5 did not confirm the EXUNU order ticket")
        verify_market(bridge, intent.market_id)
        return {"status": "submitted", "ticket": int(result.order), "request_comment": intent.comment,
                "volume": volume, "entry": entry, "stop_loss": sl, "take_profit": tp}
    except Exception as exc:
        return {"status": "uncertain", "reason": str(exc)}
