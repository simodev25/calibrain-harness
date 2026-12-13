"""Reproducible, read-only broker backfill and local research campaign."""
from __future__ import annotations

import argparse
import asyncio
from datetime import date, datetime, timezone
import json
import os
from pathlib import Path
import sqlite3
import time

import aiohttp

from ..config import load_settings
from .data import FRAMES, collect, instruments_from_json
from .research import Agent, Journal, Protocol
from .runtime import broker_source, database_path, study_series
from .proposer import DEFAULT_MODEL, ProposalClient, propose_for_run


def _epoch(day):
    return int(datetime.combine(date.fromisoformat(day), datetime.min.time(), timezone.utc).timestamp())


def _evidence_path(settings, value):
    default = database_path(settings)
    if value is None:
        return default
    requested = Path(value).expanduser().absolute()
    if requested.is_symlink() or not requested.name.endswith(".xasset.sqlite3"):
        raise ValueError("Use a dedicated *.xasset.sqlite3 file")
    if requested.exists():
        with sqlite3.connect(requested.resolve().as_uri() + "?mode=ro", uri=True) as db:
            is_xasset = db.execute("SELECT 1 FROM sqlite_schema WHERE name='research_runs' AND type='table'").fetchone()
            if not is_xasset:
                raise ValueError("Existing path is not a research journal")
    return requested


async def execute(args):
    settings = load_settings()
    journal = Journal(_evidence_path(settings, args.database))
    universe = instruments_from_json(os.getenv("CTB_XASSET_INSTRUMENTS"))
    if args.symbols:
        chosen = set(args.symbols.split(","))
        universe = tuple(i for i in universe if i.instrument_id in chosen)
        if chosen != {i.instrument_id for i in universe} or len(universe) < 2:
            raise ValueError("Select 2 or more configured canonical IDs")
    start, stop = _epoch(args.start), _epoch(args.stop)
    control_policy = ()
    if args.action == "campaign":
        from .runtime import MAX_RESEARCH_GRID
        if (stop - start) // (args.minutes * 60) > MAX_RESEARCH_GRID:
            raise ValueError("Campaign exceeds the 20,000-interval grid budget")
        if args.controls:
            with args.controls.open("rb") as handle:
                raw = handle.read(24_001)
            if len(raw) > 24_000:
                raise ValueError("Control policy exceeds the byte budget")
            control_policy = json.loads(raw)
            if not isinstance(control_policy, dict):
                raise ValueError("Control policy must map target IDs to ordered controls")
        # Reject malformed user inputs before any broker I/O.
        Protocol("preflight", args.minutes, start, stop, tuple(i.instrument_id for i in universe),
                 budget=args.budget, seed=args.seed, control_policy=control_policy)
    async with broker_source(settings) as provider:
        imported = await collect(provider, journal.store, universe, args.minutes, start, stop)
    output = {"collection": imported}
    if args.action == "campaign":
        p = Protocol(imported["market"], args.minutes, start, stop, tuple(i.instrument_id for i in universe),
                     budget=args.budget, seed=args.seed, control_policy=control_policy)
        key = journal.start(args.key, p)
        agent, series = Agent(journal), study_series(journal, p)
        suggestions = ()
        if args.llm:
            async with aiohttp.ClientSession() as session:
                client = ProposalClient(session, lambda: settings.kairos_api_key,
                                        os.getenv("CTB_XASSET_LLM_MODEL", DEFAULT_MODEL))
                suggestions = await propose_for_run(journal, key, p, series, client)
        for _ in range(p.budget + 2):
            if journal.run(key)["status"] != "RUNNING":
                break
            await asyncio.to_thread(agent.advance, key, series, suggestions=suggestions)
        row = journal.run(key)
        output.update({"run": row, "experiments": journal.experiments(key), "audit": journal.audit(key)})
    print(json.dumps(output, indent=2, allow_nan=False))
    return int(args.action == "campaign" and output["run"]["status"] != "COMPLETED")


def main(argv=None):
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--database", help="Dedicated evidence file (*.xasset.sqlite3); defaults beside Calibrain's DB")
    actions = cli.add_subparsers(dest="action", required=True)
    for action in ("backfill", "campaign"):
        command = actions.add_parser(action)
        command.add_argument("--start", required=True, help="Inclusive UTC YYYY-MM-DD")
        command.add_argument("--stop", default=time.strftime("%Y-%m-%d", time.gmtime()), help="Exclusive UTC YYYY-MM-DD")
        command.add_argument("--minutes", type=int, default=5, choices=FRAMES)
        command.add_argument("--symbols", help="Comma-separated canonical IDs (default: all configured)")
        if action == "campaign":
            command.add_argument("--key", required=True, help="Campaign idempotency key (dash, underscore or alphanumeric)")
            command.add_argument("--budget", type=int, default=12)
            command.add_argument("--seed", type=int, default=42)
            command.add_argument("--llm", action="store_true", help="Allow one bounded, paid model proposal if configured")
            command.add_argument("--controls", type=Path, help="JSON economic control policy by canonical target; never sent to the model")
    args = cli.parse_args(argv)
    try:
        return asyncio.run(execute(args))
    except (OSError, sqlite3.Error, ValueError, RuntimeError, TypeError) as exc:
        # Provider exception text can carry configuration details; do not dump it.
        cli.exit(1, f"XASSET failed ({type(exc).__name__}); check the command, MT5 demo bridge and local evidence path.\n")


if __name__ == "__main__":
    raise SystemExit(main())
