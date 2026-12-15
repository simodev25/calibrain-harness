import copy
import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CAPTURE = ROOT / "research/exunu/last_analysis.json"
_spec = importlib.util.spec_from_file_location("exunu_compare", ROOT / "research/exunu/compare.py")
compare_mod = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(compare_mod)
compare = compare_mod.compare


def _xau() -> dict:
    data = json.loads(CAPTURE.read_text())
    key = next(k for k in data if k.endswith("XAU/USD"))
    return data[key]["result"]


def test_compare_on_identity():
    r = _xau()
    out = compare(r, copy.deepcopy(r))
    assert out["liquidity_total"] == len(r["liquidityTargets"]) > 0
    assert out["liquidity_matched"] == out["liquidity_total"]
    assert out["range_delta_pct"] == 0.0
    assert out["ote_overlap"] == 1.0
    assert out["stage_equal"] and out["bias_equal"] and out["plan_equal"]


def test_compare_price_tolerance():
    r = _xau()
    ours = copy.deepcopy(r)
    t0, t1 = ours["liquidityTargets"][0], ours["liquidityTargets"][1]
    t0["price"] *= 1.0003   # within 0.04 %
    t1["price"] *= 1.0006   # outside
    ours["liquidityTargets"][2]["side"] = "buy"  # wrong side
    ours["liquidityTargets"][3]["timeframe"] = "1H"  # wrong timeframe
    out = compare(r, ours)
    assert out["liquidity_matched"] == out["liquidity_total"] - 3


def test_compare_missing_range_and_ote():
    r = _xau()
    ours = copy.deepcopy(r)
    ours["dealingRange"] = None
    ours["ote"] = None
    ours["marketStatus"]["stage"] = "ready"
    out = compare(r, ours)
    assert out["range_delta_pct"] is None
    assert out["ote_overlap"] == 0.0
    assert not out["stage_equal"]


def test_compare_bias_ranging_is_sideways():
    r = _xau()
    ours = copy.deepcopy(r)
    r["marketStatus"]["htf"] = "ranging"
    ours["marketStatus"]["htf"] = "sideways"
    assert compare(r, ours)["bias_equal"]
