"""Autonomous Scraper Gold A/B/C/D engine — offline, causal, deterministic.

Reads only a simulated quote path (``rows``) and a causal H1 pivot book; it
never reads a native date, ticket or report. Produces a canonical ordered
trace and a realized balance.

Validated rules (each pinned by a test in tests/test_scraper_gold_engine.py and
by the sealed experiments under research/ea_analysis/scraper_gold/E*.md):

* A  pivot window 10/7, buy/sell offsets 270/240, oldest pivot age 49 (E167).
     At most 6 pending A orders per side (E167). A can hedge when
     a_occupancy=='side'; B and D are always per side.
* B  pivot windows buy 13/0, sell 10/0; buy offset 450, sell 230. The buy
     candidate is ranked on the *previous closed M1 close* (E155/E156).
     Weekday window 01:15-22:00. Occupancy is per (engine, side) (E159).
     A close below a confirmed higher M15 trough can arm a young B sell (E169–175).
* C  pivot window 7/5, buy offset 390, sell 250; sell needs a raw gap of at
     least 41 c; pivot age bound 199 closed H1 for both sides (E146). The
     spread gate is <= 79 c (E158), and a review consumes the hour only when
     it acts (E159).
* D  pivot window 26/20, buy offset 270, sell 150, age bound 234 (E146).
* Pending orders expire after their engine horizon, and a holiday early-close
  sweep at 18:00 cancels every pending order and blocks new placements for the
  rest of the day (E158). The holiday list is an explicit calendar input.
* No placements on Saturday/Sunday, and 00:00 is not a decision slot (E160).
* Trailing is per engine/side (table ``TRAILING``, E165/E166). A freshly filled
  position is trailed on its fill tick only with a strictly greater activation
  (E167).
* Decision grid: every M15 boundary except 00:00, plus 00:05.

This module is the research engine. It is not yet the Backtest production
provider; parity against the reserved SG-V1 window is still pending.
"""
from __future__ import annotations

import argparse
from bisect import bisect_right
from dataclasses import dataclass, field
from datetime import datetime, timezone
from decimal import Decimal
from heapq import merge
from itertools import chain
import json
from pathlib import Path

from research.ea_analysis.scraper_gold.analyze_levels import MT5
from research.ea_analysis.scraper_gold.b_confirmation import SellConfirmation
from research.ea_analysis.scraper_gold.e107_replay import WARMUP
from research.ea_analysis.scraper_gold.position_replay import Entry, Position, LIMITS
from research.ea_analysis.scraper_gold.portfolio_budget import OpenExposure, indicative_budget
from research.ea_analysis.scraper_gold.rank_audit import PivotBook, cents, open_hour_prefixes, ts
from research.ea_analysis.scraper_gold.scheduler import ShortInterestSwap, friday_sweep, session_sweep
from research.ea_analysis.scraper_gold.tick_audit import rates_until, tape

START = ts('2026.06.01 00:00:00')
END = ts('2026.12.01 00:00:00')

#: Observed "US holiday early close" dates in the sealed native runs. This is a
#: fixed table embedded in the EA build, not a computable calendar: the 2025
#: equivalents (2025.04.17, 2025.07.03, 2025.11.28) carried pending orders at
#: 18:00 and did not fire. See E158.
HOLIDAY_EARLY_CLOSE = ('2026.04.02', '2026.07.03', '2026.11.27')
HOLIDAY_HOUR = 18
HORIZON_B = 21 * 3600
HORIZON_C = 15 * 3600
HORIZON_D = 55 * 3600

#: Trailing (activation, step) per engine/side, identified from the
#: (activation, step) actually used by every native trailing edit across the
#: sealed arms (E165/E166). A buy, A sell, B sell, C buy and D buy match the
#: shared defaults; B buy, C sell and D sell are corrected.
TRAILING = {('A', 'buy'): (71, 70), ('A', 'sell'): (70, 40),
            ('B', 'buy'): (106, 86), ('B', 'sell'): (70, 40),
            ('C', 'buy'): (45, 70), ('C', 'sell'): (80, 134),
            ('D', 'buy'): (141, 160), ('D', 'sell'): (192, 148)}

#: Placement geometry (offset, stop, target) per engine/side, in gold cents. A model
#: may override any subset through ``replay(offsets=...)`` to diverge from gold.
OFFSETS = {('A', 'buy'): (270, 300, 1100), ('A', 'sell'): (240, 825, 2000),
           ('B', 'buy'): (450, 900, 2500), ('B', 'sell'): (230, 525, 1300),
           ('C', 'buy'): (390, 950, 2500), ('C', 'sell'): (250, 900, 1300),
           ('D', 'buy'): (270, 800, 1100), ('D', 'sell'): (150, 900, 1200)}


@dataclass
class State:
    balance: int = 1_000_000  # thousandths of a cent (1_000_000 == 10.00 USD * 100)
    pending: dict = field(default_factory=dict)
    positions: dict = field(default_factory=dict)


def admissible(state: State, engine_name: str, side: str, *, a_occupancy: str = 'side') -> bool:
    """E144/E159: A can hedge when a_occupancy=='side'; B and D are always per side."""
    if engine_name == 'A' and a_occupancy == 'engine':
        return not any(p.engine == 'A' for p in state.positions.values())
    return not any(p.engine == engine_name and p.side == side for p in state.positions.values())


def holiday_days():
    return frozenset(ts(d + ' 00:00:00') // 86400 for d in HOLIDAY_EARLY_CLOSE)


def is_weekend(t):
    return datetime.fromtimestamp(t, timezone.utc).weekday() >= 5


def is_decision_slot(t):
    clock = t % 86400
    if clock == 0:
        return False
    return clock % 900 == 0 or clock == 300


def _closed_cancel_clock(rows, start, end):
    """Quote-only Sunday 23h in the archived GOLD.pro tester sessions.

    Mark request times, not executable prices. The first quoted minute of an
    M15 bar need not lie on a quarter-hour boundary. A three-tick minute uses
    :00/:30/:59 in the journal. Nothing here changes the simulated price tape.
    """
    last_bar = None
    for row in rows.values():
        t, volume = row[0], row[-1]
        if t >= end:
            break
        if t // 900 < start // 900 or not volume or (t // 86400 + 3) % 7 != 6 or t % 86400 < 23*3600:
            continue
        offsets = ((0,), (0, 59), (0, 30, 59), (0, 20, 40, 59))[min(volume, 4)-1]
        for dt in offsets:
            first = last_bar != t // 900
            last_bar = t // 900
            if start <= t + dt < end:
                yield t + dt, None, first


MARGIN_REFUSED_RETCODE = 10019


def trail_modify_allowed(stop, executable, spread):
    """A trail move is sent only when the stop is at least the spread away.

    A stop closer than the spread is rejected by the broker, so the native keeps
    it virtual and closes at market when it is crossed (E183 2025.04.07).
    """
    return abs(stop - executable) >= spread


def virtual_exits(live, quote):
    """Refs to close as virtual exits at one tick.

    The native closes every position that shares the entry price of the
    largest-ref position whose virtual stop is crossed at this tick, and
    leaves the others to the ordinary trail (E177 buys close together;
    SG-REF-2 sells at different entries trail the smaller ref).
    """
    hits = [ref for ref in sorted(live, reverse=True)
            if live[ref].virtual_exit(quote) is not None]
    if not hits:
        return []
    level = live[hits[0]].entry.price
    return [ref for ref in hits if live[ref].entry.price == level]


def margin_refusal(t, engine_name, side, budget, live, pending, warned):
    """Journal row for a placement refused for margin, or None.

    The native logs one message per run: the first placement refused while no
    position is open and the pending book is below its nine-slot cap. freeMargin
    is the tester's available margin in cents.
    """
    if warned or live or len(pending) > 8:
        return None
    return (t, 'margin_refused', engine_name, side, MARGIN_REFUSED_RETCODE, 0,
            budget.available_milli_cents // 1000, None)


def _observed_schedule(quotes, session_time=lambda t: t):
    """Experimental policy: first observed quote in a decision minute, never a later minute."""
    previous_ms, minute = -1, None
    for raw_ms, bid, ask in quotes:
        if type(raw_ms) is not int or raw_ms < previous_ms:
            raise ValueError("Observed quotes are out of millisecond order")
        if type(bid) is not int or type(ask) is not int or not 0 < bid <= ask:
            raise ValueError("Observed quotes must be executable integer-cent prices")
        t, millis = divmod(raw_ms, 1000)
        floor = t - t % 60
        slot = floor if floor != minute and is_decision_slot(session_time(floor)) else None
        previous_ms, minute = raw_ms, floor
        yield t, bid, ask, slot, millis


def replay(rows, *, engines='ABCD', start=START, end=END, holidays=None, d_age=234,
           c_spread=79, d_spread=79, b_spread=80, c_sell_age=199, a_age=49,
           a_max_pending=6, a_occupancy='side', margin_phase='entry',
           details=False, trailing=None, cancel_requests=False, refusals=False, on_close=None,
           observed_ticks=None, offsets=None, weekend_block=True, swap_long=-6.93, swap_short=0.93,
           swap_weekday=(1, 1, 3, 1, 1, 0, 0), session_time=None, vol_min=None):
    """Run the A/B/C/D book over ``rows`` and return ``(trace, balance)``.

    ``rows`` maps ``t -> (t, open, high, low, close, spread, tick_volume)``.
    The trace is a list of tuples: ``place_stop`` rows carry engine, side,
    sl, tp and the decision quote; every other kind is ``(t, kind, ref,
    price, lot)``. ``cancel_requests=True`` also journals failed Sunday cancel
    requests as ``(time, 'cancel_failed', ref, price, lot, engine, side, sl,
    tp, reason)``. ``on_close(ref, net_cents)`` optionally observes the balance
    change at each exit, including swaps, without changing the trace.

    ``observed_ticks`` is a separate offline diagnostic: native wall-time ms,
    bid and ask in cents, in source sequence. Fills and ledger are still
    simulated. No synthetic closed-session requests or end-of-test cancels
    are manufactured in this mode.
    """
    if session_time is not None and cancel_requests:
        raise ValueError("Archived closed-session fixtures require the native time axis")
    local_time = session_time or (lambda t: t)
    vol_by_time = {}
    if vol_min:
        # Realized 60-minute volatility of M1 closes, known at each minute.
        from statistics import pstdev
        times = sorted(rows)
        closes = [rows[t][4] for t in times]
        for i, t in enumerate(times):
            lo = max(0, i - 60)
            seg = closes[lo:i + 1]
            if len(seg) > 2 and seg[0]:
                rets = [(seg[k] - seg[k - 1]) / seg[k - 1] for k in range(1, len(seg))]
                vol_by_time[t] = pstdev(rets)
    if observed_ticks is not None and cancel_requests:
        raise ValueError("Synthetic closed-session requests are not valid for observed ticks")
    if holidays is None:
        holidays = holiday_days()
    if offsets is None:
        offsets = OFFSETS
    h1 = {}
    for t, _, h, l, c, *_ in rows.values():
        a = h1.setdefault(t - t % 3600, [h, l])
        a[:] = max(a[0], h), min(a[1], l)
    bars = [(h, l, t) for t, (h, l) in h1.items()]
    a_book = PivotBook(bars, 10, 7)
    d_book = PivotBook(bars, 26, 20)
    c_book = PivotBook(bars, 7, 5)
    b_books = {1: PivotBook(bars, 13, 0), -1: PivotBook(bars, 10, 0)}
    sell_confirmation = SellConfirmation(rows) if 'B' in engines else None
    minutes = list(rows)
    previous_bid = None
    filled_b = {1: set(), -1: set()}
    spent_b = {}
    hour = None
    hour_quote = None
    recent = {}
    pre = open_hour_prefixes(k[:5] for k in rows.values() if observed_ticks is not None or k[0] >= start)
    swaps = {1: ShortInterestSwap(Decimal(str(swap_long)), tuple(swap_weekday)),
             -1: ShortInterestSwap(Decimal(str(swap_short)), tuple(swap_weekday))}
    balance = 1_000_000
    pending = {}
    live = {}
    sizes = {}
    fees = {}
    previous = None
    last_day = None
    tlast = None
    next_id = 0
    requests = 0
    quote_millis = 0
    margin_warned = False
    events = []
    reviewed = {}
    quote = (0, 0)

    # Never mutate the shared research defaults, including if a tape fails.
    stop_limits = {**LIMITS, **TRAILING, **(trailing or {})}

    def emit(t, kind, order, price=None):
        nonlocal requests
        if kind in ('place_stop', 'cancel', 'modify'):
            # The tester applies the 100 ms execution delay to every trade
            # request, so the k-th request in one tick is booked at
            # t + k*100 ms (truncated to the second).
            requests += 1
            t += (quote_millis + requests * 100) // 1000
        row = (t, kind, order.ref, order.price if price is None else price, sizes[order.ref])
        if details and kind == 'place_stop':
            row += (order.engine, order.side, order.sl, order.tp, *quote)
        events.append(row)

    def close(t, ref, kind, price):
        nonlocal balance
        p = live.pop(ref)
        emit(t, kind, p.entry, price)
        emit(t, 'deal_out', p.entry, price)
        gross = p.sign * (price - p.entry.price) * sizes.pop(ref)
        net = (1 if gross >= 0 else -1) * ((abs(gross) + 5) // 10) + fees.pop(ref, 0)
        balance += net
        if on_close is not None:
            on_close(ref, net)

    def remove(t, order):
        emit(t, 'cancel', order)
        del pending[order.ref]
        sizes.pop(order.ref)

    def trail(t, quote, filled_now):
        for ref in sorted(live, reverse=True):
            p = live[ref]
            if (stop := p.next_stop(quote, strict=ref in filled_now and p.sign < 0, limits=stop_limits)) is not None:
                if not trail_modify_allowed(stop, p.executable(quote), quote[1] - quote[0]):
                    # Inside the spread the broker would reject the move: keep the
                    # stop virtual and close at market when it is crossed (E183 125).
                    p.virtual_sl = stop
                    break
                p.sl = stop
                emit(t, 'modify', p.entry, stop)
                break

    def place(t, engine_name, side, price, sign, sl, tp):
        nonlocal next_id, margin_warned
        size = balance // 10000
        exposures = (OpenExposure(p.entry.price, p.executable(quote), sizes[ref], p.sign)
                     for ref, p in live.items())
        budget = indicative_budget(balance, ((o.price, sizes[o.ref]) for o in pending.values()),
                                   (price, size), positions=exposures,
                                   basis='quote' if margin_phase == 'current' else margin_phase)
        if not budget.affordable:
            if refusals and (row := margin_refusal(t, engine_name, side, budget, live, pending, margin_warned)):
                events.append(row)
                margin_warned = True
            return
        next_id += 1
        o = Entry(next_id, engine_name, side, price, price - sign * sl, price + sign * tp, t)
        pending[o.ref] = o
        sizes[o.ref] = size
        emit(t, 'place_stop', o)

    if observed_ticks is None:
        ticks = tape(rows)
        if cancel_requests:
            ticks = merge(ticks, _closed_cancel_clock(rows, start, end), key=lambda tick: tick[0])
        timeline = ((t, bid, ask, t if is_decision_slot(local_time(t)) else None, 0) for t, bid, ask in ticks)
    else:
        timeline = _observed_schedule(observed_ticks, local_time)
    horizons = {'B': HORIZON_B, 'C': HORIZON_C, 'D': HORIZON_D}
    for t, bid, ask, decision_slot, quote_millis in timeline:
        if t < start or t >= end:
            continue
        if bid is None:
            first_in_bar = ask
            due = sorted((o for o in pending.values() if o.engine in horizons
                          and t - o.placed_at >= horizons[o.engine]), key=lambda o: (o.engine, o.side, o.ref))
            # A first tick of a closed bar re-emits the first two due orders,
            # inside the six-request budget the native spends per tick.
            second = (due[:max(0, min(2, 6 - len(due)))] if first_in_bar
                      else [o for o in due if o.engine == 'B'])
            for o in chain(due if first_in_bar else (), second):
                events.append((t, 'cancel_failed', o.ref, o.price, sizes[o.ref], o.engine,
                               o.side, o.sl, o.tp, 'Market closed'))
                tlast = t
            continue
        quote = bid, ask
        requests = 0
        local = local_time(t)
        day, clock = divmod(local, 86400)
        if t // 3600 != hour:
            hour = t // 3600
            hour_quote = quote
            cutoff = t if observed_ticks is None else hour * 3600
            j = bisect_right(minutes, cutoff - 1) - 1
            previous_bid = rows[minutes[j]][4] if j >= 0 else bid
        if previous is not None and day != last_day:
            # Keep the archived Gold convention; broker-clock replay enumerates
            # each civil rollover even when several days have no quotes.
            days = range(last_day, day) if session_time is not None else (last_day,)
            for rollover in days:
                weekday = (rollover + 3) % 7
                for ref, p in live.items():
                    fees[ref] = fees.get(ref, 0) + swaps[p.sign].charge(p.executable(previous), sizes[ref], weekday)
        last_day = day
        tlast = t
        previous = quote
        # Quoted but not tradable: the 23:05-23:59 pre-session and the first
        # minutes of the new day. The native fills, trails and cancels nothing
        # there; the first tradable minute is 00:05.
        if clock < 300 or clock >= 23 * 3600:
            continue
        for ref in sorted(live):
            if (out := live[ref].protective_exit(quote)) is not None:
                close(t, ref, *out)
        filled_now = set()
        for ref, o in sorted(pending.items()):
            if o.crossed(quote):
                emit(t, 'trigger', o)
                emit(t, 'deal_in', o)
                live[ref] = Position.from_fill(o, quote)
                del pending[ref]
                filled_now.add(ref)
                if o.engine == 'B':
                    filled_b[live[ref].sign].add(o.price)
        for ref in virtual_exits(live, quote):
            close(t, ref, 'market_close', live[ref].virtual_exit(quote))

        if decision_slot is None:
            trail(t, quote, filled_now)
            continue
        session_slot = local_time(decision_slot)
        clock = session_slot % 86400
        if observed_ticks is not None and decision_slot not in pre:
            raise ValueError("Observed decision slot has no matching minute history")
        holiday = clock >= HOLIDAY_HOUR * 3600 and day in holidays
        weekend = is_weekend(local) if weekend_block else False
        sweep = session_sweep(session_slot) or holiday
        allowed = {'A': True, 'B': ask - bid <= b_spread,
                   'C': ask - bid <= c_spread, 'D': ask - bid <= d_spread}
        review = {k: allowed[k] and reviewed.get(k) != t // 3600 for k in 'CD'}
        cleanup_key = ((lambda o: (o.engine, -o.ref)) if sweep
                       else (lambda o: (o.engine, o.side, o.ref)))
        for o in sorted(pending.values(), key=cleanup_key):
            if sweep or (o.engine == 'B' and clock in (300, 80100)):
                remove(t, o)
        if sweep:
            trail(t, quote, filled_now)
            continue
        for ref in sorted(live):
            b = live[ref].entry.engine == 'B'
            if b and (clock == 80100 or (clock == 300 and local_time(live[ref].entry.placed_at) // 86400 < day)):
                close(t, ref, 'market_close', live[ref].executable(quote))
        # At the first tradable minute the native trails held positions before
        # the new day's placements (E182 12.09 00:05), and does it once.
        if clock == 300:
            trail(t, quote, filled_now)
        if vol_min and vol_by_time.get(decision_slot, 0.0) < vol_min:
            if clock != 300:
                trail(t, quote, filled_now)
            continue
        for engine_name in engines:
            if engine_name in ('B', 'C'):
                for o in sorted(pending.values(), key=lambda o: (o.side, o.ref)):
                    if o.engine == 'C' and t - o.placed_at >= HORIZON_C:
                        remove(t, o)
            phase_d = 'B' if 'B' in engines else ('D' if 'C' not in engines else 'C')
            if engine_name == phase_d:
                for o in sorted(pending.values(), key=lambda o: (o.side, o.ref)):
                    if o.engine == 'D' and t - o.placed_at >= HORIZON_D:
                        remove(t, o)
            if not allowed[engine_name]:
                continue
            if engine_name == 'A' and not (session_slot % 3600 == 0 or clock == 300):
                continue
            if engine_name == 'B' and not 4500 <= clock <= 79200:
                continue
            if weekend:
                continue
            if engine_name == 'A' and a_occupancy == 'engine' and any(p.entry.engine == 'A' for p in live.values()):
                continue
            for sign, side in ((1, 'buy'), (-1, 'sell')):
                if any(p.entry.engine == engine_name and p.entry.side == side for p in live.values()):
                    continue
                existing = [o for o in pending.values() if o.engine == engine_name and o.side == side]
                if engine_name == 'A' and len(existing) >= a_max_pending:
                    continue
                if (engine_name == 'B' and existing) or (engine_name in 'CD' and existing and not review[engine_name]):
                    continue
                q = ask if sign == 1 else bid
                if engine_name == 'A':
                    raw = a_book.ranked(decision_slot, sign, 0, q, oldest_age=a_age)
                    off, sl, tp = offsets[engine_name, side]
                elif engine_name == 'D':
                    raw = d_book.ranked(decision_slot, sign, 0, q, current_hour=pre[decision_slot], oldest_age=d_age)
                    off, sl, tp = offsets[engine_name, side]
                elif engine_name == 'C':
                    raw = c_book.ranked(decision_slot, sign, 0, q, current_hour=pre[decision_slot],
                                        oldest_age=199 if sign == 1 else c_sell_age,
                                        minimum=1 if sign == 1 else 41)
                    off, sl, tp = offsets[engine_name, side]
                else:
                    b = b_books[sign]
                    lookup = previous_bid if sign == 1 else hour_quote[0]
                    minimum = 0 if sign == 1 else 1
                    k = (hour, sign)
                    if k not in recent:
                        recent[k] = b.ranked(decision_slot, sign, 0, lookup, minimum=minimum)
                    raw = recent[k]
                    off, sl, tp = offsets[engine_name, side]
                    if raw:
                        i = bisect_right(b.starts, decision_slot - 3600) - 1
                        values, piv, broken = b.direction[sign]
                        a = raw[0]
                        age = min(i - j for j in piv if j <= i and broken[j] > i and values[j] == sign * a)
                        if age > 99 or spent_b.get(sign) == (day, a):
                            continue
                        if sign == 1 and age < 2:
                            continue
                        if sign == -1 and age < 3 and not sell_confirmation.broken_after(decision_slot, b.starts[i-age], a):
                            continue
                if not raw:
                    continue
                price = raw[0] - sign * off
                if sign * (price - q) <= 0:
                    continue
                if engine_name == 'B' and price in filled_b[sign]:
                    continue
                if engine_name == 'A' and any(o.price == price for o in existing):
                    continue
                if engine_name in 'CD' and existing:
                    o, = existing
                    if sign * (price - o.price) >= 0:
                        continue
                    remove(t, o)
                before = next_id
                place(t, engine_name, side, price, sign, sl, tp)
                if engine_name == 'B' and next_id != before:
                    spent_b[sign] = day, raw[0]
                if engine_name in 'CD' and next_id != before:
                    reviewed[engine_name] = t // 3600
        if clock != 300:
            trail(t, quote, filled_now)

    if observed_ticks is None:
        for o in sorted(pending.values(), key=lambda o: o.ref, reverse=True):
            emit(tlast, 'cancel_eot', o)
    return events, balance


def load_rows(hist, start=START, end=END, *, warmup_start=WARMUP):
    """Load the M1 quote path from the dedicated tester history."""
    year = datetime.fromtimestamp(end - 1, timezone.utc).year
    first_year = datetime.fromtimestamp(warmup_start, timezone.utc).year
    return {r[0]: r for y in range(first_year, year + 1)
            for r in rates_until(Path(hist) / f'{y}.hcc', end) if r[0] >= warmup_start}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--history', type=Path, default=Path(MT5) / 'bases/OANDATMS-MT5/history/GOLD.pro')
    ap.add_argument('--start', default='2026.06.01 00:00:00')
    ap.add_argument('--end', default='2026.12.01 00:00:00')
    ap.add_argument('--out', type=Path)
    ap.add_argument('--cancel-requests', action='store_true', help='include observed-class Sunday cancel retries')
    args = ap.parse_args()
    rows = load_rows(args.history, ts(args.start), ts(args.end))
    trace, balance = replay(rows, start=ts(args.start), end=ts(args.end), details=True,
                            cancel_requests=args.cancel_requests)
    payload = {'events': trace, 'balance_cents': balance}
    text = json.dumps(payload)
    if args.out:
        args.out.write_text(text + '\n')
    else:
        print(text)


if __name__ == '__main__':
    main()
