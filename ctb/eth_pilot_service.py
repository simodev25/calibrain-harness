"""ETHUSD demo pilot: one confirmed signal becomes one protected market order.

This is the only place in the pilot that can write to the broker. It is kept
apart from Jev's executor and from Scraper Gold's route: its own scope, its own
request ids, and a market order that carries its native stop and a far backup
target so the portfolio protection checks stay untouched. It never retries an
uncertain submission and never adopts a position it did not submit.
"""
from __future__ import annotations

from collections import Counter

from .eth_pilot_execution import EthPilotExecutor
from .eth_pilot_signal import Quote


class EthPilotService:
    """One pilot loop: fresh quotes -> gate -> (confirmed) protected order."""

    SUBMIT_MAX_AGE_MS = 2_000

    def __init__(self, mcp, journal, settings, *, gate, planner, rows_fn, symbol="ETHUSD",
                 model="scraper-eth", execution=False, executor=None, clock_ms=None, shadow=None,
                 halted=lambda: False):
        self.mcp, self.s, self.gate, self.planner, self.rows_fn = mcp, settings, gate, planner, rows_fn
        self.symbol, self.model, self.execution = symbol, model, execution
        self.executor = executor or EthPilotExecutor(mcp, journal, settings, symbol=symbol, model=model, halted=halted)
        self.ticks: list[tuple[int, int, int]] = []
        self.last_mode: str | None = None
        self.journal = journal
        self.clock_ms = clock_ms
        self.shadow = shadow
        self.reconcile_at = 0
        self.report_at = None
        self.counts = Counter()

    def _record(self, kind: str, detail: str) -> None:
        self.counts[kind] += 1
        if self.journal and hasattr(self.journal, "note"):
            self.journal.note(self.executor.scope, kind, detail)

    async def cycle(self, now_ms: int) -> dict:
        if not self.execution and self.shadow is None:
            self.last_mode = "observe"
            return {"mode": "observe"}
        if self.execution and now_ms >= self.reconcile_at:
            self.reconcile_at = now_ms + 5000
            for event in await self.executor.reconcile(now_ms):
                self._record("reconcile", repr(event))
        if self.execution and (self.report_at is None or now_ms >= self.report_at):
            self.report_at = now_ms + 300_000
            block = self.executor.blocker()
            self._record("heartbeat", f"ticks={len(self.ticks)} counts={dict(self.counts)} blocker={block}")
            self.counts.clear()
        quote = await self.mcp.call("quote", {"symbol": self.symbol})
        now_ms = self.clock_ms() if self.clock_ms else now_ms
        q = Quote(int(quote["time_ms"]), float(quote["bid"]), float(quote["ask"]))
        if quote.get("stale") or not 0 <= now_ms - q.ms <= self.gate.QUOTE_STALE_MS:
            self.counts["quote_stale_poll"] += 1
            self.last_mode = "data_unavailable"
            return {"mode": "data_unavailable", "reason": "stale quote"}
        if q.ms <= self.gate.watermark:
            return {"mode": self.last_mode or "warming"}
        gap = q.ms - self.gate.watermark > self.gate.GAP_MS
        if gap:
            self.ticks.clear()
        self.ticks.append((q.ms, round(q.bid * 100), round(q.ask * 100)))
        # Keep the buffer bounded: the engine only needs the ticks since the
        # last decision slot, and an unbounded list would slow every replay.
        if len(self.ticks) > 20_000:
            floor = q.ms - 2 * 3_600_000
            self.ticks = [tick for tick in self.ticks if tick[0] >= floor]
        # Arm any new clone placement before consuming the quote, so a level is
        # never armed retroactively from a price that already crossed it.
        rows = self.rows_fn()
        pivot = [] if gap else self.planner.live_intents(rows, self.ticks, q)
        shadow_events, shadow_error = [], None
        if self.shadow is not None:
            try:
                shadow_events = self.shadow.on_quote(rows, q, now_ms, pivot, gap=gap)
                if self.journal and shadow_events:
                    self.journal.record_shadow(shadow_events)
            except Exception as exc:
                shadow_error = repr(exc)
        if not self.execution:
            self.gate.on_quote(q, now_ms)  # advance the feed cursor without arming the execution gate
            self.last_mode = "shadow"
            return {"mode": "shadow", "shadow": shadow_events, "shadow_error": shadow_error}
        for intent in pivot:
            if not self.gate.arm(intent):
                self._record("arm_rejected", intent.ref)
            else:
                self._record("armed", intent.ref)
        confirmed_before = set(self.gate.confirmed)
        gap_refs = list(self.gate.armed) if gap else ()
        decisions = self.gate.on_quote(q, now_ms)
        for ref in gap_refs:
            self._record("unmeasured_signal", ref)
        for ref in self.gate.confirmed.keys() - confirmed_before:
            self._record("confirmed", f"{ref} time_ms={self.gate.confirmed[ref]}")
        applied = []
        for decision in decisions:
            if decision.kind != "ready":
                self._record(decision.kind, getattr(decision.intent, "ref", ""))
                continue
            now_ms = self.clock_ms() if self.clock_ms else now_ms
            if (not 0 <= now_ms - decision.confirmed_at_ms <= self.SUBMIT_MAX_AGE_MS
                    or not 0 <= now_ms - q.ms <= self.gate.QUOTE_STALE_MS):
                self._record("stale_dropped", decision.intent.ref)
                continue
            intent = decision.intent
            outcome = await self.executor.submit(intent, confirmed_ms=decision.confirmed_at_ms,
                                                 quote_ms=q.ms, at_ms=now_ms)
            details = f"{intent.ref} {outcome.get('reason') or ''}".rstrip()
            self._record(outcome["status"], details)
            applied.append(outcome)
        self.last_mode = "execute"
        return {"mode": "execute", "ticks": len(self.ticks), "applied": applied,
                "shadow": shadow_events, "shadow_error": shadow_error}
