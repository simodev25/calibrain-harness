"""Python reproduction of the Scraper Gold MT5 expert (EdgeLab v3.9) — SEED.

This module encodes only rules *identified from the sealed native reference*
(`reference/native_events.jsonl`). Every constant carries its evidence. Rules
that are still unknown are marked `UNKNOWN` and are NOT guessed here.

Mission registry: MISSION.md. Reference: reference/native_trace.txt.
"""
from __future__ import annotations

import math

# ---------------------------------------------------------------------------
# Identified: bracket families.
#
# From the 825 native `place_stop` events, the (SL, TP) distance to the order
# price takes exactly 8 values, cleanly split by side (see analyze1.py):
#   buy  : (-9.50, 25.00) n=256 | (-9.00, 25.00) n=124 | (-8.00, 11.00) n=56
#          | (-3.00, 11.00) n=46
#   sell : (-9.00, 13.00) n=192 | (-5.25, 13.00) n=83 | (-8.25, 20.00) n=42
#          | (-9.00, 12.00) n=26
# Four engines (A/B/C/D) each contribute one buy and one sell bracket. The
# engine->family assignment is NOT yet established (the trace does not label the
# engine on placement). `InpAdaptiveOffset=true` is the suspected cause of the
# paired SL values within one TP (e.g. TP=25 with SL 9.50 and 9.00).
# ---------------------------------------------------------------------------
BUY_BRACKETS = {
    (9.50, 25.00),
    (9.00, 25.00),
    (8.00, 11.00),
    (3.00, 11.00),
}
SELL_BRACKETS = {
    (9.00, 13.00),
    (5.25, 13.00),
    (8.25, 20.00),
    (9.00, 12.00),
}


def bracket(side: str, px: float, sl: float, tp: float):
    """Return (sl_dist, tp_dist) as positive dollar distances, or None."""
    if side == "buy":
        return (round(px - sl, 2), round(tp - px, 2))
    return (round(sl - px, 2), round(px - tp, 2))


def known_bracket(side: str, px: float, sl: float, tp: float) -> bool:
    b = bracket(side, px, sl, tp)
    return b in (BUY_BRACKETS if side == "buy" else SELL_BRACKETS)


# ---------------------------------------------------------------------------
# Identified: money management (engine profile "Fixed Entry", lot mode 2).
#
# The placed lot tracks the realised balance: 0.100 at 10 000 USD, 0.222 at the
# final 22 262.74 USD, i.e. 0.01 lot per 1 000 USD of balance
# (InpBalanceRefScrap=1000, InpFixedLotScrap=0.01, InpLotModeScrap=2).
# Lot = balance / 100 000, truncated to 0.001 (evidence: monotone growth in step
# with the balance, with small pull-backs when the balance drops).
# NOTE: the rounding rule (truncate vs round) and the exact balance source
# (balance vs equity, before/after the current fill) are NOT yet confirmed; the
# tester trace does not carry the balance per order. Marked UNKNOWN.
# ---------------------------------------------------------------------------
LOT_PER_BALANCE = 0.01 / 1000.0     # 0.01 lot per 1 000 USD
LOT_STEP = 0.001
LOT_MIN = 0.01


def native_lot(balance: float) -> float:
    """Hypothesised lot for a given balance (truncated to the 0.001 step)."""
    raw = balance * LOT_PER_BALANCE
    return max(LOT_MIN, math.floor(raw / LOT_STEP) * LOT_STEP)


# ---------------------------------------------------------------------------
# Identified: cadence. Pending orders are placed at M15 bar boundaries and at
# :05; cancellations at :00/:15 (and a small :05/:45 tail). Counts from the
# sealed reference: place at :00=285 :05=133 :15=267 :30=56 :45=84;
# cancel at :00=325 :05=31 :15=183 :30=3 :45=9.
# The exact trigger (which bar, which engine) is NOT yet identified.
# ---------------------------------------------------------------------------
PLACE_MINUTES = (0, 5, 15, 30, 45)
CANCEL_MINUTES = (0, 5, 15, 30, 45)

# ---------------------------------------------------------------------------
# Partially identified: entry-level selector (E2).
#
# The stop level is the extreme (high for a buy, low for a sell) of the recent
# M15 window, offset *inward* by a per-family amount. The per-family offset is
# stable and reproducible (modal value, matches E1):
#   buy  (-9.5/25): -3.90   (-9/25): -4.50   (-8/11): -2.70   (-3/11): -2.70
#   sell (-9/13):   -2.50   (-5.25/13): -2.30  (-8.25/20): -2.40  (-9/12): -1.50
# The window is ~24 h of M15 bars (best fit N=86..96 of 825 placements, ~51 %).
# E3: the level is *sticky* — set once (from the recent extreme minus the family
# offset) and reused across days; matching at each level's first appearance
# reaches ~66 %. The remaining ~34 % come from older extremes (a level book).
# NOT identified: the exact window boundary and the *selector* (which extreme,
# and when the level is recomputed / held sticky). ~49 % of placements remain
# outliers, so this is necessary but not sufficient.
# ---------------------------------------------------------------------------
ENTRY_WINDOW_M15 = 96
ENTRY_OFFSET = {
    ("buy", (9.50, 25.00)): 3.90,
    ("buy", (9.00, 25.00)): 4.50,
    ("buy", (8.00, 11.00)): 2.70,
    ("buy", (3.00, 11.00)): 2.70,
    ("sell", (9.00, 13.00)): 2.50,
    ("sell", (5.25, 13.00)): 2.30,
    ("sell", (8.25, 20.00)): 2.40,
    ("sell", (9.00, 12.00)): 1.50,
}


def entry_level(side: str, bars, offset_dollars: float):
    """Hypothesised stop level from the last `ENTRY_WINDOW_M15` M15 bars.

    `bars` : iterable of (high, low) as floats for the recent window (oldest
    first, current forming bar excluded). A buy stop sits `offset` below the
    window high; a sell stop sits `offset` above the window low.
    """
    hs = [b[0] for b in bars]
    ls = [b[1] for b in bars]
    if side == "buy":
        return max(hs) - offset_dollars
    return min(ls) + offset_dollars


# ---------------------------------------------------------------------------
# Identified (E18): the report's `Comment` column names the engine per order.
# Each engine owns one buy and one sell bracket, and a distinct holding horizon:
#   Scrap A : buy (-3/11)    sell (-8.25/20)   lifetime ~4.9 days
#   Scrap B : buy (-9/25)    sell (-5.25/13)   lifetime 7-21 h
#   Scrap C : buy (-9.5/25)  sell (-9/13)      lifetime ~15 h   (the main engine)
#   Scrap D : buy (-8/11)    sell (-9/12)      lifetime ~2.3 days
# Source: reference reports SG_stabA.htm / SG_2y.htm (report_orders.py).
# ---------------------------------------------------------------------------
ENGINE_OF = {
    ("buy", (9.50, 25.00)): "C", ("sell", (9.00, 13.00)): "C",
    ("buy", (9.00, 25.00)): "B", ("sell", (5.25, 13.00)): "B",
    ("buy", (8.00, 11.00)): "D", ("sell", (9.00, 12.00)): "D",
    ("buy", (3.00, 11.00)): "A", ("sell", (8.25, 20.00)): "A",
}


def engine_of(side, px, sl, tp):
    return ENGINE_OF.get((side, bracket(side, px, sl, tp)))


# ---------------------------------------------------------------------------
# Identified (E4/E5): the level is a **live unbroken swing extreme** (a level
# book): 98.9 % of placements map to a swing extreme that price has not
# exceeded. The selector is "nearest to price" for 6 of the 8 engines on H1 +/-7
# (70-82 %); the two small-bracket engines (buy 8/11, sell 9/12) do not fit.
# Identified (E6/E7, partial): the stop trails the M1 favourable extreme, updated
# about every minute (buy distance mode 1.34 USD, dispersed); cancellation is a
# replacement (79 % same-second) with an end-of-day sweep (22 h, mode 15 h).
# Blocking full parity: those two engines, the exact trailing clock/step, the
# residual cancellations, and the margin-refusal ordering. See MISSION.md.
# ---------------------------------------------------------------------------
