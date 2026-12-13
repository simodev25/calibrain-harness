import math
import random

import pytest

from ctb.cross_asset.data import Bar
from ctb.cross_asset.quant import Condition, Rule, features, rows_for, screen, walk_forward


def bars(returns):
    price = 100.0
    result = []
    for i, ret in enumerate(returns):
        prev, price = price, price * math.exp(ret)
        end = (i + 1) * 300
        result.append(Bar(end - 300, end, end + 5, end + 6, prev, max(prev, price), min(prev, price), price))
    return result


def test_positive_lag_detects_inverse_return_in_expected_direction():
    rng = random.Random(12)
    a = [rng.gauss(0, .003) for _ in range(1600)]
    b = [.001, .001] + [-v + rng.gauss(0, .0005) for v in a[:-2]]
    panel = features({"aa": bars(a), "bb": bars(b)}, 5)
    results = screen(panel, 5, lags=(1, 2, 3), horizons=(1,))
    strongest = max(results, key=lambda x: abs(x["correlation"] or 0))
    assert (strongest["source"], strongest["target"], strongest["lag_bars"]) == ("aa", "bb", 1)
    assert strongest["correlation"] < -.95
    run = walk_forward(rows_for(panel, Rule(("aa",), "bb", 5, 1, 1)),
                       start=0, stop=1600 * 300 + 6, step=300)
    assert run["folds_scored"] == 5
    assert run["mse_skill"] > .8
    assert run["improvement_ci95"][0] > 0


def test_normalization_is_causal_and_does_not_bridge_missing_bars():
    base = bars([.001 * (i % 7) for i in range(85)])
    prefix = features({"aa": base[:60]}, 5)["aa"]
    full = features({"aa": base[:62] + base[63:]}, 5)["aa"]
    assert prefix == {t: x for t, x in full.items() if t <= 60 * 300}
    assert full[64 * 300].ret is None
    assert full[65 * 300].return_zscore is None
    panel = {"aa": full, "bb": full}
    assert (61 * 300 + 5) not in {r.decision for r in rows_for(panel, Rule(("aa",), "bb", 5, 1, 2))}


def test_rule_schema_ignores_no_untrusted_operator_or_status():
    spec = {"schema_version": 1, "sources": ["aa", "cc"], "target": "bb", "minutes": 5,
            "lag_bars": 1, "horizon_bars": 1, "conditions": [
                {"symbol": "aa", "feature": "return_zscore", "operator": ">", "value": 2},
                {"symbol": "cc", "feature": "return_zscore", "operator": "<", "value": -1}]}
    schema = Rule.parse(spec, {"aa", "bb", "cc"})
    assert schema.signature == Rule.parse({**spec, "conditions": spec["conditions"][::-1]}, {"aa", "bb", "cc"}).signature
    with pytest.raises(ValueError):
        Rule.parse({**spec, "status": "ACTIVE"}, {"aa", "bb", "cc"})
    with pytest.raises(ValueError):
        Rule.parse({**spec, "lag_bars": 0}, {"aa", "bb", "cc"})
    with pytest.raises(ValueError):
        Condition("aa", "return_zscore", "eval", 2)


def test_common_factor_baseline_neutralizes_redundant_leader():
    rng = random.Random(20)
    common = [rng.gauss(0, .004) for _ in range(1600)]
    panel = features({"aa": bars(common), "cc": bars(common), "bb": bars([0, 0] + common[:-2])}, 5)
    result = walk_forward(rows_for(panel, Rule(("aa",), "bb", 5, 1, 1), controls=("cc",)),
                          start=0, stop=1600 * 300 + 6, step=300)
    assert result["comparison"] == "target_and_common"
    assert result["mse_skill"] < .002


def test_three_hour_path_does_not_bridge_a_gap_in_delay_or_outcome():
    seq = bars([.001,-.002] * 50)
    rule = Rule(("aa",), "bb", 5, 12, 24)
    complete = features({"aa":seq,"bb":seq},5)
    decision = 20*300+5
    row = next(x for x in rows_for(complete,rule) if x.decision == decision)
    assert row.entry == 32*300 and row.label_end == 56*300+5
    for missing in (25,45):
        panel = features({"aa":seq,"bb":seq[:missing]+seq[missing+1:]},5)
        realized = rows_for(panel,rule)
        assert decision not in {x.decision for x in realized}
        match = next(x for x in screen(panel,5,lags=(12,),horizons=(24,)) if x["source"]=="aa")
        assert match["n"] == len(realized)
