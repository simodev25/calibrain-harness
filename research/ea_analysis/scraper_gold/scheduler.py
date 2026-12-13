"""Scrap C scheduler — offline replay from quotes and a causal H1 book.

Not a port of the whole preset: only Scrap C. The scheduler reads the
simulated quote path and the causal H1 pivot book and decides, on its own, when
to place, renew and cancel. Native timings are comparison data only, never an
input: nothing here reads a native date or ticket to decide.

Micro-rules carried from the sealed experiments (each has its own test):
  E111  nearest *raw* pivot (offset 0) then the inward offset; no fallback when
        the resulting stop is invalid.
  E106  spread > 80 c at a review: defer the placement to the next quoted M15
        inside the same hour, and retry there.
  E28   expiry: cancel at the first decision grid slot at or after place + 15 h.
  E78   the decision grid is every M15 boundary plus 00:05.
  E71   Friday 22 h sweep; the annual pause follows the preset dates.
  E112  an expiry cancel is emitted even when the spread veto blocks a
        replacement, so cancellation does not depend on the placement gate.
  E146  C sell uses at most 199 closed, quoted H1 bars of pivot age.

``plan`` preserves the E114 sell placements-only baseline. ``replay_c_sell``
and ``replay_c_buy`` run individual legs; ``replay_c_both`` shares the order
book and realized balance. Holiday cleanup and multiengine admission are absent.
"""
from __future__ import annotations

import argparse
from bisect import bisect_right
from datetime import datetime, timezone
from decimal import Decimal, ROUND_HALF_UP
from itertools import zip_longest
import json
from pathlib import Path
from typing import NamedTuple

from . import model
from . import schedule_audit as sched
from .admission_audit import MT5
from .position_replay import Entry, Position
from .rank_audit import END, PivotBook, ReviewClock, cents, load_market, ts
from .tick_audit import rates_until

OFFSET = cents(model.ENTRY_OFFSET[('sell', (9.00, 13.00))])
SPREAD_MAX = 80
HORIZON = 15 * 3600
PRICE_WINDOW = (7, 5)  # E24b: Scrap C left/right H1 widths
C_SELL_SL, C_SELL_TP = 900, 1300
C_SELL_MIN_RAW_GAP = 41  # E122/E123: 40 c or less is skipped before applying the offset.
C_SELL_OLDEST_AGE = 199  # E146, tested independently of the buy leg.
C_BUY_SL, C_BUY_TP = 950, 2500
C_BUY_OFFSET = cents(model.ENTRY_OFFSET[('buy', (9.50, 25.00))])
C_BUY_OLDEST_AGE = 199  # E125/E126: age from the most recent closed, quoted H1.


class TradeEvent(NamedTuple):
    time: int
    kind: str
    order_ref: int
    price: int
    lot_steps: int
    sl: int | None = None
    tp: int | None = None
    bid: int | None = None
    ask: int | None = None


class SellReplay(NamedTuple):
    events: list[TradeEvent]
    balance_cents: int
    unclosed_position: int | None
    settled_swap_cents: int


class CBookReplay(NamedTuple):
    events: list[TradeEvent]
    balance_cents: int
    unclosed_positions: tuple[int, ...]
    settled_swap_cents: int


class ShortInterestSwap(NamedTuple):
    annual_percent: Decimal
    weekday_multipliers: tuple[int, ...]

    def charge(self, quote_cents, lot_steps, weekday):
        # 100 contract units, 0.001 lot steps, and a 360-day bank year.
        raw = Decimal(quote_cents * lot_steps * self.weekday_multipliers[weekday]) * self.annual_percent / 360_000
        return int(raw.quantize(Decimal(1), rounding=ROUND_HALF_UP))


def decision_grid(openings):
    """Every quoted M15 boundary plus 00:05, in order."""
    clock = ReviewClock(openings)
    return clock, sorted(t for t in clock.first.values() if sched.is_decision_instant(t))


def nearest_raw(book, prefixes, t, quote, *, minimum=1, oldest_age=None):
    """The raw pivot level before the inward offset: the highest unbroken low
    under the quote. ``None`` when the book has no valid level."""
    levels = book.ranked(t, -1, 0, quote, minimum=minimum, oldest_age=oldest_age,
                         current_hour=prefixes.get(t, (None, None)))
    return levels[0] if levels else None


def candidate_price(book, prefixes, t, quote, *, minimum=1, oldest_age=None):
    """Offset the nearest eligible raw pivot, then reject an invalid stop.

    The raw gap filter precedes the offset (E122). A pivot that passes it but
    gives an invalid stop does not fall back to a farther pivot (E111).
    """
    level = nearest_raw(book, prefixes, t, quote, minimum=minimum, oldest_age=oldest_age)
    if level is None:
        return None
    price = level + OFFSET
    return None if price >= quote else price


def year_end(t):
    d = datetime.fromtimestamp(t, timezone.utc)
    return (d.month == 12 and d.day >= 18) or (d.month == 1 and d.day <= 4)


def friday_sweep(t):
    d = datetime.fromtimestamp(t, timezone.utc)
    return d.weekday() == 4 and d.hour >= 22


def session_sweep(t):
    return friday_sweep(t) or year_end(t)


def expiry_grid(clock, opened):
    """E28: first decision grid slot at or after ``opened`` + 15 h civil."""
    return clock.deadlines(opened, HORIZON // 60)[0]


def deferred_spread(spreads, clock, t, limit, maximum=SPREAD_MAX):
    """E106: the first quoted M15 at or after ``t``, inside the same hour, whose
    spread fits; ``None`` when the hour ends first."""
    if spreads[t] <= maximum:
        return t
    j = bisect_right(clock.bars, t - t % 900)
    while j < len(clock.bars):
        n = clock.first[clock.bars[j]]
        if n >= limit or n // 3600 != t // 3600:
            return None
        if spreads[n] <= maximum:
            return n
        j += 1
    return None


def plan(book, clock, grid, openings, prefixes, spreads, start, end):
    """Historical E114 baseline without fills or portfolio accounting.

    Returns an ordered list of ``(t, kind, price)`` with ``kind`` in
    ``{'place', 'cancel'}``. Only the sell leg of Scrap C is simulated.

    A *renewal* (the armed level moved closer) is only acted on at the first
    quoted minute of an H1 (E28); expiry and the session sweep are checked at
    every grid slot.
    """
    actions = []
    pending = None        # dict(price, opened)
    blocked = None        # level the leg was just freed from (expiry gate)
    for t in grid:
        if not (start <= t < end):
            continue
        quote = openings[t]
        cand = candidate_price(book, prefixes, t, quote)
        h1_first = clock.hours.get(t - t % 3600) == t

        if pending is not None:
            expiry = expiry_grid(clock, pending['opened'])
            due = expiry is not None and t >= expiry
            closer = h1_first and cand is not None and cand > pending['price']
            if due or closer or session_sweep(t):
                actions.append((t, 'cancel', pending['price']))
                blocked = pending['price']
                pending = None
                if closer and not due:
                    slot = deferred_spread(spreads, clock, t, end)
                    if slot == t:
                        actions.append((t, 'place', cand))
                        pending = {'price': cand, 'opened': t}
                        blocked = None

        if pending is None and cand is not None and cand != blocked and not session_sweep(t):
            slot = deferred_spread(spreads, clock, t, end)
            if slot == t:
                actions.append((t, 'place', cand))
                pending = {'price': cand, 'opened': t}
                blocked = None
    return actions


def replay_c_sell(book, prefixes, ticks, *, balance_cents, swap_terms=None):
    """E115: C sell only, from empty state and ordered broker-time ticks.

    Prices are integer cents; size is in units of .001 lot. This witness uses
    the E107 profit multiplier (100 units per lot) and no commission. Optional
    explicit financing terms apply to a position carried from a quoted day.
    Pending orders still present at the end are canceled; open positions are
    reported separately, not silently liquidated.
    """
    return _replay_c_leg(book, prefixes, ticks, balance_cents=balance_cents, side='sell', swap_terms=swap_terms)


def replay_c_buy(book, prefixes, ticks, *, balance_cents):
    """Independent E124 buy-side candidate, without a mirrored raw gap filter."""
    return _replay_c_leg(book, prefixes, ticks, balance_cents=balance_cents, side='buy', swap_terms=None)


def replay_c_both(book, prefixes, ticks, *, balance_cents, swap_terms=None):
    """Both C sides with shared realized balance, without A/B/D admission."""
    return _replay_c_book(book, prefixes, ticks, balance_cents=balance_cents, sides=('buy', 'sell'),
                          swap_terms=swap_terms)


def _replay_c_leg(book, prefixes, ticks, *, balance_cents, side, swap_terms):
    result = _replay_c_book(book, prefixes, ticks, balance_cents=balance_cents, sides=(side,), swap_terms=swap_terms)
    open_ref, = result.unclosed_positions or (None,)
    return SellReplay(result.events, result.balance_cents, open_ref, result.settled_swap_cents)


def _replay_c_book(book, prefixes, ticks, *, balance_cents, sides, swap_terms):
    events = []
    pending, live, sizes, accrued_swap = {}, {}, {}, {}
    next_ref = settled_swap = 0
    reviewed_hour = last_tick = None
    last_ask = None

    def close(t, ref, exit_at):
        nonlocal balance_cents, settled_swap
        position = live.pop(ref)
        kind, price = exit_at
        lot_steps = sizes.pop(ref)
        events.append(TradeEvent(t, kind, ref, price, lot_steps, position.sl, position.entry.tp))
        events.append(TradeEvent(t, 'deal_out', ref, price, lot_steps))
        # Divide by 1000 for lots, multiply by 100 for contract units.
        gross_tenths = position.sign * (price - position.entry.price) * lot_steps
        settled = (abs(gross_tenths) + 5) // 10
        swap = accrued_swap.pop(ref, 0)
        balance_cents += (settled if gross_tenths >= 0 else -settled) + swap
        settled_swap += swap

    for t, bid, ask in ticks:
        if (last_tick is not None and t <= last_tick) or not 0 < bid <= ask:
            raise ValueError('Invalid Scraper C quote sequence')
        if swap_terms is not None and live and t // 86400 != last_tick // 86400:
            weekday = (last_tick // 86400 + 3) % 7  # broker-wall epoch; 1970-01-01 = Thursday
            for ref, position in live.items():
                if position.sign == -1:
                    accrued_swap[ref] = accrued_swap.get(ref, 0) + swap_terms.charge(last_ask, sizes[ref], weekday)
        last_tick, last_ask = t, ask
        quote = bid, ask

        for ref in sorted(live):
            if (exit_at := live[ref].protective_exit(quote)) is not None:
                close(t, ref, exit_at)
        for order in sorted(pending.values(), key=lambda p: p.ref):
            if order.crossed(quote):
                events.extend(TradeEvent(t, kind, order.ref, order.price, sizes[order.ref])
                              for kind in ('trigger', 'deal_in'))
                live[order.ref] = Position.from_fill(order, quote)
                del pending[order.side]
        for ref in sorted(live, reverse=True):
            if (virtual := live[ref].virtual_exit(quote)) is not None:
                close(t, ref, ('market_close', virtual))
                break
        for ref in sorted(live, reverse=True):
            position = live[ref]
            if (stop := position.next_stop(quote)) is not None:
                position.sl = stop
                events.append(TradeEvent(t, 'modify', ref, position.entry.price, sizes[ref], stop, position.entry.tp))
                break

        if not sched.is_decision_instant(t) or t % 60:
            continue
        sweep = session_sweep(t)
        spread_ok = ask - bid <= SPREAD_MAX
        review = spread_ok and reviewed_hour != t // 3600
        if review:
            reviewed_hour = t // 3600
        occupied = {p.entry.side for p in live.values()}
        # Expiries and cleanup run before the per-leg review/entry phase.
        # A price renewal, unlike a timed expiry, is evaluated inline.
        for side in sides:
            order = pending.get(side)
            if order is not None and (sweep or t >= order.placed_at + HORIZON):
                events.append(TradeEvent(t, 'cancel', order.ref, order.price, sizes.pop(order.ref)))
                del pending[side]
        for side in sides:
            sign = 1 if side == 'buy' else -1
            order = pending.get(side)
            candidate = None
            if spread_ok and not sweep and side not in occupied and (not order or review):
                if sign < 0:
                    candidate = candidate_price(book, prefixes, t, bid, minimum=C_SELL_MIN_RAW_GAP,
                                                oldest_age=C_SELL_OLDEST_AGE)
                else:
                    rank = book.ranked(t, 1, 0, ask, oldest_age=C_BUY_OLDEST_AGE,
                                       current_hour=prefixes.get(t, (None, None)))
                    if rank and rank[0] - C_BUY_OFFSET > ask:
                        candidate = rank[0] - C_BUY_OFFSET
            renewal = order is not None and review and candidate is not None and sign * (candidate - order.price) < 0
            if renewal:
                events.append(TradeEvent(t, 'cancel', order.ref, order.price, sizes.pop(order.ref)))
                del pending[side]
            if side not in pending and candidate is not None:
                lot_steps = balance_cents // 10_000
                if lot_steps < 10:
                    raise ValueError('Balance below the supported Scraper C lot range')
                next_ref += 1
                sl_gap, tp_gap = (C_BUY_SL, C_BUY_TP) if sign == 1 else (C_SELL_SL, C_SELL_TP)
                order = Entry(next_ref, 'C', side, candidate, candidate - sign * sl_gap, candidate + sign * tp_gap, t)
                pending[side], sizes[next_ref] = order, lot_steps
                events.append(TradeEvent(t, 'place_stop', next_ref, candidate, lot_steps, order.sl, order.tp, bid, ask))

    if last_tick is None:
        raise ValueError('No Scraper C ticks in the requested period')
    for order in sorted(pending.values(), key=lambda p: p.ref):
        events.append(TradeEvent(last_tick, 'cancel_eot', order.ref, order.price, sizes[order.ref]))
    return CBookReplay(events, balance_cents, tuple(sorted(live)), settled_swap)


def native_c_sell(mt5, long):
    """The native C-sell trace, as comparison data only."""
    from . import admission_audit as ad
    events, _, _, pairs = ad.load_run(mt5, long)
    places = {}
    meta = {int(o['ticket']): o for _, o in pairs}
    for e, o in pairs:
        if o['engine'] == 'Scrap C' and o['type'] == 'sell stop':
            places[ts(e['time'])] = cents(o['price'])
    cancels = set()
    for e in events:
        tk = e['data'].get('ticket')
        if tk in meta and meta[tk]['engine'] == 'Scrap C' and meta[tk]['type'] == 'sell stop' \
                and e['kind'] in ('cancel', 'cancel_eot'):
            cancels.add(ts(e['time']))
    return places, cancels


def first_divergence(model_trace, native_trace):
    for i, (a, b) in enumerate(zip_longest(model_trace, native_trace)):
        if a is None or b is None or a[:2] != b[:2]:
            return i, a, b
    return None, None, None


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--run', choices=('6m', '2y'), required=True)
    ap.add_argument('--mt5', type=Path, default=Path(MT5))
    ap.add_argument('--detail', action='store_true', help='print the before-state at the first divergence')
    args = ap.parse_args()
    long = args.run == '2y'
    hist = args.mt5 / 'bases/OANDATMS-MT5/history/GOLD.pro'
    bars, openings, prefixes, _ = load_market(hist, 2024 if long else 2025)
    book = PivotBook(bars, *PRICE_WINDOW)
    stop = ts(END)
    spreads = {row[0]: row[-2] for year in ((2025, 2026) if long else (2026,))
               for row in rates_until(hist / f'{year}.hcc', stop)}
    clock, grid = decision_grid(openings)
    start = ts('2025.01.02 00:00:00' if long else '2026.06.01 00:00:00')
    trace = plan(book, clock, grid, openings, prefixes, spreads, start, stop)
    native_places, native_cancels = native_c_sell(args.mt5, long)
    native = sorted([(t, 'place', p) for t, p in native_places.items()]
                    + [(t, 'cancel', None) for t in native_cancels])
    index, a, b = first_divergence(trace, native)
    out = dict(run=args.run, model_actions=len(trace), native_actions=len(native),
               native_places=len(native_places), native_cancels=len(native_cancels),
               model_places=sum(k == 'place' for _, k, _ in trace),
               model_cancels=sum(k == 'cancel' for _, k, _ in trace),
               prefix=index, first_model=a, first_native=b)
    if args.detail and index is not None:
        t = (a or b)[0]
        quote = openings.get(t)
        rank = book.ranked(t, -1, 0, quote, current_hour=prefixes.get(t, (None, None))) if quote is not None else []
        out['before'] = dict(
            time=t, quote=quote, spread=spreads.get(t),
            candidates=[c + OFFSET for c in rank[:4]],
            native_price=(native_places.get(t)),
        )
    print(json.dumps(out, indent=2))


if __name__ == '__main__':
    main()
