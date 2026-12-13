"""E16: passive automaton learning (RPNI) of the per-branch scheduler.

For each engine (side, bracket) we build, at every M15 trigger boundary, an
abstract environment input and the observed action, grouped per day (one trace
per day = one RPNI sample), then learn a Moore machine.
Run with the isolated AALpy venv:

    /…/aalpy-venv/bin/python -m research.ea_analysis.scraper_gold.aalpy_branch
"""
from __future__ import annotations

import bisect
import json
import os
import sys
from collections import Counter, defaultdict
from datetime import datetime, timezone

sys.path.insert(0, os.getcwd())

from research.ea_analysis.scraper_gold.analyze_levels5 import H1Book, h1_bars  # noqa: E402
from research.ea_analysis.scraper_gold.analyze_levels import ts  # noqa: E402
from research.ea_analysis.scraper_gold.model_run import m1_closes, TRIGGER_MIN  # noqa: E402
from research.ea_analysis.scraper_gold import model as M  # noqa: E402

REF = "research/ea_analysis/scraper_gold/reference/native_events.jsonl"
START = ts("2026.06.01 00:00:00")
END = ts("2026.12.01 00:00:00")
BRANCHES = list(M.ENTRY_OFFSET.items())   # [((side, bracket), offset), ...]


def fmt(t):
    return datetime.fromtimestamp(t, timezone.utc).strftime("%Y.%m.%d %H:%M:%S")


def native_actions():
    ev = [json.loads(l) for l in open(REF)]
    fam_of_place = {}
    acts = defaultdict(set)
    for e in ev:
        d = e.get("data", {})
        if e["kind"] == "place_stop":
            fam = (d["side"], M.bracket(d["side"], d["px"], d["sl"], d["tp"]))
            fam_of_place[(d["side"], round(d["px"], 2))] = fam
            acts[(fam, e["time"])].add("P")
        elif e["kind"] == "cancel":
            fam = fam_of_place.get((d["side"], round(d["px"], 2)))
            if fam:
                acts[(fam, e["time"])].add("C")
        elif e["kind"] == "trigger":
            # a fill closes a pending order of the same side/bracket position id
            fam = fam_of_place.get((d["side"], round(d["px"], 2)))
            if fam:
                acts[(fam, e["time"])].add("F")
    return acts


def dist_bucket(x):
    if x is None:
        return "N"
    return "0" if x <= 5 else "1" if x <= 20 else "2" if x <= 50 else "3"


def build():
    book = H1Book(h1_bars(), 7)
    tape = m1_closes()
    tix = [t for t, _ in tape]
    acts = native_actions()
    data = {fam: defaultdict(lambda: ([], [])) for fam, _ in BRANCHES}
    pending = {fam: False for fam, _ in BRANCHES}
    prev_lvl = {fam: None for fam, _ in BRANCHES}
    t = START
    while t <= END:
        mm = (t // 60) % 60
        hh = (t // 3600) % 24
        if mm in TRIGGER_MIN:
            j = bisect.bisect_right(tix, t - 1) - 1
            price = tape[j][1]
            day = fmt(t)[:10]
            for (side, bracket), off in BRANCHES:
                ref = price + 0.4 if side == "buy" else price - 0.4
                lvl = book.nearest_level(fmt(t), side, off, ref)
                pl = prev_lvl[(side, bracket)]
                newl = "n" if (lvl is not None and (pl is None or abs(lvl - pl) > 0.05)) else "s"
                if lvl is not None:
                    prev_lvl[(side, bracket)] = lvl
                inp = (dist_bucket(None if lvl is None else abs(lvl - price)),
                       "c" if hh == 22 else "d",
                       "P" if pending[(side, bracket)] else "i", newl)
                a = acts.get(((side, bracket), fmt(t)))
                out = "H" if not a else ("".join(sorted(a)))
                d = data[(side, bracket)][day]
                d[0].append(inp)
                d[1].append(out)
                if "P" in (a or ()):
                    pending[(side, bracket)] = True
                if "C" in (a or ()) or "F" in (a or ()):
                    pending[(side, bracket)] = False
        t += 60
    return data


def outputs_of(model, inp):
    s = model.initial_state
    res = [s.output]
    for i in inp[1:]:
        s = s.transitions.get(i)
        if s is None:
            return res
        res.append(s.output)
    return res


def main():
    from aalpy.learning_algs import run_RPNI
    data = build()
    for fam, _ in BRANCHES:
        samples = [[tuple(v[0]), tuple(v[1])] for v in data[fam].values() if v[0]]
        model = run_RPNI(samples, automaton_type="moore",
                         input_completeness="self_loop", print_info=False)
        correct = tot = 0
        for v in data[fam].values():
            if not v[0]:
                continue
            got = outputs_of(model, v[0])
            correct += sum(1 for a, b in zip(v[1], got) if a == b)
            tot += len(v[1])
        outs = Counter(o for v in data[fam].values() for o in v[1])
        print(f"{str(fam):22} states={len(model.states):3} train-acc={correct/tot:6.1%}  {outs.most_common()}")


if __name__ == "__main__":
    main()
