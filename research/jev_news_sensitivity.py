"""Research-only Jev 1.14 sensitivity test with private synthetic headlines."""
from __future__ import annotations

import argparse
import asyncio
import copy
import hashlib
import json
import math
import os
import random
import sqlite3
import tempfile
import time
from collections import Counter
from contextlib import closing
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from pathlib import Path
from typing import Any, Awaitable, Callable, Iterable

import aiohttp

from ctb.config import load_dotenv
from ctb.forex_choice import QUESTION, RESOLVED, choice_probability
from ctb.models import OPENROUTER_BASE_URL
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
_APP_ID = 0x4A4E5331  # JNS1
_PROVIDER = {
    "only": ["typesafe"],
    "allow_fallbacks": False,
    "max_price": {"prompt": 0.05, "completion": 0},
}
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


@dataclass(frozen=True)
class NewsResult:
    decision_id: int
    condition: str
    status: str
    p: float | None
    decision: str | None
    cost: Decimal | None
    latency_ms: float | None
    weights: dict[str, float] | None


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


def _wire_payload(case: NewsCase) -> dict[str, Any]:
    return {
        "model": RESOLVED,
        "provider": _PROVIDER,
        "state": case.state,
        "questions": {"residual_direction": QUESTION},
    }


def _reserved_cost(payload: dict[str, Any]) -> Decimal:
    return Decimal(len(_canonical(payload))) * Decimal("0.00000005")


class NewsLedger:
    def __init__(
        self,
        path: Path,
        sample_hash_value: str,
        *,
        max_calls: int = MAX_CALLS,
        max_usd: Decimal = MAX_USD,
    ):
        if (
            not isinstance(sample_hash_value, str)
            or len(sample_hash_value) != 64
            or type(max_calls) is not int
            or max_calls < 1
            or max_usd <= 0
        ):
            raise ValueError("invalid news ledger bounds")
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
                    CREATE TABLE models (name TEXT PRIMARY KEY, resolved TEXT NOT NULL);
                    CREATE TABLE calls (
                        kind TEXT NOT NULL,
                        decision_id INTEGER NOT NULL,
                        condition TEXT NOT NULL,
                        requested_model TEXT NOT NULL,
                        status TEXT NOT NULL,
                        resolved_model TEXT,
                        provider TEXT,
                        response_id TEXT,
                        weights TEXT,
                        p REAL,
                        decision TEXT,
                        latency_ms REAL,
                        cost TEXT,
                        reserved_cost TEXT NOT NULL,
                        error TEXT,
                        PRIMARY KEY(kind,decision_id,condition)
                    );
                    INSERT INTO meta VALUES ('sample_hash','{sample_hash_value}');
                """)
                db.commit()
            app = db.execute("PRAGMA application_id").fetchone()[0]
            saved = db.execute(
                "SELECT value FROM meta WHERE key='sample_hash'"
            ).fetchone()
            if app != _APP_ID or saved != (sample_hash_value,):
                raise ValueError("not this news ledger or sample")
        os.chmod(path, 0o600)

    def _open(self) -> sqlite3.Connection:
        return sqlite3.connect(
            self.path.resolve().as_uri() + "?mode=rw", uri=True, timeout=1,
        )

    @property
    def locked(self) -> bool:
        with closing(self._open()) as db:
            return bool(db.execute(
                "SELECT 1 FROM calls WHERE status='uncertain' LIMIT 1"
            ).fetchone())

    def reserve(
        self,
        kind: str,
        decision_id: int,
        condition: str,
        reserved_cost: Decimal,
    ) -> bool:
        if (
            kind not in ("preflight", "collect")
            or type(decision_id) is not int
            or condition not in (*CONDITIONS, "preflight")
            or reserved_cost <= 0
        ):
            raise ValueError("invalid news reservation")
        with closing(self._open()) as db:
            db.execute("BEGIN IMMEDIATE")
            if db.execute(
                "SELECT 1 FROM calls WHERE status='uncertain' LIMIT 1"
            ).fetchone():
                db.rollback()
                return False
            rows = db.execute(
                "SELECT status,cost,reserved_cost FROM calls"
            ).fetchall()
            exposure = sum(
                (
                    Decimal(cost)
                    if status in ("ok", "invalid") and cost is not None
                    else Decimal(reserved)
                    for status, cost, reserved in rows
                ),
                Decimal(0),
            )
            if len(rows) >= self.max_calls or exposure + reserved_cost > self.max_usd:
                db.rollback()
                return False
            inserted = db.execute(
                """INSERT OR IGNORE INTO calls
                   (kind,decision_id,condition,requested_model,status,reserved_cost)
                   VALUES (?,?,?,?,'reserved',?)""",
                (kind, decision_id, condition, RESOLVED, str(reserved_cost)),
            ).rowcount
            db.commit()
            return bool(inserted)

    def settle(
        self,
        kind: str,
        decision_id: int,
        condition: str,
        *,
        status: str,
        raw: dict[str, Any],
        p: float | None,
        decision: str | None,
        cost: Decimal,
        latency_ms: float,
        weights: dict[str, float] | None,
    ) -> None:
        if status not in ("ok", "invalid"):
            raise ValueError("invalid settled status")
        with closing(self._open()) as db, db:
            changed = db.execute(
                """UPDATE calls SET status=?,resolved_model=?,provider=?,response_id=?,
                   weights=?,p=?,decision=?,latency_ms=?,cost=?
                   WHERE kind=? AND decision_id=? AND condition=? AND status='reserved'""",
                (
                    status,
                    raw["model"],
                    raw["provider"],
                    raw["id"],
                    json.dumps(weights, sort_keys=True) if weights is not None else None,
                    p,
                    decision,
                    latency_ms,
                    str(cost),
                    kind,
                    decision_id,
                    condition,
                ),
            ).rowcount
            if changed != 1:
                raise sqlite3.IntegrityError("news settlement was not unique")

    def mark_uncertain(
        self, kind: str, decision_id: int, condition: str, error: str,
    ) -> None:
        with closing(self._open()) as db, db:
            db.execute(
                """UPDATE calls SET status='uncertain',error=?
                   WHERE kind=? AND decision_id=? AND condition=? AND status='reserved'""",
                (error[:200], kind, decision_id, condition),
            )

    def pin_model(self, resolved: str) -> None:
        if resolved != RESOLVED:
            raise ValueError("invalid news model identity")
        with closing(self._open()) as db, db:
            db.execute("INSERT OR IGNORE INTO models VALUES ('J14',?)", (resolved,))
            saved = db.execute(
                "SELECT resolved FROM models WHERE name='J14'"
            ).fetchone()
            if saved != (resolved,):
                raise ValueError("conflicting news model identity")

    def model(self) -> str | None:
        with closing(self._open()) as db:
            row = db.execute(
                "SELECT resolved FROM models WHERE name='J14'"
            ).fetchone()
            return row[0] if row else None

    def results(self) -> dict[tuple[int, str], NewsResult]:
        with closing(self._open()) as db:
            rows = db.execute(
                """SELECT decision_id,condition,status,p,decision,cost,latency_ms,weights
                   FROM calls WHERE kind='collect' ORDER BY decision_id,condition"""
            )
            return {
                (decision_id, condition): NewsResult(
                    decision_id,
                    condition,
                    status,
                    p,
                    decision,
                    Decimal(cost) if cost is not None else None,
                    latency,
                    json.loads(weights) if weights else None,
                )
                for decision_id, condition, status, p, decision, cost, latency, weights in rows
            }

    def summary(self) -> dict[str, Any]:
        with closing(self._open()) as db:
            statuses = dict(db.execute(
                "SELECT status,count(*) FROM calls GROUP BY status"
            ))
            cost = db.execute(
                "SELECT coalesce(sum(CAST(cost AS REAL)),0) FROM calls"
            ).fetchone()[0]
            return {
                "calls": sum(statuses.values()),
                "statuses": statuses,
                "verified_cost_usd": cost,
                "locked": "uncertain" in statuses,
            }


def _verified(
    raw: object, reservation: Decimal,
) -> tuple[dict[str, Any], Decimal] | None:
    if not isinstance(raw, dict):
        return None
    usage = raw.get("usage")
    cost = usage.get("cost") if isinstance(usage, dict) else None
    if (
        raw.get("model") != RESOLVED
        or raw.get("provider") != "TypeSafe"
        or not isinstance(raw.get("id"), str)
        or not raw["id"]
        or type(cost) not in (int, float)
        or not math.isfinite(cost)
        or cost < 0
    ):
        return None
    bill = Decimal(str(cost))
    return (raw, bill) if bill <= reservation else None


def _prediction(
    case: NewsCase, raw: dict[str, Any],
) -> tuple[float | None, str | None, dict[str, float] | None]:
    if raw.get("truncated", False) is not False:
        return None, None, None
    answers = raw.get("answers")
    answer = answers.get("residual_direction") if (
        isinstance(answers, dict) and list(answers) == ["residual_direction"]
    ) else None
    p = choice_probability(
        case.state["historical_base_rates"]["price_higher_at_horizon"], answer,
    )
    probabilities = answer.get("probabilities") if isinstance(answer, dict) else None
    weights = (
        {key: float(value) for key, value in probabilities.items()}
        if isinstance(probabilities, dict) and p is not None
        else None
    )
    decision = (
        "long" if p is not None and p >= 0.53
        else "short" if p is not None and p <= 0.47
        else "flat" if p is not None
        else None
    )
    return p, decision, weights


async def preflight_news_model(
    ledger: NewsLedger,
    ask: Callable[[dict[str, Any]], Awaitable[dict[str, Any]]],
    case: NewsCase,
) -> str:
    payload = _wire_payload(case)
    reservation = _reserved_cost(payload)
    if not ledger.reserve("preflight", 0, "preflight", reservation):
        pinned = ledger.model()
        if pinned:
            return pinned
        raise RuntimeError("preflight reservation unavailable")
    started = time.monotonic()
    try:
        raw = await ask(payload)
    except Exception as exc:
        ledger.mark_uncertain("preflight", 0, "preflight", type(exc).__name__)
        raise RuntimeError("preflight response unverified") from exc
    latency = (time.monotonic() - started) * 1000
    checked = _verified(raw, reservation)
    if checked is None:
        ledger.mark_uncertain("preflight", 0, "preflight", "identity_or_billing")
        raise RuntimeError("preflight identity or billing unverified")
    raw, bill = checked
    p, decision, weights = _prediction(case, raw)
    ledger.settle(
        "preflight",
        0,
        "preflight",
        status="ok" if p is not None else "invalid",
        raw=raw,
        p=p,
        decision=decision,
        cost=bill,
        latency_ms=latency,
        weights=weights,
    )
    if p is None:
        raise RuntimeError("preflight response unverified")
    ledger.pin_model(RESOLVED)
    return RESOLVED


async def _collect_one(
    case: NewsCase,
    ledger: NewsLedger,
    ask: Callable[[dict[str, Any]], Awaitable[dict[str, Any]]],
) -> None:
    payload = _wire_payload(case)
    reservation = _reserved_cost(payload)
    if not ledger.reserve("collect", case.decision_id, case.condition, reservation):
        return
    started = time.monotonic()
    try:
        raw = await ask(payload)
    except Exception as exc:
        ledger.mark_uncertain(
            "collect", case.decision_id, case.condition, type(exc).__name__,
        )
        return
    latency = (time.monotonic() - started) * 1000
    checked = _verified(raw, reservation)
    if checked is None:
        ledger.mark_uncertain(
            "collect", case.decision_id, case.condition, "identity_or_billing",
        )
        return
    raw, bill = checked
    p, decision, weights = _prediction(case, raw)
    try:
        ledger.settle(
            "collect",
            case.decision_id,
            case.condition,
            status="ok" if p is not None else "invalid",
            raw=raw,
            p=p,
            decision=decision,
            cost=bill,
            latency_ms=latency,
            weights=weights,
        )
    except sqlite3.Error:
        ledger.mark_uncertain(
            "collect", case.decision_id, case.condition, "ledger_write",
        )
        raise


async def collect_news(
    cases: Iterable[NewsCase],
    ledger: NewsLedger,
    ask: Callable[[dict[str, Any]], Awaitable[dict[str, Any]]],
    *,
    concurrency: int = 8,
) -> None:
    if ledger.model() != RESOLVED:
        raise ValueError("dated Jev 1.14 must be pinned before collection")
    if type(concurrency) is not int or not 1 <= concurrency <= 32:
        raise ValueError("invalid concurrency")
    work = list(cases)
    random.Random(14102026).shuffle(work)
    cursor = 0
    mutex = asyncio.Lock()

    async def worker() -> None:
        nonlocal cursor
        while not ledger.locked:
            async with mutex:
                if cursor >= len(work):
                    return
                case = work[cursor]
                cursor += 1
            await _collect_one(case, ledger, ask)

    await asyncio.gather(*(worker() for _ in range(concurrency)))


class HttpTransport:
    def __init__(self, session: aiohttp.ClientSession, key: str):
        self.session = session
        self.key = key

    async def __call__(self, payload: dict[str, Any]) -> dict[str, Any]:
        async with self.session.post(
            OPENROUTER_BASE_URL + "/v1/systemone",
            data=_canonical(payload),
            headers={
                "Authorization": f"Bearer {self.key}",
                "Content-Type": "application/json",
            },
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


def _load_frozen_cases(
    source: Path, history_output: Path, output: Path,
) -> tuple[tuple[HistoryRow, ...], tuple[NewsCase, ...], str]:
    cohort, archived = load_history_source(source, history_output)
    manifest = json.loads((output / "manifest.json").read_text())
    sample = select_sample(cohort, archived)
    if (
        manifest.get("decision_ids") != [row.decision_id for row in sample]
        or manifest.get("sample_hash") != sample_hash(sample)
        or manifest.get("case_count") != len(sample) * len(CONDITIONS)
    ):
        raise ValueError("frozen news manifest mismatch")
    return sample, build_cases(sample), sample_hash(sample)


async def _preflight_command(
    source: Path, history_output: Path, output: Path,
) -> dict[str, Any]:
    _, cases, digest = _load_frozen_cases(source, history_output, output)
    ledger = NewsLedger(output / "journal.sqlite3", digest)
    timeout = aiohttp.ClientTimeout(total=10)
    async with aiohttp.ClientSession(timeout=timeout) as session:
        model = await preflight_news_model(
            ledger, HttpTransport(session, load_api_key()), cases[0],
        )
    return {"model": model, **ledger.summary()}


async def _collect_command(
    source: Path, history_output: Path, output: Path, concurrency: int,
) -> dict[str, Any]:
    _, cases, digest = _load_frozen_cases(source, history_output, output)
    ledger = NewsLedger(output / "journal.sqlite3", digest)
    timeout = aiohttp.ClientTimeout(total=10)
    async with aiohttp.ClientSession(timeout=timeout) as session:
        await collect_news(
            cases,
            ledger,
            HttpTransport(session, load_api_key()),
            concurrency=concurrency,
        )
    return {"model": ledger.model(), **ledger.summary()}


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
    preflight = sub.add_parser("preflight")
    preflight.add_argument("--source", type=Path, required=True)
    preflight.add_argument("--history-output", type=Path, required=True)
    preflight.add_argument("--output", type=Path, required=True)
    collection = sub.add_parser("collect")
    collection.add_argument("--source", type=Path, required=True)
    collection.add_argument("--history-output", type=Path, required=True)
    collection.add_argument("--output", type=Path, required=True)
    collection.add_argument("--concurrency", type=int, default=8)
    args = parser.parse_args(argv)
    if args.command == "freeze":
        print(json.dumps(_freeze_command(args.source, args.history_output, args.output), sort_keys=True))
    elif args.command == "preflight":
        print(json.dumps(asyncio.run(_preflight_command(
            args.source, args.history_output, args.output,
        )), sort_keys=True))
    elif args.command == "collect":
        print(json.dumps(asyncio.run(_collect_command(
            args.source, args.history_output, args.output, args.concurrency,
        )), sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
