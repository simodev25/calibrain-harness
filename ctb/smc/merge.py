import sys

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


def _merge_zones(prev: list[dict], nxt: list[dict], price: float) -> list[dict]:
    tol = _tol(price)
    out = list(nxt)
    kept = 0
    for z in prev:
        gone = price < z["bottom"] if z["bias"] == "bull" else price > z["top"]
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


def merge_previous(prev: dict | None, new: dict, price: float) -> dict:
    if not prev:
        return new
    return {
        **new,
        "liquidityTargets": _merge_liquidity(
            prev.get("liquidityTargets") or [], new.get("liquidityTargets") or [], price
        ),
        "zones": _merge_zones(prev.get("zones") or [], new.get("zones") or [], price),
    }
