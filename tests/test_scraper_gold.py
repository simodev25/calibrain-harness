"""Regression tests for the Scraper Gold reproduction (reference + comparator).

The reference trace is sealed (see MISSION.md). These tests pin the extractor's
output and the identified rules so that any later change is a visible regression.
"""
import json
from pathlib import Path

from research.ea_analysis.scraper_gold import native_trace, model
from research.ea_analysis.scraper_gold.compare_trace import compare, key_of, load as load_jsonl

REF = Path("research/ea_analysis/scraper_gold/reference/native_trace.txt")

# Counts observed in the sealed native reference (2026.06.01..2026.12.01).
EXPECTED_COUNTS = {
    "place_stop": 825,
    "cancel": 551,
    "cancel_eot": 5,
    "deal": 538,
    "modify": 329,
    "place_failed": 13,
    "sl_trigger": 260,
    "tp_trigger": 6,
    "trigger": 269,
}


def test_parse_reproduces_reference_counts():
    rep = native_trace.load(str(REF))
    for kind, n in EXPECTED_COUNTS.items():
        assert rep["counts"].get(kind, 0) == n, kind
    assert len(rep["events"]) == 2796


def test_bracket_families_are_exactly_the_eight():
    rep = native_trace.load(str(REF))
    buy, sell = set(), set()
    for e in rep["events"]:
        if e.kind != "place_stop":
            continue
        d = e.data
        b = model.bracket(d["side"], d["px"], d["sl"], d["tp"])
        (buy if d["side"] == "buy" else sell).add(b)
    assert buy == model.BUY_BRACKETS
    assert sell == model.SELL_BRACKETS


def test_every_placed_bracket_is_known():
    rep = native_trace.load(str(REF))
    placed = [e for e in rep["events"] if e.kind == "place_stop"]
    assert placed and all(
        model.known_bracket(e.data["side"], e.data["px"], e.data["sl"], e.data["tp"])
        for e in placed)


def test_lot_scales_with_balance():
    assert model.native_lot(10000) == 0.1
    assert model.native_lot(22262.74) == 0.222
    assert model.native_lot(500) == 0.01            # floor at minimum


def test_compare_identical_is_equal(tmp_path):
    rep = native_trace.load(str(REF))
    p = tmp_path / "t.jsonl"
    with open(p, "w") as fh:
        for e in rep["events"]:
            fh.write(json.dumps(e.as_dict()) + "\n")
    code, report = compare(native_trace.load(str(REF))["events"], load_jsonl(p))
    assert code == 0 and report["missing_total"] == 0


def test_compare_empty_is_invalid():
    assert compare([], []) [0] == 2


def test_compare_detects_one_missing():
    rep = native_trace.load(str(REF))
    events = rep["events"]
    code, report = compare(events, events[:-1])
    assert code == 1 and report["missing_total"] >= 1


def test_ticket_numbers_are_not_compared():
    a = {"kind": "cancel", "time": "2026.06.01 00:05:00",
         "data": {"side": "buy", "px": 4591.38, "lot": 0.1, "ticket": 3}}
    b = {"kind": "cancel", "time": "2026.06.01 00:05:00",
         "data": {"side": "buy", "px": 4591.38, "lot": 0.1, "ticket": 999}}
    assert key_of(a) == key_of(b)


def test_entry_offset_rule_is_stable_but_incomplete():
    """E2: the per-family offset (extreme of the recent M15 window, offset
    inward) is stable, but only covers ~half the placements."""
    import bisect
    from collections import Counter, defaultdict
    from research.ea_analysis.scraper_gold.analyze_levels import m15_bars, ts

    bars = m15_bars()
    starts = [b[0] for b in bars]
    rep = native_trace.load(str(REF))
    fam_off = defaultdict(list)
    for e in rep["events"]:
        if e.kind != "place_stop":
            continue
        d = e.data
        T = ts(e.time)
        i = bisect.bisect_left(starts, T - (T % 900)) - 1
        win = bars[i - model.ENTRY_WINDOW_M15 + 1:i + 1]
        ext = (min(b[2] for b in win) if d["side"] == "sell"
               else max(b[1] for b in win)) / 100.0
        off = round((ext - d["px"]) if d["side"] == "sell" else (d["px"] - ext), 2)
        fam_off[(d["side"], model.bracket(d["side"], d["px"], d["sl"], d["tp"]))].append(off)

    matched = total = 0
    for fam, offs in fam_off.items():
        mode = -Counter(offs).most_common(1)[0][0]     # off = -offset (inward)
        assert abs(mode - model.ENTRY_OFFSET[fam]) <= 0.01, (fam, mode)
        matched += sum(1 for o in offs if abs(-o - model.ENTRY_OFFSET[fam]) <= 0.05)
        total += len(offs)
    # necessary but not sufficient: about half the placements are explained.
    assert 0.45 <= matched / total <= 0.60


def test_entry_level_is_sticky_set_once():
    """E3: a level is set once (from the recent extreme minus the family offset)
    and reused; matching at each level's first appearance reaches ~2/3."""
    import bisect
    from collections import Counter, defaultdict
    from research.ea_analysis.scraper_gold.analyze_levels import m15_bars, ts

    bars = m15_bars()
    starts = [b[0] for b in bars]
    rep = native_trace.load(str(REF))
    first = {}
    for e in rep["events"]:
        if e.kind != "place_stop":
            continue
        key = (e.data["side"], round(e.data["px"], 2))
        first.setdefault(key, e)

    hit = total = 0
    for (side, px), e in first.items():
        d = e.data
        fam = (side, model.bracket(side, d["px"], d["sl"], d["tp"]))
        T = ts(e.time)
        i = bisect.bisect_left(starts, T - (T % 900)) - 1
        win = bars[i - model.ENTRY_WINDOW_M15 + 1:i + 1]
        ext = (min(b[2] for b in win) if side == "sell"
               else max(b[1] for b in win)) / 100.0
        off = (ext - px) if side == "sell" else (px - ext)
        total += 1
        if abs(-off - model.ENTRY_OFFSET[fam]) <= 0.05:
            hit += 1
    assert 0.60 <= hit / total <= 0.72


def test_entry_level_is_a_live_swing_extreme():
    """E4: every placed level matches a live (unbroken) swing extreme from the
    recent M15 book, minus the family offset. The selector among them is open."""
    from research.ea_analysis.scraper_gold.analyze_levels import m15_bars
    from research.ea_analysis.scraper_gold import analyze_levels4 as e4

    book = e4.Book(m15_bars())
    places = e4.load_places()
    matched = 0
    for e in places:
        d = e["data"]
        fam = (d["side"], model.bracket(d["side"], d["px"], d["sl"], d["tp"]))
        i = book.closed_index(e["time"])
        o = model.ENTRY_OFFSET[fam]
        lvls = [lvl - o if d["side"] == "buy" else lvl + o
                for _, lvl in book.live_candidates(i, d["side"])]
        if any(abs(x - d["px"]) <= 0.05 for x in lvls):
            matched += 1
    assert matched / len(places) >= 0.95


def test_swing_selector_is_nearest_live_extreme():
    """E4: on H1, the placed level is the nearest live unbroken swing extreme
    (minus the family offset) for ~3/4 of placements."""
    from research.ea_analysis.scraper_gold import analyze_levels5 as e5

    hit, total = e5.coverage(width=7)
    assert hit / total >= 0.70


def test_trailing_distance_buy_tp25():
    """E8: with the modify's own minute excluded, the buy (TP=25) stop trails the
    favourable M1 extreme by 1.34 USD for most observations."""
    from research.ea_analysis.scraper_gold.analyze_trailing import trailing_distance_by_family

    fam = trailing_distance_by_family(exclude_minute=True)
    mode, n, total = fam[("buy", 25.0)]
    assert abs(mode - 1.34) <= 0.01
    assert n / total >= 0.55


def test_entry_rule_generalises_out_of_sample():
    """SG-REF-3 (2025.12..2026.06, never used to build the model): the bracket
    families and the nearest-extreme selector hold (~74 %, no new families)."""
    from research.ea_analysis.scraper_gold import validate_holdout

    r = validate_holdout.validate()
    assert r["unknown_families"] == []
    assert r["coverage"] >= 0.70


def test_engine_mapping_from_report():
    """E18: the report Comment column maps each bracket to an engine A/B/C/D."""
    import csv
    from collections import defaultdict
    from research.ea_analysis.scraper_gold import model

    seen = defaultdict(set)
    with open("research/ea_analysis/scraper_gold/reference/orders_6m.csv") as fh:
        for row in csv.DictReader(fh):
            side = "buy" if row["type"].startswith("buy") else "sell"
            eng = model.engine_of(side, float(row["price"]), float(row["sl"]), float(row["tp"]))
            seen[eng].add((side, model.bracket(side, float(row["price"]),
                                               float(row["sl"]), float(row["tp"]))))
    assert set(seen) == {"A", "B", "C", "D"}
    assert len(seen["C"]) == 2 and len(seen["B"]) == 2
