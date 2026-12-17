"""Reproducible, research-only comparison of dated Jev versions on Forex history."""
from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
import math
import os
import sqlite3
import tempfile
import time
from collections import Counter
from contextlib import closing
from dataclasses import dataclass
from datetime import UTC, datetime
from decimal import Decimal
from pathlib import Path
from typing import Any, Awaitable, Callable, Iterable

import aiohttp

from ctb.config import load_dotenv
from ctb.forex_choice import MARKETS, QUESTION, RESOLVED, _state, choice_probability
from ctb.models import OPENROUTER_BASE_URL

J14 = "J14"
J16 = "J16"
J16_ALIAS = "typesafe/jev-1.16"
MAX_CALLS = 6_898
MAX_USD = Decimal("3.40")
_APP_ID = 0x4A563136  # JV16
_PROVIDER = {"only": ["typesafe"], "allow_fallbacks": False,
             "max_price": {"prompt": 0.05, "completion": 0}}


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


@dataclass(frozen=True)
class HistoryResult:
    arm: str
    decision_id: int
    status: str
    p: float | None
    cost: Decimal | None
    latency_ms: float | None
    weights: dict[str, float] | None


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


def _wire_payload(model: str, row: HistoryRow) -> dict[str, Any]:
    return {
        "model": model,
        "provider": _PROVIDER,
        "state": row.state,
        "questions": {"residual_direction": QUESTION},
    }


def _reserved_cost(payload: dict[str, Any]) -> Decimal:
    # At the provider ceiling of $0.05/M input tokens, UTF-8 bytes are a
    # conservative token upper bound for this numeric ASCII envelope.
    return Decimal(len(_canonical(payload))) * Decimal("0.00000005")


class HistoryLedger:
    """Private, restart-safe call ledger; reservations are never reissued."""

    def __init__(self, path: Path, cohort_hash: str, *, max_calls: int = MAX_CALLS,
                 max_usd: Decimal = MAX_USD):
        if (not isinstance(cohort_hash, str) or len(cohort_hash) != 64
                or type(max_calls) is not int or max_calls < 1 or max_usd <= 0):
            raise ValueError("invalid ledger bounds")
        self.path = path
        self.max_calls = max_calls
        self.max_usd = max_usd
        path.parent.mkdir(parents=True, exist_ok=True)
        created = False
        try:
            fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        except FileExistsError:
            pass
        else:
            os.close(fd)
            created = True
        with closing(sqlite3.connect(path.resolve().as_uri() + "?mode=rw", uri=True)) as db:
            if created:
                db.executescript(f"""
                    PRAGMA application_id={_APP_ID};
                    CREATE TABLE meta (key TEXT PRIMARY KEY, value TEXT NOT NULL);
                    CREATE TABLE models (arm TEXT PRIMARY KEY, resolved TEXT NOT NULL);
                    CREATE TABLE calls (
                        kind TEXT NOT NULL, decision_id INTEGER NOT NULL, arm TEXT NOT NULL,
                        requested_model TEXT NOT NULL, status TEXT NOT NULL,
                        resolved_model TEXT, provider TEXT, response_id TEXT,
                        weights TEXT, p REAL, latency_ms REAL, cost TEXT,
                        reserved_cost TEXT NOT NULL, error TEXT,
                        PRIMARY KEY(kind, decision_id, arm)
                    );
                    INSERT INTO meta VALUES ('cohort_hash', '{cohort_hash}');
                """)
                db.commit()
            app = db.execute("PRAGMA application_id").fetchone()[0]
            saved = db.execute("SELECT value FROM meta WHERE key='cohort_hash'").fetchone()
            if app != _APP_ID or saved != (cohort_hash,):
                raise ValueError("not this Jev version-history ledger or cohort")
        os.chmod(path, 0o600)

    def _open(self) -> sqlite3.Connection:
        return sqlite3.connect(self.path.resolve().as_uri() + "?mode=rw", uri=True, timeout=1)

    @property
    def locked(self) -> bool:
        with closing(self._open()) as db:
            return bool(db.execute("SELECT 1 FROM calls WHERE status='uncertain' LIMIT 1").fetchone())

    def reserve(self, kind: str, decision_id: int, arm: str, requested_model: str,
                reserved_cost: Decimal) -> bool:
        if (kind not in ("preflight", "collect") or type(decision_id) is not int or not arm
                or not requested_model or reserved_cost <= 0):
            raise ValueError("invalid reservation")
        with closing(self._open()) as db:
            db.execute("BEGIN IMMEDIATE")
            if db.execute("SELECT 1 FROM calls WHERE status='uncertain' LIMIT 1").fetchone():
                db.rollback()
                return False
            count, exposure = db.execute(
                """SELECT count(*), coalesce(sum(CAST(
                       CASE WHEN status IN ('ok','invalid','error') AND cost IS NOT NULL
                            THEN cost ELSE reserved_cost END AS REAL)),0)
                   FROM calls"""
            ).fetchone()
            if count >= self.max_calls or Decimal(str(exposure)) + reserved_cost > self.max_usd:
                db.rollback()
                return False
            inserted = db.execute(
                """INSERT OR IGNORE INTO calls
                   (kind,decision_id,arm,requested_model,status,reserved_cost)
                   VALUES (?,?,?,?,'reserved',?)""",
                (kind, decision_id, arm, requested_model, str(reserved_cost)),
            ).rowcount
            db.commit()
            return bool(inserted)

    def settle(self, kind: str, decision_id: int, arm: str, *, status: str,
               raw: dict[str, Any], p: float | None, cost: Decimal,
               latency_ms: float, weights: dict[str, float] | None) -> None:
        if status not in ("ok", "invalid"):
            raise ValueError("invalid settled status")
        with closing(self._open()) as db, db:
            changed = db.execute(
                """UPDATE calls SET status=?,resolved_model=?,provider=?,response_id=?,
                   weights=?,p=?,latency_ms=?,cost=?
                   WHERE kind=? AND decision_id=? AND arm=? AND status='reserved'""",
                (status, raw["model"], raw["provider"], raw["id"],
                 json.dumps(weights, sort_keys=True) if weights is not None else None,
                 p, latency_ms, str(cost), kind, decision_id, arm),
            ).rowcount
            if changed != 1:
                raise sqlite3.IntegrityError("reservation settlement was not unique")

    def mark_uncertain(self, kind: str, decision_id: int, arm: str, error: str) -> None:
        with closing(self._open()) as db, db:
            db.execute(
                """UPDATE calls SET status='uncertain',error=?
                   WHERE kind=? AND decision_id=? AND arm=? AND status='reserved'""",
                (error[:200], kind, decision_id, arm),
            )

    def pin_model(self, arm: str, resolved: str) -> None:
        if arm not in (J14, J16) or not resolved:
            raise ValueError("invalid model pin")
        with closing(self._open()) as db, db:
            db.execute("INSERT OR IGNORE INTO models VALUES (?,?)", (arm, resolved))
            saved = db.execute("SELECT resolved FROM models WHERE arm=?", (arm,)).fetchone()
            if saved != (resolved,):
                raise ValueError("conflicting model identity")

    def models(self) -> dict[str, str]:
        with closing(self._open()) as db:
            return dict(db.execute("SELECT arm,resolved FROM models ORDER BY arm"))

    def results(self) -> dict[tuple[str, int], HistoryResult]:
        with closing(self._open()) as db:
            rows = db.execute(
                """SELECT arm,decision_id,status,p,cost,latency_ms,weights
                   FROM calls WHERE kind='collect' ORDER BY decision_id,arm"""
            )
            result = {}
            for arm, decision_id, status, p, cost, latency, weights in rows:
                result[arm, decision_id] = HistoryResult(
                    arm, decision_id, status, p, Decimal(cost) if cost is not None else None,
                    latency, json.loads(weights) if weights else None,
                )
            return result

    def summary(self) -> dict[str, Any]:
        with closing(self._open()) as db:
            statuses = dict(db.execute("SELECT status,count(*) FROM calls GROUP BY status"))
            cost = db.execute("SELECT coalesce(sum(CAST(cost AS REAL)),0) FROM calls").fetchone()[0]
            return {"statuses": statuses, "verified_cost_usd": cost,
                    "calls": sum(statuses.values()), "locked": "uncertain" in statuses}


def _verified(raw: object, expected: str, reservation: Decimal) -> tuple[dict[str, Any], Decimal] | None:
    if not isinstance(raw, dict):
        return None
    usage = raw.get("usage")
    cost = usage.get("cost") if isinstance(usage, dict) else None
    if (raw.get("model") != expected or raw.get("provider") != "TypeSafe"
            or not isinstance(raw.get("id"), str) or not raw["id"]
            or type(cost) not in (int, float) or not math.isfinite(cost) or cost < 0):
        return None
    bill = Decimal(str(cost))
    return (raw, bill) if bill <= reservation else None


def _prediction(row: HistoryRow, raw: dict[str, Any]) -> tuple[float | None, dict[str, float] | None]:
    if raw.get("truncated", False) is not False:
        return None, None
    answers = raw.get("answers")
    answer = answers.get("residual_direction") if (
        isinstance(answers, dict) and list(answers) == ["residual_direction"]
    ) else None
    p = choice_probability(
        row.state["historical_base_rates"]["price_higher_at_horizon"], answer,
    )
    probabilities = answer.get("probabilities") if isinstance(answer, dict) else None
    weights = ({key: float(value) for key, value in probabilities.items()}
               if isinstance(probabilities, dict) and p is not None else None)
    return p, weights


async def preflight_model(
    ledger: HistoryLedger, ask: Callable[[dict[str, Any]], Awaitable[dict[str, Any]]],
    arm: str, requested_model: str, expected_model: str, row: HistoryRow,
) -> str:
    payload = _wire_payload(requested_model, row)
    reservation = _reserved_cost(payload)
    if not ledger.reserve("preflight", 0, arm, requested_model, reservation):
        pinned = ledger.models().get(arm)
        if pinned:
            return pinned
        raise RuntimeError("preflight reservation unavailable")
    started = time.monotonic()
    try:
        raw = await ask(payload)
    except Exception as exc:
        ledger.mark_uncertain("preflight", 0, arm, type(exc).__name__)
        raise RuntimeError("preflight billing uncertain") from exc
    latency = (time.monotonic() - started) * 1000
    resolved = raw.get("model") if isinstance(raw, dict) else None
    identity_ok = resolved == expected_model if not expected_model.endswith("-") else (
        isinstance(resolved, str) and resolved.startswith(expected_model)
        and len(resolved) == len(expected_model) + 8 and resolved[-8:].isdigit()
    )
    checked = _verified(raw, resolved, reservation) if identity_ok else None
    if checked is None:
        ledger.mark_uncertain("preflight", 0, arm, "identity_or_billing")
        raise RuntimeError("preflight identity or billing unverified")
    raw, bill = checked
    p, weights = _prediction(row, raw)
    ledger.settle("preflight", 0, arm, status="ok" if p is not None else "invalid",
                  raw=raw, p=p, cost=bill, latency_ms=latency, weights=weights)
    if p is None:
        raise RuntimeError("preflight response invalid")
    ledger.pin_model(arm, resolved)
    return resolved


async def _collect_one(
    row: HistoryRow, arm: str, model: str, ledger: HistoryLedger,
    ask: Callable[[dict[str, Any]], Awaitable[dict[str, Any]]],
) -> None:
    payload = _wire_payload(model, row)
    reservation = _reserved_cost(payload)
    if not ledger.reserve("collect", row.decision_id, arm, model, reservation):
        return
    started = time.monotonic()
    try:
        raw = await ask(payload)
    except Exception as exc:
        ledger.mark_uncertain("collect", row.decision_id, arm, type(exc).__name__)
        return
    latency = (time.monotonic() - started) * 1000
    checked = _verified(raw, model, reservation)
    if checked is None:
        ledger.mark_uncertain("collect", row.decision_id, arm, "identity_or_billing")
        return
    raw, bill = checked
    p, weights = _prediction(row, raw)
    try:
        ledger.settle("collect", row.decision_id, arm, status="ok" if p is not None else "invalid",
                      raw=raw, p=p, cost=bill, latency_ms=latency, weights=weights)
    except sqlite3.Error:
        try:
            ledger.mark_uncertain("collect", row.decision_id, arm, "ledger_write")
        finally:
            raise


async def collect(
    cohort: FrozenCohort, ledger: HistoryLedger,
    ask: Callable[[dict[str, Any]], Awaitable[dict[str, Any]]], *,
    arms: Iterable[str] = (J14, J16), concurrency: int = 8,
) -> None:
    if type(concurrency) is not int or not 1 <= concurrency <= 32:
        raise ValueError("invalid concurrency")
    pins = ledger.models()
    requested = tuple(arms)
    if any(arm not in pins for arm in requested):
        raise ValueError("all collection arms must be pinned")
    work = [(row, arm, pins[arm]) for row in cohort.rows for arm in requested]
    cursor = 0
    mutex = asyncio.Lock()

    async def worker():
        nonlocal cursor
        while not ledger.locked:
            async with mutex:
                if cursor >= len(work):
                    return
                item = work[cursor]
                cursor += 1
            await _collect_one(*item, ledger, ask)

    await asyncio.gather(*(worker() for _ in range(concurrency)))


class _HttpTransport:
    def __init__(self, session: aiohttp.ClientSession, key: str):
        self.session = session
        self.key = key

    async def __call__(self, payload: dict[str, Any]) -> dict[str, Any]:
        async with self.session.post(
            OPENROUTER_BASE_URL + "/v1/systemone",
            data=_canonical(payload),
            headers={"Authorization": f"Bearer {self.key}", "Content-Type": "application/json"},
            allow_redirects=False,
        ) as response:
            if response.status != 200:
                raise RuntimeError(f"HTTP {response.status}")
            return json.loads(await response.text())


def load_api_key(path: Path | None = None) -> str:
    load_dotenv(path)
    key = os.environ.get("OPENROUTER_API_KEY", "").strip()
    if not key:
        raise RuntimeError("OPENROUTER_API_KEY is not set")
    return key


def _load_frozen(source: Path, output: Path) -> FrozenCohort:
    manifest = json.loads((output / "manifest.json").read_text())
    ids = manifest.get("decision_ids")
    if not isinstance(ids, list) or not ids or not all(type(value) is int for value in ids):
        raise ValueError("invalid frozen manifest")
    cohort = load_cohort(source, max_decision_id=max(ids))
    if cohort.sha256 != manifest.get("sha256") or [row.decision_id for row in cohort.rows] != ids:
        raise ValueError("source no longer matches frozen cohort")
    return cohort


async def _preflight_command(source: Path, output: Path) -> dict[str, Any]:
    cohort = _load_frozen(source, output)
    ledger = HistoryLedger(output / "journal.sqlite3", cohort.sha256)
    timeout = aiohttp.ClientTimeout(total=10)
    async with aiohttp.ClientSession(timeout=timeout) as session:
        ask = _HttpTransport(session, load_api_key())
        old = await preflight_model(ledger, ask, J14, RESOLVED, RESOLVED, cohort.rows[0])
        new = await preflight_model(ledger, ask, J16, J16_ALIAS, "typesafe/jev-1.16-", cohort.rows[0])
    return {"models": {J14: old, J16: new}, **ledger.summary()}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="command", required=True)
    freeze = sub.add_parser("freeze")
    freeze.add_argument("--source", type=Path, required=True)
    freeze.add_argument("--output", type=Path, required=True)
    freeze.add_argument("--max-decision-id", type=int)
    preflight = sub.add_parser("preflight")
    preflight.add_argument("--source", type=Path, required=True)
    preflight.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    if args.command == "freeze":
        cohort = load_cohort(args.source, max_decision_id=args.max_decision_id)
        path = freeze_manifest(cohort, args.output)
        print(json.dumps({"manifest": str(path), "sha256": cohort.sha256, "rows": len(cohort.rows),
                          "symbols": cohort.symbol_count, "bars": cohort.bar_count,
                          "actions": cohort.action_counts}, sort_keys=True))
    elif args.command == "preflight":
        print(json.dumps(asyncio.run(_preflight_command(args.source, args.output)), sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
