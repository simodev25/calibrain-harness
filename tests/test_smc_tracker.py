from ctb.smc.journal import SmcJournal
from ctb.smc.tracker import plan_from_result, step

NOW = 1_000_000_000
P = 0.0001


def result(direction="BUY"):
    if direction == "BUY":
        return {"direction": "BUY", "entry": 1.1000, "stopLoss": 1.0950, "takeProfit1": 1.1050, "takeProfit2": 1.1100}
    return {"direction": "SELL", "entry": 1.1000, "stopLoss": 1.1050, "takeProfit1": 1.0950, "takeProfit2": 1.0900}


def go(plan, bid, ask, quote_ms=NOW, now=NOW, bar=7):
    return step(plan, bid, ask, quote_ms, now, P, bar)


def test_plan_from_neutral_is_none():
    assert plan_from_result({"direction": "NEUTRAL"}, NOW) is None
    p = plan_from_result(result(), NOW)
    assert p["state"] == "pending" and p["issuedAt"] == NOW and p["entryReached"] is False


def test_buy_lifecycle_tp1_breakeven_then_stopped():
    p0 = plan_from_result(result(), NOW)
    p1 = go(p0, 1.1001, 1.1000)
    assert p0["state"] == "pending" and p1["state"] == "running" and p1["entryReached"]
    p2 = go(p1, 1.1020, 1.1022)
    assert p2["state"] == "running" and p2["pips"] == 20.0
    p3 = go(p2, 1.1050, 1.1052, now=NOW + 5)
    assert p3["state"] == "tp1" and p3["outcome"] == "tp1" and p3["stopLoss"] == 1.1000
    assert p3["breakeven"] == {"movedAt": NOW + 5, "previousStopLoss": 1.0950, "barAtMove": 7}
    p4 = go(p3, 1.1000, 1.1002)
    assert p4["state"] == "stopped" and p4["outcome"] == "breakeven" and p4["partialThenStopped"]
    assert p4["hitPrice"] == 1.1000 and p4["pips"] == 0.0


def test_buy_tp2_and_stop():
    p = go(plan_from_result(result(), NOW), 1.1, 1.1)
    t = go(go(p, 1.1050, 1.1051), 1.1100, 1.1101)
    assert t["state"] == "tp2" and t["outcome"] == "tp2" and t["pips"] == 100.0
    s = go(p, 1.0950, 1.0952)
    assert s["state"] == "stopped" and s["outcome"] == "sl" and s["pips"] == -50.0 and not s["partialThenStopped"]


def test_equal_tps_go_straight_to_tp2():
    r = result(); r["takeProfit2"] = r["takeProfit1"]
    p = go(plan_from_result(r, NOW), 1.1, 1.1)
    t = go(p, 1.1050, 1.1051)
    assert t["state"] == "tp2" and t["outcome"] == "tp2" and t["breakeven"] is None


def test_sell_uses_ask_for_exits():
    p = go(plan_from_result(result("SELL"), NOW), 1.1000, 1.1002)
    assert p["state"] == "running"
    assert go(p, 1.0940, 1.0990)["state"] == "running"
    t = go(p, 1.0940, 1.0950)
    assert t["state"] == "tp1" and t["stopLoss"] == 1.1000
    s = go(p, 1.1040, 1.1050)
    assert s["state"] == "stopped" and s["pips"] == -50.0
    assert go(p, 1.1060, 1.1040)["state"] == "running"


def test_stop_wins_on_gap():
    p = go(plan_from_result(result(), NOW), 1.1, 1.1)
    gap = {**p, "takeProfit1": 1.0940}
    assert go(gap, 1.0940, 1.0942)["state"] == "stopped"


def test_pending_cancelled_when_tp1_first():
    p = plan_from_result(result(), NOW)
    c = go(p, 1.1050, 1.1052)
    assert c["state"] == "cancelled" and c["entryReached"] is False
    assert go(p, 1.0950, 1.0951)["state"] == "cancelled"
    assert go(p, 1.1020, 1.1022)["state"] == "pending"


def test_stale_quote_ignored():
    p = plan_from_result(result(), NOW)
    assert go(p, 1.1, 1.1, quote_ms=NOW - 60_001) == p
    assert go(p, 1.1, 1.1, quote_ms=NOW - 60_000)["state"] == "running"


def test_terminal_state_frozen():
    p = go(plan_from_result(result(), NOW), 1.1, 1.1)
    s = go(p, 1.0900, 1.0901)
    assert go(s, 1.1100, 1.1101) == s
    w = {**p, "state": "withdrawn"}
    assert go(w, 1.0, 1.0) == w


def test_journal_survives_reopen(tmp_path):
    p = go(go(plan_from_result(result(), NOW), 1.1, 1.1), 1.1050, 1.1051)
    rec = {"symbol": "EURUSD", "tf": "60", "result": result(), "narration": "done", "plan": p, "updatedAt": NOW}
    j = SmcJournal(tmp_path / "sub" / "smc.db")
    j.save(rec)
    j.conn.close()
    j2 = SmcJournal(tmp_path / "sub" / "smc.db")
    assert j2.active("EURUSD") == rec and j2.all_active() == [rec]
    assert j2.active("GBPUSD") is None


def test_clear_removes_active_keeps_history(tmp_path):
    j = SmcJournal(tmp_path / "smc.db")
    j.save({"symbol": "EURUSD", "updatedAt": 1})
    j.save({"symbol": "EURUSD", "updatedAt": 2})
    j.clear("EURUSD")
    assert j.active("EURUSD") is None and j.all_active() == []
    assert j.conn.execute("select count(*) from smc_history").fetchone()[0] == 2
