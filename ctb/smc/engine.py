from datetime import datetime, timezone

from ctb.market.store import Bar
from ctb.smc.entry_costs import EntryCosts
from ctb.smc.inputs import (
    HTF,
    SUPPORTED_TF,
    aggregate_daily,
    candles_from_bars,
    next_session,
    pip_size,
)
from ctb.smc.liquidity import SWING_K, liquidity, swings, sweeps
from ctb.smc.plan import StageInput, dealing_range, ote, stage
from ctb.smc.structure import bias, breaks
from ctb.smc.templates import texts
from ctb.smc.zones import zones

MIN_CHART = 200
MIN_HTF = 100
PHASES = ["Market Context", "Liquidity Mapping", "Structure Validation",
          "Execution Planning"]


class InsufficientBars(Exception):
    pass


def _iso(now: int) -> str:
    dt = datetime.fromtimestamp(now, timezone.utc)
    return dt.strftime("%Y-%m-%dT%H:%M:%S.") + f"{dt.microsecond // 1000:03d}Z"


def analyze(symbol: str, tf: str, bars: dict[str, list[Bar]], price: float,
            digits: int, point: float, now: int, id: str, *, entry_costs: EntryCosts | None = None) -> dict:
    if tf not in SUPPORTED_TF:
        raise ValueError(f"unsupported timeframe {tf}")
    htf = HTF[tf]
    by_tf = {k: candles_from_bars(v) for k, v in bars.items()}
    if "240" in by_tf:
        by_tf["1D"] = aggregate_daily(by_tf["240"])
    chart = by_tf.get(tf, [])
    htf_c = by_tf.get(htf, [])
    if len(chart) < MIN_CHART:
        raise InsufficientBars(f"{tf}: {len(chart)} closed candles, need {MIN_CHART}")
    if len(htf_c) < MIN_HTF:
        raise InsufficientBars(f"{htf}: {len(htf_c)} closed candles, need {MIN_HTF}")

    label = SUPPORTED_TF[tf]
    if tf != "15":
        entry_costs = None
    k = SWING_K[tf]
    pip = pip_size(symbol, digits, point)
    sw = swings(chart, k)
    brk = breaks(chart, k)
    htf_bias = bias(htf_c, SWING_K[htf])
    trend = bias(chart, k)
    liq = liquidity({t: by_tf[t] for t in ("15", "60", "240", "1D") if t in by_tf},
                    tf, price, now)
    zs = zones(chart, brk, label, price)
    rng = dealing_range(sw, label, digits)
    out = stage(StageInput(
        htf_bias=htf_bias, chart=chart, liquidity=liq, sweeps=sweeps(chart, sw),
        breaks=brk, zones=zs, rng=rng, price=price, pip=pip, decimals=digits,
        swing_k=k, entry_costs=entry_costs,
    ))

    ready = out.stage == "ready"
    zone = out.zone
    if zone is not None:
        zone["primary"] = True
    plan = out.plan
    direction = out.direction if ready else "NEUTRAL"
    draw, asw = out.draw, out.awaiting_sweep
    shift = {k_: v for k_, v in out.shift.items()}
    result = {
        "id": id, "symbol": symbol, "timeframe": label,
        "direction": direction,
        "setupBias": out.direction,
        "headlineFrom": "engine",
        "confidence": min(95, 50 + 10 * len(out.confluences)) if ready else 0,
        "entry": plan["entry"] if ready else 0,
        "takeProfit1": plan["tp1"] if ready else 0,
        "takeProfit2": plan["tp2"] if ready else 0,
        "stopLoss": plan["sl"] if ready else 0,
        "riskReward": plan["riskReward"] if ready else 0,
        "htfBias": htf_bias, "trend": trend,
        "setupName": "", "headline": "", "decimals": digits, "insights": [],
        "confluences": list(out.confluences),
        "zones": zs, "entryZone": zone if ready else None,
        "levels": [
            {"kind": "entry", "price": plan["entry"], "label": "Entry"},
            {"kind": "sl", "price": plan["sl"], "label": "SL"},
            {"kind": "tp1", "price": plan["tp1"], "label": "TP1"},
            {"kind": "tp2", "price": plan["tp2"], "label": "TP2"},
        ] if ready else [],
        "markers": brk[-6:],
        "ote": ote(rng, out.direction, digits) if rng and out.direction else None,
        "recommendation": "", "recommendationDetail": "", "verdictLabel": "",
        "plannedLevels": {
            "entry": plan["entry"], "stopLoss": plan["sl"],
            "takeProfit1": plan["tp1"], "takeProfit2": plan["tp2"],
        } if plan and out.stage == "awaiting_retrace" else None,
        "basedOnClose": True, "createdAt": _iso(now),
        "liquidityTargets": liq, "dealingRange": rng,
        "pendingZone": zone if out.stage == "awaiting_retrace" else None,
        "drawnWait": "running" if ready else "withheld",
        "pip": pip,
        "marketStatus": {
            "htf": htf_bias, "direction": out.direction,
            "drawLabel": draw["name"] if draw else None,
            "drawPrice": draw["price"] if draw else None,
            "drawSide": draw["side"] if draw else None,
            "stage": out.stage,
            "awaitingSweepLabel": asw["name"] if asw else None,
            "awaitingSweepPrice": asw["price"] if asw else None,
            "nextSession": next_session(now),
            "phases": list(PHASES),
            "structureShift": shift,
            "headlineFrom": "engine",
        },
    }
    if plan and entry_costs is not None:
        result["riskRewardBasis"] = "tp1_net"
        if result["plannedLevels"] is not None:
            result["plannedLevels"]["riskReward"] = plan["riskReward"]
    t = texts(result)
    ms = t.pop("marketStatus")
    result.update(t)
    result["marketStatus"].update(ms)
    return result
