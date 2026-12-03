from dataclasses import replace

import pytest

from ctb.backtest.execution import Signal, simulate_entry, simulate_exit
from ctb.backtest.history import Candle, Dataset, HistoryRequest, Period

T = 1796292000000


def fixture():
    request = HistoryRequest("TEST.pro", Period(1796256000000, 1796342400000), "5")
    candles = (Candle(T, T + 60_000, 100, 120, 80, 100, 40, 1),
               Candle(T+60_000, T+120_000, 100, 104, 98, 102, 40, 1))
    return Dataset(request, "demo", "UTC", 0.1, {"1": candles},
                   ticks=((T+300, 90, 90.1), (T+500, 100, 100.1), (T+25000, 100.2, 100.3)),
                   tick_coverage=((T, T+60_000),))


def test_entry_uses_first_executable_quote_after_response_and_honors_expiry():
    data = fixture()
    signal = Signal(T, "long", 100, 200, 3)
    entry = simulate_entry(data, signal, 400)
    assert (entry.status, entry.at_ms, entry.price) == ("filled", T+500, 100.1)
    assert simulate_entry(data, signal, 30_001).status == "expired"
    assert simulate_entry(replace(data, tick_coverage=()), signal, 400).status == "indeterminate"


def test_double_touch_excludes_entry_minute_extremes_and_charges_spread_once():
    data = fixture()
    signal = Signal(T, "long", 100, 200, 3, fee_bp=2)
    result = simulate_exit(data, simulate_entry(data, signal, 400), signal)
    assert (result.status, result.exit_ms, result.reason, result.ambiguous) == (
        "closed", T+120_000, "stop", True)
    assert result.net_r == pytest.approx(-1.02)
    assert result.gross_r - result.cost_r == pytest.approx(result.net_r)
    assert result.cost_r == pytest.approx(0.02 + (0.05 + 0.05) / 1.001)


def test_gap_before_later_candle_makes_position_unknown():
    data = fixture()
    signal = Signal(T, "long", 100, 200, 3)
    entry = simulate_entry(data, signal, 400)
    assert simulate_exit(replace(data, bars={"1": ()}), entry, signal).status == "indeterminate"


def test_time_stop_uses_later_tail_and_side_appropriate_quote():
    data = fixture()
    at_end = Candle(T+120_000, T+180_000, 101, 102, 100, 101, 40, 1)
    data = replace(data, bars={"1": (*data.bars["1"], at_end)})
    signal = Signal(T, "short", 1000, 2000, 1)
    result = simulate_exit(data, simulate_entry(data, signal, 400), signal)
    assert (result.status, result.reason, result.exit_ms) == ("closed", "time", T+120_000)
    assert result.price == pytest.approx(101.1)
