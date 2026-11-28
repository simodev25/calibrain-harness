"""Estimate shadow exits using recorded, account-scoped observation data only."""
from __future__ import annotations

import argparse
from datetime import datetime
import json
from pathlib import Path
import sqlite3
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from ctb.supervisor.replay import compare_trade, summarize


def utc(text: str) -> float:
    try:
        value = datetime.fromisoformat(text.replace("Z", "+00:00"))
        if value.utcoffset() is not None and value.utcoffset().total_seconds() == 0:
            return value.timestamp()
    except ValueError:
        pass
    raise argparse.ArgumentTypeError("date must be ISO-8601 UTC")


def report(path: Path, market: str, start: float, end: float) -> dict:
    conn = sqlite3.connect(path.resolve().as_uri()+"?mode=ro", uri=True)
    try:
        conn.row_factory = sqlite3.Row
        conn.execute("BEGIN")  # quotes, analyses and trades from one consistent read snapshot
        trades = conn.execute("SELECT t.* FROM trades t WHERE market_id=? AND venue='mt5' AND opened_ts>=? "
                              "AND opened_ts<? AND (EXISTS (SELECT 1 FROM supervisor_quotes q WHERE "
                              "q.market_id=t.market_id AND q.trade_id=t.id) OR EXISTS "
                              "(SELECT 1 FROM supervisor_analyses a WHERE a.market_id=t.market_id AND a.trade_id=t.id)) "
                              "ORDER BY opened_ts,id", (market, start, end))
        results = []
        for trade in trades:
            analyses = []
            for row in conn.execute("SELECT * FROM supervisor_analyses WHERE market_id=? AND trade_id=? ORDER BY id",
                                    (market, trade["id"])):
                analyses.append(dict(row) | {"proposal":json.loads(row["proposal_json"] or "null"),
                                             "position_before":json.loads(row["position_before_json"] or "null")})
            quotes = [dict(r) for r in conn.execute("SELECT observed_at,quote_ts,bid,ask FROM supervisor_quotes "
                      "WHERE market_id=? AND trade_id=? ORDER BY observed_at,id", (market, trade["id"]))]
            original = dict(trade) | {"entry":trade["entry_price"], "sl":trade["sl_price"], "tp":trade["tp_price"]}
            # V1 does not record verified historical account-currency conversion at each candidate exit.
            # Do not infer it from position size or from the actual realized P&L.
            results.append(compare_trade(original, analyses, quotes, fees=trade["fees"]))
        return summarize(results)
    finally:
        conn.close()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--db", type=Path, required=True)
    p.add_argument("--market-id", required=True)
    p.add_argument("--from", dest="start", type=utc, required=True)
    p.add_argument("--to", dest="end", type=utc, required=True)
    a = p.parse_args()
    if a.end <= a.start:
        p.error("--to must follow --from")
    print(json.dumps(report(a.db, a.market_id, a.start, a.end), indent=2))


if __name__ == "__main__":
    main()
