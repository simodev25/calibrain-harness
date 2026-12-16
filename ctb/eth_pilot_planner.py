"""Turn the validated clone's placements into gate-armed intents for the ETH pilot.

The planner mirrors the engine's decision logic over *closed* M1 rows and the
ticks the pilot has actually received. It never re-decides geometry: it exposes
the engine's own ``place_stop`` events, unscaled back to the symbol, as intents
the entry gate can arm. No broker client here, and no order can be sent from it.
"""
from __future__ import annotations

from dataclasses import replace

from .backtest import scraper_gold as base
from .backtest.scraper_gold import engine_module
from .eth_pilot_signal import Intent, Quote
from .instrument import volume_for
from .scraper_gold_driver import _PARAM_KEYS, _decision_slot_second


class PilotPlanner:
    """One planner per pilot session; it remembers which placements it already armed."""

    def __init__(self, *, model, symbol, params, session_time, factor, start_s,
                 engine=None, sizer=volume_for):
        self.model, self.symbol = model, symbol
        self.params, self.session_time = params, session_time
        self.factor, self.start_s = factor, start_s
        self.engine = engine or engine_module()
        self.sizer = sizer
        self.seen: set[tuple[int, int]] = set()
        self.last_live_slot = start_s - 1

    def live_intents(self, rows, ticks, quote: Quote) -> list[Intent]:
        """Publish a just-closed decision once, without replaying a crossing."""
        minute_ms = quote.ms - quote.ms % 60_000
        slot = minute_ms // 1000 - 60
        if (quote.ms - minute_ms > 15_000 or slot <= self.last_live_slot or slot < self.start_s
                or slot not in rows or _decision_slot_second(slot * 1000, self.session_time) is None):
            return []
        prior = [(b / 100, a / 100) for ms, b, a in ticks if slot * 1000 <= ms < quote.ms]
        if not any(slot * 1000 <= ms < minute_ms for ms, _, _ in ticks):
            return []
        intents = self.intents(rows, ticks, quote.ms // 1000)
        self.last_live_slot = slot
        prior.append((quote.bid, quote.ask))
        return [
            replace(intent, armed_ms=quote.ms)
            for intent in intents
            if slot <= intent.armed_ms // 1000 < slot + 60
            and all(ask < intent.level if intent.side == 1 else bid > intent.level for bid, ask in prior)
        ]

    def _replayable(self, rows, ticks):
        """Drop ticks whose decision minute has no closed M1 row.

        The engine refuses an observed decision slot with no matching minute, so a
        single broker gap (a missing M1 bar) would otherwise poison every later
        replay for as long as the tick stays buffered. The Gold route defers the
        whole window; the pilot just excludes the unusable minute."""
        closed = set(rows)
        return [tick for tick in ticks
                if (slot := _decision_slot_second(tick[0], self.session_time)) is None or slot in closed]

    def intents(self, rows, ticks, now_s: int) -> list[Intent]:
        """New armable intents from the engine's placements; native prices, never scaled.

        ``ticks`` are native integer-cent quotes ``(ms, bid, ask)`` received so
        far; they are scaled for the engine and the resulting level/risk are
        unscaled back to the symbol before they reach the gate.
        """
        if self.engine is None:
            raise RuntimeError("scraper_clone_engine_unavailable")
        overrides = {k: self.params.get(k, default) for k, default in _PARAM_KEYS.items()}
        ticks = self._replayable(rows, ticks)
        scaled_ticks = [(ms, round(bid * self.factor), round(ask * self.factor))
                        for ms, bid, ask in ticks]
        trace, _ = self.engine.replay(
            base.scaled_rows(rows, self.factor), start=self.start_s, end=now_s, details=True,
            observed_ticks=scaled_ticks, session_time=self.session_time, **overrides)
        scale = 100 * self.factor
        out: list[Intent] = []
        for event in trace:
            if event[1] != "place_stop":
                continue
            t, ref = event[0], event[2]
            if (t, ref) in self.seen:
                continue
            self.seen.add((t, ref))
            _, _, _, price, lot, _engine_name, side, sl, _tp, *_ = event
            out.append(Intent(ref=f"{self.model}:{t}:{ref}", armed_ms=t * 1000,
                              side=1 if side == "buy" else -1,
                              level=price / scale, risk=abs(price - sl) / scale,
                              volume=self.sizer(self.symbol, lot, self.factor)))
        return out
