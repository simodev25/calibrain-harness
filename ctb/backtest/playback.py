"""Read-only, time-bounded projection of the frozen backtest archive."""
from __future__ import annotations

import zlib
from bisect import bisect_right, insort_right
from dataclasses import astuple, dataclass, field
from functools import lru_cache
from heapq import merge
from itertools import groupby, islice

from ..broker.mt5_clock import BrokerClock
from .history import MINUTE, Candle
from .journal import JobError

PAGE_LIMIT = 500
PRELUDE_BARS = 100


@lru_cache(maxsize=4)
def _price_snapshot(journal, preview_id, _size):
    data, _, _ = journal.preview(preview_id)
    request = data.request
    step = int(request.timeframe) * MINUTE
    last = request.period.end_ms
    bars = data.bars.get(request.timeframe, ())
    # Keep a short visual lead-in, not the entire indicator warmup.
    i = bisect_right(bars, request.period.start_ms, key=lambda b: b.end_ms)
    chart = list(bars[max(0, i - PRELUDE_BARS):])
    digits = data.instrument.get("digits")
    digits = digits if type(digits) is int and 0 <= digits <= 10 else None
    if request.timeframe == "1":  # native M1 already includes the exit tail
        return tuple(chart), digits
    if not bars:
        return tuple(chart), digits
    clock = BrokerClock(data.timezone, data.broker)
    try:
        offset = round(clock.from_utc(bars[-1].start_ms / 1000) * 1000) % step
    except ValueError:
        return tuple(chart), digits
    first_tail_start = max(bars[-1].end_ms, last - step + MINUTE)
    fine = tuple(b for b in data.bars.get("1", ()) if b.start_ms >= first_tail_start)
    for i, bar in enumerate(fine):
        try:
            wall_start = round(clock.from_utc(bar.start_ms / 1000) * 1000)
            if wall_start % step != offset or round(clock.from_utc(bar.start_ms / 1000 + step / 1000) * 1000) != wall_start + step:
                continue
        except ValueError:
            continue
        block = fine[i:i + step // MINUTE]
        if len(block) != step // MINUTE or any(
            b.start_ms != bar.start_ms + j * MINUTE or b.end_ms != b.start_ms + MINUTE
            for j, b in enumerate(block)
        ):
            continue
        chart.append(Candle(bar.start_ms, block[-1].end_ms, bar.open, max(b.high for b in block),
                            min(b.low for b in block), block[-1].close, sum(b.tick_volume for b in block), None))
    return tuple(chart), digits


def _events(row):
    at, ordinal = row["at_ms"], row["ordinal"]
    if "replay_event" in row:
        yield {**row["replay_event"], "at_ms": at, "ordinal": ordinal}
        return
    action, reason = row.get("action"), row.get("reason")
    yield {"kind": "decision", "at_ms": at, "ordinal": ordinal, "action": action,
           "model_status": row.get("model_status"), "reason": reason}
    trade = (row.get("outcomes") or {}).get("original") or {}
    if action not in ("long", "short"):
        return
    entry = trade.get("entry") or {}
    opened, price = entry.get("at_ms"), entry.get("price")
    if entry.get("status") == "filled" and opened is not None and price is not None:
        forecast = row.get("forecast") or {}
        sl, tp = forecast.get("sl_bp"), forecast.get("tp_bp")
        sign = 1 if action == "long" else -1
        yield {"kind": "entry", "at_ms": opened, "ordinal": ordinal, "action": action, "price": price,
               "sl": price * (1 - sign * sl / 10_000) if sl is not None else None,
               "tp": price * (1 + sign * tp / 10_000) if tp is not None else None}
    if trade.get("status") == "closed" and trade.get("exit_ms") is not None:
        yield {"kind": "exit", "at_ms": trade["exit_ms"], "ordinal": ordinal, "price": trade.get("price"),
               "net_r": trade.get("net_r"), "reason": trade.get("reason")}
    elif trade.get("status") in ("expired", "indeterminate"):
        # A release is not a close and has no price. Legacy steps only have an
        # approximate time at which to display their insufficient-data status.
        known_at = trade.get("release_ms")
        if known_at is None:
            known_at = max(opened, (row.get("mature_ms") or at) + MINUTE) if opened is not None else at + 30_000
        yield {"kind": "execution_status", "at_ms": known_at, "ordinal": ordinal,
               "status": trade["status"], "reason": trade.get("reason")}


@dataclass
class _EventArchive:
    events: list = field(default_factory=list)
    last_ordinal: int = -1
    last_at: int | None = None
    tail_at: int = 0

    def update(self, journal, run):
        if self.last_ordinal + 1 >= run["processed"]:
            return
        rows = journal.steps(run["id"], cursor=self.last_ordinal)
        for row in rows:
            self.last_ordinal, self.last_at = row["ordinal"], row["at_ms"]
            for event in _events(row):
                insort_right(self.events, event, key=lambda e: e["at_ms"])
                if event["kind"] in ("exit", "execution_status"):
                    self.tail_at = max(self.tail_at, event["at_ms"])


@lru_cache(maxsize=4)
def _event_archive(journal, run_id):
    return _EventArchive()


def _bounded(items, after_ms, available, key):
    after = bisect_right(items, after_ms, key=key) if after_ms is not None else 0
    stop = bisect_right(items, available, lo=after, key=key)
    return (items[i] for i in range(after, stop))


def playback_page(journal, *, preview_id=None, run_id=None, after_ms=None, limit=PAGE_LIMIT):
    if type(limit) is not int or not 1 <= limit <= PAGE_LIMIT:
        raise JobError("invalid_replay_limit")
    if after_ms is not None and (type(after_ms) is not int or not -62135596800000 <= after_ms <= 253402300800000):
        raise JobError("invalid_replay_cursor")
    run = journal.playback_state(run_id) if run_id is not None else None
    if run is not None:
        preview_id = run["preview_id"]
    summary, manifest = journal.run_summary(run) if run is not None else journal.summary(preview_id)
    start, end = summary["start_ms"], summary["end_ms"]
    candidates = summary["candidates"]
    bars, digits = (), None
    size = journal.conn.execute("SELECT length(data) FROM previews WHERE id=?", (preview_id,)).fetchone()
    if size is not None:
        try:
            bars, digits = _price_snapshot(journal, preview_id, size[0])
        except (zlib.error, ValueError, TypeError, KeyError):
            pass
    available = end
    events = ()
    if run is not None:
        archive = _event_archive(journal, run_id)
        archive.update(journal, run)
        events = archive.events
        if (run["status"] == "completed" and not summary.get("archive_missing") and
                (manifest.get('replay_mode') == 'events' or run["processed"] == len(candidates))):
            # Outcome events are independently archived. An unresolved
            # execution may occur after the last available price candle.
            available = max(end, archive.tail_at)
        else:
            available = archive.last_at if archive.last_at is not None else start

    candle_frames = ({"at_ms": bar.end_ms, "candle": astuple(bar)[:6], "events": []}
                     for bar in _bounded(bars, after_ms, available, lambda b: b.end_ms))
    event_frames = ({"at_ms": at, "events": list(group)}
                    for at, group in groupby(_bounded(events, after_ms, available, lambda e: e["at_ms"]), key=lambda e: e["at_ms"]))
    if run is not None and run['status'] == 'completed' and manifest.get('replay_mode') == 'events' and (
            available >= end and (after_ms is None or after_ms < end)):
        # Preserve a reachable period end during a market break. Merge rather
        # than append it so a last candle with the same timestamp appears once.
        event_frames = merge(event_frames, ({'at_ms': end, 'events': []},), key=lambda f: f['at_ms'])
    combined = groupby(merge(candle_frames, event_frames, key=lambda f: f["at_ms"]), key=lambda f: f["at_ms"])
    frames = []
    for _, group in islice(combined, limit + 1):
        frame = next(group)
        for same_time in group:
            frame["events"].extend(same_time["events"])
        frames.append(frame)
    return {"start_ms": start, "end_ms": end, "available_to_ms": available, "price_available": bool(bars),
            "digits": digits, "next_after_ms": frames[limit - 1]["at_ms"] if len(frames) > limit else None,
            "frames": frames[:limit]}
