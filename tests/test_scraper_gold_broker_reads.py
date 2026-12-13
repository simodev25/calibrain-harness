"""Gold qualification inputs; SDK doubles cannot connect or submit orders."""
from datetime import datetime, timezone
from types import SimpleNamespace

import pytest

from ctb.broker.mt5_bridge import Mt5Bridge
from test_mt5_bridge import SDK


GOLD = "GOLD.pro"


class GoldSdk(SDK):
    COPY_TICKS_ALL = 0

    def __init__(self):
        super().__init__()
        self.pending = ()
        self.ticks = ()
        self.calls = []
        self.change_account = False

    def orders_get(self, *, symbol):
        self.calls.append(("orders", symbol))
        if self.change_account:
            self.a.login += 1
        return self.pending

    def copy_ticks_range(self, symbol, start, end, flags):
        self.calls.append(("ticks", symbol, flags))
        return self.ticks


def tick(stamp, bid):
    return {"time_msc": stamp, "bid": bid, "ask": 2120.01, "last": 0.0, "flags": 2, "volume": 0, "volume_real": 0.0}


def test_gold_input_ticks_keep_sdk_order_and_do_not_deduplicate():
    sdk = GoldSdk()
    bridge = Mt5Bridge(sdk)
    start = 1_799_000_000_000
    sdk.ticks = [tick(start - 1, 2119.0), tick(start, 2119.02), tick(start, 2119.01),
                 tick(start, 2119.01), tick(start + 1000, 2119.03)]
    result = bridge.scraper_gold_ticks(start, start + 1000)
    assert result["bracketed"]
    assert [(r["time_msc"], r["bid"]) for r in result["ticks"]] == [
        (start, 2119.02), (start, 2119.01), (start, 2119.01)]
    assert all(r["flags"] == 2 and r["raw_time_msc"] == start for r in result["ticks"])
    assert sdk.calls == [("ticks", GOLD, sdk.COPY_TICKS_ALL)]
    assert not sdk.sent
    sdk.ticks = list(reversed(sdk.ticks))
    with pytest.raises(ValueError, match="order"):
        bridge.scraper_gold_ticks(start, start + 1000)
    sdk.ticks = [tick(start, 2119.01)]
    assert not bridge.scraper_gold_ticks(start, start + 1000)["bracketed"]


def test_pending_snapshot_is_read_only_and_refuses_unknown_or_changed_account():
    sdk = GoldSdk()
    bridge = Mt5Bridge(sdk)
    sdk.pending = [SimpleNamespace(symbol=GOLD, ticket=104, time_setup_msc=1_799_000_000_001, magic=123)]
    assert bridge.pending_orders(GOLD)[0]["ticket"] == 104
    sdk.pending = None
    with pytest.raises(RuntimeError, match="unavailable"):
        bridge.pending_orders(GOLD)
    sdk.pending = []
    sdk.change_account = True
    with pytest.raises(RuntimeError, match="changed"):
        bridge.pending_orders(GOLD)
    assert not sdk.sent and not sdk.checked


def test_gold_broker_reads_refuse_real_account():
    sdk = GoldSdk()
    sdk.a.trade_mode = 2
    bridge = Mt5Bridge(sdk)
    for read in (lambda: bridge.pending_orders(GOLD), lambda: bridge.scraper_gold_ticks(1_799_000_000_000, 1_799_000_000_001)):
        with pytest.raises(PermissionError, match="demo"):
            read()
    assert sdk.calls == []


def test_gold_broker_tick_samples_fail_closed_on_a_repeated_broker_hour():
    sdk = GoldSdk()
    bridge = Mt5Bridge(sdk, timezone_name="Europe/Athens", timezone_server="Broker-Demo")
    repeated = round(datetime(2026, 10, 25, 1, 30, tzinfo=timezone.utc).timestamp() * 1000)
    with pytest.raises(ValueError, match="ambiguous"):
        bridge.scraper_gold_ticks(repeated, repeated + 1000)
    assert not sdk.calls
