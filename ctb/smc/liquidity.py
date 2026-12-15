from dataclasses import dataclass
from typing import Literal

from ctb.smc.inputs import SUPPORTED_TF, Candle, last_sessions

SWING_K = {"15": 3, "60": 3, "240": 3, "1D": 2}
_ORDER = ["15", "60", "240", "1D"]
_LABEL = {**SUPPORTED_TF, "1D": "1D"}
_SESSION_TOL = 0.0004


@dataclass(frozen=True)
class Swing:
    kind: Literal["high", "low"]
    price: float
    time: int
    index: int


def swings(c: list[Candle], k: int) -> list[Swing]:
    out: list[Swing] = []
    for i in range(k, len(c) - k):
        left = c[i - k : i]
        right = c[i + 1 : i + k + 1]
        if c[i].high > max(x.high for x in left) and c[i].high >= max(
            x.high for x in right
        ):
            out.append(Swing("high", c[i].high, c[i].time, i))
        if c[i].low < min(x.low for x in left) and c[i].low <= min(
            x.low for x in right
        ):
            out.append(Swing("low", c[i].low, c[i].time, i))
    return out


def _item(price, is_high, tf_label, chart_label, time, name):
    return {
        "price": price,
        "label": "BSL" if is_high else "SSL",
        "side": "buy" if is_high else "sell",
        "timeframe": tf_label,
        "primary": False,
        "state": "untapped",
        "time": time,
        "external": tf_label != chart_label,
        "name": name,
    }


def _untapped(c: list[Candle], after_time: int, price: float, is_high: bool) -> bool:
    for x in c:
        if x.time <= after_time:
            continue
        if (x.high > price) if is_high else (x.low < price):
            return False
    return True


def liquidity(
    by_tf: dict[str, list[Candle]], chart_tf: str, price: float, now: int
) -> list[dict]:
    chart_label = _LABEL[chart_tf]
    pos = _ORDER.index(chart_tf)
    out: list[dict] = []
    for tf in _ORDER[pos:]:
        c = by_tf.get(tf)
        if not c:
            continue
        label = _LABEL[tf]
        cap = 3 if tf == chart_tf else 2
        items = []
        for s in swings(c, SWING_K[tf]):
            is_high = s.kind == "high"
            if (s.price > price) != is_high or s.price == price:
                continue
            if not _untapped(c[s.index + 1 :], s.time, s.price, is_high):
                continue
            items.append(
                _item(s.price, is_high, label, chart_label, s.time,
                      "Swing H" if is_high else "Swing L")
            )
        if tf == chart_tf:
            for name, (hi, hi_t, lo, lo_t) in last_sessions(c, now).items():
                for p, t, is_high in ((hi, hi_t, True), (lo, lo_t, False)):
                    if (p > price) != is_high or p == price:
                        continue
                    if not _untapped(c, t, p, is_high):
                        continue
                    nm = f"{name} {'H' if is_high else 'L'}"
                    same = [
                        it for it in items
                        if it["label"] == ("BSL" if is_high else "SSL")
                        and abs(it["price"] - p) <= _SESSION_TOL * p
                    ]
                    if same:
                        items.remove(same[0])
                    items.append(_item(p, is_high, label, chart_label, t, nm))
        for lab in ("BSL", "SSL"):
            side = sorted(
                (i for i in items if i["label"] == lab),
                key=lambda i: abs(i["price"] - price),
            )
            out.extend(side[:cap])
    return sorted(out, key=lambda i: i["time"])


def sweeps(c: list[Candle], levels: list[Swing], lookback: int = 20) -> list[dict]:
    out: list[dict] = []
    start = max(0, len(c) - lookback)
    for lv in levels:
        is_high = lv.kind == "high"
        for i in range(max(lv.index + 1, start), len(c)):
            x = c[i]
            crossed = x.high > lv.price if is_high else x.low < lv.price
            if not crossed:
                continue
            closed_beyond = x.close > lv.price if is_high else x.close < lv.price
            if closed_beyond:
                break
            out.append({
                "side": "buy" if is_high else "sell",
                "level": lv.price,
                "time": x.time,
                "extreme": x.high if is_high else x.low,
                "extreme_time": x.time,
            })
            break
    return out
