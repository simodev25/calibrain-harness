"""Final tick verdicts for every collectable clone, once the caches are complete.

Offline measurement only. Compares each clone to ETH on the *same* days, so the
"is this clone like ETH or like BTC?" question is answered apples-to-apples.
"""
from __future__ import annotations

import datetime as dt
import json
import sys
from pathlib import Path

from research.ea_analysis.scraper_gold import clone_tick_verdict as v

CACHES = {m: Path(f"data/tick-cache/{sym}") for m, sym in
          (("scraper-btc", "BTCUSD"), ("scraper-eth", "ETHUSD"), ("scraper-sol", "SOLUSD"),
           ("scraper-us500", "US500.pro"))}

WINDOWS = {
    "2026 (principal)": (dt.date(2026, 2, 16), dt.date(2026, 12, 11)),
    "2025 (indépendant)": (dt.date(2025, 2, 16), dt.date(2025, 12, 31)),
}


def run(label, first, last, models):
    rows = []
    for model in models:
        cache = CACHES[model]
        ds = [d for d in v.cached_days(cache) if first <= d <= last]
        if not ds:
            rows.append((model, None, 0))
            continue
        rows.append((model, v.verdict(model, cache, ds), len(ds)))
    return rows


def main():
    out = {}
    for label, (first, last) in WINDOWS.items():
        rows = run(label, first, last, list(CACHES))
        out[label] = {"window": [str(first), str(last)],
                      "results": [{"model": m, "days": n, **(r or {})} for m, r, n in rows]}
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
