import asyncio
from datetime import datetime, timezone

import pytest

from ctb.backtest.history import HistoryRequest, HistorySource, freeze_history, parse_period
from ctb.broker.mt5_bridge import Mt5Bridge
from ctb.broker.mt5_clock import BrokerClock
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


def test_fall_back_ambiguous_warmup_bound_keeps_reliable_history():
    class Warsaw(BrokerFixture):
        async def call(self, name, args=None):
            if name == "account":
                return {**await super().call(name), "time_basis": {"timezone": "Europe/Warsaw"}}
            if name == "candles":
                clock = BrokerClock("Europe/Warsaw", "Demo")
                for k in ("start_ms", "end_ms"):
                    clock.from_utc(args[k] / 1000)
                step = int(args["timeframe"]) * 60
                first = ms("2026-11-27") // 1000
                warmup = ms("2026-10-24") // 1000
                return [{"time": t, "close_time": t + step, "open": 100, "high": 103,
                         "low": 99, "close": 101}
                        for t in [warmup, *range(first, first + 70 * step, step)]
                        if args["start_ms"] <= t * 1000 <= args["end_ms"]]
            return await super().call(name, args)

    request = HistoryRequest("TEST.pro", parse_period("2026-11-27", "2026-12-03",
                                                       now_ms=ms("2026-12-04")), "5")
    data = asyncio.run(freeze_history(HistorySource(Warsaw()), request))
    assert data.candidates
    assert any("ambiguous" in x.lower() for x in data.warnings)
    assert data.bars["5"][0].start_ms == ms("2026-10-24")
    assert data.candidates[0] == ms("2026-11-27T05:00")  # 60 bars without borrowing across the fold


def test_history_does_not_hide_unrelated_broker_failure():
    class Offline(BrokerFixture):
        async def call(self, name, args=None):
            if name == "candles":
                raise RuntimeError("bridge is offline")
            return await super().call(name, args)

    request = HistoryRequest("TEST.pro", parse_period("2026-11-27", "2026-12-03",
                                                       now_ms=ms("2026-12-04")), "5")
    with pytest.raises(RuntimeError, match="offline"):
        asyncio.run(freeze_history(HistorySource(Offline()), request))


@pytest.mark.parametrize("timeframe", ["1", "60"])
def test_new_cadences_warm_up_before_first_call_and_exclude_tail(timeframe):
    from ctb.backtest.history import DAY, MINUTE
    step = int(timeframe) * MINUTE
    start = ms("2026-11-27")
    ticks = []

    class Fixture(BrokerFixture):
        async def call(self, name, args=None):
            if name == "candles":
                if args["timeframe"] != timeframe:
                    return []
                times = [*range(start - 61 * step, start + 3 * step, step), start + DAY]
                return [{"time": t // 1000, "close_time": (t + step) // 1000, "open": 100,
                         "high": 103, "low": 99, "close": 101}
                        for t in times if args["start_ms"] <= t <= args["end_ms"]]
            if name == "quote_history":
                a, b = args["start_ms"], args["end_ms"]
                ticks.append((a, b))
                if b - a > MINUTE:
                    return {"covered": False}
                if a == start + MINUTE:
                    return {"covered": False, "ticks": [[a, 100, 101]]}
                return {"covered": True, "ticks": [[a, 100, 101], [b, 100, 101]]}
            return await super().call(name, args)

    request = HistoryRequest("TEST.pro", parse_period("2026-11-27", "2026-11-27",
                                                       now_ms=ms("2026-12-04")), timeframe)
    data = asyncio.run(freeze_history(HistorySource(Fixture()), request, include_ticks=True))
    assert data.candidates == tuple(start+i*step for i in range(4))
    if timeframe == "1":
        assert (start, start + 4 * MINUTE) in ticks
        assert (start + MINUTE, start + 2 * MINUTE) not in data.tick_coverage
        assert (start + 2 * MINUTE, start + 3 * MINUTE) in data.tick_coverage


def test_grouped_m1_ticks_do_not_copy_the_next_minute_into_previous_coverage():
    from ctb.backtest.history import MINUTE, _entry_quotes

    start = ms("2026-11-27")
    calls = []

    class Source:
        async def quotes(self, symbol, a, b):
            calls.append((a, b))
            return {"covered": True, "ticks": [[a, 100, 101], [a + MINUTE, 101, 102], [b, 102, 103]]}

    async def sample():
        return [r async for r in _entry_quotes(Source(), "TEST.pro", start, start + 2 * MINUTE, set())]

    chunks = asyncio.run(sample())
    assert calls == [(start, start + 2 * MINUTE)]
    assert [t for _, _, rows in chunks for t, *_ in rows] == [start, start + MINUTE]
