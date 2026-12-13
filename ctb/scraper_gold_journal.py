"""Durable intent map for the Scraper executors, keyed by route (model:symbol).

The route scope keeps each model's refs, comments and tickets separate: an ETH
executor can never adopt a Gold ref. The legacy ``gold_intents`` table is left
untouched (quarantine); this module only ever reads and writes its own table.
"""
from __future__ import annotations

SCHEMA = """
CREATE TABLE IF NOT EXISTS scraper_intents (
  scope TEXT NOT NULL,
  ref INTEGER NOT NULL,
  comment TEXT NOT NULL,
  ticket INTEGER,
  status TEXT NOT NULL,
  PRIMARY KEY (scope, ref)
);
"""


class GoldJournal:
    def __init__(self, db):
        self.db = db
        db.conn.executescript(SCHEMA)

    def remember(self, scope: str, ref: int, comment: str) -> None:
        self.db.conn.execute(
            "INSERT INTO scraper_intents (scope, ref, comment, ticket, status) VALUES (?, ?, ?, NULL, 'placed') "
            "ON CONFLICT(scope, ref) DO UPDATE SET comment=excluded.comment, status='placed'",
            (str(scope), int(ref), str(comment)))

    def ticket(self, scope: str, ref: int, ticket: int) -> None:
        # A returned ticket is a broker order, not a fill: the broker owns fills.
        self.db.conn.execute("UPDATE scraper_intents SET ticket=?, status='placed' WHERE scope=? AND ref=?",
                             (int(ticket), str(scope), int(ref)))

    def forget(self, scope: str, ref: int) -> None:
        self.db.conn.execute("DELETE FROM scraper_intents WHERE scope=? AND ref=?", (str(scope), int(ref)))

    def comments(self, scope: str) -> dict[int, str]:
        return {r["ref"]: r["comment"] for r in
                self.db.query("SELECT ref, comment FROM scraper_intents WHERE scope=?", (str(scope),))}
