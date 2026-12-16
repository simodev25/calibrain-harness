"""Recon: how much M1 history does the broker store actually hold per symbol?

Instrument choice needs data. This walks the tester history and reports, per
symbol, the first and last M1 bar and the number of bars, so an instrument can
be judged on coverage as well as on cost. Read-only.

Run:  .venv/bin/python -B -m research.coverage_recon
"""
from __future__ import annotations

import datetime as dt
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path("research/ea_analysis/scraper_gold").resolve()))
import engine  # noqa: E402

ROOT = (Path.home() / "Library/Application Support/net.metaquotes.wine.metatrader5"
        / "drive_c/MT5-sg/bases/OANDATMS-MT5/history")
OUT = Path("research/coverage_recon.json")

SYMBOLS = [
    "GOLD.pro", "SILVER.pro", "OILWTI.pro", "EURUSD", "US500.pro", "US100.pro",
    "EURUSD.pro", "GBPUSD.pro", "USDJPY.pro", "AUDUSD.pro", "USDCHF.pro",
    "EURJPY.pro", "EURGBP.pro", "EURAUD.pro", "EURCAD.pro", "EURCHF.pro",
    "GBPUSD.pro", "AUDCAD.pro", "AUDCHF.pro", "AUDNZD.pro", "CADCHF.pro",
    "CADJPY.pro", "CHFJPY.pro", "GBPCAD.pro", "GBPCHF.pro", "AUDJPY.pro", "GBPJPY.pro",
]


def main() -> None:
    end = int(dt.datetime(2026, 12, 16, tzinfo=dt.timezone.utc).timestamp())
    rows_out = []
    print(f"{'symbole':<13}{'barres M1':>10}{'premier':>12}{'dernier':>12}{'jours':>7}{'ans':>6}")
    for sym in SYMBOLS:
        hist = ROOT / sym
        if not hist.exists():
            print(f"{sym:<13}{'—':>10}{'absent':>12}")
            continue
        years = sorted(int(p.stem) for p in hist.glob("*.hcc") if p.stem.isdigit())
        if not years:
            print(f"{sym:<13}{'—':>10}{'aucun .hcc':>12}")
            continue
        warmup = int(dt.datetime(years[0], 1, 1, tzinfo=dt.timezone.utc).timestamp())
        try:
            rows = engine.load_rows(hist, end=end, warmup_start=warmup)
        except Exception as exc:  # noqa: BLE001
            print(f"{sym:<13}ERR {str(exc)[:60]}")
            continue
        if not rows:
            print(f"{sym:<13}{0:>10}")
            continue
        first, last = min(rows), max(rows)
        days = (last - first) / 86400
        rec = {"symbol": sym, "bars": len(rows),
               "first": dt.datetime.fromtimestamp(first, dt.timezone.utc).strftime("%Y-%m-%d"),
               "last": dt.datetime.fromtimestamp(last, dt.timezone.utc).strftime("%Y-%m-%d"),
               "days": round(days, 1), "years": round(days / 365, 2)}
        rows_out.append(rec)
        print(f"{sym:<13}{len(rows):>10}{rec['first']:>12}{rec['last']:>12}{days:>7.0f}{days / 365:>6.2f}")
    OUT.write_text(json.dumps(rows_out, indent=2), encoding="utf-8")
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()
