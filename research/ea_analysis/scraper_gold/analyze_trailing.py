"""E6: the trailing-stop rule (native `modify` events).

Links each fill (trigger -> deal) to the subsequent `position modified` events
for the same ticket and measures the stop level against the favourable extreme
of the M1 tape since the fill. A constant per family => rule identified.
"""
from __future__ import annotations

import bisect
import json
from collections import Counter, defaultdict
from datetime import datetime, timezone

from research.ea_analysis.scraper_gold.analyze_levels import ts
from research.ea_analysis.scraper_gold.analyze_levels4 import load_places  # noqa: F401

MT5 = ("/Users/mbensass/Library/Application Support/net.metaquotes.wine.metatrader5/"
       "drive_c/Program Files/MetaTrader 5")
EVENTS = "research/ea_analysis/scraper_gold/reference/native_events.jsonl"


def m1_tape():
    """(times, highs_c, lows_c) for 2026, tolerant of the live last block."""
    import struct
    from pathlib import Path
    INDEX = struct.Struct("<HHIHII")
    RATE = struct.Struct("<qddddqiq")
    buf = Path(f"{MT5}/bases/OANDATMS-MT5/history/GOLD.pro/2026.hcc").read_bytes()
    blocks = []
    for ix in range(228, 15144 - INDEX.size + 1, INDEX.size):
        day_id, n, _, _, size, off = INDEX.unpack_from(buf, ix)
        if not day_id:
            break
        if n == 0:
            n = (size - 189) // RATE.size
        blocks.append((off, size))
    rows = []
    for off, size in sorted(blocks):
        for t, op, hi, lo, cl, vol, sp, _ in RATE.iter_unpack(memoryview(buf)[off + 189:off + size]):
            rows.append((t, round(hi * 100), round(lo * 100)))
    rows.sort()
    return [r[0] for r in rows], [r[1] for r in rows], [r[2] for r in rows]


def events():
    return [json.loads(l) for l in open(EVENTS)]


def trailing_distance_by_family(exclude_minute=True):
    """Mode trailing distance (favourable extreme - stop) per (side, tp_dist).

    With `exclude_minute=True` the modify's own M1 bar is dropped (the modify is
    on the :40 tick, before the minute closes), which sharpens the distance.
    """
    ev = events()
    times, highs, lows = m1_tape()
    fills = {}
    for e in ev:
        if e["kind"] == "trigger":
            d = e["data"]
            fills[d["ticket"]] = (e["time"], d["side"], d["px"])
    fam = defaultdict(Counter)
    for e in ev:
        if e["kind"] != "modify":
            continue
        d = e["data"]
        if d["ticket"] not in fills:
            continue
        ftime, side, _ = fills[d["ticket"]]
        a = bisect.bisect_left(times, ts(ftime))
        b = bisect.bisect_left(times, ts(e["time"]))
        if exclude_minute:
            b -= 1
        if b <= a:
            continue
        tpdist = round(abs(d["tp"] - d["open"]), 2)
        dist = (round(max(highs[a:b + 1]) / 100.0 - d["sl"], 2) if side == "buy"
                else round(d["sl"] - min(lows[a:b + 1]) / 100.0, 2))
        fam[(side, tpdist)][dist] += 1
    out = {}
    for k, c in fam.items():
        mode, n = c.most_common(1)[0]
        out[k] = (mode, n, sum(c.values()))
    return out


def main():
    ev = events()
    times, highs, lows = m1_tape()
    # fills: trigger ticket -> (time, side, px)
    fills = {}
    for e in ev:
        if e["kind"] == "trigger":
            d = e["data"]
            fills[d["ticket"]] = (e["time"], d["side"], d["px"])
    dist = defaultdict(Counter)
    nmod = 0
    for e in ev:
        if e["kind"] != "modify":
            continue
        d = e["data"]
        if d["ticket"] not in fills:
            continue
        nmod += 1
        ftime, side, fpx = fills[d["ticket"]]
        a = bisect.bisect_left(times, ts(ftime))
        b = bisect.bisect_left(times, ts(e["time"]))
        if side == "buy":
            ext = max(highs[a:b + 1]) / 100.0
            dist[side][round(ext - d["sl"], 2)] += 1
        else:
            ext = min(lows[a:b + 1]) / 100.0
            dist[side][round(d["sl"] - ext, 2)] += 1
    print(f"modifies linked to a fill: {nmod}")
    for side in ("buy", "sell"):
        print(f"\n{side}: stop distance behind the M1 favourable extreme")
        for v, n in dist[side].most_common(10):
            print(f"   {v:+.2f}  x{n}")


if __name__ == "__main__":
    main()
