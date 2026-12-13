"""Exploratory changes in simultaneous correlation, not directional signals."""
from __future__ import annotations

from collections import defaultdict
from itertools import combinations
import math
import random
import json

from ..backtest.history import canonical
from ..quant import correlation
from .quant import features

RECENT = 192
REFERENCE = 384
BLOCK = 16
SCHEMA = """
CREATE TABLE IF NOT EXISTS correlation_breaks (
    market TEXT NOT NULL, minutes INTEGER NOT NULL, source TEXT NOT NULL, target TEXT NOT NULL,
    starts INTEGER NOT NULL, ends INTEGER NOT NULL, evidence TEXT NOT NULL,
    PRIMARY KEY(market,minutes,source,target,ends)
);
"""


class BreakMonitor:
    def __init__(self, store):
        self.store = store
        with store.connect() as db:
            db.executescript(SCHEMA)

    def observe(self, market, symbols, minutes, *, now):
        limit = RECENT + REFERENCE + BLOCK + 30
        step = minutes * 60
        since = max(0, now - limit * step)
        series = {symbol: self.store.bars(market, symbol, minutes, since, now, limit=limit,
                                         observed=True, public=True) for symbol in symbols}
        pending = correlation_breaks(features(series, minutes), minutes, now=now)
        if not pending:
            return
        with self.store.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            for event in pending:
                a, b = event["source"], event["target"]
                first, last = event["reference_start"] - step, event["recent_end"]
                refused = db.execute("SELECT 1 FROM research_embargo WHERE market=? AND begins<=? AND ends>?",
                                     (market, last, first)).fetchone()
                recent = db.execute("SELECT 1 FROM correlation_breaks WHERE market=? AND minutes=? AND source=? "
                                    "AND target=? AND ends>?", (market, minutes, a, b, last - BLOCK * step)).fetchone()
                if not refused and not recent:
                    db.execute("INSERT OR IGNORE INTO correlation_breaks VALUES (?,?,?,?,?,?,?)", (
                        market, minutes, a, b, first, last, canonical({**event, "observed_at": now}).decode()))

    def events(self, market, minutes):
        with self.store.connect() as db:
            result = db.execute("SELECT evidence FROM correlation_breaks c WHERE market=? AND minutes=? "
                                "AND NOT EXISTS (SELECT 1 FROM research_embargo e WHERE e.market=c.market "
                                "AND e.begins<=c.ends AND e.ends>c.starts) ORDER BY ends DESC,source,target LIMIT 100",
                                (market, minutes))
            return [json.loads(payload) for (payload,) in result]


def _blocks(observations, step):
    by_time = defaultdict(list)
    for stamp, x, y in observations:
        by_time[stamp // (BLOCK * step)].append((x, y))
    return [(len(a), sum(x for x, _ in a), sum(y for _, y in a), sum(x*x for x, _ in a),
             sum(y*y for _, y in a), sum(x*y for x, y in a)) for a in by_time.values()]


def _sample_corr(pieces):
    n, x, y, xx, yy, xy = map(sum, zip(*pieces))
    vx, vy = xx - x*x/n, yy - y*y/n
    if vx <= 0 or vy <= 0:
        return None
    return (xy - x*y/n) / math.sqrt(vx*vy)


def correlation_breaks(panel, minutes: int, *, now: int) -> list[dict]:
    step = minutes * 60
    candidates = []
    for a, b in combinations(sorted(panel), 2):
        left, right = panel[a], panel[b]
        paired = [(t, f.ret, right[t].ret) for t, f in left.items() if t in right and f.ret is not None
                  and right[t].ret is not None and f.ret_ready is not None and right[t].ret_ready is not None
                  and max(f.ret_ready, right[t].ret_ready) <= now]
        if not paired or now - paired[-1][0] > step + 30:
            continue
        end = paired[-1][0]
        split = end - RECENT * step
        recent = [r for r in paired if split < r[0] <= end]
        # One block gap between the two samples, no overlapping observations.
        reference_stop = split - BLOCK * step
        reference = [r for r in paired if reference_stop - REFERENCE * step < r[0] <= reference_stop]
        if len(recent) < 96 or len(reference) < 192:
            continue
        r1 = correlation([x for _, x, _ in reference], [y for _, _, y in reference])
        r2 = correlation([x for _, x, _ in recent], [y for _, _, y in recent])
        if r1 is None or r2 is None or abs(r2 - r1) < .35:
            continue
        candidates.append((a, b, r1, r2, reference, recent))
    result = []
    for a, b, r1, r2, reference, recent in sorted(candidates, key=lambda v: (-abs(v[3]-v[2]), v[0], v[1]))[:12]:
        left_blocks, right_blocks = _blocks(reference, step), _blocks(recent, step)
        if min(len(left_blocks), len(right_blocks)) < 8:
            continue
        draws = []
        rng = random.Random(812)
        for _ in range(399):
            left = _sample_corr(rng.choices(left_blocks, k=len(left_blocks)))
            right = _sample_corr(rng.choices(right_blocks, k=len(right_blocks)))
            if left is not None and right is not None:
                draws.append(right - left)
        if len(draws) < 380:
            continue
        draws.sort()
        ci = [draws[int(len(draws)*.025)], draws[int(len(draws)*.975)]]
        if ci[0] <= 0 <= ci[1]:
            continue
        result.append({"source": a, "target": b, "state": "BREAK_OBSERVATION", "minutes": minutes,
                       "reference_start": reference[0][0], "reference_end": reference[-1][0],
                       "recent_start": recent[0][0], "recent_end": recent[-1][0], "reference_r": r1, "recent_r": r2,
                       "reference_n": len(reference), "recent_n": len(recent), "delta_ci95": ci,
                       "multiplicity_adjusted": False, "scope": "EXPLORATORY_NOT_PREDICTIVE"})
    return result
