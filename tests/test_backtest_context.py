import json
from dataclasses import replace

from ctb.backtest.context import build_replay_context
from ctb.backtest.history import Candle, Dataset, HistoryRequest, Period
from ctb.config import Settings
from ctb.kairos.questions import build_questions


def test_clock_and_model_payload_do_not_see_unclosed_history():
    at = 1796292000000  # 10:00 UTC
    request = HistoryRequest("TEST.pro", Period(1796256000000, 1796342400000), "5")
    frames = {}
    for tf in ("1", "5", "15", "60", "240"):
        step = int(tf) * 60000
        frames[tf] = tuple(Candle(at + i * step, at + (i + 1) * step, 100, 103, 99, 101, 2, 1)
                           for i in range(-100, 1))
    data = Dataset(request, "demo", "UTC", 0.01, frames)
    settings = Settings(decision_tf="5", atr_tf="15", bracket_mode="atr", horizon_bars=8)
    first = build_replay_context(data, at, settings, position=None)
    future = {tf: (*bars[:-1], replace(bars[-1], high=161, close=151)) for tf, bars in frames.items()}
    second = build_replay_context(replace(data, bars=future), at, settings, position=None)
    assert json.dumps(first) == json.dumps(second)
    state, meta = first
    assert state["as_of_utc"] == "2026-12-03T10:00:00Z"
    assert state["session"]["hour_utc"] == 10
    assert state["last_price"] == 101.005  # bid candle + half the measured bar spread
    assert build_questions(meta["sl_bp"], meta["tp_bp"], meta["horizon_min"]) == build_questions(
        *(second[1][k] for k in ("sl_bp", "tp_bp", "horizon_min")))
