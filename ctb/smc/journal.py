from __future__ import annotations

import json
import sqlite3
import threading
import time
from pathlib import Path
from dataclasses import asdict

from ctb.smc.execution import ExunuIntent


_EXUNU_TRANSITIONS = {
    "submitted": ("reserved", "uncertain"),
    "not_submitted": ("reserved",),
    "uncertain": ("reserved", "submitted", "filled"),
    "filled": ("reserved", "uncertain", "submitted"),
    "cancelled": ("reserved", "uncertain", "submitted"),
    "expired": ("reserved", "uncertain", "submitted"),
    "closed": ("reserved", "uncertain", "submitted", "filled"),
}


class SmcJournal:
    def __init__(self, path: Path):
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
        self.conn = sqlite3.connect(path, check_same_thread=False)
        self.conn.execute(
            "CREATE TABLE IF NOT EXISTS smc_active("
            "symbol TEXT PRIMARY KEY, record_json TEXT, updated_ms INTEGER)")
        self.conn.execute(
            "CREATE TABLE IF NOT EXISTS smc_history("
            "id INTEGER PRIMARY KEY, symbol TEXT, at_ms INTEGER, record_json TEXT)")
        self.conn.execute(
            "CREATE TABLE IF NOT EXISTS exunu_orders("
            "request_id TEXT PRIMARY KEY, market_id TEXT NOT NULL, intent_json TEXT NOT NULL,"
            "status TEXT NOT NULL, ticket INTEGER, reason TEXT)")
        self.conn.execute(
            "CREATE TABLE IF NOT EXISTS exunu_seen_setups("
            "symbol TEXT NOT NULL, setup_key TEXT NOT NULL, PRIMARY KEY(symbol, setup_key))")
        self.conn.execute(
            "CREATE TABLE IF NOT EXISTS exunu_cancel_requests(request_id TEXT PRIMARY KEY)")
        # Upgrade existing history, including plans cleared from the active chart.
        # Only read the original zone identity; the levels may have been null.
        self.conn.execute("""
            WITH history AS (
                SELECT symbol, json_extract(record_json,'$.marketStatus.direction') AS side,
                       json_extract(record_json, CASE json_extract(record_json,'$.marketStatus.stage')
                           WHEN 'ready' THEN '$.entryZone' WHEN 'awaiting_retrace' THEN '$.pendingZone' END) AS zone
                FROM smc_history WHERE json_valid(record_json) AND json_extract(record_json,'$.timeframe')='15m'
            )
            INSERT OR IGNORE INTO exunu_seen_setups(symbol,setup_key)
            SELECT DISTINCT symbol, side || ':' || json_extract(zone,'$.type') || ':' || json_extract(zone,'$.time')
            FROM history WHERE side IN ('BUY','SELL') AND json_extract(zone,'$.type') IN ('ob','fvg')
              AND json_type(zone,'$.time')='integer'
        """)
        self.conn.commit()

    def save(self, record: dict) -> None:
        text = json.dumps(record, separators=(",", ":"))
        at = int(record.get("updatedAt") or time.time() * 1000)
        with self._lock, self.conn:
            self.conn.execute(
                "INSERT INTO smc_active(symbol, record_json, updated_ms) VALUES(?,?,?) "
                "ON CONFLICT(symbol) DO UPDATE SET record_json=excluded.record_json, "
                "updated_ms=excluded.updated_ms", (record["symbol"], text, at))
            self.conn.execute(
                "INSERT INTO smc_history(symbol, at_ms, record_json) VALUES(?,?,?)",
                (record["symbol"], at, text))

    def active(self, symbol: str) -> dict | None:
        row = self.conn.execute(
            "SELECT record_json FROM smc_active WHERE symbol=?", (symbol,)).fetchone()
        return json.loads(row[0]) if row else None

    def all_active(self) -> list[dict]:
        rows = self.conn.execute("SELECT record_json FROM smc_active ORDER BY symbol").fetchall()
        return [json.loads(r[0]) for r in rows]

    def clear(self, symbol: str) -> None:
        with self._lock, self.conn:
            self.conn.execute("DELETE FROM smc_active WHERE symbol=?", (symbol,))

    def reserve_exunu(self, intent: ExunuIntent) -> bool:
        with self._lock, self.conn:
            res = self.conn.execute(
                "INSERT OR IGNORE INTO exunu_orders(request_id, market_id, intent_json, status) VALUES(?,?,?,'reserved')",
                (intent.request_id, intent.market_id, json.dumps(asdict(intent), allow_nan=False)))
            return res.rowcount == 1

    def observe_exunu_setup(self, symbol: str, setup_key: str) -> bool:
        """First automatic observation only; expiry, OFF and clearing a chart never rearm it."""
        with self._lock, self.conn:
            return self.conn.execute("INSERT OR IGNORE INTO exunu_seen_setups VALUES(?,?)",
                                     (symbol, setup_key)).rowcount == 1

    def request_exunu_cancel(self, request_id: str) -> None:
        with self._lock, self.conn:
            self.conn.execute("INSERT OR IGNORE INTO exunu_cancel_requests VALUES(?)", (request_id,))

    def exunu_status(self, intent: ExunuIntent) -> dict | None:
        with self._lock:
            row = self.conn.execute(
                "SELECT intent_json,status,ticket,reason FROM exunu_orders WHERE request_id=? AND market_id=?",
                (intent.request_id, intent.market_id)).fetchone()
        if row is None or ExunuIntent(**json.loads(row[0])) != intent:
            return None
        return dict(zip(("status", "ticket", "reason"), row[1:]))

    def legacy_plan_close(self, symbol: str, issued_at: int) -> int | None:
        """Recover a legacy plan's first fresh close, never a later carried close."""
        with self._lock:
            row = self.conn.execute(
                "SELECT json_extract(record_json,'$._autoCloseMs'), json_extract(record_json,'$.plan.issuedAt') "
                "FROM smc_history WHERE symbol=? AND at_ms BETWEEN ? AND ? "
                "AND json_extract(record_json,'$.timeframe')='15m' "
                "AND json_extract(record_json,'$.plan.state')='pending' "
                "AND json_extract(record_json,'$._autoCloseMs') BETWEEN ? AND ? "
                "AND json_extract(record_json,'$.plan.issuedAt')>=json_extract(record_json,'$._autoCloseMs') "
                "ORDER BY id LIMIT 1", (symbol, issued_at - 30_000, issued_at + 30_000,
                                        issued_at - 30_000, issued_at)).fetchone()
        return row[0] if row and row[1] == issued_at else None

    def update_exunu(self, request_id: str, status: str, *, ticket: int | None = None,
                     reason: str | None = None) -> bool:
        previous = _EXUNU_TRANSITIONS[status]
        with self._lock, self.conn:
            res = self.conn.execute(
                "UPDATE exunu_orders SET status=?,ticket=coalesce(?,ticket),reason=? WHERE request_id=? AND status IN ("
                + ",".join("?" for _ in previous) + ")",
                (status, ticket, reason, request_id, *previous))
            return res.rowcount == 1

    def exunu_unresolved(self, market_id: str) -> list[dict]:
        with self._lock:
            rows = self.conn.execute(
                "SELECT o.intent_json,o.status,o.ticket,o.reason,c.request_id IS NOT NULL FROM exunu_orders o "
                "LEFT JOIN exunu_cancel_requests c USING(request_id) WHERE o.market_id=? "
                "AND o.status IN ('reserved','submitted','uncertain','filled') ORDER BY o.rowid", (market_id,)).fetchall()
        return [{"intent": ExunuIntent(**json.loads(text)), "status": status, "ticket": ticket,
                 "reason": reason, "cancel_requested": bool(cancel_requested)}
                for text, status, ticket, reason, cancel_requested in rows]

    def close(self) -> None:
        with self._lock:
            self.conn.close()
