import pytest

from ctb.cross_asset.ablation import evaluate_ablation


def fixture():
    arms = dict(A="kairos-version", B="kairos-version", C="jev-version", D="jev-version", E="xasset-version", F="ensemble-v1")
    schedule = [{"id": f"event-{i}", "symbol": "EURUSD.pro", "decision": 180000 + i*86400,
                 "entry": 180060 + i*86400, "exit": 180360 + i*86400} for i in range(32)]
    protocol = {"schema": 1, "frozen_at": 100000, "neutral_band": .0003, "arms": arms,
                "baseline": [1/3]*3, "schedule": schedule}
    events = [{"id": row["id"], "available": row["exit"]+5, "log_return": .001} for row in schedule]
    forecasts = [
        {"event": event["id"], "arm": arm, "model": model, "information_at": event["decision"],
         "published": event["entry"]-5, "calibration_end": protocol["frozen_at"],
         "probs": [0.1, 0.1, 0.8] if arm in "BDF" else [0.2, 0.2, 0.6]}
        for event in schedule for arm, model in arms.items()
    ]
    return protocol, events, forecasts


def test_six_variants_are_scored_on_exactly_the_same_available_events():
    protocol, events, forecasts = fixture()
    results = evaluate_ablation(protocol, events, forecasts[:-1], now=events[-1]["available"]+1)
    assert results["eligible_events"] == 32 and results["matched_events"] == 31
    assert results["arms"]["A"]["brier"] == pytest.approx(.24)
    assert results["arms"]["B"]["brier"] == pytest.approx(.06)
    assert results["paired"]["B-A"]["delta_brier"] == pytest.approx(-.18)
    assert results["coverage_by_arm"]["F"] == 31


def test_ablation_is_blocked_by_unmatched_probabilities_or_future_inputs():
    protocol, events, forecasts = fixture()
    f = forecasts[0]
    forecasts[0] = {**f, "information_at": f["information_at"]+1}
    with pytest.raises(ValueError, match="future information"):
        evaluate_ablation(protocol, events, forecasts, now=events[-1]["available"]+1)
    result = evaluate_ablation(protocol, events, [f for f in forecasts if f["arm"] in ("C", "D")],
                               now=events[-1]["available"]+1)
    assert result["status"] == "NO_MATCHED_SIX_ARM_COHORT" and result["arms"] == {}


def test_ablation_rejects_duplicate_outcome_windows_with_different_event_ids():
    protocol, events, forecasts = fixture()
    a = protocol["schedule"][0]
    protocol["schedule"].append({**a, "id": "duplicated", "decision": a["decision"]-5})
    with pytest.raises(ValueError, match="duplicate target window"):
        evaluate_ablation(protocol, events, forecasts, now=events[-1]["available"]+1)


def test_ablation_distinguishes_elapsed_without_outcome_from_future():
    protocol, events, forecasts = fixture()
    r=evaluate_ablation(protocol,events[:1],forecasts,now=events[2]["available"]+1)
    assert r["scheduled_events"]==32 and r["elapsed_target_windows"]==3
    assert r["eligible_events"]==1 and r["elapsed_without_available_outcome"]==2


def test_matched_model_audit_keeps_projection_distinct_from_signed_experiment_contract():
    protocol, events, forecasts = fixture()
    from hashlib import sha256
    from ctb.backtest.history import canonical
    from ctb.cross_asset.ablation import inspect_cohort

    p = sha256(canonical(protocol)).hexdigest()
    report=inspect_cohort(protocol,events,forecasts,expected_protocol_sha256=p,now=events[-1]["available"]+1)
    assert report["provenance_gate"]=="EXTERNAL_PROTOCOL_HASH_MATCHED"
    assert report["status"]=="EVALUATED_SUPPLIED_COHORT" and not report["authorizes_activation"]
    changed={**protocol,"neutral_band":.002}
    with pytest.raises(ValueError,match="sealed protocol"):
        inspect_cohort(changed,events,forecasts,expected_protocol_sha256=p,now=events[-1]["available"]+1)
