"""Dedicated durable ledger. Reserve before send; a pending reservation is never resent."""
from __future__ import annotations

import json
import sqlite3
import time
import uuid
import zlib
from dataclasses import asdict, dataclass
from pathlib import Path

from .history import Candle, Dataset, HistoryRequest, Period, canonical
from .provider import CallOutcome


class JobError(ValueError):
    pass


@dataclass(frozen=True)
class Budget:
    max_calls: int
    max_cost_microusd: int

    def __post_init__(self):
        if (type(self.max_calls) is not int or not 1 <= self.max_calls <= 30_000 or
                type(self.max_cost_microusd) is not int or not 0 <= self.max_cost_microusd <= 100_000_000):
            raise JobError("invalid_budget")


def _dataset(value: bytes) -> Dataset:
    src = json.loads(zlib.decompress(value))
    req = src.pop("request")
    req["period"] = Period(**req["period"])
    src["bars"] = {tf: tuple(Candle(**row) for row in rows) for tf, rows in src["bars"].items()}
    for key in ("ticks", "tick_coverage", "unknown_ranges"):
        src[key] = tuple(tuple(x) for x in src[key])
    for key in ("candidates", "warnings", "clock_breaks"):
        src[key] = tuple(src.get(key, ()))
    return Dataset(HistoryRequest(**req), **src)


class BacktestJournal:
    def __init__(self, path: str | Path, *, clock=time.time):
        self.clock = clock
        self.conn = sqlite3.connect(path)
        self.conn.row_factory = sqlite3.Row
        try:
            self._initialize()
        except sqlite3.Error:
            self.conn.close()
            raise

    def _initialize(self):
        self.conn.executescript("""
            PRAGMA journal_mode=WAL;
            PRAGMA foreign_keys=ON;
            CREATE TABLE IF NOT EXISTS previews(
                id TEXT PRIMARY KEY, expires REAL NOT NULL, data BLOB NOT NULL,
                bound INTEGER, manifest TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS runs(
                id TEXT PRIMARY KEY, launch_key TEXT UNIQUE NOT NULL, preview_id TEXT NOT NULL REFERENCES previews,
                status TEXT NOT NULL, max_calls INTEGER NOT NULL, max_cost_microusd INTEGER NOT NULL,
                created REAL NOT NULL, processed INTEGER NOT NULL DEFAULT 0, report TEXT);
            CREATE TABLE IF NOT EXISTS calls(
                run_id TEXT NOT NULL REFERENCES runs, ordinal INTEGER NOT NULL,
                bound INTEGER NOT NULL, outcome TEXT, input TEXT,
                PRIMARY KEY(run_id, ordinal));
            CREATE TABLE IF NOT EXISTS steps(
                run_id TEXT NOT NULL REFERENCES runs, ordinal INTEGER NOT NULL, data TEXT NOT NULL,
                PRIMARY KEY(run_id, ordinal));
            CREATE TABLE IF NOT EXISTS preview_summaries(id TEXT PRIMARY KEY REFERENCES previews ON DELETE CASCADE,
                                                         data TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS control_history(symbol TEXT, timeframe TEXT, start INTEGER, end INTEGER,
                                                       PRIMARY KEY(symbol,timeframe,start,end));
            CREATE TABLE IF NOT EXISTS run_controls(run_id TEXT PRIMARY KEY REFERENCES runs,
                                                     pristine INTEGER NOT NULL);
        """)
        # CREATE IF NOT EXISTS does not validate an existing table's shape.
        for projection in (
            "id, expires, data, bound, manifest FROM previews",
            "id, launch_key, preview_id, status, max_calls, max_cost_microusd, created, processed, report FROM runs",
            "run_id, ordinal, bound, outcome, input FROM calls",
            "run_id, ordinal, data FROM steps",
            "id, data FROM preview_summaries",
            "symbol, timeframe, start, end FROM control_history",
            "run_id, pristine FROM run_controls",
        ):
            self.conn.execute(f"SELECT {projection} LIMIT 0")
        with self.conn:
            self.conn.execute("UPDATE runs SET status='interrupted' WHERE status IN ('running','stopping')")

    def close(self):
        self.conn.close()

    def save_preview(self, dataset: Dataset, bound: int | None, *, ttl_s=900, manifest=None) -> dict:
        ident, expires = uuid.uuid4().hex, self.clock() + ttl_s
        value = zlib.compress(canonical(asdict(dataset)))
        with self.conn:
            self.conn.execute("DELETE FROM previews WHERE expires<? AND id NOT IN (SELECT preview_id FROM runs)",
                              (self.clock(),))
            self.conn.execute("INSERT INTO previews VALUES (?,?,?,?,?)",
                              (ident, expires, value, bound, canonical(manifest or {}).decode()))
            dr = dataset.request
            summary = {"symbol": dr.symbol, "timeframe": dr.timeframe, "start_ms": dr.period.start_ms,
                       "end_ms": dr.period.end_ms, "candidates": dataset.candidates}
            self.conn.execute("INSERT INTO preview_summaries VALUES (?,?)", (ident, canonical(summary).decode()))
        return {"id": ident, "expires_at": expires, "calls": len(dataset.candidates)}

    def summary(self, ident):
        row = self.conn.execute("SELECT s.data,p.manifest FROM preview_summaries s JOIN previews p USING(id) WHERE id=?",
                                (ident,)).fetchone()
        if row:
            return json.loads(row["data"]), json.loads(row["manifest"])
        dataset, manifest, _ = self.preview(ident)
        r = dataset.request
        return {"symbol": r.symbol, "timeframe": r.timeframe, "start_ms": r.period.start_ms, "end_ms": r.period.end_ms,
                "candidates": dataset.candidates}, manifest

    def run_summary(self, run):
        try:
            return self.summary(run["preview_id"])
        except (JobError, zlib.error, ValueError, TypeError, KeyError):
            # Legacy archives can lose the blob and lack a separate summary.
            # Only the surviving decision timestamps are known in that case.
            rows = self.conn.execute(
                "SELECT json_extract(data,'$.at_ms') FROM steps WHERE run_id=? ORDER BY ordinal", (run["id"],))
            times = tuple(r[0] for r in rows if type(r[0]) is int)
            fallback = int(run["created"] * 1000)
            first = times[0] if times else fallback
            last = times[-1] if times else fallback
            return {"symbol": "Unknown instrument", "timeframe": None, "start_ms": first,
                    "end_ms": last + 1, "candidates": times, "archive_missing": True}, {}

    def playback_state(self, ident):
        row = self.conn.execute("SELECT id, preview_id, status, created, processed FROM runs WHERE id=?",
                                (ident,)).fetchone()
        if row is None:
            raise JobError("run_not_found")
        return dict(row)

    def claim_control(self, symbol, timeframe, start, end):
        with self.conn:
            self.conn.execute("BEGIN IMMEDIATE")
            seen = self.conn.execute("SELECT 1 FROM control_history WHERE symbol=? AND start<? AND end>?",
                                     (symbol, end, start)).fetchone()
            self.conn.execute("INSERT OR IGNORE INTO control_history VALUES (?,?,?,?)", (symbol, timeframe, start, end))
        return seen is None

    def run_control(self, ident, symbol, start, end, *, historical=False):
        """A previous run's observed window invalidates an overlapping holdout."""
        with self.conn:
            self.conn.execute("BEGIN IMMEDIATE")
            saved = self.conn.execute("SELECT pristine FROM run_controls WHERE run_id=?", (ident,)).fetchone()
            if saved is not None and not saved[0]:
                return False
            overlaps = self.conn.execute("""
                SELECT DISTINCT r.preview_id, p.data FROM runs r LEFT JOIN preview_summaries p ON p.id=r.preview_id
                JOIN steps st ON st.run_id=r.id
                WHERE r.id<>? AND (p.data IS NULL OR json_extract(p.data,'$.symbol')=?)
                  AND (NOT ? OR (
                    r.rowid < (SELECT rowid FROM runs WHERE id=?) AND
                    st.rowid < coalesce((SELECT max(rowid) FROM steps WHERE run_id=?), st.rowid+1)
                  ))
                  AND json_extract(st.data,'$.at_ms')<?
                  AND max(json_extract(st.data,'$.at_ms')+1,
                          coalesce(json_extract(st.data,'$.mature_ms'),0),
                          coalesce(json_extract(st.data,'$.outcomes.original.exit_ms'),0),
                          coalesce(json_extract(st.data,'$.outcomes.positive_explore.exit_ms'),0),
                          coalesce(json_extract(st.data,'$.outcomes.reference.exit_ms'),0))>?
                  AND json_extract(st.data,'$.model_status') NOT IN ('skipped_context','skipped_boundary')
            """, (ident, symbol, historical, ident, ident, end, start))
            seen = any(row["data"] is not None or self.summary(row["preview_id"])[0]["symbol"] == symbol
                       for row in overlaps)
            previous = self.get(ident)["report"] or {}
            pristine = not seen and previous.get("pristine_control", True)
            if not historical:
                self.conn.execute("""INSERT INTO run_controls VALUES (?,?)
                    ON CONFLICT(run_id) DO UPDATE SET pristine=excluded.pristine""", (ident, pristine))
        return bool(pristine)

    def preview(self, ident):
        row = self.conn.execute("SELECT * FROM previews WHERE id=?", (ident,)).fetchone()
        if row is None:
            raise JobError("preview_not_found")
        return _dataset(row["data"]), json.loads(row["manifest"]), row["bound"]

    def admit(self, preview_id: str, idempotency_key: str, budget: Budget) -> dict:
        if not isinstance(idempotency_key, str) or not 1 <= len(idempotency_key) <= 100:
            raise JobError("invalid_idempotency_key")
        with self.conn:
            self.conn.execute("BEGIN IMMEDIATE")
            old = self.conn.execute("SELECT * FROM runs WHERE launch_key=?", (idempotency_key,)).fetchone()
            if old:
                if (old["preview_id"], old["max_calls"], old["max_cost_microusd"]) != (
                        preview_id, budget.max_calls, budget.max_cost_microusd):
                    raise JobError("idempotency_conflict")
                return self.get(old["id"])
            p = self.conn.execute("SELECT expires,bound FROM previews WHERE id=?", (preview_id,)).fetchone()
            if p is None or p["expires"] < self.clock():
                raise JobError("preview_expired")
            if p["bound"] is None:
                raise JobError("price_unavailable")
            if p["bound"] > budget.max_cost_microusd:
                raise JobError("budget_below_one_call")
            self._require_idle()
            ident = uuid.uuid4().hex
            self.conn.execute("INSERT INTO runs(id,launch_key,preview_id,status,max_calls,max_cost_microusd,created)"
                              " VALUES (?,?,?,'running',?,?,?)",
                              (ident, idempotency_key, preview_id, budget.max_calls, budget.max_cost_microusd, self.clock()))
        return self.get(ident)

    def _require_idle(self):
        if self.conn.execute("SELECT 1 FROM runs WHERE status IN ('running','stopping')").fetchone():
            raise JobError("worker_busy")

    def get(self, ident):
        row = self.conn.execute("SELECT id,preview_id,status,max_calls,max_cost_microusd,created,processed,report"
                                " FROM runs WHERE id=?", (ident,)).fetchone()
        if row is None:
            raise JobError("run_not_found")
        value = dict(row)
        value["report"] = json.loads(value["report"]) if value["report"] else None
        value["usage"] = dict(self.conn.execute("""
            SELECT COUNT(*) AS attempts,
                   COALESCE(SUM(json_extract(outcome,'$.status')='ok'),0) AS succeeded,
                   COALESCE(SUM(json_extract(outcome,'$.status')!='ok'),0) AS errors,
                   COALESCE(SUM(json_extract(outcome,'$.charge_microusd')),0) AS confirmed_microusd,
                   COALESCE(SUM(CASE WHEN json_extract(outcome,'$.charge_microusd') IS NULL THEN bound ELSE 0 END),0)
                      AS uncertain_microusd
            FROM calls WHERE run_id=?
        """, (ident,)).fetchone())
        return value

    def list(self):
        return [self.get(row["id"]) for row in self.conn.execute("SELECT id FROM runs ORDER BY created DESC LIMIT 50")]

    def reserve_call(self, run_id: str, ordinal: int, cap_microusd: int, payload=None) -> bool:
        with self.conn:
            self.conn.execute("BEGIN IMMEDIATE")
            run = self.get(run_id)
            usage = run["usage"]
            if (run["status"] != "running" or self.call(run_id, ordinal) is not None or
                    usage["attempts"] >= run["max_calls"] or
                    usage["confirmed_microusd"] + usage["uncertain_microusd"] + cap_microusd > run["max_cost_microusd"]):
                return False
            self.conn.execute("INSERT INTO calls(run_id,ordinal,bound,input) VALUES (?,?,?,?)",
                              (run_id, ordinal, cap_microusd, canonical(payload).decode()))
            return True

    @staticmethod
    def _call_value(row):
        result = json.loads(row["outcome"]) if row["outcome"] else None
        return {"ordinal": row["ordinal"], "outcome": result,
                "input": json.loads(row["input"]) if "input" in row.keys() and row["input"] else None,
                "uncertain_microusd": row["bound"] if (result or {}).get("charge_microusd") is None else 0}

    def call(self, run_id, ordinal):
        row = self.conn.execute("SELECT * FROM calls WHERE run_id=? AND ordinal=?", (run_id, ordinal)).fetchone()
        return self._call_value(row) if row else None

    def calls(self, run_id, *, with_input=True):
        fields = "ordinal,bound,outcome,input" if with_input else "ordinal,bound,outcome"
        rows = self.conn.execute(f"SELECT {fields} FROM calls WHERE run_id=? ORDER BY ordinal", (run_id,))
        return [self._call_value(row) for row in rows]

    def record_call(self, run_id: str, ordinal: int, outcome: CallOutcome) -> None:
        with self.conn:
            cursor = self.conn.execute("UPDATE calls SET outcome=? WHERE run_id=? AND ordinal=? AND outcome IS NULL",
                                       (canonical(asdict(outcome)).decode(), run_id, ordinal))
            if cursor.rowcount != 1:
                raise JobError("call_not_reserved_or_already_recorded")
            if outcome.charge_microusd is not None:
                self.conn.execute("""UPDATE runs SET status='price_bound_exceeded' WHERE id=? AND
                    ? > (SELECT bound FROM calls WHERE run_id=? AND ordinal=?)""",
                                  (run_id, outcome.charge_microusd, run_id, ordinal))

    def step(self, run_id, ordinal, data):
        with self.conn:
            self.conn.execute("INSERT INTO steps VALUES (?,?,?)", (run_id, ordinal, canonical(data).decode()))
            self.conn.execute("UPDATE runs SET processed=? WHERE id=?", (ordinal+1, run_id))

    def complete_local_replay(self, run_id, rows, report):
        """Publish the whole event stream and report together, or keep a stopped run empty."""
        with self.conn:
            saved = self.conn.execute("""UPDATE runs SET status='completed', processed=?, report=?
                WHERE id=? AND status='running' AND processed=0""",
                (len(rows), canonical(report).decode(), run_id))
            if saved.rowcount:
                self.conn.executemany("INSERT INTO steps VALUES (?,?,?)",
                                      ((run_id, i, canonical(row).decode()) for i, row in enumerate(rows)))
            elif not self.conn.execute("UPDATE runs SET status='stopped' WHERE id=? AND status='stopping'",
                                       (run_id,)).rowcount:
                raise JobError('local_replay_not_empty_or_running')

    def steps(self, run_id, *, cursor=-1, limit=30_000):
        rows = self.conn.execute("SELECT ordinal,data FROM steps WHERE run_id=? AND ordinal>? ORDER BY ordinal LIMIT ?",
                                 (run_id, cursor, limit))
        return [dict(json.loads(row["data"]), ordinal=row["ordinal"]) for row in rows]

    def stop(self, run_id):
        with self.conn:
            self.conn.execute("UPDATE runs SET status='stopping' WHERE id=? AND status='running'", (run_id,))
        return self.get(run_id)

    def resume(self, run_id):
        with self.conn:
            self.conn.execute("BEGIN IMMEDIATE")
            self._require_idle()
            if self.get(run_id)["status"] not in ("interrupted", "stopped"):
                raise JobError("not_resumable")
            self.conn.execute("UPDATE runs SET status='running' WHERE id=?", (run_id,))
        return self.get(run_id)

    def finish(self, run_id, status, report=None):
        with self.conn:
            self.conn.execute("""UPDATE runs SET status=CASE WHEN status='price_bound_exceeded' THEN status ELSE ? END,
                              report=COALESCE(?,report) WHERE id=?""",
                              (status, None if report is None else canonical(report).decode(), run_id))
