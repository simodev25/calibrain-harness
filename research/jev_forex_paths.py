"""Conservative bid/ask replay; no broker or order dependencies."""
from __future__ import annotations

from collections.abc import Sequence
from datetime import datetime, time
from decimal import Decimal
from itertools import groupby

from .jev_residual_evaluation import Outcome
from .jev_residual_shadow import HORIZON, HORIZON_MIN, Snapshot, _aware, _finite

_BP = Decimal(10_000)
_LATEST_BAR = time(17, 30)


def join_quote_chunks(chunks, *, start: int, end: int) -> list[tuple[int, float, float]] | None:
    """Join inclusive broker slices without losing real equal-time quote changes."""
    cursor = start
    result = []
    boundary = None
    for lo, hi, data in chunks:
        if lo != cursor or not lo < hi <= end or hi - lo > 600_000 or data.get("covered") is not True:
            return None
        rows = []
        prior = lo
        for raw in data.get("ticks", ()):
            if not isinstance(raw, (tuple, list)) or len(raw) != 3:
                return None
            stamp, bid, ask = raw
            if type(stamp) is not int or not prior <= stamp <= hi:
                return None
            prior = stamp
            rows.append((stamp, bid, ask))
        if boundary is not None and boundary != [row for row in rows if row[0] == lo]:
            return None
        result.extend(row for row in rows if boundary is None or row[0] > lo)
        boundary = [row for row in rows if row[0] == hi]
        cursor = hi
    return result if cursor == end and end > start else None


def _side_r(groups, sign: int, sl_bp: Decimal, tp_bp: Decimal) -> float:
    bid, ask = groups[0][1][0]
    entry = ask if sign > 0 else bid
    risk = entry * sl_bp / _BP
    stop, target = entry - sign * risk, entry + sign * entry * tp_bp / _BP
    fill = entry
    for _, quotes in groups:
        # If equally timestamped quotes disagree, a stop takes priority over a
        # target. No favorable improvement is assumed on a resting target.
        bad = min(bid for bid, _ in quotes) if sign > 0 else max(ask for _, ask in quotes)
        fill = bad
        if sign * (bad - stop) <= 0:
            break
        good = max(bid for bid, _ in quotes) if sign > 0 else min(ask for _, ask in quotes)
        if sign * (good - target) > 0:
            fill = target
            break
    return float(sign * (fill - entry) / risk)


def quote_outcome(
    snapshot: Snapshot, quotes: Sequence[Sequence[float]], *, received_at: datetime, covered: bool,
    ordered_ties: bool = False,
) -> Outcome | None:
    """Score both sides only from a proved, ordered intraday quote path."""
    bar = snapshot.bar_close_at
    if not (
        covered is True and _aware(bar) and _aware(received_at)
        and snapshot.horizon_min == HORIZON_MIN and bar.time() <= _LATEST_BAR
        and all(_finite(x) and 0 < x < 10_000 for x in (snapshot.sl_bp, snapshot.tp_bp))
    ):
        return None
    reference = snapshot.state.get("last_price")
    if not _finite(reference) or reference <= 0:
        return None
    start = int(bar.timestamp() * 1000)
    entry_barrier = start + 30_000
    horizon = int((bar + HORIZON).timestamp() * 1000)
    previous = -1
    last_witness = None
    tape = []
    for quote in quotes:
        if len(quote) != 3:
            return None
        stamp, bid, ask = quote
        if (type(stamp) is not int or stamp < previous
                or not (_finite(bid) and _finite(ask) and 0 < bid <= ask)):
            return None
        previous = stamp
        if stamp < entry_barrier:
            last_witness = stamp
        else:
            tape.append((stamp, Decimal(str(bid)), Decimal(str(ask))))
    if not tape:
        return None
    entry = tape[0][0]
    if entry != entry_barrier and (last_witness is None or entry - last_witness > 60_000):
        return None
    if entry - entry_barrier > 30_000:
        return None
    groups = []
    previous = entry
    for stamp, prices in groupby(tape, key=lambda x: x[0]):
        if stamp - previous > 60_000:
            return None
        group = [(b, a) for _, b, a in prices]
        if not groups and not ordered_ties and len(set(group)) != 1:
            return None  # there is no proved common entry quote
        if ordered_ties:
            if stamp >= horizon:
                # The time exit uses the first quote at or after maturity.
                group = group[:1]
            groups.extend((stamp, [quote]) for quote in group)
        else:
            groups.append((stamp, group))
        previous = stamp
        if stamp >= horizon:
            break
    terminal, quotes_at_exit = groups[-1]
    if not horizon <= terminal <= min(horizon + 30_000, received_at.timestamp() * 1000):
        return None
    ref = Decimal(str(reference))
    directions = {int((bid + ask) / 2 > ref) for bid, ask in quotes_at_exit}
    direction = directions.pop() if len(directions) == 1 else None
    sl, tp = Decimal(str(snapshot.sl_bp)), Decimal(str(snapshot.tp_bp))
    return Outcome(received_at, direction, _side_r(groups, 1, sl, tp), _side_r(groups, -1, sl, tp))
