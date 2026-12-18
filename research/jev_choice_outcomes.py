"""Prospective 240-minute labels for the targeted ``choice-margin-v1`` shadow.

Labels are read only from the live loopback market endpoint during the 30-second
maturity window. A window that is never observed stays unlabelled and is never
reconstructed from history.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import time
from datetime import UTC, datetime, timedelta
from pathlib import Path

import aiohttp

from .jev_choice_shadow import ChoiceOutcome, ChoiceShadowStore, ChoiceSnapshot
from .jev_forex_observer import FX, HttpSource, SourceUnavailable, Study, _identity
from .jev_residual_shadow import HORIZON, _aware, _finite

MATURITY_GRACE_S = 30


def label_from_quote(snapshot: ChoiceSnapshot, payload: dict, seen_at: datetime) -> ChoiceOutcome | None:
    """Score one observed quote against the frozen reference, inside the maturity window only."""
    if not _aware(seen_at):
        return None
    seen = seen_at.astimezone(UTC)
    mature = snapshot.bar_close_at + HORIZON
    if not (mature <= seen <= mature + timedelta(seconds=MATURITY_GRACE_S)):
        return None
    if not isinstance(payload, dict) or payload.get("source") != "mt5" or payload.get("symbol") != snapshot.symbol:
        return None
    tick = payload.get("ticker")
    if not isinstance(tick, dict):
        return None
    bid, ask, stamp = (tick.get(key) for key in ("bid1Price", "ask1Price", "quote_time_s"))
    if not (
        tick.get("quote_stale") is False and tick.get("feed_connected") is True
        and all(_finite(value) for value in (bid, ask, stamp))
        and 0 < bid <= ask
        and 0 <= seen.timestamp() - stamp <= MATURITY_GRACE_S
    ):
        return None
    midpoint = (bid + ask) / 2
    return ChoiceOutcome(seen, stamp, bid, ask, midpoint, int(midpoint > snapshot.reference_price))


async def capture_due(source, store: ChoiceShadowStore, study: Study, run_id: str, *,
                      clock=time.time, wait=asyncio.sleep) -> dict[str, int]:
    """Label every answered opportunity whose maturity window is open now."""
    totals = {"labelled": 0, "pending": 0, "missed": 0}
    for opp in store.read(run_id):
        if opp.outcome is not None or opp.prediction.status != "ok":
            continue
        mature = opp.snapshot.bar_close_at + HORIZON
        deadline = (mature + timedelta(seconds=MATURITY_GRACE_S)).timestamp()
        while True:
            now = clock()
            if now < mature.timestamp():
                totals["pending"] += 1
                break
            if now > deadline:
                totals["missed"] += 1
                break
            _identity(await source.mt5(), study)
            try:
                payload = await source.market(opp.snapshot.symbol)
            except SourceUnavailable:
                payload = None
            outcome = (
                label_from_quote(opp.snapshot, payload, datetime.fromtimestamp(now, UTC))
                if payload is not None else None
            )
            if outcome is not None:
                _identity(await source.mt5(), study)
                store.label(run_id, opp.snapshot.id, outcome)
                totals["labelled"] += 1
                break
            if clock() > deadline:
                totals["missed"] += 1
                break
            await wait(min(1, deadline - clock()))
    return totals


async def capture_until(source, store: ChoiceShadowStore, study: Study, run_id: str, *,
                        minutes: float, interval: float = 15.0, clock=time.time,
                        wait=asyncio.sleep, capture=capture_due) -> dict[str, int]:
    """Keep capturing until ``minutes`` elapse, because each window is only open for 30 seconds."""
    totals = {"labelled": 0, "pending": 0, "missed": 0}
    deadline = clock() + minutes * 60
    while clock() < deadline:
        counts = await capture(source, store, study, run_id, clock=clock, wait=wait)
        totals = {key: totals[key] + counts[key] for key in totals}
        await wait(interval)
    return totals


async def _capture(args) -> int:
    study = Study(args.market_id, FX)
    with ChoiceShadowStore(args.store, resume=True) as store:
        async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=3), trust_env=False) as session:
            totals = await capture_until(HttpSource(session), store, study, args.run_id,
                                         minutes=args.minutes, interval=args.interval)
    print(json.dumps(totals), flush=True)
    return 0


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--market-id", required=True, help="verified demo account fingerprint")
    parser.add_argument("--store", type=Path, required=True, help="existing JFC3 Choice shadow store")
    parser.add_argument("--minutes", type=float, default=360.0, help="how long to keep polling")
    parser.add_argument("--interval", type=float, default=15.0, help="seconds between capture passes")
    args = parser.parse_args(argv)
    return asyncio.run(_capture(args))


if __name__ == "__main__":
    raise SystemExit(main())
