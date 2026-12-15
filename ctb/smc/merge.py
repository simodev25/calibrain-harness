import sys

from ctb.smc.inputs import Candle
from ctb.smc.zones import MAX_HEIGHT_ATR, _atr

KEEP = 4


def _tol(price: float) -> float:
    return max(4e-4 * abs(price), sys.float_info.epsilon)


def _merge_liquidity(prev: list[dict], nxt: list[dict], price: float) -> list[dict]:
    tol = _tol(price)
    out = list(nxt)
    kept = {"buy": 0, "sell": 0}
    for item in sorted(prev, key=lambda i: abs(i["price"] - price)):
        gone = item["state"] == "swept" or (
            price > item["price"] if item["side"] == "buy" else price < item["price"]
        )
        dup = any(
            item["side"] == o["side"] and abs(item["price"] - o["price"]) <= tol
            for o in out
        )
        if gone or dup or kept[item["side"]] >= KEEP:
            continue
        kept[item["side"]] += 1
        out.append({**item, "primary": False})
    return out


def _invalidated(z: dict, price: float, chart: list[Candle] | None) -> bool:
    bull = z["bias"] == "bull"
    if z["type"] == "ob" and chart:
        return any((c.close < z["bottom"] if bull else c.close > z["top"])
                   for c in chart if c.time > z["time"])
    if z["type"] != "fvg":
        return False
    mid = (z["top"] + z["bottom"]) / 2
    if (bull and price <= mid) or (not bull and price >= mid):
        return True
    if not chart:
        return False
    if z["time"] >= chart[0].time:
        return True  # inside the window the engine just re-evaluated and did not keep it
    atr = _atr(chart)
    if atr is not None and z["top"] - z["bottom"] > MAX_HEIGHT_ATR * atr:
        return True
    return any((c.low <= mid) if bull else (c.high >= mid) for c in chart if c.time > z["time"])


def _merge_zones(prev: list[dict], nxt: list[dict], price: float,
                 chart: list[Candle] | None = None) -> list[dict]:
    tol = _tol(price)
    out = list(nxt)
    kept = 0
    for z in prev:
        gone = (price < z["bottom"] if z["bias"] == "bull" else price > z["top"]) \
            or _invalidated(z, price, chart)
        dup = any(
            z["type"] == o["type"]
            and abs(z["top"] - o["top"]) <= tol
            and abs(z["bottom"] - o["bottom"]) <= tol
            for o in out
        )
        if gone or dup or kept >= KEEP:
            continue
        kept += 1
        out.append({**z, "primary": False})
    return out


def merge_previous(prev: dict | None, new: dict, price: float,
                   chart: list[Candle] | None = None) -> dict:
    if not prev or prev.get("timeframe") != new.get("timeframe"):
        return new
    return {
        **new,
        "liquidityTargets": _merge_liquidity(
            prev.get("liquidityTargets") or [], new.get("liquidityTargets") or [], price
        ),
        "zones": _merge_zones(prev.get("zones") or [], new.get("zones") or [], price, chart),
    }
