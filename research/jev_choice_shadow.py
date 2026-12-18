"""Private records for the prospective ``choice-margin-v1`` shadow."""

from __future__ import annotations

import json
import math
import os
import sqlite3
from dataclasses import asdict, dataclass, field
from datetime import UTC, datetime, timedelta
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any, Literal

PredictionStatus = Literal["pending", "ok", "error", "invalid", "late", "interrupted"]
_APPLICATION_ID = 0x4A464333  # JFC3


def _aware(value: object) -> bool:
    return isinstance(value, datetime) and value.utcoffset() is not None


def _utc(value: datetime) -> datetime:
    if not _aware(value):
        raise ValueError("timestamp must be timezone-aware")
    return value.astimezone(UTC)


def _finite(value: object) -> bool:
    return type(value) in (int, float) and math.isfinite(value)


def _jsonable(value: Any) -> bool:
    if value is None or isinstance(value, (str, bool)):
        return True
    if _finite(value):
        return True
    if isinstance(value, (list, tuple)):
        return all(_jsonable(item) for item in value)
    if isinstance(value, dict):
        return all(isinstance(key, str) and _jsonable(item) for key, item in value.items())
    return False


def _canonical(value: Any) -> str:
    if not _jsonable(value):
        raise ValueError("record contains unsupported or non-finite JSON")
    return json.dumps(value, allow_nan=False, separators=(",", ":"), sort_keys=True)


def _iso(value: datetime) -> str:
    return _utc(value).isoformat()


@dataclass(frozen=True)
class ChoiceSnapshot:
    id: str
    symbol: str
    account_id: str
    account_mode: str
    model_id: str
    tf: str
    horizon_min: int
    bar_close_at: datetime
    available_at: datetime
    state: dict
    p_base: float
    reference_price: float
    events: tuple[str, ...]
    hard_gates: tuple[str, ...]
    quality_gates: tuple[str, ...]
    model_drift: bool
    quote: dict

    def __post_init__(self) -> None:
        object.__setattr__(self, "bar_close_at", _utc(self.bar_close_at))
        object.__setattr__(self, "available_at", _utc(self.available_at))
        rates = self.state.get("historical_base_rates") if isinstance(self.state, dict) else None
        base = rates.get("price_higher_at_horizon") if isinstance(rates, dict) else None
        valid = (
            bool(self.id)
            and bool(self.symbol)
            and bool(self.account_id)
            and self.account_mode == "demo"
            and bool(self.model_id)
            and self.tf == "15"
            and self.horizon_min == 240
            and self.bar_close_at <= self.available_at
            and _finite(self.p_base)
            and 0 <= self.p_base <= 1
            and base == self.p_base
            and _finite(self.reference_price)
            and self.reference_price > 0
            and isinstance(self.events, tuple)
            and bool(self.events)
            and all(isinstance(item, str) and item for item in self.events)
            and all(isinstance(item, str) and item for item in self.hard_gates)
            and all(isinstance(item, str) and item for item in self.quality_gates)
            and type(self.model_drift) is bool
            and isinstance(self.quote, dict)
            and _jsonable(self.state)
            and _jsonable(self.quote)
        )
        if not valid:
            raise ValueError("invalid Choice snapshot")


@dataclass(frozen=True)
class ChoicePrediction:
    status: PredictionStatus
    p: float | None = None
    received_at: datetime | None = None
    raw_response: dict = field(default_factory=dict)
    usage: dict = field(default_factory=dict)
    latency_ms: float | None = None
    cost_usd: str | None = None

    def __post_init__(self) -> None:
        if self.status not in ("pending", "ok", "error", "invalid", "late", "interrupted"):
            raise ValueError("invalid prediction status")
        if self.received_at is not None:
            object.__setattr__(self, "received_at", _utc(self.received_at))
        if self.p is not None and not (_finite(self.p) and 0 <= self.p <= 1):
            raise ValueError("invalid prediction probability")
        if self.status == "ok" and (self.p is None or self.received_at is None):
            raise ValueError("successful prediction lacks value or timestamp")
        if self.latency_ms is not None and not (_finite(self.latency_ms) and self.latency_ms >= 0):
            raise ValueError("invalid prediction latency")
        if not (_jsonable(self.raw_response) and _jsonable(self.usage)):
            raise ValueError("invalid prediction metadata")
        if self.cost_usd is not None:
            try:
                cost = Decimal(self.cost_usd)
            except (InvalidOperation, ValueError):
                raise ValueError("invalid prediction cost") from None
            if not cost.is_finite() or cost < 0:
                raise ValueError("invalid prediction cost")


@dataclass(frozen=True)
class ChoiceOutcome:
    observed_at: datetime
    source_time_s: float
    bid: float
    ask: float
    midpoint: float
    direction: int

    def __post_init__(self) -> None:
        object.__setattr__(self, "observed_at", _utc(self.observed_at))
        if not (
            all(_finite(value) for value in (self.source_time_s, self.bid, self.ask, self.midpoint))
            and 0 < self.bid <= self.ask
            and self.midpoint == (self.bid + self.ask) / 2
            and type(self.direction) is int
            and self.direction in (0, 1)
        ):
            raise ValueError("invalid Choice outcome")


@dataclass(frozen=True)
class ChoiceOpportunity:
    run_id: str
    snapshot: ChoiceSnapshot
    deadline: datetime
    prediction: ChoicePrediction
    outcome: ChoiceOutcome | None

    def __post_init__(self) -> None:
        object.__setattr__(self, "deadline", _utc(self.deadline))


def _snapshot_payload(row: ChoiceSnapshot) -> str:
    data = asdict(row)
    data["bar_close_at"] = _iso(row.bar_close_at)
    data["available_at"] = _iso(row.available_at)
    return _canonical(data)


class ChoiceShadowStore:
    """Append-only study journal; never creates over or migrates another file."""

    def __init__(self, path: Path, *, resume: bool = False):
        if not resume:
            try:
                fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
            except FileExistsError:
                raise
            else:
                os.close(fd)
        self._db = sqlite3.connect(path.resolve().as_uri() + "?mode=rw", uri=True)
        try:
            if resume:
                try:
                    app = self._db.execute("PRAGMA application_id").fetchone()[0]
                except sqlite3.DatabaseError as exc:
                    raise ValueError("not a Choice shadow journal") from exc
                if app != _APPLICATION_ID:
                    raise ValueError("not a Choice shadow journal")
            else:
                self._db.executescript(f"""
                    BEGIN;
                    PRAGMA application_id = {_APPLICATION_ID};
                    CREATE TABLE opportunities (
                        run_id TEXT NOT NULL,
                        id TEXT NOT NULL,
                        available_at TEXT NOT NULL,
                        snapshot TEXT NOT NULL,
                        deadline TEXT NOT NULL,
                        PRIMARY KEY (run_id, id)
                    );
                    CREATE TABLE predictions (
                        run_id TEXT NOT NULL,
                        id TEXT NOT NULL,
                        status TEXT NOT NULL,
                        p REAL,
                        received_at TEXT,
                        raw_response TEXT NOT NULL,
                        usage TEXT NOT NULL,
                        latency_ms REAL,
                        cost_usd TEXT,
                        PRIMARY KEY (run_id, id),
                        FOREIGN KEY (run_id, id) REFERENCES opportunities (run_id, id)
                    );
                    CREATE TABLE outcomes (
                        run_id TEXT NOT NULL,
                        id TEXT NOT NULL,
                        observed_at TEXT NOT NULL,
                        source_time_s REAL NOT NULL,
                        bid REAL NOT NULL,
                        ask REAL NOT NULL,
                        midpoint REAL NOT NULL,
                        direction INTEGER NOT NULL,
                        PRIMARY KEY (run_id, id),
                        FOREIGN KEY (run_id, id) REFERENCES opportunities (run_id, id)
                    );
                    COMMIT;
                """)
            self._db.execute("PRAGMA foreign_keys=ON")
        except BaseException:
            self._db.close()
            raise

    def __enter__(self) -> ChoiceShadowStore:
        return self

    def __exit__(self, *_: object) -> None:
        self._db.close()

    def reserve(self, run_id: str, snapshot: ChoiceSnapshot, deadline: datetime) -> bool:
        if not run_id or not _aware(deadline):
            raise ValueError("invalid reservation identity or deadline")
        due = _utc(deadline)
        if not snapshot.available_at <= due < snapshot.bar_close_at + timedelta(minutes=240):
            raise ValueError("invalid prediction deadline")
        payload = _snapshot_payload(snapshot)
        with self._db:
            self._db.execute("BEGIN IMMEDIATE")
            inserted = self._db.execute(
                "INSERT INTO opportunities VALUES (?, ?, ?, ?, ?) ON CONFLICT(run_id,id) DO NOTHING",
                (run_id, snapshot.id, _iso(snapshot.available_at), payload, _iso(due)),
            )
            if not inserted.rowcount:
                saved = self._db.execute(
                    "SELECT snapshot, deadline FROM opportunities WHERE run_id=? AND id=?",
                    (run_id, snapshot.id),
                ).fetchone()
                if saved != (payload, _iso(due)):
                    raise ValueError(f"conflicting reservation for {snapshot.id}")
                return False
            self._db.execute(
                "INSERT INTO predictions VALUES (?, ?, 'pending', NULL, NULL, '{}', '{}', NULL, NULL)",
                (run_id, snapshot.id),
            )
        return True

    def finish(self, run_id: str, snapshot_id: str, prediction: ChoicePrediction) -> None:
        if prediction.status == "pending":
            raise ValueError("cannot finish with pending status")
        with self._db:
            self._db.execute("BEGIN IMMEDIATE")
            changed = self._db.execute(
                """UPDATE predictions
                   SET status=?, p=?, received_at=?, raw_response=?, usage=?, latency_ms=?, cost_usd=?
                   WHERE run_id=? AND id=? AND status='pending'""",
                (
                    prediction.status,
                    prediction.p,
                    _iso(prediction.received_at) if prediction.received_at else None,
                    _canonical(prediction.raw_response),
                    _canonical(prediction.usage),
                    prediction.latency_ms,
                    prediction.cost_usd,
                    run_id,
                    snapshot_id,
                ),
            )
            if changed.rowcount != 1:
                raise ValueError("prediction already finished or was never reserved")

    def label(self, run_id: str, snapshot_id: str, outcome: ChoiceOutcome) -> None:
        try:
            with self._db:
                self._db.execute("BEGIN IMMEDIATE")
                self._db.execute(
                    "INSERT INTO outcomes VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                    (
                        run_id,
                        snapshot_id,
                        _iso(outcome.observed_at),
                        outcome.source_time_s,
                        outcome.bid,
                        outcome.ask,
                        outcome.midpoint,
                        outcome.direction,
                    ),
                )
        except sqlite3.IntegrityError as exc:
            if self._db.execute(
                "SELECT 1 FROM outcomes WHERE run_id=? AND id=?", (run_id, snapshot_id)
            ).fetchone():
                raise ValueError("outcome already labelled") from exc
            raise ValueError("outcome was never reserved") from exc

    def recover_interrupted(self, run_id: str) -> None:
        with self._db:
            self._db.execute("BEGIN IMMEDIATE")
            self._db.execute(
                "UPDATE predictions SET status='interrupted' WHERE run_id=? AND status='pending'",
                (run_id,),
            )

    def read(self, run_id: str) -> list[ChoiceOpportunity]:
        rows = []
        query = """
            SELECT o.snapshot, o.deadline,
                   p.status, p.p, p.received_at, p.raw_response, p.usage, p.latency_ms, p.cost_usd,
                   x.observed_at, x.source_time_s, x.bid, x.ask, x.midpoint, x.direction
            FROM opportunities o
            JOIN predictions p USING(run_id, id)
            LEFT JOIN outcomes x USING(run_id, id)
            WHERE o.run_id=?
            ORDER BY o.available_at, o.id
        """
        for raw in self._db.execute(query, (run_id,)):
            data = json.loads(raw[0])
            data["bar_close_at"] = datetime.fromisoformat(data["bar_close_at"])
            data["available_at"] = datetime.fromisoformat(data["available_at"])
            for key in ("events", "hard_gates", "quality_gates"):
                data[key] = tuple(data[key])
            shot = ChoiceSnapshot(**data)
            pred = ChoicePrediction(
                raw[2],
                raw[3],
                datetime.fromisoformat(raw[4]) if raw[4] else None,
                json.loads(raw[5]),
                json.loads(raw[6]),
                raw[7],
                raw[8],
            )
            result = None
            if raw[9] is not None:
                result = ChoiceOutcome(datetime.fromisoformat(raw[9]), *raw[10:15])
            rows.append(
                ChoiceOpportunity(run_id, shot, datetime.fromisoformat(raw[1]), pred, result)
            )
        return rows
