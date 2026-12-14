"""Backtest job orchestration; HTTP and trading engine are not worker dependencies."""
from __future__ import annotations

import asyncio
from dataclasses import asdict

from .history import exit_history_minutes
from .journal import BacktestJournal, Budget, JobError
from .provider import CallOutcome, JevProvider
from .scraper_clone import CLONES, TICK_MAX_DAYS, WARMUP_DAYS, validate_m1


class BacktestService:
    def __init__(self, journal: BacktestJournal, importer, provider: JevProvider | None, *,
                 worker=None, max_calls=10_000, max_cost_microusd=10_000_000,
                 live_busy=lambda: False, delay_s=1.0, provider_for=None, import_ticks=False):
        self.journal, self.importer, self.provider = journal, importer, provider
        self.worker, self.task = worker, None
        self.max_calls, self.max_cost_microusd = max_calls, max_cost_microusd
        self.live_busy, self.delay_s = live_busy, delay_s
        self.provider_for = provider_for
        self.import_ticks = import_ticks
        self.worker_provider = None
        self.preview_lock = asyncio.Lock()

    def _provider(self, manifest):
        return self.provider_for(manifest) if self.provider_for is not None else self.provider

    async def preview(self, request, *, manifest=None):
        manifest = dict(manifest or {})
        calendar_mode = manifest.get("calendar_mode", "strict")
        provider = self._provider(manifest)
        async with self.preview_lock:
            options = ({"include_ticks": manifest.get('replay_mode') != 'events' and bool(provider and provider.available),
                        "min_tail_minutes": exit_history_minutes(request.timeframe, manifest.get("profile", {}))}
                       if self.import_ticks else {})
            if manifest.get("model") in CLONES:
                # The Scraper clones replay the same freshly imported M1 as the rest of
                # the backtest (45-day warm-up for their pivots), not the frozen tester
                # history. A short period also imports full executable ticks so the
                # replay can run on real quotes instead of the synthetic M1 tape.
                options = {**options, "m1_warmup_days": WARMUP_DAYS}
                if request.period.end_ms - request.period.start_ms <= TICK_MAX_DAYS * 86_400_000:
                    options = {**options, "full_ticks": True}
            dataset = await self.importer(request, **options)
        if calendar_mode == "disabled":
            manifest["calendar"] = []
        elif "calendar" in manifest:
            manifest["calendar"] = [row for row in manifest["calendar"]
                                    if "market_id" not in row or row["market_id"] == dataset.market_id]
        bound = provider.tariff.max_microusd if provider is not None else None
        if provider is not None:
            manifest["tariff"] = asdict(provider.tariff)
        blockers = []
        m1_coverage = None
        if manifest.get("model") in CLONES:
            try:
                m1_coverage, _ = validate_m1(dataset)
            except JobError as exc:
                blockers.append(str(exc))
        if not dataset.candidates:
            blockers.append("insufficient_history")
        if bound is None:
            blockers.append("price_unavailable")
        elif not provider.available:
            blockers.append("provider_unavailable")
        elif manifest.get("model") not in (None, provider.tariff.model):
            blockers.append("model_manifest_mismatch")
        notes = list(dataset.warnings)
        from .replay import calendar_timeline

        calendar_coverage = None
        calendar_sources = set()
        if calendar_mode != "disabled":
            calendar_coverage = dict(clear=0, blocked=0, unknown=0)
            for risk in calendar_timeline(manifest.get("calendar", ()), request.symbol, dataset.candidates):
                key = "unknown" if not risk["available"] else "blocked" if risk["blocked"] else "clear"
                calendar_coverage[key] += 1
                calendar_sources.update(risk.get("sources", ()))
            if manifest.get("policy_version") and calendar_coverage["unknown"] == len(dataset.candidates):
                notes.append("No historical calendar for this symbol and period. Model predictions can be scored, but entries remain vetoed.")
            elif manifest.get("policy_version") and calendar_coverage["unknown"]:
                notes.append("Historical calendar is partial. Entries remain vetoed at uncovered instants.")
        if (manifest or {}).get("policy_version") and manifest.get("profile", {}).get("mt5_commission_bp") is None:
            notes.append("Broker commission unknown. Simulated entries remain vetoed.")
        info = self.journal.save_preview(dataset, bound, manifest=manifest)
        return {**info, "launchable": not blockers, "blockers": blockers,
                "digest": dataset.digest, "symbol": request.symbol, "timeframe": request.timeframe, "model": manifest.get('model'),
                "start_ms": request.period.start_ms, "end_ms": request.period.end_ms,
                "calendar_mode": calendar_mode, "calendar_coverage": calendar_coverage,
                 "calendar_sources": sorted(calendar_sources),
                "coverage_from_ms": dataset.candidates[0] if dataset.candidates else None,
                "coverage_to_ms": dataset.candidates[-1] if dataset.candidates else None,
                 "unknown_ranges": dataset.unknown_ranges, "warnings": notes, "timezone": dataset.timezone,
                 "scraper_m1_coverage": m1_coverage,
                "warmup_start_ms": dataset.warmup_start_ms, "tail_end_ms": dataset.tail_end_ms,
                 "estimate_max_microusd": min(bound * min(info["calls"], self.max_calls), self.max_cost_microusd)
                 if bound is not None else None,
                "max_calls": self.max_calls, "max_cost_microusd": self.max_cost_microusd}

    def _require_provider(self, bound, manifest):
        provider = self._provider(manifest)
        if provider is None or bound is None or provider.tariff.max_microusd != bound:
            raise JobError("price_unavailable")
        if (self.provider_for is not None or "tariff" in manifest) and manifest.get("tariff") != asdict(provider.tariff):
            raise JobError("price_unavailable")
        if not provider.available or self.worker is None:
            raise JobError("provider_unavailable")
        if manifest.get("model") not in (None, provider.tariff.model):
            raise JobError("model_manifest_mismatch")
        return provider

    async def launch(self, preview_id: str, key: str, budget: Budget):
        if budget.max_calls > self.max_calls or budget.max_cost_microusd > self.max_cost_microusd:
            raise JobError("server_budget_limit")
        dataset, manifest, bound = self.journal.preview(preview_id)
        provider = self._require_provider(bound, manifest)
        self._validate_clone_archive(dataset, manifest)
        if not dataset.candidates:
            raise JobError("insufficient_history")
        run = self.journal.admit(preview_id, key, budget)
        if run["status"] == "running":
            self._schedule(run, provider)
        return self.describe(run)

    def describe(self, run):
        from .replay import display_report

        summary, manifest = self.journal.run_summary(run)
        report = None if summary.get("archive_missing") else display_report(self.journal, run, summary, manifest)
        candidates = summary.pop("candidates")
        # Full calendar snapshots are never needed by a progress poll.
        public = {k: v for k, v in manifest.items() if k != "calendar"}
        if manifest.get('replay_mode') == 'events':
            last = self.journal.steps(run['id'], cursor=run['processed'] - 2, limit=1) if run['processed'] else []
            return {**run, **summary, 'report': report, 'total': run['processed'], 'manifest': public,
                    'last_at_ms': last[0]['at_ms'] if last else None}
        return {**run, **summary, "report": report, "total": len(candidates), "manifest": public,
                "last_at_ms": candidates[min(run["processed"], len(candidates)) - 1] if candidates and run["processed"] else None}

    def _schedule(self, run, provider):
        if self.task is None or self.task.done():
            async def handle():
                self.worker_provider = provider
                try:
                    await self.worker(self, run)
                except asyncio.CancelledError:
                    self.journal.finish(run["id"], "interrupted")
                    raise
                except Exception:
                    import logging
                    logging.getLogger(__name__).exception("Backtest worker interrupted")
                    self.journal.finish(run["id"], "error")
                finally:
                    self.worker_provider = None
                    if hasattr(provider, 'close'):
                        await provider.close()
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
        provider = self.worker_provider
        bound = provider.tariff.max_microusd
        if not self.journal.reserve_call(ident, ordinal, bound, {"state": payload.state, "questions": payload.questions}):
            return None
        reply = await provider.ask(payload)
        self.journal.record_call(ident, ordinal, reply)
        if self.delay_s:
            await asyncio.sleep(self.delay_s)
        return reply

    def stop(self, ident):
        return self.describe(self.journal.stop(ident))

    async def resume(self, ident):
        run = self.journal.get(ident)
        dataset, manifest, bound = self.journal.preview(run["preview_id"])
        provider = self._require_provider(bound, manifest)
        self._validate_clone_archive(dataset, manifest)
        run = self.journal.resume(ident)
        self._schedule(run, provider)
        return self.describe(run)

    @staticmethod
    def _validate_clone_archive(dataset, manifest):
        if manifest.get("model") in CLONES:
            if manifest.get("history_source") != "broker_m1":
                raise JobError("scraper_preview_requires_refresh")
            if dataset.sealed().digest != dataset.digest:
                raise JobError("scraper_history_changed")
            validate_m1(dataset)

    async def close(self):
        if self.task is not None and not self.task.done():
            self.task.cancel()
            await asyncio.gather(self.task, return_exceptions=True)
        self.journal.close()
