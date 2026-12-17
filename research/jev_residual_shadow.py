"""Fixture-only sampling and logging for the Jev Forex comparison."""

from __future__ import annotations

import json
import math
import os
import sqlite3
from collections.abc import Callable, Iterable
from copy import deepcopy
from dataclasses import asdict, dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any, Literal

from ctb.ensemble import symmetrize
from ctb.forex_choice import BASE_KEY, MODEL, QUESTION, choice_probability as _choice_probability
from ctb.kairos.questions import build_questions

HORIZON_MIN = 240
HORIZON = timedelta(minutes=HORIZON_MIN)
_CHOICE_QUESTION = QUESTION | {
    "instructions": QUESTION["instructions"].replace("observations available at the snapshot", "synthetic observations"),
}


def _aware(value: object) -> bool:
    return isinstance(value, datetime) and value.utcoffset() is not None


def _utc(value: datetime) -> datetime:
    # Leave invalid fixture inputs for the boundary validator, not local-time coercion.
    return value.astimezone(UTC) if _aware(value) else value


@dataclass(frozen=True)
class Snapshot:
    id: str
    symbol: str
    account_id: str
    account_mode: str
    model_id: str
    tf: str
    horizon_min: int
    bar_close_at: datetime
    available_at: datetime
    state: dict[str, Any]
    p_base: float
    sl_bp: float
    tp_bp: float
    has_event: bool
    hard_gates_clear: bool | None
    symmetrize: bool

    def __post_init__(self) -> None:
        object.__setattr__(self, "bar_close_at", _utc(self.bar_close_at))
        object.__setattr__(self, "available_at", _utc(self.available_at))


def _finite(value: object) -> bool:
    # Avoid float conversion on arbitrarily large integers from malformed fixtures.
    return type(value) is int or (type(value) is float and math.isfinite(value))


def _bounded(value: object, low: float, high: float) -> bool:
    return _finite(value) and low <= value <= high


def _valid_geometry(row: Snapshot) -> bool:
    return (
        _bounded(row.p_base, 0, 1)
        and _bounded(row.sl_bp, 0, 10000) and row.sl_bp > 0
        and _bounded(row.tp_bp, 0, 10000) and row.tp_bp > 0
    )


def select_candidates(
    rows: Iterable[Snapshot], *, demo_account_id: str, symbols: frozenset[str],
    start: datetime, end: datetime, max_age: timedelta,
) -> list[Snapshot]:
    """Reserve nonoverlapping horizons in as-available order, before seeing answers."""
    start, end = _utc(start), _utc(end)
    if not (_aware(start) and _aware(end) and start < end and 0 <= max_age.total_seconds() < HORIZON.total_seconds()):
        raise ValueError("invalid cohort bounds or maximum age")
    seen: dict[str, Snapshot] = {}
    eligible = []
    for row in rows:
        if row.id in seen:
            if seen[row.id] != row:
                raise ValueError(f"conflicting snapshot for {row.id}")
            continue
        seen[row.id] = row
        if not (
            demo_account_id and row.account_mode == "demo" and row.account_id == demo_account_id
            and row.symbol in symbols and row.model_id == MODEL and row.tf == "15"
            and row.horizon_min == HORIZON_MIN and row.has_event is True and row.hard_gates_clear is True
            and type(row.symmetrize) is bool and _valid_geometry(row)
            and _aware(row.bar_close_at) and _aware(row.available_at)
            and start <= row.bar_close_at <= row.available_at < end
            and row.available_at - row.bar_close_at <= max_age
        ):
            continue
        eligible.append(row)
    reserved_until: dict[str, datetime] = {}
    selected = []
    for row in sorted(eligible, key=lambda r: (r.available_at, r.id)):
        if row.bar_close_at >= reserved_until.get(row.symbol, start):
            selected.append(row)
            reserved_until[row.symbol] = row.bar_close_at + HORIZON
    return selected


Arm = Literal["A", "B", "C"]
Status = Literal["pending", "ok", "invalid", "error", "late", "interrupted"]
FixturePredictor = Callable[[Literal["A", "B"], Literal["real", "mirror"], dict, dict], object]


@dataclass(frozen=True)
class Prediction:
    status: Status
    p: float | None = None
    received_at: datetime | None = None

    def __post_init__(self) -> None:
        if self.received_at is not None:
            object.__setattr__(self, "received_at", _utc(self.received_at))


@dataclass(frozen=True)
class Opportunity:
    run_id: str
    snapshot: Snapshot
    deadline: datetime
    predictions: dict[Arm, Prediction]

    def __post_init__(self) -> None:
        object.__setattr__(self, "deadline", _utc(self.deadline))


def _iso(value: datetime) -> str:
    return value.astimezone(UTC).isoformat()


_APPLICATION_ID = 0x4A465832  # JFX2: choice-margin-v1, not the signed-delta prototype


class ShadowStore:
    """Private fixture journal; never initialize or migrate any existing database."""

    def __init__(self, path: Path):
        created = False
        try:
            fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        except FileExistsError:
            pass
        else:
            os.close(fd)
            created = True
        self._db = sqlite3.connect(path.resolve().as_uri() + "?mode=rw", uri=True)
        try:
            if created:
                self._db.executescript(f"""
                    BEGIN;
                    PRAGMA application_id = {_APPLICATION_ID};
                    CREATE TABLE opportunities (
                        run_id TEXT NOT NULL, id TEXT NOT NULL, available_at TEXT NOT NULL,
                        snapshot TEXT NOT NULL, deadline TEXT NOT NULL, PRIMARY KEY (run_id, id)
                    );
                    CREATE TABLE predictions (
                        run_id TEXT NOT NULL, id TEXT NOT NULL, arm TEXT NOT NULL,
                        status TEXT NOT NULL, p REAL, received_at TEXT, PRIMARY KEY (run_id, id, arm),
                        FOREIGN KEY (run_id, id) REFERENCES opportunities (run_id, id)
                    );
                    COMMIT;
                """)
            elif self._db.execute("PRAGMA application_id").fetchone()[0] != _APPLICATION_ID:
                raise ValueError("not a Jev fixture journal")
            self._db.execute("PRAGMA foreign_keys=ON")
        except BaseException:
            self._db.close()
            raise

    def __enter__(self) -> ShadowStore:
        return self

    def __exit__(self, *exc: object) -> None:
        self._db.close()

    def _reserve(self, run_id: str, row: Snapshot, deadline: datetime) -> bool:
        data = asdict(row) | {"bar_close_at": _iso(row.bar_close_at), "available_at": _iso(row.available_at)}
        payload = json.dumps(data, sort_keys=True, allow_nan=False)
        due = _iso(deadline)
        with self._db:
            inserted = self._db.execute(
                "INSERT INTO opportunities VALUES (?, ?, ?, ?, ?) ON CONFLICT (run_id,id) DO NOTHING",
                (run_id, row.id, data["available_at"], payload, due),
            )
            if not inserted.rowcount:
                saved = self._db.execute(
                    "SELECT snapshot, deadline FROM opportunities WHERE run_id=? AND id=?", (run_id, row.id),
                ).fetchone()
                if saved != (payload, due):
                    raise ValueError(f"conflicting reservation for {row.id}")
                return False
            self._db.executemany("INSERT INTO predictions VALUES (?, ?, ?, ?, ?, ?)", [
                (run_id, row.id, "A", "pending", None, None),
                (run_id, row.id, "B", "pending", None, None),
                (run_id, row.id, "C", "ok", row.p_base, data["available_at"]),
            ])
        return True

    def _finish(self, run_id: str, id: str, arm: Arm, prediction: Prediction) -> None:
        with self._db:
            self._db.execute(
                "UPDATE predictions SET status=?, p=?, received_at=? WHERE run_id=? AND id=? AND arm=? AND status='pending'",
                (prediction.status, prediction.p,
                 _iso(prediction.received_at) if prediction.received_at else None, run_id, id, arm),
            )

    def recover_interrupted(self, run_id: str) -> None:
        """Call only after the previous writer has stopped. Never resend a request."""
        with self._db:
            self._db.execute(
                "UPDATE predictions SET status='interrupted' WHERE run_id=? AND status='pending'", (run_id,),
            )

    def read(self, run_id: str) -> list[Opportunity]:
        rows: dict[str, Opportunity] = {}
        for id, payload, deadline, arm, status, p, received in self._db.execute(
            """SELECT o.id, o.snapshot, o.deadline, p.arm, p.status, p.p, p.received_at
               FROM opportunities o JOIN predictions p USING(run_id, id)
               WHERE o.run_id=? ORDER BY o.available_at, o.id, p.arm""", (run_id,),
        ):
            if id not in rows:
                data = json.loads(payload)
                for key in ("bar_close_at", "available_at"):
                    data[key] = datetime.fromisoformat(data[key])
                rows[id] = Opportunity(run_id, Snapshot(**data), datetime.fromisoformat(deadline), {})
            rows[id].predictions[arm] = Prediction(status, p, datetime.fromisoformat(received) if received else None)
        return list(rows.values())


def _leg(arm: Literal["A", "B"], view: Literal["real", "mirror"], state: dict,
         question: dict, ask: FixturePredictor, available: datetime, deadline: datetime) -> Prediction:
    try:
        result = ask(arm, view, deepcopy(state), deepcopy(question))
    except Exception:  # an isolated fixture transport failure; process interrupts still propagate
        return Prediction("error")
    if not isinstance(result, tuple) or len(result) != 2 or not _aware(result[1]):
        return Prediction("invalid")
    value, at = result[0], _utc(result[1])
    if at > deadline:
        return Prediction("late", received_at=at)
    if at < available:
        return Prediction("invalid", received_at=at)
    if arm == "A":
        p = float(value) if _bounded(value, 0, 1) else None
    else:
        p = _choice_probability(state["historical_base_rates"][BASE_KEY], value)
    return Prediction("ok" if p is not None else "invalid", p, at)


def record_opportunity(
    run_id: str, candidate: Snapshot, *, store: ShadowStore,
    ask: FixturePredictor, deadline: datetime,
) -> None:
    """Record exactly one A/B/C opportunity via an injected, fixture-only predictor."""
    row = candidate
    deadline = _utc(deadline)
    if not (
        row.account_mode == "demo" and row.model_id == MODEL and row.tf == "15"
        and row.horizon_min == HORIZON_MIN and row.has_event is True and row.hard_gates_clear is True
        and type(row.symmetrize) is bool and _valid_geometry(row)
        and all(_aware(ts) for ts in (row.bar_close_at, row.available_at, deadline))
        and row.bar_close_at <= row.available_at <= deadline < row.bar_close_at + HORIZON
    ):
        raise ValueError("invalid fixture opportunity or deadline")
    real = row.state
    rates = real.get("historical_base_rates")
    base = rates.get(BASE_KEY) if isinstance(rates, dict) else None
    if not _bounded(base, 0, 1) or base != row.p_base:
        raise ValueError("state and recorded baseline disagree")
    mirrored = None
    if row.symmetrize:
        # ctb.features imports runtime config, which can create a custom home or
        # consume a supervised restart file on first import. Keep fixtures out of it.
        if os.environ.get("CTB_HOME") or os.environ.get("CTB_SUPERVISED") == "1":
            raise ValueError("the mirror needs an isolated fixture process without a runtime home or supervisor")
        from ctb.features import mirror_state

        mirrored = mirror_state(real)
    if not store._reserve(run_id, row, deadline):
        return
    a = build_questions(row.sl_bp, row.tp_bp, HORIZON_MIN)["direction"]
    for arm, question in (("A", a), ("B", _CHOICE_QUESTION)):
        real_result = _leg(arm, "real", real, question, ask, row.available_at, deadline)
        result = real_result
        if mirrored is not None:
            other = _leg(arm, "mirror", mirrored, question, ask, row.available_at, deadline)
            if real_result.p is not None and other.p is not None:
                parsed = symmetrize({"direction": {"p": real_result.p}}, {"direction": {"p": other.p}})
                result = Prediction("ok", parsed["direction"]["p"], max(real_result.received_at, other.received_at))
            elif real_result.p is not None:
                result = other
        store._finish(run_id, row.id, arm, result)
