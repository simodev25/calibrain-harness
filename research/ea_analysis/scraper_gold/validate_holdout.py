"""Out-of-sample validation of the entry rule on a fresh native window.

Held-out window: 2025.12.01..2026.06.01 (run SG-REF-3, `holdout_events.jsonl`),
never used while building the model. Re-checks the two entry rules:
  * bracket families (should be exactly the 8 known ones);
  * nearest live unbroken swing extreme (H1 +/-7).
"""
from __future__ import annotations

import json
import struct
from pathlib import Path

from research.ea_analysis.scraper_gold.analyze_levels5 import H1Book
from research.ea_analysis.scraper_gold import model

MT5 = ("/Users/mbensass/Library/Application Support/net.metaquotes.wine.metatrader5/"
       "drive_c/Program Files/MetaTrader 5")
HOLDOUT = "research/ea_analysis/scraper_gold/reference/holdout_events.jsonl"
_INDEX = struct.Struct("<HHIHII")
_RATE = struct.Struct("<qddddqiq")


def m15_multi_year(years):
    acc = {}
    for y in years:
        p = Path(f"{MT5}/bases/OANDATMS-MT5/history/GOLD.pro/{y}.hcc")
        if not p.exists():
            continue
        buf = p.read_bytes()
        for ix in range(228, 15144 - _INDEX.size + 1, _INDEX.size):
            day_id, n, _, _, size, off = _INDEX.unpack_from(buf, ix)
            if not day_id:
                break
            if n == 0:
                n = (size - 189) // _RATE.size
            for t, op, hi, lo, cl, vol, sp, _ in _RATE.iter_unpack(memoryview(buf)[off + 189:off + size]):
                b = t - (t % 900)
                h, l = round(hi * 100), round(lo * 100)
                cur = acc.get(b)
                if cur is None:
                    acc[b] = [h, l]
                else:
                    cur[0] = max(cur[0], h)
                    cur[1] = min(cur[1], l)
    return [(b, v[0], v[1], 0, 0) for b, v in sorted(acc.items())]


def h1_from(bars):
    D = {}
    for b in bars:
        k = b[0] - (b[0] % 3600)
        if k not in D:
            D[k] = [b[1], b[2], k]
        else:
            D[k][0] = max(D[k][0], b[1])
            D[k][1] = min(D[k][1], b[2])
    return sorted(D.values(), key=lambda x: x[2])


def places():
    return [json.loads(l) for l in open(HOLDOUT) if '"place_stop"' in l]


def validate(width=7, years=(2025, 2026)):
    book = H1Book(h1_from(m15_multi_year(years)), width)
    ps = places()
    known = set(model.ENTRY_OFFSET)
    unknown = []
    hit = 0
    for e in ps:
        d = e["data"]
        fam = (d["side"], model.bracket(d["side"], d["px"], d["sl"], d["tp"]))
        if fam not in known:
            unknown.append(fam)
            continue
        ref = d["ask"] if d["side"] == "buy" else d["bid"]
        lvl = book.nearest_level(e["time"], d["side"], model.ENTRY_OFFSET[fam], ref)
        if lvl is not None and abs(lvl - d["px"]) <= 0.05:
            hit += 1
    return {"n": len(ps), "coverage": hit / len(ps), "unknown_families": unknown}


def main():
    r = validate()
    print(f"held-out: {r['n']} placements, coverage = {r['coverage']:.1%}, "
          f"unknown families = {r['unknown_families']}")


if __name__ == "__main__":
    main()
