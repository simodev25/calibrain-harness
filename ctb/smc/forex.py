"""Shared Forex M15 bracket check, using MT5 tick prices and current costs."""
from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal, ROUND_HALF_UP

MIN_TP1_NET_RR = Decimal(2)


def _decimal(value) -> Decimal | None:
    if type(value) not in (int, float, Decimal):
        return None
    result = Decimal(str(value))
    return result if result.is_finite() else None


def is_fx_instrument(info: dict) -> bool:
    path = info.get("path")
    return isinstance(path, str) and bool({"FX", "FOREX"} & set(path.upper().replace("\\", "/").split("/")[:-1]))


def quote_spread(bid, ask) -> Decimal | None:
    b, a = _decimal(bid), _decimal(ask)
    return a - b if b is not None and a is not None and 0 < b <= a else None


def tp1_net_rr(direction: str, entry: float, sl: float, tp1: float,
               spread: Decimal | float | None, commission_bp: float | None) -> Decimal | None:
    e, s, t, spread_d, fee = map(_decimal, (entry, sl, tp1, spread, commission_bp))
    if (direction not in ("BUY", "SELL") or any(v is None for v in (e, s, t, spread_d, fee))
            or min(e, s, t) <= 0 or spread_d < 0 or fee < 0):
        return None
    side = 1 if direction == "BUY" else -1
    risk, reward = side * (e - s), side * (t - e)
    if min(risk, reward) <= 0:
        return None
    cost = spread_d + e * fee / 10_000
    return (reward - cost) / (risk + cost)


@dataclass(frozen=True)
class ForexCosts:
    spread: Decimal | float | None
    commission_bp: float | None
    tick_size: float | None
    bid: float | None = None
    ask: float | None = None

    def permits_limit(self, direction: str, entry: float, sl: float, tp: float) -> bool:
        if self.bid is None and self.ask is None:
            return True  # Offline estimates without an executable quote, not an order check.
        if quote_spread(self.bid, self.ask) is None:
            return False
        if direction == "BUY":
            return self.ask > entry and sl < self.bid < tp
        return self.bid < entry and tp < self.ask < sl

    def rounded_prices(self, *prices: float) -> tuple[float, ...] | None:
        step = _decimal(self.tick_size)
        if step is None or step <= 0:
            return None
        return tuple(float((Decimal(str(p)) / step).to_integral_value(rounding=ROUND_HALF_UP) * step)
                     for p in prices)
