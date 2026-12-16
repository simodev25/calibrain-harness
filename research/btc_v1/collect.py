"""BTC V1 research — collect the clone's executable-tick trades once.

Every later analysis reads this cache instead of replaying 475 days again.
Read-only. Run:  .venv/bin/python -B -m research.btc_v1.collect
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
from pathlib import Path

from research.ea_analysis.scraper_gold import clone_tick_verdict as V

CACHE = Path("data/tick-cache/BTCUSD")
MODEL = "scraper-btc"
OUT = Path("research/btc_v1/trades.json")


def collect(first: dt.date, last: dt.date) -> dict:
    days = [d for d in V.cached_days(CACHE) if first <= d <= last]
    trades, empty = [], []
    for d in days:
        r = V.replay_day(MODEL, CACHE, d)
        if not r["trades"]:
            empty.append(str(d))
        for t in r["trades"]:
            trades.append({**t, "day": str(d)})
    return {"model": MODEL, "cache": str(CACHE), "first": str(first), "last": str(last),
            "days": len(days), "trades": trades, "days_without_trades": empty}


def load(path: Path = OUT) -> list[dict]:
    return json.loads(path.read_text(encoding="utf-8"))["trades"]


def main() -> None:
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--first", type=dt.date.fromisoformat, default=dt.date(2025, 1, 2))
    cli.add_argument("--last", type=dt.date.fromisoformat, default=dt.date(2026, 12, 11))
    cli.add_argument("--out", type=Path, default=OUT)
    args = cli.parse_args()
    data = collect(args.first, args.last)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(data), encoding="utf-8")
    rs = [t["r"] for t in data["trades"]]
    print(json.dumps({"days": data["days"], "trades": len(rs), "net_r": round(sum(rs), 3),
                      "days_without_trades": len(data["days_without_trades"])}))


if __name__ == "__main__":
    main()
