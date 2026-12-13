"""Live Scraper driver: replay the validated engine over accepted ticks, emit order intents.

Only the intents that touch the broker (place / cancel / modify / market_close)
are executed; the engine's simulated fills, stop/target triggers and deals are
ignored, because the broker owns real fills. It never decides by itself and
never falls back to Jev.
"""
from __future__ import annotations

from .backtest import scraper_gold as base
from .backtest.scraper_gold import engine_module
from .scraper_gold_executor import GoldExecutionBlocked, GoldExecutor
from .scraper_gold_ticks import TickSampleError, TickSampler
from .symbol_models import GOLD_MODEL, GOLD_SYMBOL

#: Engine replay overrides a model may set (gold defaults when absent).
_PARAM_KEYS = {'offsets': None, 'trailing': None, 'c_spread': 79, 'd_spread': 79, 'b_spread': 80,
               'c_sell_age': 199, 'a_age': 49, 'd_age': 234, 'a_max_pending': 6,
               'a_occupancy': 'side', 'margin_phase': 'entry', 'weekend_block': True}


class GoldLiveDriver:
    EXECUTABLE = frozenset({"place_stop", "cancel", "modify", "market_close"})

    def __init__(self, executor, rows, start_s, ticks, *, params=None, emitted=None, factor=1.0):
        self.executor, self.rows, self.start_s, self.ticks = executor, rows, start_s, ticks
        self.params = params or {}
        self.factor = factor
        # The service owns this set across cycles so an intent is emitted once, ever.
        self.emitted: set[tuple] = emitted if emitted is not None else set()

    def _native(self, event):
        """Unscale an intent's prices back to the symbol before it reaches the broker."""
        if self.factor == 1.0:
            return event
        if event[1] == 'place_stop':
            return (*event[:3], event[3] / self.factor, event[4], event[5], event[6],
                    event[7] / self.factor, event[8] / self.factor, event[9] / self.factor, event[10] / self.factor)
        if event[1] in ('cancel', 'modify', 'market_close'):
            return (*event[:3], event[3] / self.factor, *event[4:])
        return event

    async def step(self, now_s: int) -> list[dict]:
        engine = engine_module()
        if engine is None:
            raise RuntimeError("scraper_gold_engine_unavailable")
        overrides = {k: self.params.get(k, default) for k, default in _PARAM_KEYS.items()}
        trace, _ = engine.replay(self.rows, start=self.start_s, end=now_s, details=True, refusals=True,
                                 observed_ticks=self.ticks(), **overrides)
        applied = []
        for event in trace:
            if event[1] not in self.EXECUTABLE:
                continue
            key = (event[0], event[1], event[2])
            if key in self.emitted:
                continue
            self.emitted.add(key)
            try:
                applied.append(await self.executor.apply(self._native(event)))
            except GoldExecutionBlocked as exc:
                # A refused entry must not abort the rest of the batch.
                applied.append({"kind": event[1], "ref": event[2], "blocked": str(exc)})
        return applied


def _decision_slot_second(time_msc: int) -> int | None:
    """The minute a tick would decide on, if that minute is a Scraper decision slot."""
    t = time_msc // 1000
    floor = t - t % 60
    clock = floor % 86400
    if clock != 0 and (clock % 900 == 0 or clock == 300):
        return floor
    return None


class GoldLiveService:
    """Own the tick cursor and the executor for one Scraper-routed symbol.

    Observation is always on; broker writes happen only when ``execution`` is
    True and the executor's own gates allow them. Prices and ticks are scaled to
    the model's reference volatility (gold stays 1.0) so the geometry is right.
    """

    def __init__(self, mcp, journal, settings, rows_fn, start_ms, *, symbol=GOLD_SYMBOL, model=GOLD_MODEL,
                 params=None, halted=lambda: False, execution=False):
        self.mcp, self.rows_fn, self.start_ms = mcp, rows_fn, start_ms
        self.execution, self.halted, self.symbol, self.model = execution, halted, symbol, model
        self.params = params
        self.factor: float | None = None
        self.emitted: set[tuple] = set()
        self.sampler = TickSampler(symbol)
        self.executor = GoldExecutor(mcp, journal, settings, symbol=symbol, model=model, halted=halted,
                                     factor=lambda: self.factor or 1.0)
        self.ticks: list[tuple[int, int, int]] = []
        self.last_mode: str | None = None
        self.gap_halt = False

    async def _reconcile_clear(self) -> bool:
        """True when the broker shows no owned exposure, so a fresh window cannot duplicate."""
        if not self.executor.synced:
            try:
                await self.executor.sync()
            except Exception:  # noqa: BLE001
                return False
        return not self.executor.tickets

    def _restart_window(self, now_ms: int) -> None:
        self.sampler.reset()
        self.ticks.clear()
        self.start_ms = now_ms
        self.factor = None

    async def cycle(self, now_ms: int) -> dict:
        # A lost tick window is never bridged silently. Recover only while flat; with
        # live exposure, halt and wait for reconciliation before replaying again.
        if self.gap_halt and await self._reconcile_clear():
            self.gap_halt = False
            self._restart_window(now_ms)
        if self.gap_halt:
            return {"mode": "gap", "ticks": len(self.ticks)}
        # End 10 s in the past: a live window ending at "now" can never be
        # bracketed by a later quote, and the bridge refuses unbracketed samples.
        batch = await self.mcp.call("scraper_gold_ticks",
                                    {"symbol": self.symbol, "start_ms": now_ms - 70_000, "end_ms": now_ms - 10_000})
        if not isinstance(batch, dict) or batch.get("bracketed") is not True:
            self.last_mode = "closed"
            return {"mode": "closed", "ticks": len(self.ticks)}  # no live quote (market closed)
        try:
            new = self.sampler.accept(batch)
        except TickSampleError as exc:
            self.last_mode = "gap"
            if self.execution and not await self._reconcile_clear():
                self.gap_halt = True          # live exposure: do not replay across a gap
                return {"mode": "gap", "ticks": len(self.ticks), "reason": str(exc)}
            self._restart_window(now_ms)
            return {"mode": "gap", "ticks": 0, "reason": str(exc)}
        for tick in new:
            self.ticks.append((tick.time_msc, round(tick.bid * 100), round(tick.ask * 100)))
        if not self.execution:
            self.last_mode = "observe"
            return {"mode": "observe", "ticks": len(self.ticks)}
        if not self.executor.synced:
            await self.executor.sync()
        rows = self.rows_fn()
        if self.factor is None:
            # Reference the whole loaded window (the fixed 45-day warm-up), not an empty
            # slice before the first row, which failed for every non-gold clone.
            self.factor = base.scale_factor(rows, self.symbol)
        scaled = base.scaled_rows(rows, self.factor)
        ticks = [(t, round(b * self.factor), round(a * self.factor)) for t, b, a in self.ticks]
        # Never replay a decision slot whose minute is not yet a closed candle in rows:
        # an open bar has no matching M1 history, so the engine would refuse the whole
        # batch. Defer until the bar closes rather than acting on an open bar.
        pending_slots = {slot for slot in (_decision_slot_second(t) for t, _, _ in ticks) if slot is not None}
        missing = sorted(slot for slot in pending_slots if slot not in rows)
        if missing:
            self.last_mode = "warming"
            return {"mode": "warming", "ticks": len(self.ticks), "missing": missing[:4]}
        driver = GoldLiveDriver(self.executor, scaled, self.start_ms // 1000, lambda: ticks,
                                params=self.params, emitted=self.emitted, factor=self.factor)
        return {"mode": "execute", "ticks": len(self.ticks), "applied": await driver.step(now_ms // 1000)}
