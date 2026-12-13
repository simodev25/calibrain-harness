"""E13: lifecycle simulator for the Scraper Gold pending-order book.

Each engine keeps one pending order at its nearest live swing level. The order is
cancelled by (a) an end-of-day sweep (22:00-22:15) or (b) a ~15 h expiry, then
re-armed. Measures recall/precision of the emitted `place_stop` against native.
"""
from __future__ import annotations

import bisect
from datetime import datetime, timezone

from research.ea_analysis.scraper_gold.analyze_levels5 import H1Book, h1_bars
from research.ea_analysis.scraper_gold.analyze_levels4 import load_places
from research.ea_analysis.scraper_gold.analyze_levels import ts
from research.ea_analysis.scraper_gold.model_run import m1_closes, ENGINES, TRIGGER_MIN

START = ts("2026.06.01 00:00:00")
END = ts("2026.12.01 00:00:00")
EXPIRY_MIN = 900


def simulate(expiry_min=EXPIRY_MIN, sweep=True):
    book = H1Book(h1_bars(), 7)
    tape = m1_closes()
    tix = [t for t, _ in tape]
    state = {e: {"pending": False, "level": None, "at": 0, "rearm": True} for e in ENGINES}
    props = []
    t = START
    while t <= END:
        mm = (t // 60) % 60
        hh = (t // 3600) % 24
        if mm in TRIGGER_MIN:
            j = bisect.bisect_right(tix, t - 1) - 1
            price = tape[j][1]
            for side, off in ENGINES:
                st = state[(side, off)]
                ref = price + 0.4 if side == "buy" else price - 0.4
                lvl = book.nearest_level(_fmt(t), side, off, ref)
                # cancel -> arm a re-placement
                if st["pending"]:
                    expired = (t - st["at"]) >= expiry_min * 60
                    sweep_now = sweep and hh == 22 and mm in (0, 15)
                    if expired or sweep_now:
                        st["pending"] = False
                        st["rearm"] = True
                # place (new level, or re-arm after a cancel)
                if not st["pending"] and lvl is not None and (st["rearm"] or st["level"] != lvl):
                    st["pending"] = True
                    st["level"] = lvl
                    st["at"] = t
                    st["rearm"] = False
                    props.append((_fmt(t), side, round(lvl, 2)))
        t += 60
    return props


def _fmt(epoch):
    return datetime.fromtimestamp(epoch, timezone.utc).strftime("%Y.%m.%d %H:%M:%S")


def score(props):
    native = {(e["time"], e["data"]["side"], round(e["data"]["px"], 2))
              for e in load_places()}
    ps = set(props)
    hit = len(native & ps)
    return hit, len(native), len(ps)


def main():
    for exp in (900, 540, 420, 1260, 100000):
        for sweep in (True, False):
            h, n, p = score(simulate(exp, sweep))
            print(f"expiry={exp:>6} sweep={sweep}: recall={h/n:.1%} precision={h/p:.1%} (props={p})")


if __name__ == "__main__":
    main()
