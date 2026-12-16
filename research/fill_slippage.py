"""Real stop/target slippage, measured from the system's own fills.

The engine charges a flat 2.50 bp of slippage on every stop. A synthetic probe
cannot test that cheaply: a stop 5 bp from the market rarely triggers, and the
market closes. But the live system has been closing positions for weeks, and each
exit deal carries the bracket level in its comment (``[sl 3704.80]``). The gap
between that level and the actual fill IS the realised slippage, on the exact
population the cost model is meant to describe.

Sign convention: positive = adverse (paid worse than the level). Read-only.

Run:  .venv/bin/python -B -m research.fill_slippage
"""
from __future__ import annotations

import datetime as dt
import json
import re
import statistics as st
from collections import defaultdict
from pathlib import Path

from ctb.broker.mt5_mcp import Mt5McpClient
import asyncio

OUT = Path("research/fill_slippage.json")
MARKER = re.compile(r"\[(sl|tp)\s+([0-9.]+)\]")
DAYS = 400


async def fetch() -> list[dict]:
    b = Mt5McpClient("/bin/bash", [str(Path("scripts/mt5-mcp.sh").resolve())], allow_trading=False,
                     timezone_name="Europe/Warsaw", timezone_server="OANDATMS-MT5")
    try:
        await b.start()
        now = dt.datetime(2026, 12, 16, tzinfo=dt.timezone.utc).timestamp()
        d = await b.call("deals", {"since": now - DAYS * 86400}, timeout=90)
        return d if isinstance(d, list) else (d.get("deals") or [])
    finally:
        await b.stop()


def main() -> None:
    deals = asyncio.run(fetch())
    rows, by_symbol = [], defaultdict(list)
    for r in deals:
        m = MARKER.search(str(r.get("comment") or ""))
        if not m or r.get("entry") != 1:          # exits only
            continue
        level, fill = float(m.group(2)), float(r.get("price") or 0)
        if not level or not fill:
            continue
        # closing buy (type 0): adverse when fill > level. closing sell (type 1): fill < level.
        adverse = (fill - level) if r.get("type") == 0 else (level - fill)
        bp = adverse / level * 10_000
        rec = {"time": dt.datetime.fromtimestamp(r["time"], dt.timezone.utc).strftime("%Y-%m-%d %H:%M"),
               "symbol": r["symbol"], "kind": m.group(1), "level": level, "fill": fill,
               "slippage_bp": round(bp, 3)}
        rows.append(rec)
        by_symbol[r["symbol"]].append(bp)
    print(f"{len(rows)} sorties avec niveau de bracket, {len(by_symbol)} symboles, "
          f"depuis {min(r['time'] for r in rows) if rows else '—'}")
    print(f"{'symbole':<11}{'n':>4}{'médiane bp':>12}{'moyenne':>9}{'max':>8}")
    summary = []
    for s, v in sorted(by_symbol.items(), key=lambda kv: -len(kv[1])):
        summary.append({"symbol": s, "n": len(v), "median_bp": round(st.median(v), 3),
                        "mean_bp": round(st.mean(v), 3), "max_bp": round(max(v), 3)})
        print(f"{s:<11}{len(v):>4}{st.median(v):>12.3f}{st.mean(v):>9.3f}{max(v):>8.2f}")
    allv = [r["slippage_bp"] for r in rows]
    if allv:
        print(f"{'TOUT':<11}{len(allv):>4}{st.median(allv):>12.3f}{st.mean(allv):>9.3f}{max(allv):>8.2f}")
        print(f"part favorable : {100 * sum(1 for v in allv if v <= 0) / len(allv):.0f} %")
    OUT.write_text(json.dumps({"records": rows, "by_symbol": summary}, indent=2), encoding="utf-8")
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()
