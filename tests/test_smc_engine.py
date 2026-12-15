import json
import math
from pathlib import Path

import pytest

from ctb.market.store import Bar
from ctb.smc.engine import InsufficientBars, analyze
from ctb.smc.merge import merge_previous
from ctb.smc.templates import texts

CAPTURE = Path(__file__).resolve().parents[1] / "research/exunu/last_analysis.json"
T0 = 1_800_000_000


def _bars(n: int, step: int, seed: float = 100.0) -> list[Bar]:
    out = []
    for i in range(n):
        base = seed + 8 * math.sin(i / 7) + 3 * math.sin(i / 2.3) + i * 0.01
        o, c = base, base + math.sin(i * 1.7)
        out.append(Bar((T0 + i * step) * 1000, o, max(o, c) + 0.4, min(o, c) - 0.4,
                       c, 1.0, None))
    return out


def _run(id="a", n15=260, n240=700):
    bars = {"15": _bars(n15, 900), "240": _bars(n240, 14400)}
    return analyze("XAUUSD", "15", bars, bars["15"][-1].c, 2, 0.01,
                   T0 + n15 * 900, id)


def test_result_keys_match_exunu_capture():
    cap = json.loads(CAPTURE.read_text())
    ref = list(cap.values())[0]["result"]
    res = _run()
    assert set(ref) <= set(res)
    assert set(ref["marketStatus"]) <= set(res["marketStatus"])
    assert res["basedOnClose"] is True
    assert res["marketStatus"]["headlineFrom"] == "engine"


def test_deterministic():
    a, b = _run("x"), _run("y")
    for r in (a, b):
        r.pop("id"), r.pop("createdAt")
    assert a == b


def test_neutral_zeroes_levels():
    res = _run()
    if res["direction"] == "NEUTRAL":
        assert res["entry"] == res["stopLoss"] == res["takeProfit1"] == 0
        assert res["takeProfit2"] == res["riskReward"] == 0
        assert res["levels"] == [] and res["confidence"] == 0
        assert res["drawnWait"] == "withheld"
    assert res["createdAt"].endswith("Z")


def test_insufficient_bars_raises():
    with pytest.raises(InsufficientBars):
        _run(n15=150)
    with pytest.raises(InsufficientBars):
        _run(n240=50)


def test_awaiting_shift_template_text():
    res = {
        "direction": "NEUTRAL", "decimals": 2, "confluences": [],
        "marketStatus": {
            "stage": "awaiting_shift", "direction": "SELL",
            "drawLabel": "NY L", "drawPrice": 3672.297,
            "structureShift": {"confirmLevel": 3692.62},
        },
    }
    out = texts(res)
    ms = out["marketStatus"]
    assert ms["title"] == "AI is validating structure"
    assert ms["headline"] == "Liquidity has been taken."
    assert ms["statusTag"] == "Liquidity taken"
    assert ms["focus"] == "Structure shift"
    assert ms["waitingFor"] == "Liquidity taken. Waiting for price to confirm the down move."
    assert ms["detail"] == ("Needs a close below 3,692.62 to confirm the down move "
                            "toward NY L 3,672.30.")


def test_no_plan_template_text():
    res = {"direction": "NEUTRAL", "decimals": 2, "confluences": [],
           "marketStatus": {"stage": "no_direction", "direction": None}}
    out = texts(res)
    assert out["setupName"] == "Watching the market"
    assert out["headline"] == "No plan to share yet."
    assert out["verdictLabel"] == "WAIT"
    assert out["recommendation"] == "wait_for_retracement"
    assert out["recommendationDetail"] == (
        "When a plan is ready it appears here, with its levels drawn on the chart.")


def _liq(price, side, state="untapped", primary=True):
    return {"price": price, "label": "BSL" if side == "buy" else "SSL",
            "side": side, "timeframe": "15m", "primary": primary, "state": state,
            "time": 1, "external": False}


def test_merge_keeps_valid_previous_and_drops_swept():
    prev = {"liquidityTargets": [
        _liq(101, "buy"), _liq(102, "buy", "swept"), _liq(99.0, "buy"),
        _liq(90, "sell"), _liq(105, "sell"),
    ], "zones": [
        {"type": "ob", "bias": "bear", "top": 110.0, "bottom": 109.0},
        {"type": "ob", "bias": "bull", "top": 120.0, "bottom": 110.0},
    ]}
    new = {"liquidityTargets": [_liq(101.01, "buy")], "zones": []}
    out = merge_previous(prev, new, 100.0)
    prices = [(i["side"], i["price"]) for i in out["liquidityTargets"]]
    assert ("buy", 101.01) in prices and ("buy", 101) not in prices  # duplicate
    assert ("buy", 102) not in prices                                # swept
    assert ("buy", 99.0) not in prices                               # price above
    assert ("sell", 90) in prices and ("sell", 105) not in prices
    kept = [i for i in out["liquidityTargets"] if i["price"] == 90][0]
    assert kept["primary"] is False
    assert [z["top"] for z in out["zones"]] == [110.0]               # bull below dropped
    assert merge_previous(None, new, 100.0) == new


def test_ready_builds_levels_and_confidence(monkeypatch):
    from ctb.smc import engine
    from tests.test_smc_plan import sell_scenario

    real = engine.stage
    monkeypatch.setattr(engine, "stage", lambda ctx: real(sell_scenario("ready")))
    res = _run()
    assert res["direction"] == "SELL" and res["drawnWait"] == "running"
    assert [lv["kind"] for lv in res["levels"]] == ["entry", "sl", "tp1", "tp2"]
    assert res["entryZone"]["primary"] is True and res["plannedLevels"] is None
    assert res["confidence"] == min(95, 50 + 10 * len(res["confluences"]))
    assert res["verdictLabel"] == "SELL"
