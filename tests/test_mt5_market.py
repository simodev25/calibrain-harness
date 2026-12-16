import asyncio
import time

import pytest

from ctb.broker.mt5_mcp import Mt5ToolError, Mt5TransportError
from ctb.calibration import Calibrator
from ctb.config import Settings, load_settings
from ctb.db import DB
from ctb.evaluation import metrics, validation
from ctb.evaluation.labeler import Labeler
from ctb.features import build_state
from ctb.market.mt5 import Mt5Feed
from ctb.market.store import MarketStore


class FeedClient:
    def __init__(self):
        self.now = int(time.time())//60*60
        self.calls = []
        self.stale = False
        self.login = "Broker-Demo:42"
    async def call(self, name, args=None):
        args = args or {}
        self.calls.append((name, args))
        if name == "account": return {"account_id": self.login, "mode": "demo", "currency": "EUR"}
        if name == "symbol_info":
            return {"name": args["symbol"], "trade_tick_size": .00001, "volume_step": .01,
                    "volume_min": .01, "volume_max": 10, "trade_contract_size": 100000}
        if name == "quote":
            return {"bid": 1.1000, "ask": 1.1002, "last": 1.1001,
                    "time_ms": (self.now-(120 if self.stale else 0))*1000, "stale": self.stale, "age_s": 120 if self.stale else 0}
        if name == "candles":
            tf = int(args["timeframe"])*60
            end = self.now//tf*tf
            return [{"time": end-i*tf, "open": 1.1, "high": 1.101, "low": 1.099,
                     "close": 1.1+i*.000001, "tick_volume": 100+i, "real_volume": 0, "spread_points": 20}
                    for i in range(100)]
        raise AssertionError(name)


def test_feed_orders_bars_preserves_ticks_and_only_dispatches_new_closes(monkeypatch):
    async def run():
        store, client = MarketStore(["EURUSD.pro"]), FeedClient()
        monkeypatch.setattr("ctb.market.mt5.time.time", lambda: client.now+1)
        feed = Mt5Feed(store, client)
        seen = []
        async def callback(symbol, tf, end_t): seen.append((symbol, tf))
        feed.on_bar_close.append(callback)
        await feed.warmup()
        assert seen == []
        bars = store["EURUSD.pro"].bars["1"]
        assert bars[0].t < bars[-1].t
        assert not bars[-1].closed and bars[-2].closed
        assert bars[-1].v == 100
        assert bars[-1].turnover is None
        assert bars[-1].spread_points == 20
        assert store["EURUSD.pro"].source == "mt5"
        assert store.context["market_id"].startswith("mt5:")
        client.now += 60
        await feed.poll_once()
        await asyncio.sleep(0)
        assert seen.count(("EURUSD.pro", "1")) == 1
        await feed.poll_once()
        await asyncio.sleep(0)
        assert seen.count(("EURUSD.pro", "1")) == 1
        feed.stop()
    asyncio.run(run())


@pytest.mark.parametrize("missing_quote", [False, True])
def test_watchlist_poll_delivers_fresh_m15_with_current_h4_despite_one_missing_quote(monkeypatch, missing_quote):
    class SlowBridge(FeedClient):
        delay = 0.0
        elapsed = 0.0

        async def call(self, name, args=None):
            self.elapsed += self.delay
            await asyncio.sleep(0)
            if self.delay and missing_quote and name == "quote" and args["symbol"] == "TEST0":
                raise Mt5ToolError("No quote for TEST0")
            return await super().call(name, args)

    async def run():
        symbols = [f"TEST{i}" for i in range(30)]
        store, client = MarketStore(symbols), SlowBridge()
        boundary = 1_800_000_000  # exactly on a shared M15/H4 close
        client.now = boundary - 60
        monkeypatch.setattr("ctb.market.mt5.time.time", lambda: client.now + 1 + client.elapsed)
        feed = Mt5Feed(store, client)
        seen = {}

        async def on_close(symbol, tf, closed):
            if tf == "15":
                seen[symbol] = closed, store[symbol].closed_bars("240")[-1].end_t

        feed.on_m15_close.append(on_close)
        await feed.warmup()
        client.now, client.delay = boundary, 0.2
        await feed.poll_once()
        await asyncio.gather(*feed._callbacks)
        assert seen == {sym: (boundary * 1000, boundary * 1000) for sym in symbols}
        assert store.ws_connected
        assert store["TEST0"].ticker["quote_stale"] is missing_quote
        assert not store["TEST29"].ticker["quote_stale"]
        feed.stop()

    asyncio.run(run())


def test_watchlist_poll_does_not_ignore_a_transport_failure(monkeypatch):
    async def run():
        store, client = MarketStore(["TEST0", "TEST1"]), FeedClient()
        monkeypatch.setattr("ctb.market.mt5.time.time", lambda: client.now + 1)
        feed = Mt5Feed(store, client)
        await feed.warmup()
        real_call = client.call

        async def fail(name, args=None):
            if name == "quote" and args["symbol"] == "TEST0":
                raise Mt5TransportError("bridge pipe closed")
            return await real_call(name, args)

        monkeypatch.setattr(client, "call", fail)
        stamp = store["TEST1"].last_update
        client.now += 60
        with pytest.raises(Mt5TransportError):
            await feed.poll_once()
        assert store["TEST1"].last_update == stamp

    asyncio.run(run())


def test_forecast_does_not_invent_crypto_or_volume_usd():
    async def run():
        store, client = MarketStore(["EURUSD.pro"]), FeedClient()
        feed = Mt5Feed(store, client)
        await feed.warmup()
        s = Settings(symbols=["EURUSD.pro"])
        result = build_state(store, "EURUSD.pro", s)
        assert result is not None
        state, meta = result
        assert "perpetual" not in state["instrument"]
        assert state["market_data"]["volume_unit"] == "ticks"
        assert state["derivatives"]["available"] is False
        assert state["derivatives"]["funding_rate_per_8h_pct"] is None
        assert state["order_flow"]["last_5m"] is None
        assert state["order_book"]["available"] is False
        assert meta["testnet_price"] is None
        assert meta["mainnet_spread_bp"] > 0
        feed.stop()
    asyncio.run(run())


def test_poll_refuses_a_reconnected_terminal_with_a_different_account():
    async def run():
        store, client = MarketStore(["EURUSD.pro"]), FeedClient()
        feed = Mt5Feed(store, client)
        await feed.warmup()
        client.login = "Broker-Demo:43"
        client.calls.clear()
        with pytest.raises(PermissionError, match="identity"):
            await feed.poll_once()
        assert client.calls == [("account", {})]
        assert not store.ws_connected
        assert store.context["broker_account"]["account_id"] == "Broker-Demo:42"

    asyncio.run(run())


def test_every_symbols_quote_is_refreshed_after_the_bar_reads(monkeypatch):
    """A quote polled only at the start of a long cycle ages out before the next one.

    The engine refuses to decide on a broker quote older than 30 s. In production the
    watchlist cycle reached ~29 s for the first-polled symbols, so one slow call
    blocked the model with ``stale_quote`` (13 552 blocks in 20 days). Quotes must be
    refreshed at the end of the cycle too, so no symbol waits a whole cycle."""
    class SlowBridge(FeedClient):
        delay = 0.2
        elapsed = 0.0

        async def call(self, name, args=None):
            self.elapsed += self.delay
            await asyncio.sleep(0)
            return await super().call(name, args)

    async def run():
        symbols = [f"TEST{i}" for i in range(30)]
        store, client = MarketStore(symbols), SlowBridge()
        client.now = 1_800_000_000
        monkeypatch.setattr("ctb.market.mt5.time.time", lambda: client.now + 1 + client.elapsed)
        feed = Mt5Feed(store, client)
        await feed.warmup()
        client.now += 60          # a new minute: the cycle reads bars for every symbol
        client.calls.clear()
        await feed.poll_once()
        await asyncio.gather(*feed._callbacks, return_exceptions=True)
        last_bar = max(i for i, (name, _) in enumerate(client.calls) if name == "candles")
        for symbol in symbols:
            quotes = [i for i, (name, args) in enumerate(client.calls)
                      if name == "quote" and args["symbol"] == symbol]
            assert quotes, f"{symbol} was never quoted"
            assert max(quotes) > last_bar, f"{symbol} waited a whole cycle for its quote"
        feed.stop()

    asyncio.run(run())


def test_mt5_settings_ignore_legacy_venue_symbols_and_resume_flags(monkeypatch):
    monkeypatch.setenv("CTB_VENUE", "demo")
    monkeypatch.setenv("CTB_SYMBOLS", "BTCUSDT")
    monkeypatch.setenv("CTB_TRADING_ENABLED", "1")
    monkeypatch.setenv("CTB_MT5_SYMBOLS", "EURUSD.pro,GOLD.pro")
    s = load_settings()
    assert s.venue == "mt5"
    assert s.symbols == ["EURUSD.pro", "GOLD.pro"]
    assert not s.trading_enabled
    assert not s.mt5_allow_trading


def test_source_filters_exclude_historical_other_brokers(tmp_path):
    db = DB(tmp_path / "source.db")
    for market_id in (None, "mt5:A", "mt5:B"):
        db.insert("decisions", {"ts": 1, "symbol": "EURUSD.pro", "market_id": market_id,
                                "qset_version": "perp-v2.0", "model_id": "typesafe/jev-1.14",
                                "model_provider": "openrouter", "parsed_json": {"direction": {"p": .5}},
                                "request_bytes": 100, "label_json": {}})
    assert metrics.compute(db, market_id="mt5:A")["ops"]["requests"] == 1
    assert len(validation.load(db, market_id="mt5:A")) == 1
    c = Calibrator(db, market_fn=lambda: "mt5:B")
    c.refit()
    assert len(c.labelled()) == 1


def test_mt5_labeler_never_fetches_foreign_history_or_news(tmp_path):
    db = DB(tmp_path / "labels.db")
    for market_id in (None, "mt5:A", "mt5:B"):
        db.insert("decisions", {"ts": time.time()-500, "symbol": "EURUSD.pro", "market_id": market_id,
                                "price": 1.1, "sl_bp": 10, "tp_bp": 15, "horizon_min": 1})
    seen = []
    async def fetcher(symbol, start_ms, end_ms):
        seen.append(symbol)
        return []  # market gap is unknown, not success
    asyncio.run(Labeler(db, None, lambda *args: None, fetcher=fetcher, market_id="mt5:A").run_once())
    assert seen == ["EURUSD.pro"]
    assert db.one("SELECT COUNT(*) n FROM decisions WHERE labeled_at IS NOT NULL")["n"] == 0


def test_mt5_costs_use_broker_spread_and_do_not_learn_foreign_costs(tmp_path):
    from ctb.costs import CostModel
    db = DB(tmp_path / "costs.db")
    for _ in range(10):
        db.insert("trades", {"symbol": "EURUSD.pro", "side": "long", "status": "closed", "market_id": "other",
                             "entry_mode": "taker", "entry_slip_bp": 999})
    s = Settings(venue="mt5", market_id="mt5:A", mt5_commission_bp=None)
    costs = CostModel(s, db)
    costs.quote_fn = lambda symbol: {"bid1Price": 1.1, "ask1Price": 1.1002}
    result = costs.outcome_costs(symbol="EURUSD.pro")
    assert result["spread_bp"] > 1
    assert result["commission_known"] is False
    assert result["commission_bp"] is None
    assert costs.measured["entry_slip_bp"] is None


def test_exploration_cannot_bypass_stale_quote_or_unknown_commission():
    from ctb.policy import decide
    from test_v3 import _meta, _parsed
    settings = Settings(exploration_mode=True)
    for extra, expected in [({"quote_stale": True}, "stale"),
                            ({"costs": {"reference_bp": 2, "entry_bp": 1, "target_bp": 2,
                                        "stop_bp": 2, "time_bp": 2, "commission_known": False}}, "commission")]:
        result = decide(_parsed(.8, .1, .1, .8), _meta(**extra), settings, has_position=False)
        assert result.action == "flat"
        assert any(expected in reason for reason in result.gate_kinds["hard"])


def test_incomplete_horizon_and_session_crossing_windows_remain_unknown():
    from ctb.evaluation.labeler import label_decision
    from ctb.features import base_rates
    from ctb.market.store import Bar
    decision = {"ts": 0, "horizon_min": 120, "price": 1.1, "sl_bp": 20, "tp_bp": 30}
    bars = [(i*60000, 1.1, 1.101, 1.099, 1.1) for i in range(108)]
    assert label_decision(decision, bars) is None
    complete = [(i*60000, 1.1, 1.101, 1.099, 1.1) for i in range(120)]
    assert label_decision(decision, complete) is not None
    # Missing interior candles are not repaired by duplicates or a later session.
    assert label_decision(decision, complete[:60] + complete[61:]) is None
    sample = [Bar(t=i*60000 if i < 2 else i*60000+48*3600000,
                  o=1.1, h=1.101, l=1.099, c=1.1, v=100, turnover=None) for i in range(5)]
    result = base_rates(sample, 2, 20, 30, min_windows=1)
    assert result is None  # both candidate windows cross the closure


def test_delayed_historical_bar_does_not_trigger_live_callback(monkeypatch):
    async def run():
        store, client = MarketStore(["EURUSD.pro"]), FeedClient()
        wall = client.now+1
        monkeypatch.setattr("ctb.market.mt5.time.time", lambda: wall)
        client.now -= 10*60
        feed = Mt5Feed(store, client)
        seen = []
        async def callback(*args): seen.append(args)
        feed.on_bar_close.append(callback)
        await feed.warmup()
        client.now += 5*60  # history newly delivered, but its latest close ended five minutes ago
        await feed._bars("EURUSD.pro", "1")
        await asyncio.sleep(0)
        assert seen == []
    asyncio.run(run())
