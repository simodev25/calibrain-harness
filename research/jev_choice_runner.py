"""Targeted prospective ``choice-margin-v1`` shadow entry point.

The observer writes a sealed bar; this module selects at most one eligible
observation per pair, asks the single frozen Choice question, records the
answer, and never touches MT5. Paid calls stay locked until an operator sets
``JEV_CHOICE_SHADOW_APPROVED=1`` and the source has proved three qualifying
closes.
"""

from __future__ import annotations

import argparse
import asyncio
import os
import time
from copy import deepcopy
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from pathlib import Path

import aiohttp

from ctb.forex_choice import choice_probability as _choice_probability

from .jev_choice_budget import ChoiceBudgetLedger
from .jev_choice_shadow import ChoicePrediction, ChoiceShadowStore, ChoiceSnapshot
from .jev_forex_observer import (
    BAR_SECONDS, FX, MODEL, HttpSource, Journal, Study, observe_bar, probe_status,
)
from .jev_forex_predictions import RESOLVED, _CHOICE_REAL, _wire_payload, provider_client
from .jev_residual_shadow import HORIZON_MIN, _aware, _finite

RUN_DEADLINE_S = 30
OBSERVE_GRACE_S = 20
UNLOCK_ENV = "JEV_CHOICE_SHADOW_APPROVED"


def require_qualified(journal: Journal, bars: list[int]) -> bool:
    """Refuse to spend unless three consecutive closes each saw >=16/17 pairs.

    Also refuse when those closes produced no admissible observation at all: that
    is the silent-empty-collection failure the study exists to avoid, and it means
    a gate (for example model drift routed to ``hard``) is excluding every state.
    """
    timely = []
    admissible = 0
    for bar in bars:
        rows = journal.read(bar)
        if not rows:
            raise PermissionError("source not qualified: no sealed observation for a required close")
        timely.append(sum(row.get("status") == "on_time" for row in rows))
        admissible += sum(row.get("admissible") is True for row in rows)
    if probe_status(timely) != "qualified":
        raise PermissionError("source not qualified: fewer than 16/17 timely pairs on three closes")
    if not admissible:
        raise PermissionError("source not qualified: no admissible state on any required close")
    return True


def snapshot_for(row: dict, close: datetime, market_id: str) -> ChoiceSnapshot:
    """Map one observed, eligible decision onto the frozen Choice record."""
    if not (
        _aware(close) and row.get("admissible") is True and row.get("horizon_min") == HORIZON_MIN
        and row.get("market_event") is True and row.get("hard_gates_clear") is True
        and isinstance(row.get("symbol"), str) and row["symbol"] in FX
        and isinstance(row.get("decision_id"), int)
        and isinstance(row.get("state"), dict)
        and isinstance(row.get("first_seen_s"), (int, float))
        and isinstance(row.get("quote"), dict)
    ):
        raise ValueError("observation is not an admissible Choice opportunity")
    return ChoiceSnapshot(
        id=str(row["decision_id"]), symbol=row["symbol"], account_id=market_id,
        account_mode="demo", model_id=MODEL, tf="15", horizon_min=HORIZON_MIN,
        bar_close_at=close, available_at=datetime.fromtimestamp(row["first_seen_s"], UTC),
        state=row["state"], p_base=row["p_base"], reference_price=row["reference_price"],
        events=tuple(row.get("events") or ()), hard_gates=tuple(row.get("hard_gates") or ()),
        quality_gates=tuple(row.get("quality_gates") or ()), model_drift=bool(row.get("model_drift")),
        quote=row["quote"],
    )


async def dispatch_choice(row: dict, close: datetime, store: ChoiceShadowStore, book: ChoiceBudgetLedger,
                          run_id: str, ask, *, market_id: str, clock=time.time) -> str | None:
    """Reserve and send exactly one frozen Choice question for one eligible observation."""
    bar = int(close.timestamp())
    now = clock()
    if not (bar <= now < bar + RUN_DEADLINE_S):
        return None
    try:
        snapshot = snapshot_for(row, close, market_id)
    except ValueError:
        return None
    deadline = close + timedelta(seconds=RUN_DEADLINE_S)
    if not store.reserve(run_id, snapshot, deadline):
        return None
    if not book.reserve(snapshot.symbol, close):
        store.finish(run_id, snapshot.id, ChoicePrediction("error", raw_response={"reason": "budget_or_duplicate"}))
        return None
    questions = {"residual_direction": _CHOICE_REAL}
    try:
        _wire_payload(snapshot.state, questions)
    except (ValueError, TypeError):
        book.settle(snapshot.symbol, close, Decimal(0))
        store.finish(run_id, snapshot.id, ChoicePrediction("invalid", raw_response={"reason": "envelope"}))
        return snapshot.id
    started = clock()
    remaining = bar + RUN_DEADLINE_S - started
    if remaining <= 0:
        book.settle(snapshot.symbol, close, Decimal(0))
        store.finish(run_id, snapshot.id, ChoicePrediction("late"))
        return snapshot.id
    try:
        response = await asyncio.wait_for(ask(deepcopy(snapshot.state), deepcopy(questions)), timeout=remaining)
    except Exception:
        # A timeout or drop may already have been billed. Never retry or free the reservation.
        book.settle(snapshot.symbol, close, None)
        store.finish(run_id, snapshot.id, ChoicePrediction("error", raw_response={"reason": "transport"}))
        return snapshot.id
    received = datetime.fromtimestamp(clock(), UTC)
    meta = response.raw if isinstance(response.raw, dict) else {}
    usage = response.usage if isinstance(response.usage, dict) else {}
    identity = (
        meta.get("model") == RESOLVED and meta.get("provider") == "TypeSafe"
        and bool(meta.get("id")) and response.attempts == 1
    )
    cost = usage.get("cost")
    bill = Decimal(str(cost)) if identity and _finite(cost) else None
    settled = book.settle(snapshot.symbol, close, bill)
    base = ChoicePrediction(
        "error", received_at=received, raw_response=meta, usage=usage,
        latency_ms=(clock() - started) * 1000,
        cost_usd=str(bill) if bill is not None else None,
    )
    if not settled:
        store.finish(run_id, snapshot.id, base)
        return snapshot.id
    if received.timestamp() > bar + RUN_DEADLINE_S:
        store.finish(run_id, snapshot.id, replace(base, status="late"))
        return snapshot.id
    if meta.get("truncated", False) is not False:
        store.finish(run_id, snapshot.id, replace(base, status="invalid"))
        return snapshot.id
    answers = response.answers
    answer = (
        answers.get("residual_direction")
        if hasattr(answers, "keys") and answers.keys() == questions.keys() else None
    )
    p = _choice_probability(snapshot.p_base, answer)
    store.finish(run_id, snapshot.id, replace(base, status="ok", p=p) if p is not None
                 else replace(base, status="invalid"))
    return snapshot.id


async def dispatch_close(journal: Journal, store: ChoiceShadowStore, book: ChoiceBudgetLedger,
                         study: Study, run_id: str, close: datetime, ask, *, clock=time.time) -> list[str]:
    """Dispatch at most one Choice call per eligible pair on one sealed close."""
    dispatched = []
    for row in journal.read(int(close.timestamp())):
        if row.get("admissible") is not True:
            continue
        snapshot_id = await dispatch_choice(row, close, store, book, run_id, ask,
                                            market_id=study.market_id, clock=clock)
        if snapshot_id is not None:
            dispatched.append(snapshot_id)
    return dispatched


async def run_session(source, journal, store, book, study, run_id, bars, ask, *, clock=time.time) -> dict:
    """Observe, then dispatch, each frozen close in order. One process, one window."""
    totals = {"closes": 0, "dispatched": 0}
    for bar in bars:
        await observe_bar(source, journal, study, bar, clock=clock, grace_s=OBSERVE_GRACE_S)
        ids = await dispatch_close(journal, store, book, study, run_id,
                                   datetime.fromtimestamp(bar, UTC), ask, clock=clock)
        totals["closes"] += 1
        totals["dispatched"] += len(ids)
    return totals


def _closes(first: int, count: int) -> list[int]:
    return [first + BAR_SECONDS * i for i in range(count)]


async def _run(args) -> dict:
    study = Study(args.market_id, FX)
    with Journal(args.journal, resume=True) as journal:
        require_qualified(journal, _closes(args.first_close - BAR_SECONDS, 3))
        with ChoiceShadowStore(args.store, resume=args.store.exists()) as store, \
                ChoiceBudgetLedger(args.budget, resume=args.budget.exists()) as book:
            store.recover_interrupted(args.run_id)
            async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=3), trust_env=False) as read:
                source = HttpSource(read)
                async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=10)) as llm:
                    return await run_session(source, journal, store, book, study, args.run_id,
                                             _closes(args.first_close, args.closes), provider_client(llm).ask)


def main(argv=None) -> int:
    if os.environ.get(UNLOCK_ENV) != "1":
        raise PermissionError(f"paid Choice shadow is not approved; set {UNLOCK_ENV}=1 only after qualification")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--market-id", required=True, help="already verified demo account fingerprint")
    parser.add_argument("--journal", type=Path, required=True, help="sealed observer journal")
    parser.add_argument("--store", type=Path, required=True, help="JFC3 Choice shadow store (created on first start)")
    parser.add_argument("--budget", type=Path, required=True, help="single-call budget ledger (created on first start)")
    parser.add_argument("--first-close", type=int, required=True, help="UTC epoch seconds of the first close")
    parser.add_argument("--closes", type=int, required=True, help="number of M15 closes to run")
    args = parser.parse_args(argv)
    print(asyncio.run(_run(args)), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
