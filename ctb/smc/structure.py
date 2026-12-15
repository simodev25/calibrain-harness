from typing import Literal

from ctb.smc.inputs import Candle
from ctb.smc.liquidity import swings

BIAS_WINDOW = 60


def _breaks(c: list[Candle], k: int) -> list[tuple[int, dict]]:
    sw = swings(c, k)
    broken: set[int] = set()
    out: list[tuple[int, dict]] = []
    last_bias = None
    for j, cd in enumerate(c):
        for kind, side in (("high", "bull"), ("low", "bear")):
            hit = [
                s for s in sw
                if s.kind == kind and id(s) not in broken and s.index + k + 1 <= j
                and (cd.close > s.price if kind == "high" else cd.close < s.price)
            ]
            if not hit:
                continue
            broken.update(id(s) for s in hit)
            s = max(hit, key=lambda x: x.index)
            mss = last_bias is not None and last_bias != side
            out.append((j, {
                "kind": "mss" if mss else "bos", "time": cd.time, "price": s.price,
                "bias": side, "fromTime": s.time, "label": "MSS" if mss else "BOS",
            }))
            last_bias = side
    return out


def breaks(c: list[Candle], k: int) -> list[dict]:
    return [b for _, b in _breaks(c, k)]


def bias(c: list[Candle], k: int) -> Literal["bullish", "bearish", "sideways"]:
    found = _breaks(c, k)
    if not found or found[-1][0] < len(c) - BIAS_WINDOW:
        return "sideways"
    return "bullish" if found[-1][1]["bias"] == "bull" else "bearish"
