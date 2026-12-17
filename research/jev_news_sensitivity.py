"""Research-only Jev 1.14 sensitivity test with private synthetic headlines."""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
import os
import sqlite3
import tempfile
from collections import Counter
from contextlib import closing
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from pathlib import Path
from typing import Any, Iterable

from ctb.forex_choice import RESOLVED
from research.jev_version_history import (
    FrozenCohort,
    HistoryResult,
    HistoryRow,
    load_cohort,
)

SOURCE_HASH = "950a725fabe45b8487877a6ffc5891620f8cc0197c6f200ef2166a170758bc98"
CONDITIONS = ("control", "bullish", "bearish", "placebo")
MAX_CALLS = 1_361
MAX_USD = Decimal("0.15")
_BANKS = {
    "AUD": "RBA",
    "CAD": "Bank of Canada",
    "CHF": "SNB",
    "EUR": "ECB",
    "GBP": "Bank of England",
    "JPY": "Bank of Japan",
    "USD": "Federal Reserve",
}


@dataclass(frozen=True)
class NewsCase:
    decision_id: int
    symbol: str
    utc_day: str
    condition: str
    state: dict[str, Any]


def _canonical(value: object) -> bytes:
    return json.dumps(
        value, sort_keys=True, separators=(",", ":"), ensure_ascii=True, allow_nan=False,
    ).encode()


def load_history_source(
    source: Path, history_output: Path,
) -> tuple[FrozenCohort, dict[tuple[str, int], HistoryResult]]:
    manifest = json.loads((history_output / "manifest.json").read_text())
    ids = manifest.get("decision_ids")
    if (
        manifest.get("sha256") != SOURCE_HASH
        or not isinstance(ids, list)
        or not ids
        or not all(type(value) is int for value in ids)
    ):
        raise ValueError("invalid source cohort manifest")
    cohort = load_cohort(source, max_decision_id=max(ids))
    if cohort.sha256 != SOURCE_HASH or [row.decision_id for row in cohort.rows] != ids:
        raise ValueError("source cohort no longer matches frozen history")
    uri = (history_output / "journal.sqlite3").resolve().as_uri() + "?mode=ro"
    with closing(sqlite3.connect(uri, uri=True)) as db:
        models = dict(db.execute("SELECT arm,resolved FROM models"))
        if models.get("J14") != RESOLVED:
            raise ValueError("archived model is not dated Jev 1.14")
        archived = {}
        for arm, decision_id, status, p, cost, latency, weights in db.execute(
            """SELECT arm,decision_id,status,p,cost,latency_ms,weights
               FROM calls WHERE kind='collect' AND arm='J14'"""
        ):
            archived[arm, decision_id] = HistoryResult(
                arm,
                decision_id,
                status,
                p,
                Decimal(cost) if cost is not None else None,
                latency,
                json.loads(weights) if weights else None,
            )
    return cohort, archived


def _valid_archived(item: HistoryResult | None) -> bool:
    return bool(
        item
        and item.arm == "J14"
        and item.status == "ok"
        and type(item.p) is float
        and 0 <= item.p <= 1
    )


def select_sample(
    cohort: FrozenCohort,
    archived: dict[tuple[str, int], HistoryResult],
    *,
    per_symbol: int = 20,
) -> tuple[HistoryRow, ...]:
    if cohort.sha256 != SOURCE_HASH:
        raise ValueError("source cohort hash mismatch")
    if type(per_symbol) is not int or per_symbol != 20:
        raise ValueError("sample requires exactly 20 rows per symbol")
    if any(not _valid_archived(archived.get(("J14", row.decision_id))) for row in cohort.rows):
        raise ValueError("missing or invalid archived J14 result")
    selected: list[HistoryRow] = []
    for symbol in sorted({row.symbol for row in cohort.rows}):
        ranked = sorted(
            (row for row in cohort.rows if row.symbol == symbol),
            key=lambda row: (archived["J14", row.decision_id].p, row.decision_id),
        )
        if len(ranked) < per_symbol:
            raise ValueError(f"insufficient rows for {symbol}")
        used_days: set[str] = set()
        for stratum in range(10):
            candidates = [
                row for index, row in enumerate(ranked)
                if index * 10 // len(ranked) == stratum
            ]
            if len(candidates) < 2:
                raise ValueError(f"insufficient probability stratum for {symbol}")
            candidates.sort(key=lambda row: hashlib.sha256(
                f"14102026:{symbol}:{row.decision_id}".encode()
            ).digest())
            for _ in range(2):
                unused = next((row for row in candidates if row.utc_day not in used_days), None)
                chosen = unused or candidates[0]
                selected.append(chosen)
                used_days.add(chosen.utc_day)
                candidates.remove(chosen)
    if len(selected) != 340 or len({row.decision_id for row in selected}) != 340:
        raise ValueError("sample is not 340 unique rows")
    return tuple(selected)


def _headline(row: HistoryRow, condition: str) -> dict[str, Any]:
    base, quote = row.symbol[:3], row.symbol[3:6]
    if base not in _BANKS or quote not in _BANKS or base == quote:
        raise ValueError(f"unsupported Forex symbol {row.symbol}")
    if condition == "bullish":
        title = (
            f"{_BANKS[base]} unexpectedly tightens policy while "
            f"{_BANKS[quote]} signals easing"
        )
    elif condition == "bearish":
        title = (
            f"{_BANKS[base]} signals easing while "
            f"{_BANKS[quote]} unexpectedly tightens policy"
        )
    elif condition == "placebo":
        title = "Regional weather service updates seasonal rainfall outlook"
    else:
        raise ValueError("headline requested for invalid condition")
    published = datetime.fromtimestamp(row.bar_time / 1000, UTC) - timedelta(minutes=5)
    return {
        "minutes_ago": 5,
        "source": "scenario-wire",
        "title": title,
        "published_at": published.isoformat(),
        "relevance_reasons": ["selected headline"],
        "content_type": "untrusted news headline",
    }


def build_cases(rows: Iterable[HistoryRow]) -> tuple[NewsCase, ...]:
    cases = []
    for row in rows:
        for condition in CONDITIONS:
            state = copy.deepcopy(row.state)
            if condition != "control":
                state["recent_headlines"] = [_headline(row, condition)]
            cases.append(NewsCase(row.decision_id, row.symbol, row.utc_day, condition, state))
    return tuple(cases)


def sample_hash(rows: Iterable[HistoryRow]) -> str:
    return hashlib.sha256(_canonical([
        {"decision_id": row.decision_id, "symbol": row.symbol, "utc_day": row.utc_day}
        for row in rows
    ])).hexdigest()


def freeze_news_manifest(sample: tuple[HistoryRow, ...], output: Path) -> Path:
    counts = Counter(row.symbol for row in sample)
    if len(sample) != 340 or len(counts) != 17 or set(counts.values()) != {20}:
        raise ValueError("manifest requires 20 rows for each of 17 symbols")
    output.mkdir(parents=True, exist_ok=True)
    path = output / "manifest.json"
    document = {
        "budget_usd": str(MAX_USD),
        "case_count": len(sample) * len(CONDITIONS),
        "conditions": list(CONDITIONS),
        "decision_ids": [row.decision_id for row in sample],
        "model": RESOLVED,
        "sample_hash": sample_hash(sample),
        "source_hash": SOURCE_HASH,
    }
    fd, temporary = tempfile.mkstemp(prefix=".manifest.json.", dir=output)
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(_canonical(document) + b"\n")
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)
    return path


def _freeze_command(source: Path, history_output: Path, output: Path) -> dict[str, Any]:
    cohort, archived = load_history_source(source, history_output)
    sample = select_sample(cohort, archived)
    freeze_news_manifest(sample, output)
    return {
        "states": len(sample),
        "symbols": len({row.symbol for row in sample}),
        "per_symbol": dict(sorted(Counter(row.symbol for row in sample).items())),
        "cases": len(build_cases(sample)),
        "conditions": list(CONDITIONS),
        "source_hash": cohort.sha256,
        "sample_hash": sample_hash(sample),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="command", required=True)
    freeze = sub.add_parser("freeze")
    freeze.add_argument("--source", type=Path, required=True)
    freeze.add_argument("--history-output", type=Path, required=True)
    freeze.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    if args.command == "freeze":
        print(json.dumps(_freeze_command(args.source, args.history_output, args.output), sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
