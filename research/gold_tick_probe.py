"""Sonde : à quelle fréquence la fenêtre de ticks du moteur Gold est-elle perdue ?

Le service live reconstruit son curseur de ticks toutes les 15 s en demandant
`scraper_gold_ticks` sur `[now-70 s, now-10 s]`, puis en le passant à
`TickSampler.accept`, qui exige que chaque lot **chevauche et prolonge** le
précédent. Un délai de plus de 60 s entre deux passes, ou un lot non « bracketed »,
déclenche `lose_coverage` → `_restart_window` → **la fenêtre de ticks est jetée et
le rejeu du moteur repart de zéro**.

Cette sonde reproduit exactement cette logique, en lecture seule, et compte les
issues. Elle ne touche à rien : elle n'ouvre aucun ordre et ne modifie aucun état.

Run:  .venv/bin/python -B -m research.gold_tick_probe --minutes 12
"""
from __future__ import annotations

import argparse
import asyncio
import collections
import json
import time
from pathlib import Path

from ctb.broker.mt5_mcp import Mt5McpClient
from ctb.scraper_gold_ticks import TickSampleError, TickSampler

OUT = Path("research/gold_tick_probe.json")


async def main() -> None:
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--minutes", type=float, default=12.0)
    cli.add_argument("--symbol", default="GOLD.pro")
    args = cli.parse_args()

    b = Mt5McpClient("/bin/bash", [str(Path("scripts/mt5-mcp.sh").resolve())], allow_trading=False,
                     timezone_name="Europe/Warsaw", timezone_server="OANDATMS-MT5")
    sampler = TickSampler(args.symbol)
    counts: collections.Counter = collections.Counter()
    last_pass: float | None = None
    records = []
    deadline = time.monotonic() + args.minutes * 60
    try:
        await b.start()
        while time.monotonic() < deadline:
            now = time.monotonic()
            gap = None if last_pass is None else now - last_pass
            last_pass = now
            now_ms = int(time.time() * 1000)
            rec = {"at": time.strftime("%H:%M:%S", time.gmtime()), "gap_s": None if gap is None else round(gap, 1)}
            try:
                batch = await b.call("scraper_gold_ticks",
                                     {"symbol": args.symbol, "start_ms": now_ms - 70_000,
                                      "end_ms": now_ms - 10_000}, timeout=30)
            except Exception as exc:  # noqa: BLE001
                counts["appel en échec"] += 1
                rec["outcome"] = f"appel en échec: {str(exc)[:60]}"
                records.append(rec)
                await asyncio.sleep(15)
                continue
            if not isinstance(batch, dict) or batch.get("bracketed") is not True:
                if sampler.end_ms is not None:
                    counts["perte: lot non bracketed"] += 1
                    rec["outcome"] = "perte (non bracketed)"
                else:
                    counts["marché fermé"] += 1
                    rec["outcome"] = "marché fermé"
                records.append(rec)
                await asyncio.sleep(15)
                continue
            try:
                new = sampler.accept(batch)
            except TickSampleError as exc:
                counts[f"perte: {str(exc)[:40]}"] += 1
                rec["outcome"] = f"perte ({str(exc)[:50]})"
                records.append(rec)
                await asyncio.sleep(15)
                continue
            counts["accepté"] += 1
            rec["outcome"] = "accepté"
            rec["new_ticks"] = len(new)
            records.append(rec)
            await asyncio.sleep(15)
    finally:
        await b.stop()
        total = sum(counts.values())
        print(f"{total} passes sur {args.minutes} min")
        for k, v in counts.most_common():
            print(f"  {v:>4}  {100*v/max(total,1):>5.1f} %  {k}")
        OUT.write_text(json.dumps({"minutes": args.minutes, "counts": dict(counts),
                                   "records": records}, indent=2), encoding="utf-8")
        print(f"wrote {OUT}")


if __name__ == "__main__":
    asyncio.run(main())
