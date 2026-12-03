"""Separate local audit trail and durable observation-budget admissions."""
from __future__ import annotations

from ..db import DB
from .contract import PositionSnapshot, minutes_remaining

HOURLY_LIMIT = 6
QUOTE_AGE = 7*86400
ANALYSIS_AGE = 30*86400
QUOTE_LIMIT = 200_000
ANALYSIS_LIMIT = 5_000


class SupervisorJournal:
    def __init__(self, db: DB):
        self.db = db

    def claim(self, market_id: str, model_id: str, trade_id: int, captured_at: float, context_version: int) -> int | None:
        with self.db.lock:
            conn = self.db.conn
            conn.execute("BEGIN IMMEDIATE")
            try:
                used = conn.execute("SELECT count(*) FROM supervisor_analyses WHERE captured_at>=?",
                                    (captured_at-3600,)).fetchone()[0]
                if used >= HOURLY_LIMIT:
                    conn.commit()
                    return None
                row = conn.execute("INSERT INTO supervisor_analyses "
                                   "(market_id,model_id,trade_id,captured_at,context_version,status) "
                                   "VALUES (?,?,?,?,?,'pending')",
                                   (market_id, model_id, trade_id, captured_at, context_version))
                conn.execute("DELETE FROM supervisor_analyses WHERE captured_at<?", (captured_at-ANALYSIS_AGE,))
                conn.execute("DELETE FROM supervisor_analyses WHERE captured_at<? AND id IN "
                             "(SELECT id FROM supervisor_analyses ORDER BY id DESC LIMIT -1 OFFSET ?)",
                             (captured_at-3600, ANALYSIS_LIMIT))
                conn.commit()
                return row.lastrowid
            except BaseException:
                conn.rollback()
                raise

    def finish(self, id: int, outcome: dict) -> None:
        row = dict(outcome)
        row["position_before_json"] = row.pop("position_before", None)
        row["proposal_json"] = row.pop("proposal", None)
        self.db.update("supervisor_analyses", id, row)

    def history(self, market_id: str, trade_id: int, *, limit: int = 25, before_id: int | None = None) -> list[dict]:
        rows = self.db.query("SELECT * FROM supervisor_analyses WHERE market_id=? AND trade_id=? "
                             "AND (? IS NULL OR id<?) ORDER BY id DESC LIMIT ?",
                             (market_id, trade_id, before_id, before_id, limit))
        for row in rows:
            row["position_before"] = row.pop("position_before_json")
            row["minutes_remaining_at_capture"] = minutes_remaining(
                (row["position_before"] or {}).get("deadline_ts"), row["captured_at"])
            row["proposal"] = row.pop("proposal_json")
        return rows

    def extension_evidence(self, market_id: str, trade_id: int) -> frozenset[str]:
        rows = self.db.query("SELECT proposal_json FROM supervisor_analyses WHERE market_id=? "
                             "AND trade_id=? AND extended_tp=1", (market_id, trade_id))
        return frozenset(ref for row in rows for ref in row["proposal_json"]["evidence_ids"])

    def used_since(self, ts: float) -> int:
        return self.db.one("SELECT count(*) AS n FROM supervisor_analyses WHERE captured_at>=?", (ts,))["n"]

    def last_claims(self, market_id: str) -> dict[int, float]:
        return {r["trade_id"]: r["latest"] for r in self.db.query(
            "SELECT trade_id,max(captured_at) AS latest FROM supervisor_analyses "
            "WHERE market_id=? GROUP BY trade_id", (market_id,))}

    def append_quotes(self, samples: list[dict], *, now: float) -> None:
        with self.db.lock:
            conn = self.db.conn
            conn.execute("BEGIN IMMEDIATE")
            try:
                conn.executemany("INSERT OR IGNORE INTO supervisor_quotes "
                                 "(market_id,trade_id,observed_at,quote_ts,bid,ask) VALUES (?,?,?,?,?,?)",
                                 [tuple(row[k] for k in ("market_id", "trade_id", "observed_at", "quote_ts", "bid", "ask"))
                                  for row in samples])
                conn.execute("DELETE FROM supervisor_quotes WHERE observed_at<?", (now-QUOTE_AGE,))
                conn.execute("DELETE FROM supervisor_quotes WHERE id IN "
                             "(SELECT id FROM supervisor_quotes ORDER BY id DESC LIMIT -1 OFFSET ?)", (QUOTE_LIMIT,))
                conn.commit()
            except BaseException:
                conn.rollback()
                raise

    def quote_path(self, market_id: str, trade_id: int) -> list[dict]:
        return self.db.query("SELECT observed_at,quote_ts,bid,ask FROM supervisor_quotes "
                             "WHERE market_id=? AND trade_id=? ORDER BY observed_at,id", (market_id, trade_id))

    def best_exit_quote(self, p: PositionSnapshot, now: float) -> float | None:
        aggregate = 'MAX(bid)' if p.side == 'long' else 'MIN(ask)'
        return self.db.one(f"SELECT {aggregate} AS peak FROM supervisor_quotes "
                           "WHERE market_id=? AND trade_id=? AND observed_at BETWEEN ? AND ? "
                           "AND quote_ts BETWEEN ? AND ? AND bid>0 AND ask>=bid",
                           (p.market_id, p.trade_id, p.opened_ts, now, p.opened_ts, p.quote_ts))["peak"]
