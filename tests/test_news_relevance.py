import asyncio
import time
import json
from pathlib import Path

import pytest


@pytest.mark.parametrize('title,sym,want', json.loads((Path(__file__).parent/'fixtures/news/watchlist_cases.json').read_text()))
def test_candidate_watchlist_routes(title, sym, want):
    from ctb.market.relevance import candidate_reasons
    assert bool(candidate_reasons(title, '', sym)) == want


def test_candidate_rejects_late_arrivals_and_preserves_legacy_calendar():
    from ctb.market.relevance import candidate_headlines, instrument_profile
    rows = [dict(id=str(n), title='CAC 40 rises', published_ts=1000+n, first_seen_ts=1010+n,
                 fresh_until=2000) for n in range(5)]
    assert [r['id'] for r in candidate_headlines(rows,'FR40.pro',now=1012,limit=2)] == ['2','1']
    assert candidate_headlines(rows,'FR40.pro',now=2001) == []
    assert instrument_profile('PL20.pro') is None


@pytest.mark.parametrize('mode,expected,fg', [('shadow','legacy',True),('world_intel','world',False),('legacy','legacy',True)])
def test_model_reads_candidate_only_in_active_mode(mode,expected,fg):
    from ctb.config import Settings
    from ctb.features import build_state
    from ctb.market.mt5 import Mt5Feed
    from ctb.market.store import MarketStore
    from test_mt5_market import FeedClient
    async def run():
        store=MarketStore(['EURUSD.pro']); await Mt5Feed(store,FeedClient()).warmup()
        now=time.time(); base=dict(title='Federal Reserve policy update',published_ts=now-20,first_seen_ts=now-10,fresh_until=now+800)
        store.context.update(news_mode=mode,news=[dict(base,id='a',source='legacy')],
                             world_news=[dict(base,id='b',source='world')],fear_greed={'value':24,'week_ago':10})
        state,_=build_state(store,'EURUSD.pro',Settings(symbols=['EURUSD.pro']))
        assert [x['source'] for x in state['recent_headlines']]==[expected]
        assert ('fear_greed_index_0_100' in state.get('cross_market',{})) == fg
    asyncio.run(run())


@pytest.mark.parametrize("symbol,kind,currencies", [
    ("EURUSD.pro", "fx", ["EUR", "USD"]), ("EURJPY.pro", "fx", ["EUR", "JPY"]),
    ("GBPJPY.pro", "fx", ["GBP", "JPY"]), ("EURGBP.pro", "fx", ["EUR", "GBP"]),
    ("AUDCAD.pro", "fx", ["AUD", "CAD"]), ("GBPAUD.pro", "fx", ["GBP", "AUD"]),
    ("DE30.pro", "index", ["EUR", "USD"]), ("GB100.pro", "index", ["GBP", "USD"]),
    ("JP225.pro", "index", ["JPY", "USD"]),
    *[(s, "index", ["USD"]) for s in ("US30.pro", "US100.pro", "US500.pro")],
    *[(s, "commodity", ["USD"]) for s in ("GOLD.pro", "SILVER.pro", "OILWTI.pro", "OILBRNT.pro", "NATGAS.pro")],
    *[(s, "crypto", ["USD"]) for s in ("BTCUSD", "ETHUSD", "BCHUSD", "LTCUSD", "ADAUSD")],
])
def test_current_watchlist_profiles(symbol, kind, currencies):
    from ctb.market.relevance import instrument_profile
    profile = instrument_profile(symbol)
    assert profile["kind"] == kind and profile["currencies"] == currencies


def test_unknown_mapping_and_broker_metadata():
    from ctb.market.relevance import instrument_profile
    assert instrument_profile("MYSTERY") is None
    assert instrument_profile("PAIR.custom", {"currency_base": "EUR", "currency_profit": "CHF", "trade_calc_mode": 0})["currencies"] == ["EUR", "CHF"]
    assert instrument_profile("BTCUSD", {"currency_base": "BTC", "currency_profit": "USD"})["kind"] == "crypto"


@pytest.mark.parametrize("mode", [1, 2, 3, 4, None])
def test_non_fx_fiat_metadata_does_not_resolve_unknown_instrument(mode):
    from ctb.market.relevance import instrument_profile
    assert instrument_profile("MYSTERY.pro", {"currency_base": "EUR", "currency_profit": "USD",
                                             "trade_calc_mode": mode}) is None


@pytest.mark.parametrize("title,symbol,relevant", [
    ("Bitcoin ETF approved by SEC", "GBPJPY.pro", False),
    ("Crypto market liquidation wave", "GBPJPY.pro", False),
    ("Bitcoin ETF approved", "BTCUSD", True),
    ("Bitcoin ETF approved", "ADAUSD", False),
    ("Crypto market liquidation wave", "ADAUSD", True),
    ("Fed interest rate decision next week", "EURUSD.pro", True),
    ("Fed interest rate decision next week", "JP225.pro", True),
    ("Fed interest rate decision next week", "GBPJPY.pro", False),
    ("ECB inflation outlook", "EURJPY.pro", True),
    ("BOJ policy decision", "GBPJPY.pro", True),
    ("Security firm reports crypto ETF hack", "EURUSD.pro", False),
    ("Crude oil inventories surprise", "OILWTI.pro", True),
    ("Crude oil inventories surprise", "NATGAS.pro", False),
])
def test_headlines_have_scoped_relevance(title, symbol, relevant):
    from ctb.market.relevance import headline_relevance
    assert bool(headline_relevance(title, "", symbol)) is relevant


def test_publication_age_order_and_deduplication():
    from ctb.market.relevance import relevant_headlines
    now = 1_800_000_000
    def item(key, age):
        return {"id": key, "title": "Bitcoin rises", "source": "RSS",
                "published_ts": None if age is None else now-age, "first_seen_ts": now}
    items = [item("old", 21601), item("missing", None), item("future", -1),
             item("edge", 21600), item("recent", 60), item("now", 0), item("now", 0)]
    result = relevant_headlines(items, "BTCUSD", now=now)
    assert [i["id"] for i in result] == ["now", "recent", "edge"]
    assert all(i["relevance_reasons"] for i in result)
    assert relevant_headlines(items, "EURUSD.pro", now=now) == []


def test_model_and_feed_routing_ignore_legacy_global_flag():
    from ctb.config import Settings
    from ctb.features import build_state
    from ctb.market.context import match_symbols
    from ctb.market.mt5 import Mt5Feed
    from ctb.market.store import MarketStore
    from test_mt5_market import FeedClient
    async def run():
        store = MarketStore(["EURUSD.pro"])
        feed = Mt5Feed(store, FeedClient())
        await feed.warmup()
        store.context["news"] = [
            {"id": "crypto", "title": "Bitcoin ETF", "summary": "", "source": "RSS",
             "published_ts": time.time()-60, "market_wide": True, "symbols": ["EURUSD.pro"]},
            {"id": "fed", "title": "Fed interest rate decision", "summary": "", "source": "RSS",
             "published_ts": time.time()-30, "market_wide": False, "symbols": []},
        ]
        state, _ = build_state(store, "EURUSD.pro", Settings(symbols=["EURUSD.pro"]))
        assert [n["title"] for n in state["recent_headlines"]] == ["Fed interest rate decision"]
        assert state["recent_headlines"][0]["published_at"]
        assert match_symbols("Bitcoin ETF", "", ["BTCUSD", "EURUSD.pro"])[0] == ["BTCUSD"]
        feed.stop()
    asyncio.run(run())


def test_per_symbol_http_news_matches_model_titles(tmp_path, monkeypatch):
    from aiohttp.test_utils import TestClient, TestServer
    from ctb.config import Settings
    from ctb.engine import Engine
    from ctb.features import build_state
    from ctb.market.mt5 import Mt5Feed
    from ctb.server import make_app
    from test_mt5_market import FeedClient
    async def run():
        engine = Engine(Settings(db_path=tmp_path/"news.db", symbols=["EURUSD.pro"]))
        async def no_lifecycle(): pass
        monkeypatch.setattr(engine, "start", no_lifecycle)
        monkeypatch.setattr(engine, "stop", no_lifecycle)
        feed = Mt5Feed(engine.store, FeedClient())
        await feed.warmup()
        engine.store.context["news"] = [
            {"id": key, "title": title, "summary": "", "source": "RSS",
             "published_ts": time.time()-60, "market_wide": True, "symbols": []}
            for key, title in [("btc", "Bitcoin ETF"), ("fed", "Fed interest rate decision")]]
        try:
            state, _ = build_state(engine.store, "EURUSD.pro", engine.s)
            async with TestClient(TestServer(make_app(engine))) as client:
                response = await client.get("/api/market/EURUSD.pro")
                assert response.status == 200
                body = await response.json()
                assert [n["title"] for n in body["news"]] == [n["title"] for n in state["recent_headlines"]] == ["Fed interest rate decision"]
        finally:
            feed.stop()
            engine.db.conn.close()
    asyncio.run(run())
