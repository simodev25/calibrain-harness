import asyncio

import pytest

from ctb.cross_asset.data import Bar, Instrument, MarketData, collect, market_key, normalize


def raw(t, *, close=10):
    return {"time": t, "close_time": t + 300, "open": 10, "high": 12, "low": 9,
            "close": close, "tick_volume": 7, "real_volume": 0, "spread_points": 2}


def test_unavailable_bars_and_incomplete_bars_are_not_imported(tmp_path):
    market = MarketData(tmp_path / "market.sqlite")
    inst = Instrument("gold-cfd", "metals", "USD", "GOLD.pro", "CFD")
    bar = normalize(raw(0), step=300, ingested=306)
    assert normalize(raw(300), step=300, ingested=600) is None
    assert market.ingest("broker", inst, 5, [bar, bar]) == 1
    assert market.ingest("broker", inst, 5, [bar]) == 0
    assert market.bars("broker", "gold-cfd", 5, 0, 304, limit=20) == []
    assert market.bars("broker", "gold-cfd", 5, 0, 305, limit=20) == [bar]
    assert bar.real_volume == 0 and bar.tick_volume == 7


def test_conflicting_revision_cannot_rewrite_manifest(tmp_path):
    market = MarketData(tmp_path / "market.sqlite")
    inst = Instrument("gold-cfd", "metals", "USD", "GOLD.pro", "CFD")
    a = normalize(raw(0), step=300, ingested=360)
    b = normalize(raw(0, close=11), step=300, ingested=370)
    market.ingest("broker", inst, 5, [a])
    with pytest.raises(ValueError, match="revision"):
        market.ingest("broker", inst, 5, [b])
    assert market.bars("broker", inst.instrument_id, 5, 0, 370, limit=20) == [a]


def test_invalid_or_mismatched_candle_is_rejected():
    with pytest.raises(ValueError):
        normalize(raw(0, close=float("nan")), step=300, ingested=800)
    with pytest.raises(ValueError):
        normalize(raw(0), step=60, ingested=800)


def test_collection_does_not_substitute_similar_broker_symbol(tmp_path):
    class Source:
        async def account(self):
            return {"mode": "demo", "read_only": True, "server": "test", "account_id": "test:1"}

        async def symbols(self):
            return [{"symbol": "GOLD"}]

    inst = Instrument("gold-cfd", "metals", "USD", "GOLD.pro", "CFD")
    market = MarketData(tmp_path / "market.sqlite")
    outcome = asyncio.run(collect(Source(), market, (inst,), 5, 0, 300, clock=lambda: 400))
    assert outcome["instruments"]["gold-cfd"]["status"] == "SYMBOL_UNAVAILABLE"


def test_overlap_can_recover_old_missing_bar_without_retiming_prior_receipts(tmp_path):
    account = {"mode": "demo", "read_only": True, "server": "test", "account_id": "test:1"}
    inst = Instrument("gold-cfd", "metals", "USD", "GOLD.pro", "CFD")
    store = MarketData(tmp_path / "market.sqlite")
    market = market_key(account)
    store.ingest(market, inst, 5, [normalize(raw(t), step=300, ingested=3000) for t in (300, 2400)])

    class Source:
        async def account(self):
            return account

        async def symbols(self):
            return [{"symbol": inst.provider_symbol}]

        async def candles(self, symbol, tf, start, end):
            return [raw(t) for t in (300, 600, 2400) if start <= t * 1000 < end]

    report = asyncio.run(collect(Source(), store, (inst,), 5, 0, 3600, incremental=True,
                                 overlap_bars=24, clock=lambda: 3600))
    assert report["instruments"][inst.instrument_id]["inserted"] == 1
    rows = store.bars(market, inst.instrument_id, 5, 0, 3600, observed=True)
    assert [(row.start, row.ingested) for row in rows] == [(300, 3000), (600, 3600), (2400, 3000)]
