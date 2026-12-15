from __future__ import annotations

STALE_MS = 60_000
TERMINAL = {"tp2", "stopped", "cancelled", "withdrawn"}


def plan_from_result(result: dict, now_ms: int) -> dict | None:
    if result.get("direction") not in ("BUY", "SELL"):
        return None
    return {
        "state": "pending",
        "direction": result["direction"],
        "entry": result["entry"],
        "stopLoss": result["stopLoss"],
        "takeProfit1": result["takeProfit1"],
        "takeProfit2": result["takeProfit2"],
        "entryReached": False,
        "issuedAt": now_ms,
        "outcome": None,
        "hitPrice": None,
        "partialThenStopped": False,
        "breakeven": None,
        "pips": 0.0,
    }


def step(plan: dict, bid: float, ask: float, quote_ms: int, now_ms: int,
         pip: float, bar_time: int) -> dict:
    if plan["state"] in TERMINAL or now_ms - quote_ms > STALE_MS:
        return plan
    buy = plan["direction"] == "BUY"
    sign = 1 if buy else -1
    entry, sl = plan["entry"], plan["stopLoss"]
    tp1, tp2 = plan["takeProfit1"], plan["takeProfit2"]
    entry_px, exit_px = (ask, bid) if buy else (bid, ask)

    def stop_hit():
        return exit_px <= sl if buy else exit_px >= sl

    def tp_hit(tp):
        return exit_px >= tp if buy else exit_px <= tp

    def pips(price):
        return round(sign * (price - entry) / pip, 1) + 0.0

    new = dict(plan)
    state = plan["state"]
    if state == "pending":
        if stop_hit() or tp_hit(tp1):
            new["state"] = "cancelled"
        elif entry_px <= entry if buy else entry_px >= entry:
            new["state"] = "running"
            new["entryReached"] = True
        return new

    if stop_hit():
        new["state"] = "stopped"
        new["hitPrice"] = sl
        new["pips"] = pips(sl)
        if state == "tp1":
            new["outcome"] = "breakeven"
            new["partialThenStopped"] = True
        else:
            new["outcome"] = "sl"
        return new
    if state == "running" and tp_hit(tp1):
        if tp1 == tp2:
            new.update(state="tp2", outcome="tp2", hitPrice=tp2, pips=pips(tp2))
        else:
            new.update(state="tp1", outcome="tp1", hitPrice=tp1, stopLoss=entry, pips=pips(tp1),
                       breakeven={"movedAt": now_ms, "previousStopLoss": sl, "barAtMove": bar_time})
        return new
    if state == "tp1" and tp_hit(tp2):
        new.update(state="tp2", outcome="tp2", hitPrice=tp2, pips=pips(tp2))
        return new
    new["pips"] = pips(exit_px)
    return new
