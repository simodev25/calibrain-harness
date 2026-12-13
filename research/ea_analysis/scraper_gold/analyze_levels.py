"""E1: do native stop levels sit at a recent M15 extreme minus a fixed offset?

Uses the tested GOLD.pro M1 `.hcc` reader (beaver.data) to build M15 bars, then
for every native `place_stop` measures the signed distance between the order
level and the extreme (low for a sell stop, high for a buy stop) of the last N
*closed* M15 bars at the placement time. Reports the distribution per bracket
family: if a rule holds, the offset clusters tightly.
"""
from __future__ import annotations

import json
import os
from collections import Counter, defaultdict
from datetime import datetime, timezone

from research.ea_analysis.beaver import data as bdata
from research.ea_analysis.scraper_gold import model

MT5 = os.path.expanduser("~/Library/Application Support/net.metaquotes.wine.metatrader5/"
                         "drive_c/Program Files/MetaTrader 5")
HCC = os.path.join(MT5, "bases/OANDATMS-MT5/history/GOLD.pro/2026.hcc")
TRACE = "research/ea_analysis/scraper_gold/reference/native_events.jsonl"


def _minutes_tolerant(path):
    """Like beaver.data.minutes but tolerates the live-cache last block whose
    minute count is not yet committed (n==0 while size implies whole minutes)."""
    import struct
    INDEX = struct.Struct("<HHIHII")
    RATE = struct.Struct("<qddddqiq")
    buf = path.read_bytes()
    blocks = []
    for ix in range(228, 15144 - INDEX.size + 1, INDEX.size):
        day_id, n, _, _, size, off = INDEX.unpack_from(buf, ix)
        if not day_id:
            break
        if n == 0:
            n = (size - 189) // RATE.size
        blocks.append((off, size, n))
    for off, size, n in sorted(blocks):
        for t, op, high, low, close, volume, spread, _ in RATE.iter_unpack(
                memoryview(buf)[off + 189:off + size]):
            yield t, round(op * 100), round(high * 100), round(low * 100), round(close * 100)


def m15_bars():
    """Return sorted list of (bar_start_epoch, high_c, low_c, open_c, close_c)."""
    acc = {}
    for t, op, hi, lo, cl in _minutes_tolerant(__import__("pathlib").Path(HCC)):
        b = t - (t % 900)
        cur = acc.get(b)
        if cur is None:
            acc[b] = [hi, lo, op, cl]
        else:
            cur[0] = max(cur[0], hi)
            cur[1] = min(cur[1], lo)
            cur[3] = cl
    return sorted((b, *v) for b, v in acc.items())


def ts(s):
    return int(datetime.strptime(s, "%Y.%m.%d %H:%M:%S").replace(tzinfo=timezone.utc).timestamp())


def main():
    bars = m15_bars()
    starts = [b[0] for b in bars]
    import bisect
    print(f"M15 bars: {len(bars)}  {bars[0][0]}..{bars[-1][0]}")
    ev = [json.loads(l) for l in open(TRACE)]
    places = [e for e in ev if e["kind"] == "place_stop"]
    print(f"placements: {len(places)}")

    for N in (12, 24, 48, 96):
        dist = defaultdict(Counter)   # family -> offset (dollars) -> n
        for e in places:
            d = e["data"]
            T = ts(e["time"])
            i = bisect.bisect_left(starts, T - (T % 900)) - 1   # last closed bar index
            if i < N:
                continue
            win = bars[i - N + 1:i + 1]
            fam = model.bracket(d["side"], d["px"], d["sl"], d["tp"])
            if d["side"] == "sell":
                ext = min(b[2] for b in win) / 100.0
                off = round(ext - d["px"], 2)     # level below the low -> positive
            else:
                ext = max(b[1] for b in win) / 100.0
                off = round(d["px"] - ext, 2)     # level above the high -> positive
            dist[fam][off] += 1
        print(f"\n=== N={N} closed M15 : offset (level beyond extreme), per family ===")
        for fam in sorted(dist, key=lambda f: -sum(dist[f].values())):
            c = dist[fam]
            top = c.most_common(4)
            med = sorted(c.elements())[len(list(c.elements())) // 2]
            print(f"  {fam}: n={sum(c.values())} median={med:+.2f} modes={top}")


if __name__ == "__main__":
    main()
