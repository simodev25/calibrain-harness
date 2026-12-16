"""ETH V1 request lifecycle; does not share Gold's integer-ref ledger."""
from __future__ import annotations

import json

SCHEMA = """
CREATE TABLE IF NOT EXISTS eth_pilot_requests (
    market_id TEXT NOT NULL, scope TEXT NOT NULL, ref TEXT NOT NULL,
    at_ms INTEGER NOT NULL, status TEXT NOT NULL, ticket INTEGER,
    order_id INTEGER, deal_id INTEGER, reason TEXT,
    PRIMARY KEY (market_id, scope, ref)
);
"""


class EthPilotJournal:
    def __init__(self, db):
        self.db = db
        with db.lock:
            db.conn.execute(SCHEMA)
            columns = {row[1] for row in db.conn.execute("PRAGMA table_info(eth_pilot_requests)")}
            for name, kind in (("opened_ms", "INTEGER"), ("position_id", "INTEGER"), ("pnl", "REAL"),
                               ("currency", "TEXT"), ("risk_amount", "REAL"), ("entry_price", "REAL"),
                               ("closed_ms", "INTEGER"), ("position_volume", "REAL"),
                               ("position_type", "INTEGER")):
                if name not in columns:
                    db.conn.execute(f"ALTER TABLE eth_pilot_requests ADD COLUMN {name} {kind}")

    def reserve(self, market_id: str, scope: str, ref: str, at_ms: int) -> str:
        """Claim this intent before dispatch; an unresolved write blocks new ones."""
        conn = self.db.conn
        with self.db.lock:
            cur = conn.execute(
                "INSERT OR IGNORE INTO eth_pilot_requests (market_id,scope,ref,at_ms,status) "
                "SELECT ?,?,?,?,'sending' WHERE NOT EXISTS (SELECT 1 FROM eth_pilot_requests "
                "WHERE market_id=? AND scope=? AND status IN "
                "('sending','uncertain','filled','closing','close_uncertain','close_submitted'))",
                (market_id, scope, ref, at_ms, market_id, scope))
            if cur.rowcount == 1:
                return "reserved"
            row = conn.execute(
                "SELECT 1 FROM eth_pilot_requests WHERE market_id=? AND scope=? AND ref=?",
                (market_id, scope, ref)).fetchone()
            return "duplicate" if row else "blocked"

    def finish(self, market_id: str, scope: str, ref: str, status: str, result: dict) -> None:
        p = result.get("position") or {}
        with self.db.lock:
            self.db.conn.execute(
                "UPDATE eth_pilot_requests SET status=?,ticket=?,order_id=?,deal_id=?,reason=?,"
                "opened_ms=?,position_id=?,currency=?,risk_amount=?,entry_price=?,position_volume=?,position_type=? "
                "WHERE market_id=? AND scope=? AND ref=? AND status='sending'",
                (status, result.get("ticket"), result.get("order"), result.get("deal"),
                 result.get("reason"), position_open_ms(p), p.get("identifier"), result.get("currency"),
                 result.get("risk_amount"), p.get("price_open"), p.get("volume"), p.get("type"),
                 market_id, scope, ref))

    def active(self, market_id: str, scope: str) -> list[dict]:
        return self.db.query(
            "SELECT * FROM eth_pilot_requests WHERE market_id=? AND scope=? AND status IN "
            "('sending','uncertain','filled','closing','close_uncertain','close_submitted') ORDER BY at_ms",
            (market_id, scope))

    def transition(self, current: dict, status: str, *, reason=None, position=None, pnl=None,
                   currency=None, closed_ms=None) -> bool:
        p = position or {}
        with self.db.lock:
            cur = self.db.conn.execute(
                "UPDATE eth_pilot_requests SET status=?,reason=?,ticket=COALESCE(?,ticket),"
                "position_id=COALESCE(?,position_id),opened_ms=COALESCE(?,opened_ms),"
                "entry_price=COALESCE(?,entry_price),pnl=COALESCE(?,pnl),"
                "currency=COALESCE(?,currency),closed_ms=COALESCE(?,closed_ms),"
                "position_volume=COALESCE(?,position_volume),position_type=COALESCE(?,position_type) "
                "WHERE market_id=? AND scope=? AND ref=? AND status=?",
                (status, reason, p.get("ticket"), p.get("identifier"), position_open_ms(p),
                 p.get("price_open"), pnl, currency, closed_ms, p.get("volume"), p.get("type"),
                 current["market_id"], current["scope"],
                 current["ref"], current["status"]))
            return cur.rowcount == 1

    def portfolio_owners(self, market_id: str) -> list[dict]:
        """Only reconciled fills, never an opening or an unsettled close."""
        return self.db.query(
            "SELECT ref,ticket,position_id,position_volume,position_type,currency FROM eth_pilot_requests "
            "WHERE market_id=? AND scope='scraper-eth:ETHUSD' AND status='filled' "
            "AND ticket>0 AND position_id>0 AND position_volume>0 AND position_type IN (0,1)",
            (market_id,))

    def unresolved(self, market_id: str) -> int:
        """Writes whose broker outcome is not yet settled; new entries must wait."""
        row = self.db.one(
            "SELECT COUNT(*) n FROM eth_pilot_requests WHERE market_id=? AND scope='scraper-eth:ETHUSD' "
            "AND status IN ('sending','uncertain','closing','close_uncertain')", (market_id,))
        return int(row["n"]) if row else 0

    def note(self, scope: str, kind: str, detail: str) -> None:
        self.db.event("info", "eth_v1_signal", f"{scope} {kind} {detail}".rstrip(), "ETHUSD")

    def record_shadow(self, events: list[dict]) -> None:
        for event in events:
            self.db.event("info", "eth_v1_shadow", json.dumps(event, ensure_ascii=False), "ETHUSD")


def position_open_ms(p: dict) -> int | None:
    if type(p.get("time_msc")) is int and p["time_msc"] > 0:
        return p["time_msc"]
    if type(p.get("time")) is int and p["time"] > 0:
        return p["time"] * 1000
    return None
