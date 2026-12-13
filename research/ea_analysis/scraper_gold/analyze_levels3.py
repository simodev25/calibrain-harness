"""E2: identify the entry-level selector.

Hypothesis (from 06.01 00:05): the stop level is the extreme (high for a buy,
low for a sell) of the last N *existing* M15 bars before the placement, offset
inward by a per-family amount. For each candidate N, measure the per-family
offset distribution and how tightly it concentrates.
"""
from __future__ import annotations

import bisect
import json
from collections import Counter, defaultdict
from datetime import datetime, timezone

from research.ea_analysis.scraper_gold.analyze_levels import m15_bars, ts
from research.ea_analysis.scraper_gold import model

TRACE = "research/ea_analysis/scraper_gold/reference/native_events.jsonl"


def concentration(places, bars, starts, N):
    """Return (per_family_mode, score) where score = matched / total."""
    fam_off = defaultdict(list)
    for e in places:
        d = e["data"]
        T = ts(e["time"])
        i = bisect.bisect_left(starts, T - (T % 900)) - 1
        if i < N:
            continue
        win = bars[i - N + 1:i + 1]
        fam = model.bracket(d["side"], d["px"], d["sl"], d["tp"])
        if d["side"] == "sell":
            ext = min(b[2] for b in win) / 100.0
            off = round(ext - d["px"], 2)
        else:
            ext = max(b[1] for b in win) / 100.0
            off = round(d["px"] - ext, 2)
        fam_off[fam].append(off)
    modes = {f: Counter(o).most_common(1)[0][0] for f, o in fam_off.items()}
    matched = sum(1 for f, o in fam_off.items() for x in o if x == modes[f])
    total = sum(len(o) for o in fam_off.values())
    return modes, matched, total, fam_off


def main():
    bars = m15_bars()
    starts = [b[0] for b in bars]
    places = [json.loads(l) for l in open(TRACE) if '"place_stop"' in l]
    print(f"placements: {len(places)}   M15 bars: {len(bars)}")
    print(f"{'N':>5} {'hours':>6}  matched/total   score   per-family mode")
    for N in (24, 48, 96, 192, 288, 384, 480, 576, 672, 960):
        modes, m, t, _ = concentration(places, bars, starts, N)
        print(f"{N:>5} {N*15/60:>6.0f}  {m:>5}/{t:<5}  {m/t:5.1%}   " +
              " ".join(f"{f}:{o:+.2f}" for f, o in sorted(modes.items())))


if __name__ == "__main__":
    main()
