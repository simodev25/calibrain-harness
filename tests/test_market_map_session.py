import asyncio
from datetime import datetime

import pytest

from ctb.broker.mt5_bridge import Mt5Bridge
from ctb.market.mt5 import Mt5Feed, mt5_market_map
from ctb.market.store import MarketStore
from test_mt5_bridge import SDK


def utc(stamp):
    return int(datetime.fromisoformat(stamp + '+00:00').timestamp())


@pytest.mark.parametrize('case,exact,fallback', [
    ('weekend', None, 2.), ('exact', -15., None), ('old_m5', None, None),
    ('wrong_session', None, None), ('no_daily', None, None), ('invalid_close', None, None),
])
def test_market_map_reference_from_native_daily_bars(monkeypatch, case, exact, fallback):
    now = utc('2026-11-30T16:35:10'); end = now - 10
    def bar(t, price):
        return dict(time=t, open=price, high=price, low=price, close=price, tick_volume=1, real_volume=0, spread=2)
    day = utc('2026-11-30T00:00:00')
    sdk = SDK(); sdk.TIMEFRAME_D1 = 1440
    daily = [bar(day-3*86400, 0 if case=='invalid_close' else 100),
             bar(day if case!='wrong_session' else day-86400, 999)]
    m5 = [bar(end-300-(900 if case=='old_m5' else 0), 102), bar(end, 999)]
    if case=='exact': m5.insert(0, bar(end-86400-300, 120))
    sdk.copy_rates_from_pos = lambda s, tf, start, count: (None if case=='no_daily' else daily) if tf==1440 else m5
    bridge = Mt5Bridge(sdk)
    class Client:
        async def call(self, name, args): return getattr(bridge, name)(**args)
    store = MarketStore(['EURUSD.pro']); store['EURUSD.pro'].source='mt5'
    monkeypatch.setattr('ctb.market.mt5.time.time',lambda:now)
    asyncio.run(Mt5Feed(store,Client())._bars('EURUSD.pro','5',warmup=True))
    row, = mt5_market_map(store,now)
    assert row['pct24h'] == exact
    assert row.get('previous_close_pct') == fallback
