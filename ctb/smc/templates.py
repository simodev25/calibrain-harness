def _fmt(value: float, decimals: int) -> str:
    return f"{value:,.{decimals}f}"


_NO_PLAN = {
    "setupName": "Watching the market",
    "headline": "No plan to share yet.",
    "verdictLabel": "WAIT",
    "recommendation": "wait_for_retracement",
    "recommendationDetail": (
        "When a plan is ready it appears here, with its levels drawn on the chart."
    ),
}


_ZONE_NAME = {"fvg": "FVG", "ob": "Order Block"}


def setup_name(direction: str | None, zone: dict | None) -> str:
    bias = {"SELL": "Bearish", "BUY": "Bullish"}.get(direction or "")
    if not bias:
        return _NO_PLAN["setupName"]
    kind = _ZONE_NAME.get((zone or {}).get("type"), "Zone")
    return f"{bias} {kind} Retracement"


def texts(result: dict) -> dict:
    ms = result["marketStatus"]
    d = result.get("decimals", 2)
    stage = ms["stage"]
    sell = ms.get("direction") == "SELL"
    move = "down" if sell else "up"
    label, price = ms.get("drawLabel"), ms.get("drawPrice")
    target = f" toward {label} {_fmt(price, d)}" if label and price is not None else ""
    shift = ms.get("structureShift") or {}
    out = dict(_NO_PLAN)
    out["insights"] = [
        "A trade is planned only from a zone drawn on the chart: an order block or a "
        "fair-value gap, after liquidity is taken and structure shifts.",
        "Nothing to do until then.",
    ]

    if stage == "awaiting_sweep":
        sweep = ms.get("awaitingSweepLabel")
        at = ms.get("awaitingSweepPrice")
        where = f" {sweep} {_fmt(at, d)}" if sweep and at is not None else ""
        side = "above" if sell else "below"
        m = {
            "title": "AI is watching liquidity",
            "headline": "Price has not taken liquidity yet.",
            "statusTag": "Awaiting sweep",
            "focus": "Liquidity",
            "waitingFor": f"Waiting for price to take liquidity {side} the range.",
            "detail": f"Needs a sweep of{where or ' the nearest liquidity'}"
                      f" before the {move} move can be confirmed.",
        }
    elif stage == "awaiting_shift":
        level = shift.get("confirmLevel")
        word = "below" if sell else "above"
        m = {
            "title": "AI is validating structure",
            "headline": "Liquidity has been taken.",
            "statusTag": "Liquidity taken",
            "focus": "Structure shift",
            "waitingFor": f"Liquidity taken. Waiting for price to confirm the {move} move.",
            "detail": (
                f"Needs a close {word} {_fmt(level, d)} to confirm the {move} move{target}."
                if level is not None
                else f"Needs a structure break to confirm the {move} move{target}."
            ),
        }
    elif stage == "awaiting_zone":
        m = {
            "title": "AI is looking for a zone",
            "headline": "Structure has shifted.",
            "statusTag": "Structure shifted",
            "focus": "Entry zone",
            "waitingFor": "Structure shifted. Waiting for an order block or fair-value gap.",
            "detail": f"Waiting for a clean zone to form before planning the {move} move{target}.",
        }
    elif stage == "awaiting_retrace":
        m = {
            "title": "AI is preparing the plan",
            "headline": "A zone is drawn on the chart.",
            "statusTag": "Zone drawn",
            "focus": "Retracement",
            "waitingFor": "Waiting for price to retrace into the zone.",
            "detail": f"The plan activates when price touches the zone{target}.",
        }
        out["setupName"] = setup_name(ms.get("direction"), result.get("pendingZone"))
        out["headline"] = "Waiting for price to reach the zone."
        out["recommendationDetail"] = "Wait for price to retrace into the zone before acting."
    elif stage == "ready":
        m = {
            "title": "AI plan is ready",
            "headline": "Price is in the zone.",
            "statusTag": "Plan ready",
            "focus": "Execution",
            "waitingFor": "Plan ready. Levels are drawn on the chart.",
            "detail": f"Price reached the zone; the plan targets the {move} move{target}.",
        }
        out.update(
            setupName=setup_name(ms.get("direction"), result.get("entryZone")),
            headline="A plan is ready.",
            verdictLabel=ms.get("direction") or "WAIT",
            recommendation="enter_on_zone",
            recommendationDetail="Entry, stop and targets are drawn on the chart.",
        )
        out["insights"] = list(result.get("confluences") or []) or ["Price is inside the zone."]
    else:
        rng = result.get("dealingRange")
        if rng:
            detail = (
                f"A close above {_fmt(rng['high'], d)} turns the bias up; "
                f"a close below {_fmt(rng['low'], d)} turns the bias down."
            )
        else:
            detail = "Waiting for a clear structure break to set the bias."
        m = {
            "title": "AI is mapping the range",
            "headline": "Price is trapped between major liquidity pools.",
            "statusTag": "Range-bound",
            "focus": "Range mapping",
            "waitingFor": detail,
            "detail": detail,
        }
    out["marketStatus"] = m
    return out
