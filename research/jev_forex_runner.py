"""Prospective Jev Forex entry point. Locked until the source is qualified.

The observer writes a sealed bar; this module reads it, reserves at most one
A/B opportunity per admissible pair, and records the outcome. It is the only
place that spends the paid budget, and it never runs without an explicit
operator unlock plus a journal that already proved three qualifying closes.
"""
from __future__ import annotations

import argparse
import asyncio
import os
import time
from datetime import UTC, datetime, timedelta
from pathlib import Path

import aiohttp

from .jev_forex_budget import BudgetLedger
from .jev_forex_observer import (
    BAR_SECONDS, FX, HttpSource, Journal, Study, observe_bar, probe_status,
)
from .jev_forex_predictions import dispatch_pair, provider_client
from .jev_residual_shadow import HORIZON_MIN, MODEL, Prediction, ShadowStore, Snapshot, _aware

RUN_DEADLINE_S = 30
OBSERVE_GRACE_S = 20
UNLOCK_ENV = "JEV_FOREX_RUN_APPROVED"


def require_qualified(journal: Journal, bars: list[int]) -> bool:
    """Refuse to spend unless three consecutive closes each saw >=16/17 pairs."""
    timely = []
    for bar in bars:
        rows = journal.read(bar)
        if not rows:
            raise PermissionError("source not qualified: no sealed observation for a required close")
        timely.append(sum(row.get("status") == "on_time" for row in rows))
    if probe_status(timely) != "qualified":
        raise PermissionError("source not qualified: fewer than 16/17 timely pairs on three closes")
    return True


def snapshot_for(run_id: str, row: dict, close: datetime, market_id: str) -> Snapshot:
    """Map one observed, admissible decision onto the frozen comparison record."""
    if not (
        _aware(close) and row.get("admissible") is True and row.get("horizon_min") == HORIZON_MIN
        and row.get("market_event") is True and row.get("hard_gates_clear") is True
        and isinstance(row.get("symbol"), str) and row["symbol"] in FX
        and isinstance(row.get("decision_id"), int)
        and isinstance(row.get("state"), dict) and isinstance(row.get("first_seen_s"), (int, float))
    ):
        raise ValueError("observation is not an admissible frozen opportunity")
    return Snapshot(
        id=str(row["decision_id"]), symbol=row["symbol"], account_id=market_id, account_mode="demo",
        model_id=MODEL, tf="15", horizon_min=HORIZON_MIN, bar_close_at=close,
        available_at=datetime.fromtimestamp(row["first_seen_s"], UTC), state=row["state"],
        p_base=row["p_base"], sl_bp=row["sl_bp"], tp_bp=row["tp_bp"],
        has_event=row["market_event"], hard_gates_clear=row["hard_gates_clear"], symmetrize=False,
    )


async def dispatch_close(journal, store, book, study, run_id, close, ask, *, clock=time.time) -> list[str]:
    """Reserve and dispatch at most one A/B opportunity per admissible pair on one close."""
    bar = int(close.timestamp())
    deadline = close + timedelta(seconds=RUN_DEADLINE_S)
    dispatched = []
    for row in journal.read(bar):
        if row.get("admissible") is not True:
            continue
        snapshot = snapshot_for(run_id, row, close, study.market_id)
        if not store._reserve(run_id, snapshot, deadline):
            continue
        predictions = await dispatch_pair(row, close, book, ask, clock=clock)
        if predictions is None:
            # Reserved but not dispatched: keep the reservation, never resend.
            for arm in ("A", "B"):
                store._finish(run_id, snapshot.id, arm, Prediction("interrupted"))
            continue
        for arm, prediction in predictions.items():
            store._finish(run_id, snapshot.id, arm, prediction)
        dispatched.append(snapshot.id)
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
    with Journal(args.journal) as journal:
        require_qualified(journal, _closes(args.first_close - BAR_SECONDS, 3))
        with ShadowStore(args.store) as store, BudgetLedger(args.budget) as book:
            async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=3), trust_env=False) as read:
                source = HttpSource(read)
                async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=10)) as llm:
                    return await run_session(source, journal, store, book, study, args.run_id,
                                             _closes(args.first_close, args.closes), provider_client(llm).ask)


def main(argv=None) -> int:
    if os.environ.get(UNLOCK_ENV) != "1":
        raise PermissionError(f"paid Jev run is not approved; set {UNLOCK_ENV}=1 only after qualification")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--market-id", required=True, help="already verified demo account fingerprint")
    parser.add_argument("--journal", type=Path, required=True, help="sealed observer journal")
    parser.add_argument("--store", type=Path, required=True, help="new JFX2 comparison store")
    parser.add_argument("--budget", type=Path, required=True, help="new budget ledger")
    parser.add_argument("--first-close", type=int, required=True, help="UTC epoch seconds of the first close")
    parser.add_argument("--closes", type=int, required=True, help="number of M15 closes to run")
    args = parser.parse_args(argv)
    print(asyncio.run(_run(args)), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
