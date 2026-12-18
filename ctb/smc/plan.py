import math
from dataclasses import dataclass, field

from ctb.smc.entry_costs import MIN_TP1_NET_RR, EntryCosts, tp1_net_rr
from ctb.smc.inputs import Candle
from ctb.smc.liquidity import Swing, swings
from ctb.smc.zones import _atr

MIN_RR = 2.0
SWEEP_LOOKBACK = 20


@dataclass
class StageInput:
    htf_bias: str
    chart: list[Candle]
    liquidity: list[dict]
    sweeps: list[dict]
    breaks: list[dict]
    zones: list[dict]
    rng: dict | None
    price: float
    pip: float
    decimals: int
    swing_k: int = 3
    entry_costs: EntryCosts | None = None


@dataclass
class StageOutput:
    stage: str
    direction: str | None = None
    draw: dict | None = None
    awaiting_sweep: dict | None = None
    shift: dict = field(default_factory=dict)
    zone: dict | None = None
    plan: dict | None = None
    confluences: list[str] = field(default_factory=list)


def dealing_range(sw: list[Swing], tf_label: str, decimals: int = 2) -> dict | None:
    highs = [s for s in sw if s.kind == "high"]
    lows = [s for s in sw if s.kind == "low"]
    if not highs or not lows:
        return None
    hi = max(highs, key=lambda s: s.index)
    lo = max(lows, key=lambda s: s.index)
    return {
        "high": hi.price,
        "low": lo.price,
        "equilibrium": round((hi.price + lo.price) / 2, decimals),
        "from": min(hi.time, lo.time),
        "highFrom": hi.time,
        "lowFrom": lo.time,
        "timeframe": tf_label,
    }


def ote(rng: dict, direction: str, decimals: int = 2) -> dict:
    hi, lo = rng["high"], rng["low"]
    r = hi - lo
    if direction == "SELL":
        a, b = lo + 0.618 * r, lo + 0.79 * r
    else:
        a, b = hi - 0.79 * r, hi - 0.618 * r
    q = 10**decimals
    # outward rounding reproduces the EXUNU sample (3792.03, 1.08527)
    return {
        "low": math.floor(round(a * q, 6)) / q,
        "high": math.ceil(round(b * q, 6)) / q,
    }


def _shift(direction, sweep=None, brk=None, confirm=None) -> dict:
    return {
        "direction": direction,
        "confirmed": brk is not None,
        "kind": brk["kind"] if brk else None,
        "sweepTime": sweep["time"] if sweep else None,
        "sweepLevel": sweep["level"] if sweep else None,
        "raidExtremeTime": sweep["extreme_time"] if sweep else None,
        "raidExtreme": sweep["extreme"] if sweep else None,
        "confirmLevel": confirm,
    }


def _valid_sweep(s: dict, sw: list[Swing], chart: list[Candle], is_high: bool) -> bool:
    index = {c.time: i for i, c in enumerate(chart)}
    j = index.get(s["time"])
    if j is None:
        return False
    for lv in sw:
        if lv.kind != ("high" if is_high else "low") or lv.price != s["level"]:
            continue
        for c in chart[lv.index + 1 : j]:
            if (c.close > lv.price) if is_high else (c.close < lv.price):
                break
        else:
            return True
    return not any(
        lv.kind == ("high" if is_high else "low") and lv.price == s["level"] for lv in sw
    )


def _nearest(items: list[dict], price: float, key=None) -> dict | None:
    if not items:
        return None
    return min(items, key=lambda i: (abs(i["price"] - price), i["time"]))


def _plan(ctx: StageInput, sell: bool, zone: dict, draw: dict | None,
          sweep: dict) -> dict | None:
    if draw is None:
        return None
    entry = zone["bottom"] if sell else zone["top"]
    atr = _atr(ctx.chart)
    buf = max(2 * ctx.pip, 0.1 * atr if atr is not None else 0.0)
    sl = sweep["extreme"] + buf if sell else sweep["extreme"] - buf
    tp2 = draw["price"]
    risk = (sl - entry) if sell else (entry - sl)
    if risk <= 0 or ((tp2 >= entry) if sell else (tp2 <= entry)):
        return None
    rr = abs(tp2 - entry) / risk
    if ctx.entry_costs is None and rr < MIN_RR:
        return None
    side = "sell" if sell else "buy"
    between = [
        i for i in ctx.liquidity
        if i["side"] == side and i["state"] == "untapped"
        and i is not draw and i["price"] != tp2
        and ((tp2 < i["price"] < entry) if sell else (entry < i["price"] < tp2))
    ]
    near = _nearest(between, entry)
    tp1 = near["price"] if near else tp2
    d = ctx.decimals
    direction = "SELL" if sell else "BUY"
    if ctx.entry_costs is not None:
        costs = ctx.entry_costs
        levels = costs.rounded_prices(entry, sl, tp1, tp2)
        if levels is None:
            return None
        entry, sl, tp1, tp2 = levels
        net = tp1_net_rr(direction, entry, sl, tp1, costs.spread, costs.commission_bp)
        if net is None or net < MIN_TP1_NET_RR:
            return None
        return {"direction": direction, "entry": entry, "sl": sl, "tp1": tp1, "tp2": tp2,
                "riskReward": round(float(net), 2)}
    return {
        "direction": direction,
        "entry": round(entry, d),
        "sl": round(sl, d),
        "tp1": round(tp1, d),
        "tp2": round(tp2, d),
        "riskReward": round(rr, 1),
    }


def _overlap(a_lo: float, a_hi: float, b_lo: float, b_hi: float) -> bool:
    return a_lo <= b_hi and b_lo <= a_hi


def stage(ctx: StageInput) -> StageOutput:
    if ctx.htf_bias not in ("bullish", "bearish"):
        return StageOutput("no_direction", shift=_shift(None))
    sell = ctx.htf_bias == "bearish"
    direction = "SELL" if sell else "BUY"
    price = ctx.price
    draw_side, opp_side = ("sell", "buy") if sell else ("buy", "sell")

    def beyond(i: dict, down: bool) -> bool:
        return i["price"] < price if down else i["price"] > price

    draws = [i for i in ctx.liquidity
             if i["side"] == draw_side and i["state"] == "untapped" and beyond(i, sell)]
    draw = _nearest(draws, price)
    if draw is not None:
        draw["primary"] = True
    out = StageOutput("awaiting_sweep", direction, draw, shift=_shift(direction),
                      confluences=["HTF bias aligned"])

    sw = swings(ctx.chart, ctx.swing_k)
    recent = {c.time for c in ctx.chart[-SWEEP_LOOKBACK:]}
    want = "bear" if sell else "bull"
    against = {b["time"] for b in ctx.breaks if b["bias"] != want}
    valid = [s for s in ctx.sweeps
             if s["side"] == opp_side and s["time"] in recent and s["time"] not in against
             and _valid_sweep(s, sw, ctx.chart, sell)]
    if not valid:
        opp = [i for i in ctx.liquidity
               if i["side"] == opp_side and i["state"] == "untapped"
               and beyond(i, not sell)]
        out.awaiting_sweep = _nearest(opp, price)
        return out

    sweep = dict(max(valid, key=lambda s: s["time"]))
    out.confluences.append("Liquidity swept")
    hits = [b for b in ctx.breaks if b["bias"] == want and b["time"] > sweep["time"]]
    brk = min(hits, key=lambda b: b["time"]) if hits else None
    # the raid extreme is the most extreme price from the sweep up to the confirming break
    end = brk["time"] if brk else ctx.chart[-1].time
    leg = [c for c in ctx.chart if sweep["time"] <= c.time <= end]
    top = max(leg, key=lambda c: c.high) if sell else min(leg, key=lambda c: c.low)
    sweep["extreme"], sweep["extreme_time"] = (top.high if sell else top.low), top.time
    kind = "low" if sell else "high"
    after = [s for s in sw if s.kind == kind and s.time >= sweep["extreme_time"]]
    before = [s for s in sw if s.kind == kind and s.time < sweep["extreme_time"]]
    pick = after or before
    confirm = max(pick, key=lambda s: s.index).price if pick else None

    if brk is None:
        out.stage = "awaiting_shift"
        out.shift = _shift(direction, sweep, None, confirm)
        return out
    out.shift = _shift(direction, sweep, brk, brk["price"])
    out.confluences.append("Structure shift confirmed")

    cands = [z for z in ctx.zones if z["bias"] == want and z["time"] >= sweep["extreme_time"]]
    if not cands:
        out.stage = "awaiting_zone"
        return out

    def dist(z: dict) -> float:
        if z["bottom"] <= price <= z["top"]:
            return 0.0
        return min(abs(price - z["top"]), abs(price - z["bottom"]))

    last = ctx.chart[-1]

    def retested(z: dict) -> bool:
        # FVG time is the middle candle; a retest must come after formation and the break.
        formed = z["time"] < (ctx.chart[-2].time if z["type"] == "fvg" else last.time)
        return formed and last.time > brk["time"] and last.low <= z["top"] and last.high >= z["bottom"]

    if ctx.entry_costs is not None:
        ordered = sorted(cands, key=lambda z: (dist(z), z["time"]))
        zone, out.plan = ordered[0], None
        analysis_only = None
        for candidate in ordered:
            candidate_plan = _plan(ctx, sell, candidate, draw, sweep)
            if candidate_plan is None:
                continue
            if ctx.entry_costs.permits_limit(direction, candidate_plan["entry"], candidate_plan["sl"], candidate_plan["tp1"]):
                zone, out.plan = candidate, candidate_plan
                break
            if analysis_only is None and retested(candidate):
                analysis_only = (candidate, candidate_plan)
        else:
            if analysis_only is not None:
                zone, out.plan = analysis_only
    else:
        zone = min(cands, key=lambda z: (dist(z), z["time"]))
        out.plan = _plan(ctx, sell, zone, draw, sweep)
    out.zone = zone
    out.stage = "awaiting_retrace"

    if ctx.rng is not None:
        o = ote(ctx.rng, direction, ctx.decimals)
        if _overlap(zone["bottom"], zone["top"], o["low"], o["high"]):
            out.confluences.append("Zone inside OTE")
    kinds = {"ob", "fvg"}
    mine = {zone["type"]}
    for z in ctx.zones:
        if z is not zone and z["bias"] == want and z["type"] in kinds - mine \
                and _overlap(zone["bottom"], zone["top"], z["bottom"], z["top"]):
            out.confluences.append("OB and FVG overlap")
            break

    if out.plan is not None and retested(zone):
        out.stage = "ready"
    return out
