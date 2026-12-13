"""Verify overlapping read-only Gold tick samples without reordering quotes."""

from dataclasses import dataclass
import math

from .symbol_models import GOLD_SYMBOL


class TickSampleError(ValueError):
    """The input cannot safely extend this sample."""


@dataclass(frozen=True, slots=True)
class Tick:
    time_msc: int
    raw_time_msc: int
    bid: float
    ask: float
    last: float
    flags: int
    volume: int
    volume_real: float

    @classmethod
    def parse(cls, row):
        try:
            tick = cls(**row)
            if (any(type(v) is not int or v < 0 for v in (tick.time_msc, tick.raw_time_msc, tick.flags, tick.volume))
                    or any(type(v) not in (int, float) or not math.isfinite(v) for v in
                           (tick.bid, tick.ask, tick.last, tick.volume_real))
                    or not 0 < tick.bid <= tick.ask or min(tick.last, tick.volume_real) < 0):
                raise TickSampleError("Invalid native quote")
            return tick
        except (TypeError, OverflowError) as exc:
            raise TickSampleError("Malformed native quote") from exc


class TickSampler:
    """A same-ms-aware cursor. Matching edges do not prove upstream tick completeness."""

    def __init__(self, symbol: str = GOLD_SYMBOL) -> None:
        self.symbol = symbol
        self._window: tuple[int, int, tuple[Tick, ...]] | None = None

    @property
    def end_ms(self) -> int | None:
        return self._window[1] if self._window else None

    def reset(self) -> None:
        """Drop the cursor after a coverage gap: the next window starts fresh."""
        self._window = None

    def accept(self, batch: dict) -> tuple[Tick, ...]:
        if (not isinstance(batch, dict) or batch.get("symbol") != self.symbol
                or batch.get("bracketed") is not True):
            raise TickSampleError(f"Expected a bracketed {self.symbol} sample")
        start, end, rows = batch.get("start_ms"), batch.get("end_ms"), batch.get("ticks")
        if (type(start) is not int or type(end) is not int or start < 0
                or not 0 < end - start <= 60_000 or not isinstance(rows, list) or not 0 < len(rows) < 100_000):
            raise TickSampleError("Invalid sample bounds or missing ticks")
        ticks = tuple(Tick.parse(row) for row in rows)
        if (ticks[0].time_msc < start or ticks[-1].time_msc >= end or
                any(a.time_msc > b.time_msc or a.raw_time_msc > b.raw_time_msc for a, b in zip(ticks, ticks[1:]))):
            raise TickSampleError("Quotes are out of range or out of order")
        new = ticks
        if self._window:
            old_start, edge, previous = self._window
            if end <= edge:
                if start < old_start:
                    raise TickSampleError("Window is before the accepted range")
                return ()  # no tick beyond the accepted range: nothing new this cycle
            if not old_start <= start < edge:
                raise TickSampleError("Window does not overlap and extend the accepted range")
            expected = tuple(row for row in previous if row.time_msc >= start)
            if not expected:
                raise TickSampleError("No tick witness in the overlap")
            actual = tuple(row for row in ticks if row.time_msc < edge)
            if expected != actual:
                raise TickSampleError("Native tick overlap changed")
            new = ticks[len(actual):]
        self._window = (start, end, ticks)
        return new
