"""Durable single-call reservations for the prospective ``choice-margin-v1`` shadow.

No network or execution client. Any unknown or excessive bill permanently blocks
new reservations instead of guessing the spend.
"""

from __future__ import annotations

import os
import sqlite3
from datetime import UTC, date, datetime, time
from decimal import Decimal
from pathlib import Path

from .jev_forex_observer import FX

MAX_CALLS = 1700
PER_CALL_USD = Decimal("0.001")
SESSION_DATES = frozenset(date(2027, 1, i) for i in (
    4, 5, 6, 7, 8, 11, 12, 13, 14, 15, 18, 19, 20, 21, 22, 25, 26, 27, 28, 29,
))
_APP_ID = 0x4A464334  # JFC4


def _bar_key(symbol: str, close: datetime) -> int:
    if symbol not in FX or not isinstance(close, datetime) or close.utcoffset() is None:
        raise ValueError("unapproved symbol or naive close")
    utc = close.astimezone(UTC)
    if (
        utc.date() not in SESSION_DATES
        or utc.time() > time(17, 30)
        or utc.minute % 15
        or utc.second
        or utc.microsecond
    ):
        raise ValueError("close is outside the frozen study window")
    return int(utc.timestamp())


class ChoiceBudgetLedger:
    """Reserve each single call once; any unknown bill permanently halts new spend."""

    def __init__(self, path: Path, *, cap_calls: int = MAX_CALLS, resume: bool = False):
        if type(cap_calls) is not int or not 1 <= cap_calls <= MAX_CALLS:
            raise ValueError("unapproved call ceiling")
        if not resume:
            fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
            os.close(fd)
        self._db = sqlite3.connect(path.resolve().as_uri() + "?mode=rw", uri=True)
        try:
            if resume:
                try:
                    app = self._db.execute("PRAGMA application_id").fetchone()[0]
                except sqlite3.DatabaseError as exc:
                    raise ValueError("not a Choice budget journal") from exc
                if app != _APP_ID:
                    raise ValueError("not a Choice budget journal")
                if self._db.execute("SELECT cap_calls FROM guard").fetchone() != (cap_calls,):
                    raise ValueError("budget changed since the journal was sealed")
                with self._db:
                    self._db.execute(
                        "UPDATE guard SET halted=1 WHERE EXISTS (SELECT 1 FROM calls WHERE cost IS NULL)"
                    )
            else:
                self._db.executescript(f"""
                    BEGIN;
                    PRAGMA application_id = {_APP_ID};
                    CREATE TABLE guard (cap_calls INTEGER NOT NULL, halted INTEGER NOT NULL);
                    CREATE TABLE calls (
                        symbol TEXT NOT NULL, bar INTEGER NOT NULL, cost TEXT,
                        PRIMARY KEY(symbol, bar)
                    );
                    INSERT INTO guard VALUES ({cap_calls}, 0);
                    COMMIT;
                """)
        except BaseException:
            self._db.close()
            raise

    def __enter__(self) -> ChoiceBudgetLedger:
        return self

    def __exit__(self, *_: object) -> None:
        self._db.close()

    def reserve(self, symbol: str, close: datetime) -> bool:
        bar = _bar_key(symbol, close)
        with self._db:
            self._db.execute("BEGIN IMMEDIATE")
            cap, halted = self._db.execute("SELECT cap_calls, halted FROM guard").fetchone()
            n = self._db.execute("SELECT count(*) FROM calls").fetchone()[0]
            prior = self._db.execute(
                "SELECT 1 FROM calls WHERE symbol=? AND abs(bar-?)<14400 LIMIT 1", (symbol, bar),
            ).fetchone()
            if halted or n + 1 > cap or prior:
                return False
            self._db.execute("INSERT INTO calls(symbol, bar) VALUES (?, ?)", (symbol, bar))
        return True

    def settle(self, symbol: str, close: datetime, cost: Decimal | None) -> bool:
        bar = _bar_key(symbol, close)
        valid = isinstance(cost, Decimal) and cost.is_finite() and 0 <= cost <= PER_CALL_USD
        with self._db:
            self._db.execute("BEGIN IMMEDIATE")
            row = self._db.execute(
                "SELECT cost FROM calls WHERE symbol=? AND bar=?", (symbol, bar),
            ).fetchone()
            if row is None or row[0] is not None:
                raise ValueError("attempt unreserved or already settled")
            if not valid:
                self._db.execute("UPDATE guard SET halted=1")
                return False
            self._db.execute("UPDATE calls SET cost=? WHERE symbol=? AND bar=?", (str(cost), symbol, bar))
        return True

    def summary(self) -> dict[str, object]:
        costs = [row[0] for row in self._db.execute("SELECT cost FROM calls")]
        known = sum(
            (Decimal(cost) for cost in costs if cost is not None), Decimal(0),
        )
        return {
            "reserved_calls": len(costs),
            "known_cost_usd": str(known),
            "unresolved": sum(cost is None for cost in costs),
            "halted": bool(self._db.execute("SELECT halted FROM guard").fetchone()[0]),
        }
