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
        elif (manifest or {}).get("model") not in (None, self.provider.tariff.model):
            blockers.append("model_manifest_mismatch")
        notes = list(dataset.warnings)
        if (manifest or {}).get("policy_version") and not manifest.get("calendar"):
            notes.append("No historical calendar for this symbol and period. Jev predictions can be scored, but entries remain vetoed.")
        if (manifest or {}).get("policy_version") and manifest.get("profile", {}).get("mt5_commission_bp") is None:
            notes.append("Broker commission unknown. Simulated entries remain vetoed.")
        info = self.journal.save_preview(dataset, bound, manifest=manifest)
        return {**info, "launchable": not blockers, "blockers": blockers,
                "digest": dataset.digest, "symbol": request.symbol, "timeframe": request.timeframe,
                "start_ms": request.period.start_ms, "end_ms": request.period.end_ms,
                "coverage_from_ms": dataset.candidates[0] if dataset.candidates else None,
                "coverage_to_ms": dataset.candidates[-1] if dataset.candidates else None,
                "unknown_ranges": dataset.unknown_ranges, "warnings": notes, "timezone": dataset.timezone,
                "warmup_start_ms": dataset.warmup_start_ms, "tail_end_ms": dataset.tail_end_ms,
                "estimate_max_microusd": bound * info["calls"] if bound is not None else None,
                "max_calls": self.max_calls, "max_cost_microusd": self.max_cost_microusd}

    def _require_provider(self, bound, manifest):
        if self.provider is None or bound is None or self.provider.tariff.max_microusd != bound:
            raise JobError("price_unavailable")
        if not self.provider.available or self.worker is None:
            raise JobError("provider_unavailable")
        if manifest.get("model") not in (None, self.provider.tariff.model):
            raise JobError("model_manifest_mismatch")

    async def launch(self, preview_id: str, key: str, budget: Budget):
        if budget.max_calls > self.max_calls or budget.max_cost_microusd > self.max_cost_microusd:
            raise JobError("server_budget_limit")
        dataset, manifest, bound = self.journal.preview(preview_id)
        self._require_provider(bound, manifest)
        if not dataset.candidates:
            raise JobError("insufficient_history")
        run = self.journal.admit(preview_id, key, budget)
        if run["status"] == "running":
            self._schedule(run)
        return self.describe(run)

    def describe(self, run):
        summary, manifest = self.journal.summary(run["preview_id"])
        candidates = summary.pop("candidates")
        # Full calendar snapshots are never needed by a progress poll.
        public = {k: v for k, v in manifest.items() if k != "calendar"}
        return {**run, **summary, "total": len(candidates), "manifest": public,
                "last_at_ms": candidates[run["processed"] - 1] if run["processed"] else None}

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
        _, manifest, bound = self.journal.preview(run["preview_id"])
        self._require_provider(bound, manifest)
        run = self.journal.resume(ident)
        self._schedule(run)
        return self.describe(run)

    async def close(self):
        if self.task is not None and not self.task.done():
            self.task.cancel()
            await asyncio.gather(self.task, return_exceptions=True)
        self.journal.close()
