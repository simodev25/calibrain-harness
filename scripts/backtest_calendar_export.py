"""Export observed calendar coverage from an existing MT5 journal (no writes or paid calls)."""
import argparse
import json
import sqlite3
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from ctb.backtest.calendar_archive import export_calendar
from ctb.backtest.history import parse_period


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", type=Path, required=True)
    parser.add_argument("--market-id", required=True, help="exact MT5 market identifier")
    parser.add_argument("--symbol", required=True, help="exact broker symbol, e.g. EURUSD.pro")
    parser.add_argument("--from", dest="start", required=True, help="first UTC date, inclusive")
    parser.add_argument("--to", dest="end", required=True, help="last UTC date, inclusive")
    parser.add_argument("--output", type=Path, required=True, help="new JSON file; never overwritten")
    args = parser.parse_args()
    try:
        period = parse_period(args.start, args.end, now_ms=int(time.time()*1000))
        rows = export_calendar(args.db, market_id=args.market_id, symbol=args.symbol, period=period)
        with args.output.open("x", encoding="utf-8") as file:
            json.dump(rows, file, indent=2, allow_nan=False)
            file.write("\n")
    except (OSError, sqlite3.Error, ValueError) as exc:
        parser.exit(1, f"Calendar export failed: {exc}\n")
    clear = sum(r["end_ms"] - r["start_ms"] for r in rows if not r["blocked"])
    blocked = sum(r["end_ms"] - r["start_ms"] for r in rows if r["blocked"])
    print(json.dumps({"symbol": args.symbol, "intervals": len(rows), "clear_hours": round(clear/3_600_000, 2),
                      "blocked_hours": round(blocked/3_600_000, 2),
                      "unknown_hours": round((period.end_ms-period.start_ms-clear-blocked)/3_600_000, 2),
                      "output": str(args.output)}, indent=2))


if __name__ == "__main__":
    main()
