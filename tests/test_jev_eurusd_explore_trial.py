from scripts.jev_eurusd_explore_trial import scenario_metrics


def test_unknown_fills_and_exits_are_kept_separate_from_measured_pnl():
    rows = [{"outcomes": {"original": o}} for o in (
        {"action": "long", "status": "closed", "exit_ms": 100, "net_r": -.4,
         "entry": {"status": "filled"}, "decision_reason": "EXPLORE long"},
        {"action": "short", "status": "indeterminate", "entry": {"status": "filled"}},
        {"action": "long", "status": "indeterminate", "entry": {"status": "indeterminate"}},
        {"action": "long", "status": "expired", "entry": {"status": "expired"}},
        {"action": "flat", "status": "no_trade"},
    )] + [{"model_status": "error"}]
    answer = scenario_metrics(rows, "original")
    assert answer["signals"] == 4 and answer["filled"] == 2 and answer["closed"] == 1
    assert (answer["unknown_entry"], answer["unknown_exit"], answer["expired"], answer["missing_decision"]) == (1, 1, 1, 1)
    assert answer["net_r"] == -.4 and answer["drawdown_r"] == .4 and answer["partial"]


def test_complete_flat_strategy_has_zero_pnl_not_missing_pnl():
    answer = scenario_metrics([{"outcomes": {"positive_explore": {"action": "flat", "status": "no_trade"}}}],
                              "positive_explore")
    assert answer["net_r"] == 0 and not answer["partial"] and answer["signals"] == 0
