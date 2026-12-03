import asyncio
from datetime import datetime, timezone

import pytest

from ctb.backtest.history import HistoryRequest, HistorySource, freeze_history, parse_period
from ctb.broker.mt5_bridge import Mt5Bridge
from test_mt5_bridge import SDK


def ms(day):
    return int(datetime.fromisoformat(day).replace(tzinfo=timezone.utc).timestamp() * 1000)


def test_inclusive_utc_period_requires_completed_days():
    period = parse_period("2026-12-01", "2026-12-03", now_ms=ms("2026-12-04"))
    assert (period.start_ms, period.end_ms) == (1796083200000, 1796342400000)
    with pytest.raises(ValueError):
        parse_period("2026-12-01", "2026-12-03", now_ms=ms("2026-12-03T23:59"))


class BrokerFixture:
    def __init__(self, *, conflict=False, duplicate=False):
        self.conflict, self.duplicate = conflict, duplicate

    async def call(self, name, args=None):
        if name == "account":
            return {"mode": "demo", "read_only": True, "account_id": "Demo:42", "server": "Demo",
                    "time_basis": {"timezone": "UTC"}}
        if name == "symbols":
            return [{"symbol": "TEST.pro"}] * (2 if self.duplicate else 1)
        if name == "symbol_info":
            return {"point": 0.01}
        if name == "candles":
            step = int(args["timeframe"]) * 60
            start = ms("2026-12-05") // 1000
            bars = [{"time": start, "close_time": start + step, "open": 100, "high": 103,
                     "low": 99, "close": 101, "tick_volume": 10, "spread_points": 2}]
            if self.conflict:
                bars.append(dict(bars[0], close=102))
            return [x for x in bars if args["start_ms"] <= x["time"] * 1000 <= args["end_ms"]]
        if name == "quote_history":
            return {"ticks": [], "covered": False}
        pytest.fail(f"unexpected broker operation: {name}")


def test_unsourced_weekend_is_unknown_and_snapshot_is_stable():
    request = HistoryRequest("TEST.pro", parse_period("2026-12-05", "2026-12-05",
                                                      now_ms=ms("2026-12-07")), "5")
    first = asyncio.run(freeze_history(HistorySource(BrokerFixture()), request))
    second = asyncio.run(freeze_history(HistorySource(BrokerFixture()), request))
    assert first.digest == second.digest
    assert first.unknown_ranges == ((1796429100000, 1796515200000),)
    assert first.candidates == ()  # one bar cannot warm up the model


@pytest.mark.parametrize("sym,kwargs,reason", [("TEST", {}, "symbol"), ("TEST.pro", {"duplicate": True}, "symbol"),
                                              ("TEST.pro", {"conflict": True}, "conflicting")])
def test_invalid_catalogue_or_conflicting_bars_do_not_create_snapshot(sym, kwargs, reason):
    request = HistoryRequest(sym, parse_period("2026-12-05", "2026-12-05", now_ms=ms("2026-12-07")), "5")
    with pytest.raises(ValueError, match=reason):
        asyncio.run(freeze_history(HistorySource(BrokerFixture(**kwargs)), request))


def test_wine_tick_history_keeps_milliseconds_and_refuses_live_or_ambiguous_time():
    class TickSDK(SDK):
        COPY_TICKS_INFO = 1

        def copy_ticks_range(self, symbol, a, b, flags):
            return [{"time_msc": int(a.timestamp() * 1000) + 500, "bid": 1.1, "ask": 1.1002}]

    sdk = TickSDK()
    bridge = Mt5Bridge(sdk, timezone_name="Europe/Warsaw", timezone_server="Broker-Demo")
    start = ms("2026-12-03T10:00")
    result = bridge.quote_history("EURUSD.pro", start, start + 1000)
    assert not result["covered"]  # a single quote cannot prove full-minute coverage
    repeated = ms("2026-10-25T00:01")
    with pytest.raises(ValueError, match="ambiguous"):
        bridge.quote_history("EURUSD.pro", repeated, repeated + 1000)
    sdk.a.trade_mode = 2
    with pytest.raises(PermissionError):
        bridge.quote_history("EURUSD.pro", start, start + 1000)
    assert not sdk.sent
