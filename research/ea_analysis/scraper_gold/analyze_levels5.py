"""E4 (continued): the selector among live swing extremes is "nearest to price".

On H1 bars, the level of a placement is the *nearest live unbroken swing
extreme* (minus the family offset) for ~71% of placements (H1 +/-7), rising to
~93% within one rank. Per engine: buy(-9.5/25) 79%, sell(-9/13) 80%.

Remaining open: the exact swing width and the ~25% ranked >=1 / not-in-pool.
"""
from __future__ import annotations

import bisect

from research.ea_analysis.scraper_gold.analyze_levels import m15_bars, ts
from research.ea_analysis.scraper_gold.analyze_levels4 import _next_strict, load_places
from research.ea_analysis.scraper_gold import model


def h1_bars(m15=None):
    m15 = m15 or m15_bars()
    D = {}
    for b in m15:
        key = b[0] - (b[0] % 3600)
        if key not in D:
            D[key] = [b[1], b[2], key]
        else:
            D[key][0] = max(D[key][0], b[1])
            D[key][1] = min(D[key][1], b[2])
    return sorted(D.values(), key=lambda x: x[2])


class H1Book:
    def __init__(self, bars, width=7):
        self.starts = [b[2] for b in bars]
        self.high = [b[0] / 100.0 for b in bars]
        self.low = [b[1] / 100.0 for b in bars]
        w = width
        self.sw_high = [j for j in range(w, len(bars) - w)
                        if self.high[j] == max(self.high[j - w:j + w + 1])]
        self.sw_low = [j for j in range(w, len(bars) - w)
                       if self.low[j] == min(self.low[j - w:j + w + 1])]
        self.next_above = _next_strict(self.high, True)
        self.next_below = _next_strict(self.low, False)

    def closed_index(self, time_str):
        T = ts(time_str)
        return bisect.bisect_left(self.starts, T - (T % 3600)) - 1

    def nearest_level(self, time_str, side, offset, ref):
        """Level of the nearest live unbroken swing extreme ahead of `ref`, or None."""
        i = self.closed_index(time_str)
        if side == "buy":
            c = [self.high[j] - offset for j in self.sw_high
                 if j <= i and self.next_above[j] > i and self.high[j] - offset > ref - 0.01]
        else:
            c = [self.low[j] + offset for j in self.sw_low
                 if j <= i and self.next_below[j] > i and self.low[j] + offset < ref + 0.01]
        return min(c, key=lambda x: abs(x - ref)) if c else None


def coverage(width=7):
    book = H1Book(h1_bars(), width)
    places = load_places()
    hit = total = 0
    for e in places:
        d = e["data"]
        fam = (d["side"], model.bracket(d["side"], d["px"], d["sl"], d["tp"]))
        ref = d["ask"] if d["side"] == "buy" else d["bid"]
        lvl = book.nearest_level(e["time"], d["side"], model.ENTRY_OFFSET[fam], ref)
        total += 1
        if lvl is not None and abs(lvl - d["px"]) <= 0.05:
            hit += 1
    return hit, total


def main():
    for w in (5, 6, 7, 8):
        h, t = coverage(w)
        print(f"H1 +/-{w}: nearest live swing level = {h}/{t} = {h/t:.1%}")


if __name__ == "__main__":
    main()
