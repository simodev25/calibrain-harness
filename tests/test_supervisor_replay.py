from dataclasses import asdict
import json
from pathlib import Path
import subprocess
import sys

import pytest

from ctb.db import DB
from ctb.supervisor.replay import compare_trade, summarize
from test_supervisor_contract import snapshot


def make_trade(**changes):
    return {"side":"long", "opened_ts":10, "deadline_ts":20, "entry":100, "sl":95, "tp":110,
            "cash_per_price":2, **changes}


def quotes(*values):
    return [{"observed_at":t, "quote_ts":t, "bid":v, "ask":v+1} for t, v in values]


def proposal(t, *, sl=None, tp=None, action="adjust", extended=False):
    return {"id":t, "status":"accepted", "captured_at":10, "finished_at":t, "expires_at":20,
            "proposal":{"action":action, "sl":sl, "tp":tp, "reason":"fixture", "evidence_ids":[f"new-{t}"]},
            "position_before":asdict(snapshot(tick_size=1, point=1, stops_level=1, freeze_level=0)),
            "extended_tp":extended, "latency_ms":30}


def test_shadow_does_not_use_result_before_it_arrives():
    result = compare_trade(make_trade(), [proposal(12, sl=99)], quotes((11, 94), (13, 112)), fees=1)
    assert result.status == "estimated"
    assert result.baseline == result.shadow
    assert (result.shadow.at, result.shadow.price, result.shadow.pnl) == (11, 94, -13)


def test_counterfactual_quote_path_after_actual_close():
    result = compare_trade(make_trade(closed_ts=13), [proposal(12, tp=113, extended=True)],
                           quotes((11, 105), (13, 110), (15, 114)), fees=1)
    assert result.status == "estimated" and result.tp_extensions == 1
    assert result.baseline.pnl == 19 and result.baseline.at == 13
    assert result.shadow.pnl == 27 and result.shadow.at == 15
    result = compare_trade(make_trade(side="short", sl=105, tp=94), [],
                           quotes((11, 95), (13, 92)), fees=1)
    assert (result.shadow.price, result.shadow.pnl, result.shadow.at) == (93, 13, 13)


@pytest.mark.parametrize("changes,series,reviews,fees,reason", [
    ({}, [(19, 112)], [], 1, "quote_gap"),
    ({}, [(11, 106), (12, 110)], [proposal(12, tp=112, extended=True)], 1, "ambiguous_order"),
    ({"cash_per_price":None}, [(11, 115)], [], 1, "missing_cost_or_conversion"),
    ({}, [(11, 115)], [], None, "missing_cost_or_conversion"),
    ({}, [(11, 101), (13, 100)], [], 1, "incomplete_quote_path"),
])
def test_sparse_ambiguous_missing_cost_or_fx_is_not_promoted_to_gain(changes, series, reviews, fees, reason):
    result = compare_trade(make_trade(**changes), reviews, quotes(*series), fees=fees, max_gap_s=5)
    assert result.status == "indeterminate" and result.reason == reason
    summary = summarize([result])
    assert summary["trades"] == 1 and summary["estimated"] == 0 and summary["net_delta"] is None


def test_replay_preserves_shadow_stop_monotonicity():
    result = compare_trade(make_trade(), [proposal(12, sl=103, tp=114, extended=True), proposal(14, sl=101)],
                           quotes((11, 108), (13, 108), (15, 102), (17, 111)), fees=1)
    assert result.shadow.reason == "sl" and result.shadow.at == 15
    assert result.baseline.reason == "tp" and result.baseline.at == 17
    assert result.early_exit is True
    result = compare_trade(make_trade(), [proposal(12, sl=103, tp=114, extended=True), proposal(14, sl=104)],
                           quotes((11, 108), (13, 108), (15, 111), (17, 115)), fees=1)
    assert result.shadow.reason == "tp" and result.shadow.at == 17


def test_replay_cli_is_read_only_and_counts_missing_conversion(tmp_path):
    path = tmp_path/"observations.sqlite"
    db = DB(path)
    trade = db.insert("trades", {"market_id":"mt5:fixture", "venue":"mt5", "symbol":"X", "side":"long",
                               "status":"closed", "entry_price":100, "opened_ts":10,"deadline_ts":20,
                               "sl_price":95,"tp_price":110,"fees":1})
    db.conn.execute("INSERT INTO supervisor_quotes(market_id,trade_id,observed_at,quote_ts,bid,ask) VALUES (?,?,?,?,?,?)",
                    ("mt5:fixture", trade, 11, 11, 112, 113))
    db.conn.close()
    before = path.read_bytes()
    script = Path(__file__).resolve().parents[1]/"scripts/supervisor_replay.py"
    completed = subprocess.run([sys.executable, script,"--db",path,"--market-id","mt5:fixture",
                                "--from","1970-01-01T00:00:00Z","--to","1970-01-01T00:00:30Z"],
                               capture_output=True, text=True, check=True)
    result = json.loads(completed.stdout)
    assert result["trades"] == 1 and result["estimated"] == 0
    assert result["indeterminate_reasons"] == {"missing_cost_or_conversion":1}
    assert path.read_bytes() == before


def test_delayed_quote_cannot_credit_close_after_an_earlier_broker_stop():
    series = quotes((11, 105), (13, 94))
    series[1]["quote_ts"] = 11.5
    result = compare_trade(make_trade(), [proposal(12, action="close")], series, fees=1)
    assert result.baseline == result.shadow
    assert result.shadow.reason == "sl" and result.shadow.at == 11.5
    assert summarize([result])["net_delta"] == 0


def test_simulated_close_waits_for_first_eligible_quote():
    result = compare_trade(make_trade(), [proposal(12, action="close")],
                           quotes((11, 105), (13, 103), (15, 111)), fees=1)
    assert (result.shadow.at, result.shadow.price) == (13, 103)


def test_broker_tick_gap_is_not_hidden_by_observation_times():
    series = quotes((19, 105), (25, 112))
    series[0]["quote_ts"] = 11
    result = compare_trade(make_trade(deadline_ts=30), [], series, fees=1)
    assert result.status == "indeterminate" and result.reason == "quote_gap"


@pytest.mark.parametrize("next_at,expected", [(21,"estimated"), (40,"indeterminate")])
def test_between_scan_deadline_requires_a_bounded_terminal_observation(next_at, expected):
    result = compare_trade(make_trade(), [], quotes((11, 105), (16, 106), (next_at, 107)), fees=1)
    assert result.status == expected
    if expected == "estimated":
        assert (result.shadow.reason, result.shadow.at, result.shadow.price) == ("deadline", 21, 107)


@pytest.mark.parametrize("native_at", [109, 110, 110.5])
def test_delayed_close_candidate_is_ordered_against_subsequent_native_ticks(native_at):
    path = quotes((103, 104), (110, 104), (111, 94))
    path[1]["quote_ts"], path[2]["quote_ts"] = 107, native_at
    review = proposal(106, action="close") | {"captured_at":101, "expires_at":115}
    result = compare_trade(make_trade(opened_ts=100, deadline_ts=120), [review], path, fees=1)
    if native_at < 110:
        assert result.baseline == result.shadow
        assert result.shadow.reason == "sl" and result.shadow.at == native_at
    elif native_at == 110:
        assert result.status == "indeterminate" and result.reason == "ambiguous_order"
        assert summarize([result])["net_delta"] is None
    else:
        assert result.baseline.at == native_at
        assert result.shadow.reason == "supervisor_close" and result.shadow.at == 110
