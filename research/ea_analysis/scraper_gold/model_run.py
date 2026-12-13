"""E8: placement generator + recall/precision against the 825 native placements.

Each engine proposes the nearest live unbroken swing extreme (H1 +/-7) ahead of
price, once per level. Proposals are compared to the native `place_stop` events.
Because the engine *scheduler* is unknown, over-emission is expected: the point
is to quantify it, not to claim parity.
"""
from __future__ import annotations

import bisect
import json
import struct
from pathlib import Path

from research.ea_analysis.scraper_gold.analyze_levels import m15_bars, ts
from research.ea_analysis.scraper_gold.analyze_levels4 import load_places
from research.ea_analysis.scraper_gold.analyze_levels5 import H1Book, h1_bars
from research.ea_analysis.scraper_gold import model

MT5 = ("/Users/mbensass/Library/Application Support/net.metaquotes.wine.metatrader5/"
       "drive_c/Program Files/MetaTrader 5")
TRIGGER_MIN = (0, 5, 15, 30, 45)
ENGINES = [("buy", 3.90), ("buy", 4.50), ("buy", 2.70), ("buy", 2.70),
           ("sell", 2.50), ("sell", 2.30), ("sell", 2.40), ("sell", 1.50)]


def m1_closes():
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
    rows = {}
    for off, size in sorted(blocks):
        for t, op, hi, lo, cl, vol, sp, _ in RATE.iter_unpack(memoryview(buf)[off + 189:off + size]):
            rows[t] = cl
    return sorted(rows.items())


def generate():
    book = H1Book(h1_bars(), 7)
    tape = m1_closes()
    tix = [t for t, _ in tape]
    start = ts("2026.06.01 00:00:00")
    end = ts("2026.12.01 00:00:00")
    props = []
    t = start - (start % 60)
    while t <= end:
        mm = (t // 60) % 60
        if mm in TRIGGER_MIN:
            j = bisect.bisect_right(tix, t - 1) - 1      # last price known at t
            if j < 0:
                t += 60
                continue
            price = tape[j][1]                            # hcc stores dollars
            for side, off in ENGINES:
                ref = price + 0.4 if side == "buy" else price - 0.4
                lvl = book.nearest_level(_fmt(t), side, off, ref)
                if lvl is None:
                    continue
                props.append((_fmt(t), side, round(lvl, 2)))
        t += 60
    return props


def _fmt(epoch):
    from datetime import datetime, timezone
    return datetime.fromtimestamp(epoch, timezone.utc).strftime("%Y.%m.%d %H:%M:%S")


def main():
    native = [(e["time"], e["data"]["side"], round(e["data"]["px"], 2))
              for e in load_places()]
    props = generate()
    nat_set = set(native)
    pro_set = set(props)
    recall = len(nat_set & pro_set)
    print(f"native placements : {len(nat_set)}")
    print(f"model proposals   : {len(pro_set)}")
    print(f"exact matches     : {recall}")
    print(f"recall            : {recall/len(nat_set):.1%}")
    print(f"precision         : {recall/len(pro_set):.1%}")
    # near match (same minute, level +-0.05)
    def near(a, b):
        return a[1] == b[1] and abs(a[2] - b[2]) <= 0.05 and a[0][:16] == b[0][:16]
    nr = sum(1 for n in native if any(near(n, p) for p in props))
    print(f"recall (same minute, +-0.05): {nr/len(native):.1%}")


if __name__ == "__main__":
    main()
