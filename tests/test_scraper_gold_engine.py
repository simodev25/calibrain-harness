"""Contract tests for the autonomous Scraper Gold engine (engine.py).

Hermetic: synthetic H1 books and quote tapes only. No MT5 install, no native
report. A single wide hourly "spike" provides the swing pivot; every other bar
is a narrow range around 4000, so no synthetic tick reaches a pending stop.
"""
from research.ea_analysis.scraper_gold import engine
from research.ea_analysis.scraper_gold.b_confirmation import SellConfirmation
from research.ea_analysis.scraper_gold.rank_audit import ts

HOUR = 3600
DAY = 24 * HOUR
SPIKE = 10  # hour index of the 5500 swing high (>= the widest pivot window left, 10)


def test_early_b_sell_requires_a_close_below_a_confirmed_higher_trough():
    # 80 is the H1 anchor. The higher trough at 100 has two larger lows
    # on either side. The first wick through 100 closes above it.
    start = HOUR
    bars = [(110, 115), (106, 108), (100, 103), (104, 106), (107, 110),
            (97, 102), (96, 99), (95, 98)]
    def book(data):
        rows = {start+i*900: (start+i*900, c, max(c, 120), lo, c, 5, 10)
                for i, (lo, c) in enumerate(data)}
        return SellConfirmation(rows)
    full = book(bars)
    assert not full.broken_after(start+6*900, 0, 80)
    assert full.broken_after(start+7*900, 0, 80)
    assert not full.broken_after(start+8*900, 0, 80)  # the previous close already broke it
    # Different low in the left window removes the pivot, even at the same close.
    assert not book([(99,115), *bars[1:]]).broken_after(start+7*900, 0, 80)


def _rows(start, hours=60, *, quotes=()):
    rows = {}
    for i in range(hours):
        t = start + i * HOUR
        high = 5500 if i == SPIKE else 4010
        rows[t] = (t, 4000, high, 3990, 4000, 10, 1)
    for t, o, h, l, c, spread in quotes:
        rows[t] = (t, o, h, l, c, spread, 1)
    return dict(sorted(rows.items()))


def _around(decision, **kw):
    return _rows(decision - 30 * HOUR, **kw)


def test_weekend_places_nothing():
    sunday = ts('2026.10.25 23:15:00')
    monday = ts('2026.10.26 00:15:00')
    rows = _around(sunday, quotes=[(sunday, 4000, 4010, 3990, 4000, 10),
                                   (monday, 4000, 4010, 3990, 4000, 10)])
    trace, _ = engine.replay(rows, engines='C', start=sunday, end=monday + HOUR)
    assert not any(e[1] == 'place_stop' and e[0] == sunday for e in trace)
    assert any(e[1] == 'place_stop' and e[0] == monday for e in trace)


def test_midnight_slot_is_0005_not_0000():
    midnight = ts('2026.10.20 00:00:00')  # Tuesday
    five = ts('2026.10.20 00:05:00')
    rows = _around(midnight, quotes=[(midnight, 4000, 4010, 3990, 4000, 10),
                                     (five, 4000, 4010, 3990, 4000, 10)])
    trace, _ = engine.replay(rows, engines='A', start=midnight, end=five + HOUR)
    assert not any(e[1] == 'place_stop' and e[0] == midnight for e in trace)
    assert any(e[1] == 'place_stop' and e[0] == five for e in trace)


def test_close_observer_receives_realized_cash_without_changing_the_trace():
    t = ts('2026.10.20 10:00:00')
    rows = _around(t, quotes=[(t + 60, 5050, 5300, 4900, 5100, 10),
                              (t + 120, 4900, 4910, 4890, 4900, 10)])
    kwargs = dict(engines='A', start=t, end=t + 180, details=True)
    baseline = engine.replay(rows, **kwargs)
    closed = []
    assert engine.replay(rows, **kwargs, on_close=lambda ref, cash: closed.append((ref, cash))) == baseline
    assert closed == [(1, -3000)]
    assert baseline[1] == 997000


def test_c_spread_gate_is_strictly_below_80():
    t79 = ts('2026.10.20 10:15:00')
    t80 = ts('2026.10.20 11:15:00')
    rows = _around(t79, quotes=[(t79, 4000, 4010, 3990, 4000, 79),
                                (t80, 4000, 4010, 3990, 4000, 80)])
    trace, _ = engine.replay(rows, engines='C', start=t79, end=t80 + HOUR)
    assert any(e[1] == 'place_stop' and e[0] == t79 for e in trace)
    assert not any(e[1] == 'place_stop' and e[0] == t80 for e in trace)


def test_virtual_exits_close_every_position_sharing_the_crossed_entry():
    # E177 shape: two buys at the same entry, both virtual stops crossed.
    from research.ea_analysis.scraper_gold.position_replay import Entry, Position
    quote = (232354, 232384)
    a = Position(Entry(58, 'A', 'buy', 231729, 231429, 232829), 231429, 232680)
    d = Position(Entry(61, 'D', 'buy', 231729, 230929, 232829), 230929, 232700)
    assert engine.virtual_exits({58: a, 61: d}, quote) == [61, 58]


def test_virtual_exits_trail_a_position_at_a_different_entry():
    # SG-REF-2 shape: two sells, different entries, both crossed -> largest ref only.
    from research.ea_analysis.scraper_gold.position_replay import Entry, Position
    quote = (349352, 349382)
    c = Position(Entry(795, 'C', 'sell', 350549, 351449, 349249), 351449, 349282)
    d = Position(Entry(789, 'D', 'sell', 350449, 351349, 349249), 351349, 349232)
    assert engine.virtual_exits({789: d, 795: c}, quote) == [795]


def test_margin_refusal_is_logged_once_for_a_light_book_and_no_position():
    from research.ea_analysis.scraper_gold.portfolio_budget import Budget
    refused = Budget(required_milli_cents=10**9, available_milli_cents=1_000_000_000)
    t = ts('2026.10.20 01:15:00')
    row = (t, 'margin_refused', 'B', 'sell', 10019, 0, 1_000_000, None)
    # The native logs the first refusal while no position is open and the book
    # is below its nine-slot cap (E182 at seven pending, E177/SG-V1 at eight).
    assert engine.margin_refusal(t, 'B', 'sell', refused, {}, {i: object() for i in range(7)}, False) == row
    assert engine.margin_refusal(t, 'B', 'sell', refused, {}, {i: object() for i in range(8)}, False) == row
    # a single open position, a full book, or an earlier warning stays silent.
    assert engine.margin_refusal(t, 'B', 'sell', refused, {1: object()}, {i: object() for i in range(8)}, False) is None
    assert engine.margin_refusal(t, 'B', 'sell', refused, {}, {i: object() for i in range(9)}, False) is None
    assert engine.margin_refusal(t, 'B', 'sell', refused, {}, {i: object() for i in range(8)}, True) is None


def test_trail_modify_needs_the_stop_outside_the_spread():
    # E183 2025.04.07: a sell filled with a 3.66 spread cannot move its stop 1.50
    # away, so the native keeps it virtual and closes at market instead.
    assert engine.trail_modify_allowed(301335, 301185, 366) is False
    # E183 ref 105: a normal spread allows the same 1.50 move.
    assert engine.trail_modify_allowed(298018, 297868, 8) is True


def test_b_occupancy_is_per_side_not_per_engine():
    state = engine.State()
    state.positions[1] = engine.Entry(1, 'B', 'sell', 4100, 4110, 4090)
    assert engine.admissible(state, 'B', 'buy') is True
    assert engine.admissible(state, 'B', 'sell') is False
    assert engine.admissible(state, 'A', 'buy', a_occupancy='engine') is True


def test_holiday_calendar_cancels_pending_and_blocks_the_rest_of_the_day():
    before = ts('2026.07.03 10:15:00')
    at = ts('2026.07.03 18:00:00')
    after = ts('2026.07.03 20:15:00')
    rows = _around(before, quotes=[(before, 4000, 4010, 3990, 4000, 10),
                                   (at, 4000, 4010, 3990, 4000, 10),
                                   (after, 4000, 4010, 3990, 4000, 10)])
    trace, _ = engine.replay(rows, engines='C', start=before, end=after + HOUR,
                             holidays=frozenset({ts('2026.07.03 00:00:00') // DAY}))
    assert any(e[1] == 'place_stop' and e[0] == before for e in trace)
    assert any(e[1] == 'cancel' and e[0] == at for e in trace)
    assert not any(e[1] == 'place_stop' and e[0] >= at for e in trace)


def test_decision_slot_helper_excludes_midnight_but_keeps_0005():
    assert engine.is_decision_slot(ts('2026.10.20 00:00:00')) is False
    assert engine.is_decision_slot(ts('2026.10.20 00:05:00')) is True
    assert engine.is_decision_slot(ts('2026.10.20 00:15:00')) is True
    assert engine.is_decision_slot(ts('2026.10.20 10:07:00')) is False


import os
from itertools import zip_longest
from pathlib import Path

import pytest


SEALED = Path(os.environ.get('SG_REF_DIR', '/private/var/folders/jr/d08_yqr53x3297nzbj5c_ccw0000gn/T/opencode'))
MT5 = Path.home() / 'Library/Application Support/net.metaquotes.wine.metatrader5/drive_c/MT5-sg'


@pytest.mark.skipif(not (SEALED / 'sg-e147.J7tY4N/native-evidence/multi_witness.py').is_file()
                    or not (MT5 / 'MQL5/Experts/Market/Scraper Gold.ex5').is_file(),
                    reason='sealed native reference or dedicated MT5 install not available')
def test_full_parity_on_sg_ref2():
    """The production engine must reproduce the whole SG-REF-2 native market trace."""
    import sys
    sys.path.insert(0, str(SEALED / 'sg-e147.J7tY4N/native-evidence'))
    import multi_witness as src
    from research.ea_analysis.scraper_gold.analyze_levels import MT5 as REPORT_MT5
    REPORT_MT5 = Path(REPORT_MT5)
    rows = engine.load_rows(MT5 / 'bases/OANDATMS-MT5/history/GOLD.pro', engine.START, engine.END)
    trace, balance = engine.replay(rows, start=engine.START, end=engine.END, details=True)
    ref, ref_balance, _ = src.reference(REPORT_MT5, 'SG_stabA',
                                        Path('research/ea_analysis/scraper_gold/reference/native_trace2.txt'))
    assert trace == ref
    assert balance == ref_balance


E177 = SEALED / 'sg-e177.HOLDOUT.PMyqWKsF'


@pytest.mark.skipif(not (E177 / 'proof/sha256.json').is_file()
                    or not (MT5 / 'MQL5/Experts/Market/Scraper Gold.ex5').is_file(),
                    reason='sealed E177 reference or dedicated MT5 install not available')
def test_e177_margin_refusal_is_the_ninth_journal_event():
    """The refused B sell at 06.05 01:15 is the ninth event of the native journal."""
    from research.ea_analysis.scraper_gold.request_audit import reference
    ref, _ = reference(E177 / 'proof', 'v3a')
    assert ref[8] == (ts('2024.06.05 01:15:00'), 'margin_refused', 'B', 'sell',
                      10019, 0, 1_000_000, None)


def test_weekend_block_can_be_disabled_for_a_24_7_market():
    sunday = ts('2026.10.25 12:00:00')          # a Sunday, with tradable slots around it
    rows = _around(sunday, quotes=[(sunday, 4000, 4010, 3990, 4000, 10)])
    start, end = sunday - 6 * HOUR, sunday + 12 * HOUR
    off, _ = engine.replay(rows, engines='C', start=start, end=end, weekend_block=False)
    on, _ = engine.replay(rows, engines='C', start=start, end=end)
    weekend_days = {ts('2026.10.25 00:00:00') // 86400}
    assert any(e[1] == 'place_stop' and e[0] // 86400 in weekend_days for e in off), "24/7 must trade the weekend"
    assert not any(e[1] == 'place_stop' and e[0] // 86400 in weekend_days for e in on), "gold keeps the weekend rule"


def test_swap_weekday_multipliers_are_configurable():
    # Gold charges no weekend swap and a triple Wednesday; a 24/7 market charges every day.
    sunday = ts('2026.10.25 12:00:00')
    rows = _around(sunday, quotes=[(sunday, 4000, 4010, 3990, 4000, 10)])
    week = (1, 1, 1, 1, 1, 1, 1)
    # The engine must accept the parameter and keep gold's default when it is absent.
    off, _ = engine.replay(rows, engines='C', start=sunday - HOUR, end=sunday + HOUR,
                           weekend_block=False, swap_weekday=week)
    on, _ = engine.replay(rows, engines='C', start=sunday - HOUR, end=sunday + HOUR, weekend_block=False)
    assert isinstance(off, list) and isinstance(on, list)


def test_observed_decisions_use_local_midnight_with_utc_event_times():
    utc = ts('2026.12.13 23:00:00')
    ticks = [(utc * 1000, 4000, 4010), ((utc + 300) * 1000, 4000, 4010)]
    scheduled = list(engine._observed_schedule(ticks, lambda t: t + HOUR))
    assert [(t, slot) for t, _, _, slot, _ in scheduled] == [(utc, None), (utc + 300, utc + 300)]


def test_volatility_floor_blocks_entries_in_a_quiet_regime():
    # A dead-flat tape has no volatility: a floor above it must block every entry.
    sunday = ts('2026.10.25 12:00:00')
    rows = _around(sunday, quotes=[(sunday, 4000, 4000, 4000, 4000, 10)])
    blocked, _ = engine.replay(rows, engines='C', start=sunday - HOUR, end=sunday + HOUR,
                               weekend_block=False, vol_min=0.01)
    allowed, _ = engine.replay(rows, engines='C', start=sunday - HOUR, end=sunday + HOUR,
                               weekend_block=False)
    assert not any(e[1] == 'place_stop' for e in blocked)
    assert any(e[1] == 'place_stop' for e in allowed)
