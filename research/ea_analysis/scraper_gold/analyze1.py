"""First structural analysis of the native Scraper Gold trace (read-only).

Answers, from the sealed reference only:
  1. Which (SL, TP) bracket families exist, and how they split by engine?
  2. How does the lot evolve with balance?
  3. On which minutes are pending orders placed / cancelled?
  4. How far is the stop level from the executable side at placement?
"""
from __future__ import annotations

import json
from collections import Counter, defaultdict

TRACE = "research/ea_analysis/scraper_gold/reference/native_events.jsonl"


def load():
    with open(TRACE) as fh:
        return [json.loads(ln) for ln in fh if ln.strip()]


def bracket_families(ev):
    fam = Counter()
    by_side = defaultdict(Counter)
    for e in ev:
        if e["kind"] != "place_stop":
            continue
        d = e["data"]
        s = 1 if d["side"] == "buy" else -1
        dsl = round(s * (d["sl"] - d["px"]), 2)
        dtp = round(s * (d["tp"] - d["px"]), 2)
        fam[(dsl, dtp)] += 1
        by_side[d["side"]][(dsl, dtp)] += 1
    return fam, by_side


def lots(ev):
    seq = []
    for e in ev:
        if e["kind"] == "place_stop":
            seq.append((e["time"], e["data"]["lot"]))
    return seq


def cadence(ev, kind):
    c = Counter()
    for e in ev:
        if e["kind"] != kind:
            continue
        mm = int(e["time"][14:16])
        c[mm] += 1
    return c


def offset_from_exec(ev):
    """Signed distance of the stop level beyond the executable quote, in dollars."""
    c = Counter()
    for e in ev:
        if e["kind"] != "place_stop":
            continue
        d = e["data"]
        if d["side"] == "buy":      # buy stop must sit above ask
            off = round(d["px"] - d["ask"], 2)
        else:                        # sell stop must sit below bid
            off = round(d["bid"] - d["px"], 2)
        c[off] += 1
    return c


def main():
    ev = load()
    fam, by_side = bracket_families(ev)
    print("=== bracket families (SL, TP) from entry, dollars ===")
    for (dsl, dtp), n in fam.most_common():
        print(f"  SL={dsl:>6} TP={dtp:>6}  n={n}")
    print(f"  distinct families: {len(fam)}")

    print("\n=== lot sequence (first 12, last 6) ===")
    L = lots(ev)
    for t, l in L[:12]:
        print(f"  {t}  {l}")
    print("  ...")
    for t, l in L[-6:]:
        print(f"  {t}  {l}")
    print(f"  distinct lots: {sorted({l for _, l in L})}")

    print("\n=== placement minute-of-hour ===")
    for mm, n in sorted(cadence(ev, "place_stop").items()):
        print(f"  :{mm:02d}  {n}")
    print("\n=== cancel minute-of-hour ===")
    for mm, n in sorted(cadence(ev, "cancel").items()):
        print(f"  :{mm:02d}  {n}")

    print("\n=== stop level offset beyond executable quote ===")
    off = offset_from_exec(ev)
    for o, n in sorted(off.items())[:20]:
        print(f"  {o:>8}  {n}")
    print(f"  distinct offsets: {len(off)}")


if __name__ == "__main__":
    main()
