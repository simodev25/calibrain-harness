"""Backtest job orchestration; HTTP and trading engine are not worker dependencies."""
from __future__ import annotations

import asyncio

from .journal import BacktestJournal, Budget, JobError
from .provider import CallOutcome, JevProvider


class BacktestService:
    def __init__(self, journal: BacktestJournal, importer, provider: JevProvider | None, *,
                 worker=None, max_calls=10_000, max_cost_microusd=10_000_000,
                 live_busy=lambda: False, delay_s=1.0):
        self.journal, self.importer, self.provider = journal, importer, provider
        self.worker, self.task = worker, None
        self.max_calls, self.max_cost_microusd = max_calls, max_cost_microusd
        self.live_busy, self.delay_s = live_busy, delay_s
        self.preview_lock = asyncio.Lock()

    async def preview(self, request, *, manifest=None):
        async with self.preview_lock:
            dataset = await self.importer(request)
        bound = self.provider.tariff.max_microusd if self.provider is not None else None
        blockers = []
        if not dataset.candidates:
            blockers.append("insufficient_history")
        if bound is None:
            blockers.append("price_unavailable")
        elif not self.provider.available:
            blockers.append("provider_unavailable")
        info = self.journal.save_preview(dataset, bound, manifest=manifest)
        return {**info, "launchable": not blockers, "blockers": blockers,
                "digest": dataset.digest, "symbol": request.symbol, "timeframe": request.timeframe,
                "start_ms": request.period.start_ms, "end_ms": request.period.end_ms,
                "coverage_from_ms": dataset.candidates[0] if dataset.candidates else None,
                "coverage_to_ms": dataset.candidates[-1] if dataset.candidates else None,
                "unknown_ranges": dataset.unknown_ranges, "warnings": dataset.warnings, "timezone": dataset.timezone,
                "warmup_start_ms": dataset.warmup_start_ms, "tail_end_ms": dataset.tail_end_ms,
                "estimate_max_microusd": bound * info["calls"] if bound is not None else None,
                "max_calls": self.max_calls, "max_cost_microusd": self.max_cost_microusd}

    def _require_provider(self, bound):
        if self.provider is None or bound is None or self.provider.tariff.max_microusd != bound:
            raise JobError("price_unavailable")
        if not self.provider.available or self.worker is None:
            raise JobError("provider_unavailable")

    async def launch(self, preview_id: str, key: str, budget: Budget):
        if budget.max_calls > self.max_calls or budget.max_cost_microusd > self.max_cost_microusd:
            raise JobError("server_budget_limit")
        dataset, _, bound = self.journal.preview(preview_id)
        self._require_provider(bound)
        if not dataset.candidates:
            raise JobError("insufficient_history")
        run = self.journal.admit(preview_id, key, budget)
        if run["status"] == "running":
            self._schedule(run)
        return self.describe(run)

    def describe(self, run):
        dataset, manifest, _ = self.journal.preview(run["preview_id"])
        return {**run, "symbol": dataset.request.symbol, "timeframe": dataset.request.timeframe,
                "start_ms": dataset.request.period.start_ms, "end_ms": dataset.request.period.end_ms,
                "total": len(dataset.candidates), "manifest": manifest,
                "last_at_ms": dataset.candidates[run["processed"] - 1] if run["processed"] else None}

    def _schedule(self, run):
        if self.task is None or self.task.done():
            async def handle():
                try:
                    await self.worker(self, run)
                except asyncio.CancelledError:
                    self.journal.finish(run["id"], "interrupted")
                    raise
                except Exception:
                    import logging
                    logging.getLogger(__name__).exception("Backtest worker interrupted")
                    self.journal.finish(run["id"], "error")
            self.task = asyncio.create_task(handle(), name=f"backtest-{run['id']}")

    async def answer(self, ident, ordinal, payload):
        old = self.journal.call(ident, ordinal)
        if old is not None:
            saved = old["input"]
            if saved != {"state": payload.state, "questions": payload.questions}:
                raise JobError("replay_input_changed")
            return CallOutcome(**old["outcome"]) if old["outcome"] else CallOutcome("error", error="unknown_charge")
        while self.live_busy():
            if self.journal.get(ident)["status"] != "running":
                return None
            await asyncio.sleep(.2)
        bound = self.provider.tariff.max_microusd
        if not self.journal.reserve_call(ident, ordinal, bound, {"state": payload.state, "questions": payload.questions}):
            return None
        reply = await self.provider.ask(payload)
        self.journal.record_call(ident, ordinal, reply)
        if self.delay_s:
            await asyncio.sleep(self.delay_s)
        return reply

    def stop(self, ident):
        return self.describe(self.journal.stop(ident))

    async def resume(self, ident):
        run = self.journal.get(ident)
        _, _, bound = self.journal.preview(run["preview_id"])
        self._require_provider(bound)
        run = self.journal.resume(ident)
        self._schedule(run)
        return self.describe(run)

    async def close(self):
        if self.task is not None and not self.task.done():
            self.task.cancel()
            await asyncio.gather(self.task, return_exceptions=True)
        self.journal.close()
