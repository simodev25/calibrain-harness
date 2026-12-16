"""Exploratory paired markouts after a failed ETH range breakout, no broker access."""
from __future__ import annotations

import argparse
from collections import Counter
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta, timezone
import json
from math import fsum
from pathlib import Path

from ctb.eth_pilot_shadow import EXIT_TOLERANCE_MS, SLOT_MS, EthRangePlanner, EthShadowBook
from ctb.eth_pilot_signal import EntryGate, Quote
from .clone_tick_verdict import _day_m1_from_ticks, _tape, cached_days


MINUTES = (5, 15)
WINDOWS = (
    ("2026-02-16", "2026-03-13"),
    ("2026-09-01", "2026-09-28"),
    ("2026-11-09", "2026-11-20"),
    ("2026-12-07", "2026-12-11"),
)


@dataclass
class ReentryWatch:
    start_ms: int
    sign: int
    level: float
    risk: float
    reentry_ms: int | None = None

    def update(self, quote: Quote) -> str | None:
        if quote.ms <= self.start_ms:
            return None
        edge = self.level - self.sign * 0.1 * self.risk
        outside = quote.ask if self.sign == 1 else quote.bid
        qualified = (self.sign * (outside - edge) < 0
                     and quote.ask - quote.bid <= EntryGate.SPREAD_R * self.risk + 1e-10)
        if self.reentry_ms is None:
            if quote.ms - self.start_ms > EntryGate.CONFIRM_MS:
                return "no_reentry"
            if qualified:
                self.reentry_ms = quote.ms
            return None
        age = quote.ms - self.reentry_ms
        if age > EntryGate.SIGNAL_STALE_MS:
            return "requote_stale"
        if age >= EntryGate.LATENCY_MS:
            return "ready" if qualified else "requote_rejected"
        return None


@dataclass
class Pair:
    entered: Quote
    sign: int               # direction of the original breakout
    risk: float
    next_horizon: int = 0

    def mark(self, quote: Quote) -> dict[str, float]:
        values = {}
        for label, side in (("fade", -self.sign), ("continue", self.sign)):
            entry = self.entered.ask if side == 1 else self.entered.bid
            exit_price = quote.bid if side == 1 else quote.ask
            gross_r = side * (exit_price - entry) / self.risk
            fee_r = (entry + exit_price) / (20_000 * self.risk)
            for fee in (1, 2):
                values[f"{label}_{fee}bp_r"] = gross_r - fee * fee_r
        values["fade_mid_r"] = -self.sign * (
            quote.bid + quote.ask - self.entered.bid - self.entered.ask) / (2 * self.risk)
        return values


class Study:
    def __init__(self):
        self.levels: dict[str, tuple[float, float]] = {}
        self.counts = Counter()
        self.pending: list[ReentryWatch] = []
        self.active: list[Pair] = []
        self.marks: dict[int, list[dict]] = {h: [] for h in MINUTES}
        self.last_ms: int | None = None

    def observe(self, quote: Quote, events: list[dict]) -> None:
        if self.last_ms is not None and quote.ms - self.last_ms > EntryGate.GAP_MS:
            if self.pending:
                self.counts["unmeasured_reentry"] += len(self.pending)
            self.pending.clear()
            self.active.clear()
        self.last_ms = quote.ms
        if self.pending:
            remaining = []
            for watch in self.pending:
                outcome = watch.update(quote)
                if outcome is None:
                    remaining.append(watch)
                else:
                    self.counts[outcome] += 1
                    if outcome == "ready":
                        self.active.append(Pair(quote, watch.sign, watch.risk))
            self.pending = remaining
        if self.active:
            active = []
            for pair in self.active:
                while pair.next_horizon < len(MINUTES):
                    minutes = MINUTES[pair.next_horizon]
                    due = pair.entered.ms + minutes * 60_000
                    if quote.ms < due:
                        active.append(pair)
                        break
                    if quote.ms - due <= EXIT_TOLERANCE_MS:
                        self.marks[minutes].append(pair.mark(quote))
                    pair.next_horizon += 1
            self.active = active
        for e in events:
            ref, kind = e["ref"], e["kind"]
            if kind == "armed":
                self.levels[ref] = e["level"], e["risk"]
            elif kind == "entry":
                self.pending.append(ReentryWatch(quote.ms, e["side"], *self.levels.pop(ref)))
                self.counts["origin"] += 1
            else:
                self.levels.pop(ref, None)

    def report(self) -> dict:
        counts = dict(self.counts)
        if self.pending:
            counts["open_watch_at_end"] = len(self.pending)
        return {"counts": counts, "horizons": {
            str(h): {"n": len(marks), "missing": self.counts["ready"] - len(marks),
                     **({k: fsum(m[k] for m in marks) for k in marks[0]} if marks else {})}
            for h, marks in self.marks.items()}}


def replay(cache: Path, first: date, last: date) -> dict:
    days = [d for d in cached_days(cache) if first <= d <= last]
    if not days:
        raise ValueError(f"No ETH tick archive for {first}–{last}")
    start = int(datetime.combine(first, time(), timezone.utc).timestamp()) * 1000
    planner, book, study = EthRangePlanner(start), EthShadowBook("range"), Study()
    last_ms = start - 1
    sampled = 0
    for day in days:
        rows = _day_m1_from_ticks(cache, day - timedelta(days=1)) | _day_m1_from_ticks(cache, day)
        for ms, bid, ask in _tape(cache, day) or ():
            if ms <= start or ms // 1000 <= last_ms // 1000:
                continue
            sampled += 1
            q = Quote(ms, bid, ask)
            gap = ms - last_ms > EntryGate.GAP_MS
            last_ms = ms
            if gap:
                planner.last_slot = ms - ms % SLOT_MS
            intents = [] if gap else planner.live_intents(rows, q)
            study.observe(q, book.on_quote(q, ms, intents))
    return {"first": str(first), "last": str(last), "days": len(days),
            "sampled_quotes": sampled, **study.report()}


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--cache", type=Path, default=Path("data/tick-cache/ETHUSD"))
    args = cli.parse_args()
    for a, b in WINDOWS:
        result = replay(args.cache, date.fromisoformat(a), date.fromisoformat(b))
        print(json.dumps(result, allow_nan=False), flush=True)
