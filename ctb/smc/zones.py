from ctb.smc.inputs import Candle

ATR_PERIOD = 14
MIN_HEIGHT_ATR = 0.1
MAX_HEIGHT_ATR = 5.0
MAX_PER_BIAS = 4


def _atr(c: list[Candle]) -> float | None:
    if len(c) < ATR_PERIOD + 1:
        return None
    trs = [
        max(c[i].high - c[i].low, abs(c[i].high - c[i - 1].close), abs(c[i].low - c[i - 1].close))
        for i in range(len(c) - ATR_PERIOD, len(c))
    ]
    return sum(trs) / ATR_PERIOD


def _zone(kind: str, bias: str, top: float, bottom: float, time: int, tf: str) -> dict:
    return {"type": kind, "bias": bias, "top": top, "bottom": bottom,
            "time": time, "timeframe": tf, "primary": False}


def _fvgs(c: list[Candle], tf: str, atr: float | None) -> list[tuple[dict, int]]:
    out = []
    for i in range(2, len(c)):
        if c[i].low > c[i - 2].high:
            top, bottom, bias = c[i].low, c[i - 2].high, "bull"
        elif c[i].high < c[i - 2].low:
            top, bottom, bias = c[i - 2].low, c[i].high, "bear"
        else:
            continue
        if atr is not None and not MIN_HEIGHT_ATR * atr <= top - bottom <= MAX_HEIGHT_ATR * atr:
            continue
        out.append((_zone("fvg", bias, top, bottom, c[i - 1].time, tf), i))
    return out


def _obs(c: list[Candle], brk: list[dict], tf: str) -> list[tuple[dict, int]]:
    index = {x.time: i for i, x in enumerate(c)}
    out = []
    for b in brk:
        j = index.get(b["time"])
        s = index.get(b["fromTime"])
        if j is None or s is None or s >= j:
            continue
        bull = b["bias"] == "bull"
        window = range(s, j + 1)
        pivot = min(window, key=lambda i: c[i].low) if bull else max(window, key=lambda i: c[i].high)
        for i in range(j - 1, pivot - 1, -1):
            if (c[i].close < c[i].open) if bull else (c[i].close > c[i].open):
                out.append((_zone("ob", b["bias"], c[i].high, c[i].low, c[i].time, tf), i))
                break
    return out


def _alive(z: dict, i: int, c: list[Candle]) -> bool:
    later = c[i + 1:]
    mid = (z["top"] + z["bottom"]) / 2
    if z["bias"] == "bull":
        if any(x.close < z["bottom"] for x in later):
            return False
        return not (z["type"] == "fvg" and any(x.low <= mid for x in later))
    if any(x.close > z["top"] for x in later):
        return False
    return not (z["type"] == "fvg" and any(x.high >= mid for x in later))


def zones(c: list[Candle], brk: list[dict], tf_label: str, price: float | None = None) -> list[dict]:
    if not c:
        return []
    ref = c[-1].close if price is None else price
    cands = _fvgs(c, tf_label, _atr(c)) + _obs(c, brk, tf_label)
    seen: set[tuple] = set()
    live = []
    for z, i in cands:
        key = (z["type"], z["bias"], z["time"], z["top"], z["bottom"])
        if key not in seen and _alive(z, i, c):
            seen.add(key)
            live.append(z)

    def dist(z: dict) -> float:
        return 0.0 if z["bottom"] <= ref <= z["top"] else min(abs(ref - z["top"]), abs(ref - z["bottom"]))

    out = []
    for bias in ("bull", "bear"):
        out += sorted((z for z in live if z["bias"] == bias), key=dist)[:MAX_PER_BIAS]
    return sorted(out, key=dist)
