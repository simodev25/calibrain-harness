"""Versioned UTC execution-session inputs; never infer holidays from missing prices."""
from __future__ import annotations

from bisect import bisect_right
from dataclasses import dataclass
from hashlib import sha256
import json
from pathlib import Path
import re

from ..backtest.history import canonical
from .feasibility import HOLDOUT_CAP_DAYS

MAX_BYTES = 512_000
MAX_SEGMENTS = 2200


@dataclass(frozen=True)
class SessionCalendar:
    provenance: str
    instruments: dict[str, tuple[tuple[int, int], ...]]

    @classmethod
    def parse(cls, raw: dict) -> SessionCalendar:
        if (not isinstance(raw, dict) or set(raw) != {"version", "basis", "provenance", "instruments"}
                or type(raw["version"]) is not int or raw["version"] != 1 or raw["basis"] != "UTC"
                or not isinstance(raw["provenance"], str) or not 1 <= len(raw["provenance"].strip()) <= 160
                or not isinstance(raw["instruments"], dict) or not 1 <= len(raw["instruments"]) <= 64):
            raise ValueError("Invalid UTC session calendar")
        sessions = {}
        for symbol, rows in raw["instruments"].items():
            if (not isinstance(symbol, str) or not re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,47}", symbol)
                    or not isinstance(rows, (list, tuple)) or not 1 <= len(rows) <= MAX_SEGMENTS):
                raise ValueError("Invalid session instrument or segment count")
            checked = []
            for row in rows:
                if (not isinstance(row, (list, tuple)) or len(row) != 2 or
                        any(type(value) is not int for value in row) or not 0 <= row[0] < row[1] < 2**40):
                    raise ValueError("Expected UTC seconds and non-empty [open, close] spans")
                checked.append(tuple(row))
            checked.sort()
            if any(a[1] > b[0] for a, b in zip(checked, checked[1:])):
                raise ValueError("Session spans overlap")
            sessions[symbol] = tuple(checked)
        return cls(raw["provenance"].strip(), sessions)

    @classmethod
    def load(cls, path: Path) -> SessionCalendar:
        with path.open("rb") as handle:
            data = handle.read(MAX_BYTES + 1)
        if len(data) > MAX_BYTES:
            raise ValueError("UTC session calendar exceeds byte budget")
        return cls.parse(json.loads(data))

    def document(self) -> dict:
        return {"version":1, "basis":"UTC", "provenance":self.provenance, "instruments":self.instruments}

    @property
    def digest(self) -> str:
        return sha256(canonical(self.document())).hexdigest()

    def contains(self, symbol: str, beginning: int, end: int, *, step: int) -> bool:
        sessions = self.instruments.get(symbol, ())
        index = bisect_right(sessions, (beginning, 2**40)) - 1
        if index < 0 or end <= beginning or step <= 0:
            return False
        opened, closed = sessions[index]
        return end <= closed and (beginning-opened) % step == 0 and (end-opened) % step == 0

    def decision_closes(self, symbol: str, step: int, lookahead: int, begin: int, end: int,
                        *, input_bars: int = 2) -> tuple[int, ...]:
        """Schedule contract: two contiguous input closes and a path within the same trading span."""
        if step <= 0 or lookahead <= 0 or not 2 <= input_bars <= 250 or not 0 <= begin < end or end - begin > HOLDOUT_CAP_DAYS*86400:
            raise ValueError("Invalid scheduled decision window")
        result = []
        for start, close in self.instruments.get(symbol, ()):
            first = start + max(input_bars, (begin-start+step-1)//step) * step
            last = min(close, end) - lookahead * step
            result.extend(range(first, last+1, step))
        return tuple(result)

    def bar_quality(self, symbol: str, *, step: int, begin: int, stop: int,
                    observed: tuple[tuple[int,int], ...], max_lag: int) -> dict[str,int]:
        """Observed UTC closes versus the calendar, not a continuity estimate from prices."""
        if symbol not in self.instruments or step <= 0 or max_lag < 0 or not 0 <= begin < stop <= begin+HOLDOUT_CAP_DAYS*86400:
            raise ValueError("Unverified instrument or invalid bar quality interval")
        expected = set()
        for start, close in self.instruments[symbol]:
            first=start+max(1,(begin-start)//step+1)*step
            expected.update(range(first,min(stop,close)+1,step))
        received = {}
        for t, available in observed:
            if type(t) is not int or type(available) is not int or available < t:
                raise ValueError("Invalid observed bar availability")
            if begin < t <= stop:
                if t in received:
                    raise ValueError("Duplicate observed close")
                received[t]=available
        common=expected & received.keys()
        timely=sum(received[t]<=t+max_lag for t in common)
        return {"expected_bars":len(expected),"closed_bars":max(0,(stop-begin)//step-len(expected)),
                "on_time_bars":timely,"late_bars":len(common)-timely,"missing_bars":len(expected-common),
                "unexpected_bars":len(received.keys()-expected)}
