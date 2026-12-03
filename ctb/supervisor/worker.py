"""Read-only scheduling and post-response validation. No broker or execution object."""
from __future__ import annotations

import asyncio
from dataclasses import asdict, dataclass
import logging
from typing import Protocol

from .context import Dossier
from .contract import PositionSnapshot, minutes_remaining, number, parse_proposal, positive, validate_proposal
from .journal import HOURLY_LIMIT

log = logging.getLogger(__name__)
SCAN_SECONDS = 5
REVIEW_SECONDS = 300
URGENT_DEADLINE_S = 15*60
URGENCY_CREDIT_S = 30*60
TIMEOUT_SECONDS = 75
MAX_WATCHED = 128
TERMINAL_GRACE_SECONDS = 10


@dataclass(frozen=True)
class SupervisorConfig:
    enabled: bool = False
    model_id: str | None = None


@dataclass(frozen=True)
class ModelReply:
    payload: object
    attempts: int
    latency_ms: float
    cost_usd: float | None


class ModelClient(Protocol):
    async def analyze(self, model_id: str, payload: dict) -> ModelReply: ...


class ModelUnavailable(Exception):
    """Stable supervisor failure codes only; never relay provider response text."""

    def __init__(self, code: str, *, latency_ms: float | None = None, cost_usd: float | None = None):
        super().__init__(code)
        self.latency_ms, self.cost_usd = latency_ms, cost_usd


class PositionSupervisor:
    def __init__(self, *, journal, snapshots, dossier, client: ModelClient | None, scope, entry_busy,
                 observation_quotes, clock):
        self.journal, self.snapshots, self.dossier, self.client = journal, snapshots, dossier, client
        self.scope, self.entry_busy, self.observation_quotes, self.clock = scope, entry_busy, observation_quotes, clock
        self.config = SupervisorConfig()
        self._market = None
        self._generation = 0
        self._stopped = False
        self._task: asyncio.Task | None = None
        self._observed: dict[int, tuple[tuple, object]] = {}
        self._current: dict[int, tuple[int, Dossier]] = {}
        self._watched: dict[int, PositionSnapshot] = {}
        self._quote_mark: dict[int, tuple[float, float]] = {}
        self._pruned_at = float("-inf")

    def _invalidate(self) -> None:
        self._generation += 1
        self._current.clear()

    def configure(self, config: SupervisorConfig) -> None:
        if config != self.config:
            self._invalidate()
            self.config = config
            if not config.enabled:
                self._watched.clear()
                self._quote_mark.clear()

    def _positions(self, now: float) -> list[PositionSnapshot]:
        market = self.scope(now)
        if market != self._market:
            if market is not None:
                stale = [k for k, p in self._watched.items() if p.market_id != market]
                for k in stale:
                    self._watched.pop(k)
                    self._quote_mark.pop(k, None)
            self._market = market
            self._invalidate()
        positions = [p for p in self.snapshots(now) if p.market_id == market and p.fresh(now)] if market else []
        observed = {}
        for p in positions:
            old = self._observed.get(p.trade_id)
            fp = p.fingerprint()
            if old is not None and fp == old[0]:
                observed[p.trade_id] = old
            else:
                observed[p.trade_id] = (fp, object())
                self._current.pop(p.trade_id, None)
        for trade_id in self._observed.keys()-observed.keys():
            self._current.pop(trade_id, None)
        self._observed = observed
        return positions

    async def _sample(self, positions: list[PositionSnapshot], now: float) -> None:
        for p in positions:
            self._watched[p.trade_id] = p
        for trade_id in list(self._watched):
            if self._watched[trade_id].deadline_ts+TERMINAL_GRACE_SECONDS < now or len(self._watched) > MAX_WATCHED:
                self._watched.pop(trade_id)
                self._quote_mark.pop(trade_id, None)
        samples = []
        marks = {}
        terminal = set()
        for trade_id, p in self._watched.items():
            if self._market != p.market_id:
                continue
            value = self.observation_quotes(p, now)
            if value is None:
                continue
            qt, bid, ask = value
            prev_observation, prev_quote = self._quote_mark.get(trade_id, (float("-inf"), float("-inf")))
            if now-prev_observation < SCAN_SECONDS or qt <= prev_quote:
                continue
            samples.append(dict(market_id=p.market_id, trade_id=trade_id, observed_at=now, quote_ts=qt, bid=bid, ask=ask))
            marks[trade_id] = (now, qt)
            if qt >= p.deadline_ts:
                terminal.add(trade_id)
        if samples or now-self._pruned_at >= 3600:
            await asyncio.to_thread(self.journal.append_quotes, samples, now=now)
            # Do not restore cleared markers if settings changed while writing.
            if self.config.enabled:
                self._quote_mark.update({k:v for k,v in marks.items() if k in self._watched})
                for k in terminal:
                    self._watched.pop(k, None)
                    self._quote_mark.pop(k, None)
            self._pruned_at = now

    def _review_priority(self, p: PositionSnapshot, now: float, last: dict[int, float]) -> tuple:
        # A finite credit advances urgent reviews without permanently starving quiet trades.
        sign = 1 if p.side == 'long' else -1
        mark = p.bid if sign == 1 else p.ask
        urgent = p.deadline_ts - now <= URGENT_DEADLINE_S
        if positive(p.sl) and positive(p.tp) and (p.tp-p.sl)*sign > 0:
            urgent |= (mark-p.sl)*sign <= .1 * abs(p.tp-p.sl)
        target = p.initial_tp if positive(p.initial_tp) else p.tp
        if not urgent and positive(target) and (target-p.entry)*sign > 0:
            best = self.journal.best_exit_quote(p, now)
            if positive(best):
                peak_gain = (best-p.entry)*sign
                urgent = peak_gain >= .5*(target-p.entry)*sign and (best-mark)*sign >= .5*peak_gain
        return (last.get(p.trade_id, p.opened_ts) - (URGENCY_CREDIT_S if urgent else 0), p.opened_ts, p.trade_id)

    async def step(self) -> None:
        if self._stopped or not self.config.enabled:
            return
        now = self.clock()
        positions = self._positions(now)
        await self._sample(positions, now)
        if self._stopped or not self.config.enabled or self.client is None or not self.config.model_id:
            return
        if (self._task is not None and not self._task.done()) or self.entry_busy():
            return
        now = self.clock()
        positions = self._positions(now)
        if not positions or self.journal.used_since(now-3600) >= HOURLY_LIMIT:
            return
        last = self.journal.last_claims(self._market)
        due = [p for p in positions if now-last.get(p.trade_id, float("-inf")) >= REVIEW_SECONDS]
        if not due:
            return
        generation = self._generation
        revisions = {p.trade_id: self._observed[p.trade_id][1] for p in due}
        # Quote-path reads are only needed when candidates compete for a slot.
        # Keep them off the event loop; dispatch rechecks scope and revision.
        p = due[0] if len(due) == 1 else await asyncio.to_thread(
            min, due, key=lambda p: self._review_priority(p, now, last))
        if self._stopped or generation != self._generation:
            return
        self._task = asyncio.create_task(
            self._dispatch(p.trade_id, generation, revisions[p.trade_id]), name="position-review")

    async def _dispatch(self, trade_id: int, generation: int, revision: object) -> None:
        now = self.clock()
        try:
            p = next((x for x in self._positions(now) if x.trade_id == trade_id), None)
            if (p is None or self._stopped or not self.config.enabled or self.client is None
                    or not self.config.model_id or self.entry_busy() or generation != self._generation
                    or self._observed[trade_id][1] is not revision):
                return
            model = self.config.model_id
            dossier = self.dossier(p, now)
            payload = dossier.model_payload()
            id = self.journal.claim(p.market_id, model, p.trade_id, now, dossier.version)
        except Exception:
            log.warning("Supervisor could not prepare a review for trade %d", trade_id)
            return
        if id is not None:
            await self._review(id, model, dossier, payload, generation, revision)

    async def _review(self, id: int, model: str, dossier: Dossier, payload: dict, generation: int, revision: object) -> None:
        p = dossier.snapshot
        outcome = {"position_before": asdict(p), "status": "error", "reason": "provider_error"}
        try:
            async with asyncio.timeout(TIMEOUT_SECONDS):
                result = await self.client.analyze(model, payload)
            outcome.update(attempts=result.attempts, latency_ms=result.latency_ms,
                           cost_usd=result.cost_usd if number(result.cost_usd) and result.cost_usd >= 0 else None)
            now = self.clock()
            live = next((x for x in self._positions(now) if x.trade_id == p.trade_id), None)
            if (live is None or generation != self._generation or self._stopped
                    or self._observed[p.trade_id][1] is not revision):
                outcome.update(status="stale", reason="observation_scope_changed")
                return
            proposal = parse_proposal(result.payload)
            verdict = validate_proposal(proposal, dossier, live, now=now,
                                        previously_used_extension_ids=self.journal.extension_evidence(p.market_id, p.trade_id))
            normalized = verdict.proposal
            outcome.update(status=verdict.status, reason=verdict.reason, expires_at=verdict.expires_at,
                           proposal=asdict(normalized) if normalized else None,
                           extended_tp=int(bool(normalized and normalized.tp is not None and
                                                (normalized.tp-p.tp)*(1 if p.side == "long" else -1) > 0)))
            if verdict.status == "accepted":
                self._current[p.trade_id] = (id, dossier)
        except ValueError:
            outcome.update(status="invalid", reason="invalid_model_response")
        except TimeoutError:
            outcome.update(reason="provider_timeout")
        except ModelUnavailable as exc:
            outcome.update(reason=exc.args[0], latency_ms=exc.latency_ms, cost_usd=exc.cost_usd)
            if exc.latency_ms is not None:  # provider response received; preflight rejections have no timing
                outcome["attempts"] = 1
        except asyncio.CancelledError:
            outcome.update(status="cancelled", reason="observation_stopped")
            raise
        except Exception:
            log.warning("Supervisor observation failed for trade %d", p.trade_id)
        finally:
            try:
                self.journal.finish(id, {**outcome, "finished_at": self.clock()})
            except Exception:
                self._current.pop(p.trade_id, None)
                log.warning("Supervisor could not finish local audit row %d", id)

    async def run(self) -> None:
        while not self._stopped:
            try:
                await self.step()
            except Exception:
                log.exception("Position supervisor iteration failed")
            await asyncio.sleep(SCAN_SECONDS)

    async def stop(self) -> None:
        self._stopped = True
        self._invalidate()
        if self._task is not None:
            self._task.cancel()
            await asyncio.gather(self._task, return_exceptions=True)

    def view(self) -> dict:
        now = self.clock()
        rows = []
        for p in self._positions(now):
            latest = next(iter(self.journal.history(p.market_id, p.trade_id, limit=1)), None)
            if latest:
                active = self._current.get(p.trade_id)
                latest["current"] = False
                if self.config.enabled and active and latest["id"] == active[0] and latest["status"] == "accepted":
                    proposal = parse_proposal(latest["proposal"])
                    latest["current"] = validate_proposal(proposal, active[1], p, now=now).status == "accepted"
            rows.append({k: getattr(p, k) for k in ("trade_id", "ticket", "symbol", "currency", "upnl")}
                        | {"latest": latest, "minutes_remaining": minutes_remaining(p.deadline_ts, now)})
        return {"enabled": self.config.enabled, "model_id": self.config.model_id, "mode": "observation",
                "analyses_last_hour": self.journal.used_since(now-3600), "hourly_limit": HOURLY_LIMIT, "positions": rows}
