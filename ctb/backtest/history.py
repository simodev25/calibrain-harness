"""UTC-normalized, read-only historical inputs for a single replay."""
from __future__ import annotations

import hashlib
import json
import math
import re
from dataclasses import asdict, dataclass, field, replace
from datetime import date, datetime, timedelta, timezone

DAY = 86_400_000
MINUTE = 60_000
FRAMES = ("1", "5", "15", "60", "240")


@dataclass(frozen=True)
class Period:
    start_ms: int
    end_ms: int


def parse_period(start: str, end: str, *, now_ms: int) -> Period:
    def day(value: str) -> date:
        if not isinstance(value, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
            raise ValueError("Expected UTC dates in YYYY-MM-DD format")
        return date.fromisoformat(value)

    def ms(value: date) -> int:
        return int(datetime.combine(value, datetime.min.time(), timezone.utc).timestamp()) * 1000

    first, last = day(start), day(end)
    if not 0 <= (last - first).days < 93 or last >= datetime.fromtimestamp(now_ms / 1000, timezone.utc).date():
        raise ValueError("Choose 1–93 completed UTC days")
    return Period(ms(first), ms(last + timedelta(days=1)))


@dataclass(frozen=True)
class HistoryRequest:
    symbol: str
    period: Period
    timeframe: str

    def __post_init__(self):
        if self.timeframe not in ("5", "15"):
            raise ValueError("Backtests support M5 or M15")
        if not isinstance(self.symbol, str) or not self.symbol or len(self.symbol) > 80:
            raise ValueError("Select an exact broker symbol")
        start, end = self.period.start_ms, self.period.end_ms
        if start % DAY or end % DAY or not 0 < end - start <= 93 * DAY:
            raise ValueError("Invalid UTC history bounds")


@dataclass(frozen=True)
class Candle:
    start_ms: int
    end_ms: int
    open: float
    high: float
    low: float
    close: float
    tick_volume: int
    spread_points: int | None


@dataclass(frozen=True)
class Dataset:
    request: HistoryRequest
    broker: str
    timezone: str
    point: float
    bars: dict[str, tuple[Candle, ...]]
    ticks: tuple[tuple[int, float, float], ...] = ()
    tick_coverage: tuple[tuple[int, int], ...] = ()
    candidates: tuple[int, ...] = ()
    unknown_ranges: tuple[tuple[int, int], ...] = ()
    warnings: tuple[str, ...] = ()
    warmup_start_ms: int = 0
    tail_end_ms: int = 0
    instrument: dict = field(default_factory=dict)
    digest: str = ""

    def sealed(self) -> Dataset:
        return replace(self, digest=hashlib.sha256(canonical(asdict(replace(self, digest="")))).hexdigest())


def canonical(value) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


class HistorySource:
    """Deliberately narrow capability over an independently read-only MCP session."""

    def __init__(self, client):
        self._client = client

    async def account(self):
        account = await self._client.call("account")
        if account.get("mode") != "demo" or account.get("read_only") is not True:
            raise PermissionError("Historical replay requires a read-only demo connection")
        return account

    async def symbols(self):
        return await self._client.call("symbols")

    async def instrument(self, symbol):
        return await self._client.call("symbol_info", {"symbol": symbol})

    async def candles(self, symbol, tf, start, end):
        return await self._client.call("candles", {"symbol": symbol, "timeframe": tf, "count": 10000,
                                                  "start_ms": start, "end_ms": end - 1})

    async def quotes(self, symbol, start, end):
        return await self._client.call("quote_history", {"symbol": symbol, "start_ms": start, "end_ms": end})


def _candle(raw: dict, step: int) -> Candle:
    start, end = raw["time"] * 1000, raw["close_time"] * 1000
    o, h, l, c = (float(raw[k]) for k in ("open", "high", "low", "close"))
    if type(start) is not int or type(end) is not int or end - start != step:
        raise ValueError("Ambiguous candle interval")
    if not all(math.isfinite(x) and x > 0 for x in (o, h, l, c)) or not l <= min(o, c) <= max(o, c) <= h:
        raise ValueError("Invalid historical prices")
    spread = raw.get("spread_points")
    spread = spread if type(spread) is int and spread >= 0 else None
    return Candle(start, end, o, h, l, c, int(raw.get("tick_volume", 0)), spread)


async def freeze_history(source: HistorySource, request: HistoryRequest, *,
                         warmup_days: int = 45, tail_days: int = 2,
                         include_ticks: bool = False) -> Dataset:
    account = await source.account()
    symbol = request.symbol
    if sum(x.get("symbol") == symbol for x in await source.symbols()) != 1:
        raise ValueError("Expected one exact broker symbol")
    info = await source.instrument(symbol)
    point = info.get("point")
    if type(point) not in (int, float) or not math.isfinite(point) or point <= 0:
        raise ValueError("Missing broker point size")
    first, last = request.period.start_ms, request.period.end_ms
    start, end = first - warmup_days * DAY, last + tail_days * DAY
    frames, warnings = {}, set()
    for tf in FRAMES:
        lo = first if tf == "1" else start
        hi = min(end, int(datetime.now(timezone.utc).timestamp() * 1000)) if tf == "1" else last
        by_time = {}
        for a in range(lo, hi, 3 * DAY):
            b = min(a + 3 * DAY, hi)
            for raw in await source.candles(symbol, tf, a, b):
                if raw.get("clock_warning"):
                    warnings.add(str(raw["clock_warning"]))
                try:
                    bar = _candle(raw, int(tf) * MINUTE)
                except ValueError as exc:
                    warnings.add(str(exc))
                    continue
                if not a <= bar.start_ms < b or bar.end_ms > hi:
                    continue
                if by_time.setdefault(bar.start_ms, bar) != bar:
                    raise ValueError("conflicting duplicate historical candles")
        frames[tf] = tuple(by_time[k] for k in sorted(by_time))
    relevant = frames[request.timeframe]
    candidates = tuple(bar.end_ms for i, bar in enumerate(relevant)
                       if i >= 59 and first <= bar.end_ms < last)
    gaps = []
    cursor = first
    for bar in relevant:
        if bar.end_ms <= first:
            continue
        if bar.start_ms > cursor:
            gaps.append((cursor, bar.start_ms))
        cursor = bar.end_ms
    if cursor < last:
        gaps.append((cursor, last))
    ticks, coverage = {}, []
    if include_ticks:
        for instant in candidates:
            try:
                quotes = await source.quotes(symbol, instant, instant + MINUTE)
            except (RuntimeError, ValueError):
                warnings.add("Some executable tick history could not be verified")
                continue
            if quotes.get("covered") is True:
                # Preserve native ordering inside a tick timestamp, deduplicating
                # closed query boundaries. The simulator excludes the end tick.
                for tick in quotes.get("ticks", ()):
                    ticks.setdefault(tuple(tick), None)
                coverage.append((instant, instant + MINUTE))
    check = await source.account()
    if not account.get("account_id") or check.get("account_id") != account["account_id"]:
        raise RuntimeError("Demo account changed during history import")
    basis = account.get("time_basis") or {}
    instrument = {k: info[k] for k in ("point", "trade_tick_size", "trade_stops_level", "digits") if k in info}
    return Dataset(request, str(account.get("server", "")), str(basis.get("timezone", "UTC")), point, frames,
                   tuple(sorted(ticks, key=lambda x: x[0])), tuple(coverage), candidates, tuple(gaps), tuple(sorted(warnings)),
                   start, end, instrument).sealed()
