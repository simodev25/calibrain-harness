"""Real broker boundary under a fake SDK: timestamp interpretation, never real orders."""
from datetime import datetime, timezone
from types import SimpleNamespace as NS

import pytest

from ctb.broker.mt5_bridge import Mt5Bridge
from ctb.broker.mt5_mcp import subprocess_env
from test_mt5_bridge import SDK


def epoch(text):
    return datetime.fromisoformat(text).replace(tzinfo=timezone.utc).timestamp()


def configured(sdk):
    return Mt5Bridge(sdk, timezone_name="Europe/Warsaw", timezone_server="Broker-Demo")


@pytest.mark.parametrize("raw,want", [
    ("2026-11-23T15:31:00", "2026-11-23T14:31:00"),
    ("2026-06-22T15:31:00", "2026-06-22T13:31:00"),
    ("2026-03-16T14:31:00", "2026-03-16T13:31:00"),
])
def test_native_quote_uses_broker_dst_not_host_timezone(monkeypatch, raw, want):
    """Wrong fixed -1h conversion would fail the summer fixture."""
    import ctb.broker.mt5_bridge as mod
    sdk = SDK()
    sdk.tick.time_msc = int(epoch(raw)*1000)+123
    monkeypatch.setattr(mod, "time", NS(time=lambda: epoch(want)+1))
    result = configured(sdk).quote("EURUSD.pro")
    assert result["time_ms"] == int(epoch(want)*1000)+123
    assert result["raw_time_ms"] == int(epoch(raw)*1000)+123
    assert result["age_s"] == pytest.approx(.877, abs=1e-6)
    assert result["stale"] is False


@pytest.mark.parametrize("age,stale", [(0, False), (29, False), (31, True), (-4, False), (-6, True), (3600, True)])
def test_clock_conversion_cannot_launder_old_or_future_ticks(monkeypatch, age, stale):
    import ctb.broker.mt5_bridge as mod
    sdk = SDK()
    sdk.tick.time_msc = int((epoch("2026-11-26T14:00:00")-age)*1000)
    monkeypatch.setattr(mod, "time", NS(time=lambda: epoch("2026-11-26T13:00:00")))
    assert configured(sdk).quote("EURUSD.pro")["stale"] is stale
    assert sdk.sent == []


@pytest.mark.parametrize("raw", ["2026-03-29T02:30:00", "2026-10-25T02:30:00"])
def test_dst_gap_or_fold_is_blocked_instead_of_guessed(raw):
    sdk = SDK()
    sdk.tick.time_msc = int(epoch(raw)*1000)
    with pytest.raises(ValueError, match="ambiguous|nonexistent"):
        configured(sdk).quote("EURUSD.pro")
    assert sdk.sent == []


@pytest.mark.parametrize("zone,server", [("Europe/Warsaw", ""), ("Europe/Warsaw", "Other-Demo"), ("Not/AZone", "Broker-Demo")])
def test_non_utc_clock_requires_valid_zone_and_exact_server(zone, server):
    with pytest.raises(ValueError):
        Mt5Bridge(SDK(), timezone_name=zone, timezone_server=server)


def test_utc_default_does_not_shift_native_ticks():
    sdk = SDK()
    sdk.tick.time_msc = 1795698057123
    assert Mt5Bridge(sdk).quote("EURUSD.pro")["time_ms"] == 1795698057123


def test_candle_ranges_are_translated_both_directions_and_filtered():
    sdk = SDK()
    calls = []
    raw = int(epoch("2026-06-22T15:31:00"))
    bar = dict(time=raw, open=1.1, high=1.2, low=1., close=1.15,
               tick_volume=10, real_volume=0, spread=2)
    def rates(symbol, tf, start, end):
        calls.append((start.timestamp(), end.timestamp()))
        return [{**bar, "time": raw-60}, bar, {**bar, "time": raw+60}]
    sdk.copy_rates_range = rates
    result = configured(sdk).candles("EURUSD.pro", "1",
        start_ms=int(epoch("2026-06-22T13:31:00")*1000),
        end_ms=int(epoch("2026-06-22T13:31:30")*1000))
    assert calls == [(raw, raw+30)]
    assert len(result) == 1
    assert result[0]["time"] == int(epoch("2026-06-22T13:31:00"))
    assert result[0]["raw_time"] == raw


def test_recent_deal_queries_include_latest_broker_hour_and_return_utc(monkeypatch):
    import ctb.broker.mt5_bridge as mod
    sdk = SDK()
    calls = []
    raw = int(epoch("2026-11-26T14:00:00"))
    def deals(start, end):
        calls.append((start.timestamp(), end.timestamp()))
        return [NS(time=raw-3601, time_msc=(raw-3601)*1000),
                NS(time=raw, time_msc=raw*1000+456)]
    sdk.history_deals_get = deals
    monkeypatch.setattr(mod, "time", NS(time=lambda: epoch("2026-11-26T13:00:00")))
    result = configured(sdk).deals(epoch("2026-11-26T12:00:00"))
    assert calls == [(epoch("2026-11-26T13:00:00"), epoch("2026-11-26T14:00:05"))]
    assert len(result) == 1
    assert result[0]["time"] == epoch("2026-11-26T13:00:00")
    assert result[0]["time_msc"] == epoch("2026-11-26T13:00:00")*1000+456
    assert result[0]["raw_time"] == raw


def test_position_timestamps_and_zero_sentinels_are_preserved():
    sdk = SDK()
    sdk.pos = [NS(time=1795701657, time_msc=1795701657123, time_update=0,
                  time_update_msc=0, magic=0, comment="manual")]
    result = configured(sdk).positions()[0]
    assert result["time"] == 1795698057
    assert result["time_msc"] == 1795698057123
    assert result["time_update"] == result["time_update_msc"] == 0
    assert not result["owned"]


def test_mcp_clock_configuration_is_explicit_not_shell_inheritance(monkeypatch):
    monkeypatch.setenv("MT5_TIMEZONE", "America/New_York")
    monkeypatch.setenv("MT5_TIMEZONE_SERVER", "Wrong-Server")
    env = subprocess_env(False, timezone_name="Europe/Warsaw", timezone_server="Broker-Demo")
    assert env["MT5_TIMEZONE"] == "Europe/Warsaw"
    assert env["MT5_TIMEZONE_SERVER"] == "Broker-Demo"
    assert env["MT5_ALLOW_TRADING"] == "0"
    assert subprocess_env(False)["MT5_TIMEZONE"] == "UTC"


def test_old_dst_fold_does_not_block_current_crypto_history_or_guess_old_bars():
    sdk = SDK()
    def rates(symbol, tf, pos, count):
        return [dict(time=int(epoch(stamp)), open=1.1, high=1.2, low=1., close=1.15,
                     tick_volume=10, real_volume=0, spread=2) for stamp in (
                         "2026-10-25T01:00:00", "2026-10-25T02:00:00",
                         "2026-10-25T03:00:00", "2026-10-25T04:00:00")]
    sdk.copy_rates_from_pos = rates
    bars = configured(sdk).candles("EURUSD.pro", "60", count=4)
    # Only the unambiguous suffix is returned, with an explicit truncation warning.
    assert [b["time"] for b in bars] == [epoch("2026-10-25T02:00:00"), epoch("2026-10-25T03:00:00")]
    assert "ambiguous" in bars[0]["clock_warning"]
    assert bars[0]["clock_history_truncated_before_raw_time"] == epoch("2026-10-25T02:00:00")


def test_order_duplicate_query_includes_recent_broker_time(monkeypatch):
    import hashlib
    import ctb.broker.mt5_bridge as mod
    from test_mt5_bridge import send
    sdk = SDK()
    now = epoch("2026-11-26T13:00:00")
    monkeypatch.setattr(mod, "time", NS(time=lambda: now))
    raw = now+3600
    comment = "cb:"+hashlib.sha256(b"request-1").hexdigest()[:20]
    def orders(start, end):
        assert start.timestamp() == epoch("2026-11-19T14:00:00")
        assert end.timestamp() == epoch("2026-11-26T14:00:05")
        return (NS(magic=261124071, comment=comment),) if start.timestamp() <= raw <= end.timestamp() else ()
    sdk.history_orders_get = orders
    with pytest.raises(RuntimeError, match="already exists"):
        send(Mt5Bridge(sdk, allow_trading=True, timezone_name="Europe/Warsaw", timezone_server="Broker-Demo"))
    assert sdk.sent == []


def test_normalized_feed_emits_current_close_once_not_warmup_or_backfill(monkeypatch):
    import asyncio
    import ctb.market.mt5 as feed_mod
    from ctb.market.store import MarketStore
    sdk = SDK()
    sdk.copy_rates_from_pos = lambda *args: [
        dict(time=int(epoch(stamp)), open=1.1, high=1.2, low=1., close=1.15,
             tick_volume=10, real_volume=0, spread=2)
        for stamp in ("2026-11-26T13:30:00", "2026-11-26T13:45:00", "2026-11-26T14:00:00")]
    bridge = configured(sdk)
    clock = NS(value=epoch("2026-11-26T12:59:59"))
    monkeypatch.setattr(feed_mod, "time", NS(time=lambda: clock.value))
    class Client:
        async def call(self, name, args):
            return getattr(bridge, name)(**args)
    async def run():
        store = MarketStore(["EURUSD.pro"])
        feed = feed_mod.Mt5Feed(store, Client())
        calls = []
        async def close(symbol, tf, end_t):
            calls.append((symbol, tf, end_t))
        feed.on_bar_close.append(close)
        await feed._bars("EURUSD.pro", "15", warmup=True)
        assert not calls
        clock.value += 2
        await feed._bars("EURUSD.pro", "15")
        await asyncio.gather(*feed._callbacks)
        assert calls == [("EURUSD.pro", "15", epoch("2026-11-26T13:00:00") * 1000)]
        await feed._bars("EURUSD.pro", "15")
        assert calls == [("EURUSD.pro", "15", epoch("2026-11-26T13:00:00") * 1000)]
        assert store["EURUSD.pro"].closed_bars("15")[-1].t == epoch("2026-11-26T12:45:00")*1000
    asyncio.run(run())


def test_invalid_clock_configuration_fails_before_starting_a_bridge():
    from ctb.config import Settings
    with pytest.raises(ValueError, match="requires"):
        Settings(mt5_timezone="Europe/Warsaw")


def test_history_bounds_accept_system_clock_submicrosecond_precision():
    from ctb.broker.mt5_clock import BrokerClock
    clock = BrokerClock("Europe/Warsaw", "Broker-Demo")
    assert clock.from_utc(1795698057.1234567) == pytest.approx(1795701657.1234567, abs=1e-6, rel=0)


def test_autumn_h4_bar_is_not_closed_an_hour_early(monkeypatch):
    import asyncio
    import ctb.market.mt5 as feed_mod
    from ctb.market.store import MarketStore
    sdk = SDK()
    sdk.copy_rates_from_pos = lambda *args: [
        dict(time=int(epoch("2026-10-25T00:00:00")), open=1.1, high=1.2, low=1., close=1.15,
             tick_volume=10, real_volume=0, spread=2)]
    bridge = configured(sdk)
    clock = NS(value=epoch("2026-10-25T02:00:01"))
    monkeypatch.setattr(feed_mod, "time", NS(time=lambda: clock.value))
    class Client:
        async def call(self, name, args):
            return getattr(bridge, name)(**args)
    async def run():
        store = MarketStore(["EURUSD.pro"])
        feed = feed_mod.Mt5Feed(store, Client())
        seen = []
        async def close(*args):
            seen.append(args)
        feed.on_bar_close.append(close)
        await feed._bars("EURUSD.pro", "240", warmup=True)
        assert store["EURUSD.pro"].closed_bars("240") == []
        await feed._bars("EURUSD.pro", "240")
        await asyncio.gather(*feed._callbacks)
        assert seen == []
        clock.value = epoch("2026-10-25T03:00:01")
        await feed._bars("EURUSD.pro", "240")
        await asyncio.gather(*feed._callbacks)
        assert seen == [("EURUSD.pro", "240", epoch("2026-10-25T03:00:00") * 1000)]
    asyncio.run(run())


def test_live_dst_truncation_resets_cached_feature_history_without_a_signal(monkeypatch):
    import asyncio
    import ctb.market.mt5 as feed_mod
    from ctb.market.store import Bar, MarketStore
    sdk = SDK()
    sdk.copy_rates_from_pos = lambda *args: [
        dict(time=int(epoch(stamp)), open=1.1, high=1.2, low=1., close=1.15,
             tick_volume=10, real_volume=0, spread=2)
        for stamp in ("2026-10-25T02:45:00", "2026-10-25T03:00:00", "2026-10-25T03:15:00")]
    bridge = configured(sdk)
    monkeypatch.setattr(feed_mod, "time", NS(time=lambda: epoch("2026-10-25T02:15:01")))
    class Client:
        async def call(self, name, args):
            return getattr(bridge, name)(**args)
    async def run():
        store = MarketStore(["EURUSD.pro"])
        previous = epoch("2026-10-24T23:45:00")
        store["EURUSD.pro"].bars["15"] = [
            Bar(int((previous-i*900)*1000), 1., 1., 1., 1., 1, None) for i in range(59, -1, -1)]
        feed = feed_mod.Mt5Feed(store, Client())
        seen = []
        async def close(*args):
            seen.append(args)
        feed.on_bar_close.append(close)
        await feed._bars("EURUSD.pro", "15")
        await asyncio.gather(*feed._callbacks)
        assert len(store["EURUSD.pro"].bars["15"]) == 2
        assert store["EURUSD.pro"].bars["15"][0].t == epoch("2026-10-25T02:00:00")*1000
        assert not seen
        assert len(store.data_errors) == 1
    asyncio.run(run())
