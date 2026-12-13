"""Directional timing diagnostics, separate from the post-decision label contract."""
from __future__ import annotations

from itertools import combinations, permutations

from ..quant import correlation


def timing_diagnostics(panel, minutes: int, *, as_of: int, observed: bool = True) -> list[dict]:
    step = minutes * 60
    keyed = {}
    for symbol, sequence in panel.items():
        keyed[symbol] = {t: f.ret for t, f in sequence.items() if f.ret is not None
                         and (f.ret_ready if observed else f.bar.available) is not None
                         and (f.ret_ready if observed else f.bar.available) <= as_of}
    metrics = {}
    for source, target in combinations(sorted(keyed), 2):
        a, b = keyed[source], keyed[target]
        for offset in (-1, 0, 1):
            pair = [(v, b[t + offset*step]) for t,v in a.items() if t + offset*step in b]
            x, y = map(list, zip(*pair)) if pair else ([], [])
            score = len(pair), correlation(x,y)
            metrics[source,target,offset] = metrics[target,source,-offset] = score
    rows = []
    for source, target in permutations(sorted(keyed), 2):
        for offset in (-1, 0, 1):
            count, score = metrics[source,target,offset]
            rows.append({"source":source,"target":target,"minutes":minutes,"reaction_bars":offset,
                         "n":count,"correlation":score,"as_of":as_of,
                         "scope":"DESCRIPTIVE_NOT_EXECUTABLE", "selection":"NO_PROMOTION"})
    return rows
