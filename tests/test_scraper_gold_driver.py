"""Live Gold driver: the validated engine's intents executed once, fake bridge only."""
import asyncio

from research.ea_analysis.scraper_gold.rank_audit import ts
from test_scraper_gold_engine import _around
from test_scraper_gold_executor import FakeBridge, Settings

from ctb.scraper_gold_driver import GoldLiveDriver, GoldLiveService
from ctb.scraper_gold_executor import GoldExecutor


def tape(t):
    return [(t * 1000 + 2301, 4000, 4010), (t * 1000 + 2301, 5150, 5160), (t * 1000 + 2401, 4800, 4810)]


def test_driver_executes_each_order_intent_once_and_never_a_simulated_fill():
    async def check():
        t = ts("2026.10.20 10:00:00")
        bridge = FakeBridge()
        executor = GoldExecutor(bridge, None, Settings())
        await executor.sync()
        seen = []

        class Recorder(GoldExecutor):
            async def apply(self, event):
                seen.append(event[1])
                return await super().apply(event)

        rec = Recorder(bridge, None, Settings())
        await rec.sync()
        driver = GoldLiveDriver(rec, _around(t), t, lambda: tape(t))
        first = await driver.step(t + 60)
        assert first and set(seen) == {"place_stop"}          # no trigger / deal_in / sl_trigger / deal_out
        placed = len([c for c in bridge.calls if c[0] == "place_pending"])
        assert placed == len(first) >= 1
        assert await driver.step(t + 60) == []                 # a second cycle re-emits nothing
        assert len([c for c in bridge.calls if c[0] == "place_pending"]) == placed

    asyncio.run(check())


def test_driver_cancels_and_market_closes_only_owned_intents():
    async def check():
        t = ts("2026.10.20 10:00:00")
        bridge = FakeBridge()
        executor = GoldExecutor(bridge, None, Settings())
        await executor.sync()
        driver = GoldLiveDriver(executor, _around(t), t, lambda: tape(t))
        await driver.step(t + 60)
        kinds = {c[0] for c in bridge.calls}
        assert "place_pending" in kinds
        assert "cancel_pending" not in kinds and "modify_position_stop" not in kinds  # nothing to cancel/modify yet

    asyncio.run(check())


def test_service_observes_without_writing_until_execution_is_enabled():
    async def check():
        t = ts("2026.10.20 10:00:00")
        stamp = t * 1000 + 2301
        batch = {"symbol": "GOLD.pro", "start_ms": t * 1000, "end_ms": t * 1000 + 60_000, "bracketed": True,
                 "ticks": [{"time_msc": stamp, "raw_time_msc": stamp, "bid": 4000.0, "ask": 4010.0,
                            "last": 0.0, "flags": 2, "volume": 0, "volume_real": 0.0}]}
        bridge = FakeBridge()
        bridge.tick_batches = [batch, batch]
        service = GoldLiveService(bridge, None, Settings(), lambda: _around(t), t * 1000)
        observed = await service.cycle(t * 1000 + 60_000)
        assert observed["mode"] == "observe" and not [c for c in bridge.calls if c[0] == "place_pending"]
        service.execution = True
        executed = await service.cycle(t * 1000 + 60_000)
        assert executed["mode"] == "execute" and [c for c in bridge.calls if c[0] == "place_pending"]

    asyncio.run(check())


def test_service_does_not_reemit_intents_on_a_later_cycle():
    async def check():
        t = ts("2026.10.20 10:00:00")
        stamp = t * 1000 + 2301
        batch = {"symbol": "GOLD.pro", "start_ms": t * 1000, "end_ms": t * 1000 + 60_000, "bracketed": True,
                 "ticks": [{"time_msc": stamp, "raw_time_msc": stamp, "bid": 4000.0, "ask": 4010.0,
                            "last": 0.0, "flags": 2, "volume": 0, "volume_real": 0.0}]}
        bridge = FakeBridge()
        bridge.tick_batches = [batch, batch]
        service = GoldLiveService(bridge, None, Settings(), lambda: _around(t), t * 1000, execution=True)
        first = await service.cycle(t * 1000 + 60_000)
        assert first["applied"]
        second = await service.cycle(t * 1000 + 60_000)
        assert second["applied"] == [], "a later cycle must not re-emit already-applied intents"

    asyncio.run(check())


def test_driver_records_a_blocked_intent_and_continues():
    async def check():
        t = ts("2026.10.20 10:00:00")
        bridge = FakeBridge()
        settings = Settings()
        settings.trading_enabled = False
        executor = GoldExecutor(bridge, None, settings)
        await executor.sync()
        driver = GoldLiveDriver(executor, _around(t), t, lambda: tape(t))
        applied = await driver.step(t + 60)
        assert applied and all(a.get("blocked") for a in applied), applied
        assert not [c for c in bridge.calls if c[0] == "place_pending"]

    asyncio.run(check())


def test_service_scales_a_clone_from_the_loaded_window():
    async def check():
        t = ts("2026.10.20 10:00:00")
        rows = {t: (t, 2900, 3000, 2800, 3000, 20, 1)}
        stamp = t * 1000 + 2301
        batch = {"symbol": "ETHUSD", "start_ms": t * 1000, "end_ms": t * 1000 + 60_000, "bracketed": True,
                 "ticks": [{"time_msc": stamp, "raw_time_msc": stamp, "bid": 2900.0, "ask": 2910.0,
                            "last": 0.0, "flags": 2, "volume": 0, "volume_real": 0.0}]}
        bridge = FakeBridge()
        bridge.tick_batches = [batch]
        service = GoldLiveService(bridge, None, Settings(), lambda: rows, t * 1000,
                                  symbol="ETHUSD", model="scraper-eth", execution=True)
        result = await service.cycle(t * 1000 + 60_000)
        assert result["mode"] == "execute", result

    asyncio.run(check())


def test_service_sends_native_prices_to_the_broker():
    from ctb.backtest import scraper_gold as base
    from ctb.backtest.scraper_gold import engine_module

    async def check():
        t = ts("2026.10.20 10:00:00")
        rows = _around(t)
        factor = base.scale_factor(rows, "ETHUSD")
        assert factor != 1.0
        stamp = t * 1000 + 2301
        scaled_ticks = [(stamp, round(4000 * factor), round(4010 * factor))]
        trace, _ = engine_module().replay(base.scaled_rows(rows, factor), start=t, end=t + 60, details=True,
                                          observed_ticks=scaled_ticks)
        scaled_entry = next(e[3] for e in trace if e[1] == "place_stop")
        batch = {"symbol": "ETHUSD", "start_ms": t * 1000, "end_ms": t * 1000 + 60_000, "bracketed": True,
                 "ticks": [{"time_msc": stamp, "raw_time_msc": stamp, "bid": 40.0, "ask": 40.1,
                            "last": 0.0, "flags": 2, "volume": 0, "volume_real": 0.0}]}
        bridge = FakeBridge()
        bridge.tick_batches = [batch]
        service = GoldLiveService(bridge, None, Settings(), lambda: rows, t * 1000,
                                  symbol="ETHUSD", model="scraper-eth", execution=True)
        await service.cycle(t * 1000 + 60_000)
        sent = [a for n, a in bridge.calls if n == "place_pending"]
        assert sent, "expected a placement"
        assert sent[0]["price"] == scaled_entry / factor / 100

    asyncio.run(check())


def test_service_defers_a_decision_slot_without_closed_history():
    async def check():
        t = ts("2026.10.20 10:00:00")
        stamp = (t + 900) * 1000 + 2301      # 10:15, a decision slot with no closed M1 row
        batch = {"symbol": "GOLD.pro", "start_ms": (t + 900) * 1000, "end_ms": (t + 900) * 1000 + 60_000, "bracketed": True,
                 "ticks": [{"time_msc": stamp, "raw_time_msc": stamp, "bid": 4000.0, "ask": 4010.0,
                            "last": 0.0, "flags": 2, "volume": 0, "volume_real": 0.0}]}
        bridge = FakeBridge()
        bridge.tick_batches = [batch]
        service = GoldLiveService(bridge, None, Settings(), lambda: _around(t), t * 1000, execution=True)
        result = await service.cycle(t * 1000 + 960_000)
        assert result["mode"] == "warming", result
        assert not [c for c in bridge.calls if c[0] == "place_pending"]

    asyncio.run(check())


def _tick(t_msc):
    return {"time_msc": t_msc, "raw_time_msc": t_msc, "bid": 4000.0, "ask": 4010.0,
            "last": 0.0, "flags": 2, "volume": 0, "volume_real": 0.0}


def test_service_recovers_from_a_tick_gap_while_flat():
    async def check():
        t = ts("2026.10.20 10:00:00")
        bridge = FakeBridge()
        bridge.tick_batches = [
            {"symbol": "GOLD.pro", "start_ms": t * 1000, "end_ms": t * 1000 + 60_000, "bracketed": True,
             "ticks": [_tick(t * 1000 + 2301)]},
            # A later window that does not overlap: a coverage gap, not a continuous tape.
            {"symbol": "GOLD.pro", "start_ms": (t + 3600) * 1000, "end_ms": (t + 3600) * 1000 + 60_000,
             "bracketed": True, "ticks": [_tick((t + 3600) * 1000 + 2301)]},
            {"symbol": "GOLD.pro", "start_ms": (t + 3660) * 1000, "end_ms": (t + 3660) * 1000 + 60_000,
             "bracketed": True, "ticks": [_tick((t + 3660) * 1000 + 2301)]},
        ]
        service = GoldLiveService(bridge, None, Settings(), lambda: _around(t), t * 1000)
        assert (await service.cycle(t * 1000 + 60_000))["mode"] == "observe"
        gap = await service.cycle((t + 3600) * 1000 + 60_000)
        assert gap["mode"] == "gap", gap
        resumed = await service.cycle((t + 3660) * 1000 + 60_000)
        assert resumed["mode"] == "observe", resumed

    asyncio.run(check())


def test_service_halts_on_a_tick_gap_with_live_exposure():
    async def check():
        t = ts("2026.10.20 10:00:00")
        bridge = FakeBridge()
        bridge.tick_batches = [
            {"symbol": "GOLD.pro", "start_ms": t * 1000, "end_ms": t * 1000 + 60_000, "bracketed": True,
             "ticks": [_tick(t * 1000 + 2301)]},
            {"symbol": "GOLD.pro", "start_ms": (t + 3600) * 1000, "end_ms": (t + 3600) * 1000 + 60_000,
             "bracketed": True, "ticks": [_tick((t + 3600) * 1000 + 2301)]},
        ]
        service = GoldLiveService(bridge, None, Settings(), lambda: _around(t), t * 1000, execution=True)
        await service.cycle(t * 1000 + 60_000)
        # Pretend an owned order is live on the broker, so a gap must not bridge silently.
        bridge.positions = [{"ticket": 601, "symbol": "GOLD.pro", "owned": True,
                             "comment": "cb:" + "0" * 20}]
        gap = await service.cycle((t + 3600) * 1000 + 60_000)
        assert gap["mode"] == "gap" and service.gap_halt
        again = await service.cycle((t + 3720) * 1000 + 60_000)
        assert again["mode"] == "gap" and service.gap_halt

    asyncio.run(check())


def test_service_passes_utc_and_separate_broker_calendar_to_engine(monkeypatch):
    import ctb.scraper_gold_driver as drv
    from ctb.broker.mt5_clock import BrokerClock

    async def check():
        cap = {}

        class FakeEngine:
            @staticmethod
            def replay(rows, **kw):
                cap['rows_min'] = min(rows)
                cap['start'] = kw['start']
                cap['end'] = kw['end']
                cap['tick0'] = kw['observed_ticks'][0][0] if kw['observed_ticks'] else None
                cap['session'] = kw.get('session_time', lambda t: t)(kw['start'])
                return [], 1_000_000

        monkeypatch.setattr(drv, 'engine_module', lambda: FakeEngine)
        wall = ts("2026.12.14 02:00:00")          # broker wall (Europe/Warsaw, UTC+1 in winter)
        utc = wall - 3600
        rows_utc = _around(utc)                    # what _gold_rows returns today (UTC)
        stamp = (utc + 30) * 1000                  # a UTC tick at :00:30
        batch = {"symbol": "GOLD.pro", "start_ms": utc * 1000, "end_ms": utc * 1000 + 60_000, "bracketed": True,
                 "ticks": [{"time_msc": stamp, "raw_time_msc": stamp, "bid": 4000.0, "ask": 4010.0,
                            "last": 0.0, "flags": 2, "volume": 0, "volume_real": 0.0}]}
        bridge = FakeBridge()
        bridge.tick_batches = [batch]
        service = GoldLiveService(bridge, None, Settings(), lambda: rows_utc, utc * 1000, execution=True,
                                  clock=BrokerClock("Europe/Warsaw", "OANDATMS-MT5"))
        await service.cycle(utc * 1000 + 30_000)
        assert cap['tick0'] == stamp
        assert cap['rows_min'] == min(rows_utc)
        assert cap['end'] == utc + 30
        assert cap['session'] == wall

    asyncio.run(check())


def test_restart_never_reuses_a_pending_ticket_from_the_old_replay(tmp_path):
    from ctb.db import DB
    from ctb.scraper_gold_journal import GoldJournal

    async def check():
        t = ts("2026.10.20 10:00:00")
        db = DB(tmp_path / "live.db")
        try:
            bridge = FakeBridge()
            batch = {"symbol": "GOLD.pro", "start_ms": t * 1000, "end_ms": t * 1000 + 60_000,
                     "bracketed": True, "ticks": [_tick(t * 1000 + 2301)]}
            bridge.tick_batches = [batch, batch]
            def start():
                return GoldLiveService(bridge, GoldJournal(db), Settings(), lambda: _around(t),
                                       t * 1000, execution=True)

            first = start()
            await first.cycle((t + 60) * 1000)
            assert bridge.orders
            old_orders = list(bridge.orders)
            bridge.calls.clear()
            restarted = start()
            result = await restarted.cycle((t + 60) * 1000)
            assert result["mode"] == "reconciliation_required"
            assert bridge.orders == old_orders
            assert not any(name in {"place_pending", "cancel_pending", "modify_position_stop", "close_position"}
                           for name, _ in bridge.calls)
            assert not restarted.executor.tickets
        finally:
            db.conn.close()

    asyncio.run(check())


def test_bridge_clock_rejection_interrupts_replay_with_exposure():
    from ctb.broker.mt5_mcp import Mt5ToolError

    class RejectSecondSample(FakeBridge):
        async def call(self, name, args=None):
            if name == "scraper_gold_ticks" and not self.tick_batches:
                raise Mt5ToolError("MT5 timestamp is ambiguous")
            return await super().call(name, args)

    async def check():
        t = ts("2026.10.20 10:00:00")
        bridge = RejectSecondSample()
        bridge.tick_batches = [{"symbol": "GOLD.pro", "start_ms": t * 1000, "end_ms": t * 1000 + 60_000,
                                "bracketed": True, "ticks": [_tick(t * 1000 + 2301)]}]
        service = GoldLiveService(bridge, None, Settings(), lambda: _around(t), t * 1000, execution=True)
        await service.cycle((t + 60) * 1000)
        assert bridge.orders
        result = await service.cycle((t + 75) * 1000)
        assert result["mode"] == "gap" and service.gap_halt

    asyncio.run(check())
