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


@pytest.mark.parametrize("tf", ["60", "240"])
def test_net_execution_costs_are_ignored_on_higher_timeframes(tf, monkeypatch):
    from dataclasses import replace
    from ctb.smc import engine
    from ctb.smc.entry_costs import EntryCosts
    from tests.test_smc_plan import sell_scenario

    real_stage = engine.stage
    monkeypatch.setattr(engine, "stage", lambda ctx: real_stage(replace(
        sell_scenario("ready"), entry_costs=ctx.entry_costs)))
    bars = {"60": _bars(260, 3600), "240": _bars(720, 14400)}
    res = analyze("GOLD.pro", tf, bars, 96.5, 2, .01, T0, "audit", entry_costs=EntryCosts(None, None, .01))
    assert res["direction"] == "SELL" and "riskRewardBasis" not in res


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


_SNAKE = __import__("re").compile(r"\b[a-z]+_[a-z_]+\b")
_TEXT_MS = ("title", "headline", "statusTag", "focus", "waitingFor", "detail")


def _prose(res):
    out = [res["setupName"], res["headline"], res["recommendationDetail"], *res["insights"]]
    return out + [res["marketStatus"][k] for k in _TEXT_MS]


def _assert_human(res):
    for text in _prose(res):
        assert text and text[0].isupper(), text
        assert not _SNAKE.search(text), text
        assert "json" not in text.lower() and "engine" not in text.lower(), text


@pytest.mark.parametrize("step", ["awaiting_sweep", "awaiting_shift", "awaiting_zone",
                                  "awaiting_retrace", "ready"])
def test_templates_are_human_for_every_sell_stage(monkeypatch, step):
    from ctb.smc import engine
    from tests.test_smc_plan import sell_scenario

    real = engine.stage
    monkeypatch.setattr(engine, "stage", lambda ctx: real(sell_scenario(step)))
    res = _run()
    assert res["marketStatus"]["stage"] == step
    _assert_human(res)


@pytest.mark.parametrize("step", ["no_direction", "awaiting_sweep", "awaiting_shift",
                                  "awaiting_zone", "awaiting_retrace", "ready"])
@pytest.mark.parametrize("direction", ["BUY", "SELL", None])
def test_templates_are_human_mirror(step, direction):
    res = {"direction": direction if step == "ready" else "NEUTRAL", "decimals": 2,
           "confluences": ["HTF bias aligned"], "dealingRange": {"high": 3723.36, "low": 3691.55},
           "pendingZone": {"type": "fvg", "bias": "bear", "top": 3710.0, "bottom": 3705.0},
           "entryZone": {"type": "ob", "bias": "bull", "top": 3700.0, "bottom": 3695.0},
           "marketStatus": {"stage": step, "direction": direction, "drawLabel": "Swing L",
                            "drawPrice": 3691.55, "awaitingSweepLabel": "Asia H",
                            "awaitingSweepPrice": 3720.1, "structureShift": {"confirmLevel": 3700.2}}}
    out = texts(res)
    out["marketStatus"] = {**res["marketStatus"], **out["marketStatus"]}
    _assert_human(out)


def test_ready_setup_name_names_pattern_and_bias(monkeypatch):
    from ctb.smc import engine
    from tests.test_smc_plan import sell_scenario

    real = engine.stage
    monkeypatch.setattr(engine, "stage", lambda ctx: real(sell_scenario("ready")))
    assert _run()["setupName"] == "Bearish FVG Retracement"


def test_setup_bias_and_headline_source_consistent(monkeypatch):
    from ctb.smc import engine
    from tests.test_smc_plan import sell_scenario

    res = _run()
    assert res["setupBias"] == res["marketStatus"]["direction"]
    assert res["headlineFrom"] == res["marketStatus"]["headlineFrom"] == "engine"
    real = engine.stage
    monkeypatch.setattr(engine, "stage", lambda ctx: real(sell_scenario("awaiting_retrace")))
    res = _run()
    assert res["direction"] == "NEUTRAL" and res["setupBias"] == "SELL"


def _fvg(top, bottom, bias="bull", time=0):
    return {"type": "fvg", "bias": bias, "top": top, "bottom": bottom, "time": time,
            "timeframe": "15m", "primary": False}


def test_merge_drops_previous_fvg_past_midpoint_without_candles():
    new = {"zones": [], "liquidityTargets": []}
    prev = {"zones": [_fvg(110.0, 100.0), _fvg(130.0, 120.0, "bear")], "liquidityTargets": []}
    assert merge_previous(prev, new, 104.0)["zones"] == [_fvg(130.0, 120.0, "bear")]
    assert merge_previous(prev, new, 126.0)["zones"] == [_fvg(110.0, 100.0)]


def test_merge_never_resurrects_oversized_or_mitigated_fvg():
    from ctb.smc.inputs import Candle
    chart = [Candle(1000 + i * 900, 110, 111, 109, 110) for i in range(30)]  # ATR 2
    new = {"zones": [], "liquidityTargets": []}
    huge = _fvg(108.0, 70.0, time=500)                        # older than the chart, 38 tall > 5*ATR
    old_ok = _fvg(103.0, 101.5, time=500)
    inside = _fvg(108.5, 107.0, time=1000 + 5 * 900)          # in window, engine dropped it
    prev = {"zones": [huge, old_ok, inside], "liquidityTargets": []}
    assert merge_previous(prev, new, 112.0, chart)["zones"] == [old_ok]
    touched = [*chart, Candle(1000 + 30 * 900, 103, 103.5, 102.0, 103)]
    assert merge_previous({**prev, "zones": [old_ok]}, new, 112.0, touched)["zones"] == []


def test_rebound_does_not_restore_an_invalidated_order_block():
    from ctb.smc.inputs import Candle
    chart = [Candle(900, 102, 103, 98, 99), Candle(1800, 99, 106, 98, 105)]
    prev = {"zones": [{"type": "ob", "bias": "bull", "time": 0, "bottom": 100, "top": 103}]}
    assert merge_previous(prev, {"zones": []}, 105, chart)["zones"] == []
