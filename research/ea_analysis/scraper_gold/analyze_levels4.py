"""E4: the entry level is a live, unbroken swing extreme (a level book).

Findings (sealed reference, 825 placements):
  * For every placement, level +/- family offset matches the high (buy) / low
    (sell) of some M15 bar: 825/825.
  * That bar is a local extremum over +/-6 bars: 817/825 (99%).
  * It is not superseded before the placement (price has not exceeded it):
    815/825 (99%).
  * The placed level is *among* the live swing candidates: 816/825 (98.9%).
  * The selector is NOT "nearest to price" nor "most recent" (best rank-0 rate
    ~30% per family): which live candidate is chosen is still open.

This module exposes the candidate book so the test and later experiments share
one definition.
"""
from __future__ import annotations

import bisect
import json

from research.ea_analysis.scraper_gold.analyze_levels import m15_bars, ts
from research.ea_analysis.scraper_gold import model

TRACE = "research/ea_analysis/scraper_gold/reference/native_events.jsonl"


class Book:
    """Swing-extreme book for one M15 series (all heights/lows in dollars)."""

    def __init__(self, bars, width=6):
        self.starts = [b[0] for b in bars]
        self.high = [b[1] / 100.0 for b in bars]
        self.low = [b[2] / 100.0 for b in bars]
        self.width = width
        w = width
        self.sw_high = [j for j in range(w, len(bars) - w)
                        if self.high[j] == max(self.high[j - w:j + w + 1])]
        self.sw_low = [j for j in range(w, len(bars) - w)
                       if self.low[j] == min(self.low[j - w:j + w + 1])]
        # next index strictly above (high) / below (low); len if none -> unbroken
        self.next_above = _next_strict(self.high, greater=True)
        self.next_below = _next_strict(self.low, greater=False)

    def closed_index(self, time_str):
        T = ts(time_str)
        return bisect.bisect_left(self.starts, T - (T % 900)) - 1

    def live_candidates(self, i, side):
        """Unbroken swing extremes at closed-bar index `i`, as (bar_index, level)."""
        if side == "buy":
            arr, sw, nge = self.high, self.sw_high, self.next_above
            return [(j, arr[j]) for j in sw if j <= i and nge[j] > i]
        arr, sw, nle = self.low, self.sw_low, self.next_below
        return [(j, arr[j]) for j in sw if j <= i and nle[j] > i]


def _next_strict(values, greater):
    """For each j, the smallest k>j with values[k] > (or <) values[j]; else len."""
    n = len(values)
    nxt = [n] * n
    stack = []
    rng = range(n) if greater else range(n)
    for j in rng:
        while stack and ((values[j] > values[stack[-1]]) if greater
                         else (values[j] < values[stack[-1]])):
            nxt[stack.pop()] = j
        stack.append(j)
    return nxt


def load_places():
    return [json.loads(l) for l in open(TRACE) if '"place_stop"' in l]


def main():
    book = Book(m15_bars())
    places = load_places()
    matched = 0
    for e in places:
        d = e["data"]
        fam = (d["side"], model.bracket(d["side"], d["px"], d["sl"], d["tp"]))
        i = book.closed_index(e["time"])
        cands = book.live_candidates(i, d["side"])
        o = model.ENTRY_OFFSET[fam]
        lvl = [lvl - o if d["side"] == "buy" else lvl + o for _, lvl in cands]
        if any(abs(x - d["px"]) <= 0.05 for x in lvl):
            matched += 1
    print(f"placed level among live swing candidates: {matched}/{len(places)} "
          f"= {matched/len(places):.1%}")


if __name__ == "__main__":
    main()
