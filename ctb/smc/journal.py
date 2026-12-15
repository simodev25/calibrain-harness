from __future__ import annotations

import json
import sqlite3
import threading
import time
from pathlib import Path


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

    def close(self) -> None:
        with self._lock:
            self.conn.close()
