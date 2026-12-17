"""Reproducible, research-only comparison of dated Jev versions on Forex history."""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import sqlite3
import tempfile
from collections import Counter
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from ctb.forex_choice import MARKETS, _state


def _canonical(value: object) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def _number(value: object) -> bool:
    return type(value) in (int, float) and math.isfinite(value)


@dataclass(frozen=True)
class HistoryRow:
    decision_id: int
    symbol: str
    bar_time: int
    utc_day: str
    state: dict[str, Any]
    up: int
    long_r: float | None
    short_r: float | None
    action: str


@dataclass(frozen=True)
class FrozenCohort:
    rows: tuple[HistoryRow, ...]
    sha256: str
    symbol_count: int
    bar_count: int
    action_counts: dict[str, int]


def _history_row(raw: sqlite3.Row) -> HistoryRow | None:
    try:
        state = _state(raw["symbol"], json.loads(raw["state_json"]))
        label = json.loads(raw["label_json"])
    except (TypeError, ValueError, json.JSONDecodeError):
        return None
    result = label.get("return_pct") if isinstance(label, dict) else None
    action = raw["action"]
    if state is None or not _number(result) or action not in ("flat", "long", "short"):
        return None
    long_r, short_r = label.get("long_r"), label.get("short_r")
    long_r = float(long_r) if _number(long_r) else None
    short_r = float(short_r) if _number(short_r) else None
    bar = raw["bar_time"]
    if type(bar) is not int or bar <= 0:
        return None
    return HistoryRow(
        raw["id"], raw["symbol"], bar,
        datetime.fromtimestamp(bar / 1000, UTC).date().isoformat(),
        state, int(result > 0), long_r, short_r, action,
    )


def load_cohort(db_path: Path, *, max_decision_id: int | None = None) -> FrozenCohort:
    """Load eligible primary decisions without ever opening the source for writes."""
    if max_decision_id is not None and (type(max_decision_id) is not int or max_decision_id <= 0):
        raise ValueError("max_decision_id must be a positive integer")
    uri = db_path.resolve().as_uri() + "?mode=ro"
    marks = ",".join("?" for _ in MARKETS)
    cutoff = "" if max_decision_id is None else " AND id<=?"
    parameters = [*sorted(MARKETS)]
    if max_decision_id is not None:
        parameters.append(max_decision_id)
    with sqlite3.connect(uri, uri=True) as db:
        db.row_factory = sqlite3.Row
        raw = db.execute(
            f"""SELECT id,symbol,bar_time,state_json,label_json,action
                FROM decisions
                WHERE symbol IN ({marks}) AND decision_json IS NOT NULL
                  AND label_json IS NOT NULL AND decision_tf='15'
                  AND horizon_min=240 AND probe IS NULL{cutoff}
                ORDER BY id""",
            parameters,
        )
        rows = tuple(row for item in raw if (row := _history_row(item)) is not None)
    records = []
    for row in rows:
        records.append({
            "id": row.decision_id,
            "symbol": row.symbol,
            "bar_time": row.bar_time,
            "state_sha256": hashlib.sha256(_canonical(row.state)).hexdigest(),
            "label": {"up": row.up, "long_r": row.long_r, "short_r": row.short_r},
            "action": row.action,
        })
    digest = hashlib.sha256(_canonical(records)).hexdigest()
    return FrozenCohort(
        rows, digest, len({row.symbol for row in rows}), len({row.bar_time for row in rows}),
        dict(sorted(Counter(row.action for row in rows).items())),
    )


def freeze_manifest(cohort: FrozenCohort, output: Path) -> Path:
    output.mkdir(parents=True, exist_ok=True)
    path = output / "manifest.json"
    payload = {
        "version": "jev-version-history-v1",
        "sha256": cohort.sha256,
        "rows": len(cohort.rows),
        "symbols": cohort.symbol_count,
        "bars": cohort.bar_count,
        "actions": cohort.action_counts,
        "decision_ids": [row.decision_id for row in cohort.rows],
    }
    encoded = _canonical(payload) + b"\n"
    if path.exists():
        if path.read_bytes() != encoded:
            raise ValueError("conflicting frozen manifest")
        return path
    fd, temporary = tempfile.mkstemp(prefix=".manifest.", dir=output)
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(encoded)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)
    return path


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="command", required=True)
    freeze = sub.add_parser("freeze")
    freeze.add_argument("--source", type=Path, required=True)
    freeze.add_argument("--output", type=Path, required=True)
    freeze.add_argument("--max-decision-id", type=int)
    args = parser.parse_args(argv)
    if args.command == "freeze":
        cohort = load_cohort(args.source, max_decision_id=args.max_decision_id)
        path = freeze_manifest(cohort, args.output)
        print(json.dumps({"manifest": str(path), "sha256": cohort.sha256, "rows": len(cohort.rows),
                          "symbols": cohort.symbol_count, "bars": cohort.bar_count,
                          "actions": cohort.action_counts}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
