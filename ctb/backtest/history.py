"""UTC-normalized, read-only historical inputs for a single replay."""
from __future__ import annotations

import hashlib
import json
import math
import re
from bisect import bisect_left, bisect_right
from dataclasses import asdict, dataclass, field, replace
from datetime import date, datetime, timedelta, timezone

from ..broker.mt5_clock import BrokerClock, ClockConversionError
from ..config import TF_PROFILES

DAY = 86_400_000
MINUTE = 60_000
HOUR = 60 * MINUTE
FRAMES = ("1", "5", "15", "60", "240")
MAX_PERIOD_DAYS = 366
MAX_M1_DAYS = 7


def backtest_max_days(timeframe: str) -> int:
    return MAX_M1_DAYS if timeframe == "1" else MAX_PERIOD_DAYS


def exit_history_minutes(timeframe: str, profile: dict) -> int:
    bars = profile.get("horizon_bars", TF_PROFILES[timeframe]["horizon_bars"])
    if profile.get("bracket_mode") == "vol" and profile.get("auto_horizon"):
        bars = max(bars, round(bars * profile["max_horizon_mult"]))
    # Account for up to 30 seconds entry latency, the next minute open
    # used by the time stop, and its complete M1 candle with spread.
    return int(timeframe) * bars + 2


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
    if not 0 <= (last - first).days < MAX_PERIOD_DAYS or last >= datetime.fromtimestamp(now_ms / 1000, timezone.utc).date():
        raise ValueError(f"Choose 1–{MAX_PERIOD_DAYS} completed UTC days")
    return Period(ms(first), ms(last + timedelta(days=1)))


@dataclass(frozen=True)
class HistoryRequest:
    symbol: str
    period: Period
    timeframe: str

    def __post_init__(self):
        if not isinstance(self.timeframe, str) or self.timeframe not in TF_PROFILES:
            raise ValueError("Backtests support M1, M5, M15 or H1")
        if not isinstance(self.symbol, str) or not self.symbol or len(self.symbol) > 80:
            raise ValueError("Select an exact broker symbol")
        start, end = self.period.start_ms, self.period.end_ms
        if start % DAY or end % DAY or end <= start:
            raise ValueError("Invalid UTC history bounds")
        days = backtest_max_days(self.timeframe)
        if end - start > days * DAY:
            raise ValueError(f"Choose at most {days} completed UTC days for this decision timeframe")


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
    clock_breaks: tuple[int, ...] = ()
    market_id: str | None = None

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


def _clock_ranges(clock: BrokerClock, start: int, end: int):
    """Split at UTC offset changes; remove both occurrences of a repeated local time."""
    def offset(at):
        return int(datetime.fromtimestamp(at / 1000, clock.zone).utcoffset().total_seconds() * 1000)

    cuts = {start, end}
    for left in range(start - DAY, end + DAY, HOUR):
        before, after = offset(left), offset(left + HOUR)
        if before == after:
            continue
        lo, hi = left, left + HOUR
        while hi - lo > 1:
            mid = (lo + hi) // 2
            if offset(mid) == before:
                lo = mid
            else:
                hi = mid
        delta = max(0, before - after)
        cuts.update(x for x in (hi - delta, hi, hi + delta) if start < x < end)
    bounds = sorted(cuts)
    for a, b in zip(bounds, bounds[1:]):
        try:
            clock.from_utc(a / 1000)
            clock.from_utc((b - 1) / 1000)
        except ClockConversionError:
            yield a, b, False
        else:
            yield a, b, True


async def _historical_batch(source, symbol, tf, a, b, warnings):
    try:
        return await source.candles(symbol, tf, a, b)
    except (ClockConversionError, RuntimeError) as exc:
        # MCP transports the bridge's clock exception as a RuntimeError.
        if not isinstance(exc, ClockConversionError) and not (
            "MT5 timestamp is " in str(exc) and "UTC conversion blocked" in str(exc)
        ):
            raise
        warnings.add(str(exc))
        step = int(tf) * MINUTE
        mid = ((a + b) // 2 // step) * step
        if a < mid < b and b - a > step:
            first = await _historical_batch(source, symbol, tf, a, mid, warnings)
            return first + await _historical_batch(source, symbol, tf, mid, b, warnings)
        return []


def _tick_windows(candidates, max_minutes):
    """Combine contiguous entry minutes, never spanning a missing decision."""
    i = 0
    while i < len(candidates):
        j, a = i + 1, candidates[i]
        while j < len(candidates) and j - i < max_minutes and candidates[j] == a + (j-i) * MINUTE:
            j += 1
        yield a, candidates[j - 1] + MINUTE
        i = j


async def _entry_quotes(source, symbol, a, b, warnings):
    try:
        quotes = await source.quotes(symbol, a, b)
    except (RuntimeError, ValueError):
        quotes = {}
    if quotes.get("covered") is True and b == a + MINUTE:
        yield a, b, quotes.get("ticks", ())
    elif b == a + MINUTE:
        warnings.add("Some executable tick history could not be verified")
    else:
        ticks = quotes.get("ticks", ()) if quotes.get("covered") is True else ()
        stamps = [x[0] for x in ticks]
        for start in range(a, b, MINUTE):
            end = start + MINUTE
            left = bisect_right(stamps, start)
            right = bisect_left(stamps, end)
            if ticks and (start == a or left and stamps[left - 1] >= start - MINUTE) and (
                end == b or right < len(stamps) and stamps[right] <= end + MINUTE
            ):
                yield start, end, ticks[bisect_left(stamps, start):right]
            else:
                # The full response did not verify both local boundaries.
                async for minute in _entry_quotes(source, symbol, start, end, warnings):
                    yield minute


async def freeze_history(source: HistorySource, request: HistoryRequest, *,
                         warmup_days: int = 45, tail_days: int = 2,
                         min_tail_minutes: int = 0,
                         include_ticks: bool = False, m1_warmup_days: int | None = None,
                         full_ticks: bool = False) -> Dataset:
    account = await source.account()
    symbol = request.symbol
    if sum(x.get("symbol") == symbol for x in await source.symbols()) != 1:
        raise ValueError("Expected one exact broker symbol")
    info = await source.instrument(symbol)
    point = info.get("point")
    if type(point) not in (int, float) or not math.isfinite(point) or point <= 0:
        raise ValueError("Missing broker point size")
    first, last = request.period.start_ms, request.period.end_ms
    start = first - warmup_days * DAY
    end = last + max(tail_days * DAY, min_tail_minutes * MINUTE)
    basis = account.get("time_basis") or {}
    clock = BrokerClock(str(basis.get("timezone", "UTC")), str(account.get("server", "")))
    frames, warnings, clock_breaks = {}, set(), set()
    for tf in FRAMES:
        if tf == "1":
            # The Scraper clones need a long M1 warm-up for their pivots; other models
            # keep the original short (or absent) M1 pre-period.
            warm = (min(warmup_days, MAX_M1_DAYS) if request.timeframe == "1" else 0) if m1_warmup_days is None else m1_warmup_days
            lo = first - warm * DAY
        else:
            lo = start
        hi = min(end, int(datetime.now(timezone.utc).timestamp() * 1000)) if tf == "1" else last
        by_time = {}
        windows = []
        for a, b, reliable in _clock_ranges(clock, lo, hi):
            if reliable:
                windows.extend((t, min(t + 3 * DAY, b)) for t in range(a, b, 3 * DAY))
            else:
                clock_breaks.add(b)
                begin, finish = (datetime.fromtimestamp(t / 1000, timezone.utc).isoformat() for t in (a, b))
                warnings.add(f"MT5 clock ambiguous in {clock.zone_name}: excluded {begin} to {finish}")
        for a, b in windows:
            for raw in await _historical_batch(source, symbol, tf, a, b, warnings):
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
    candidates, prepared = [], 0
    breaks = iter(sorted(clock_breaks))
    next_break = next(breaks, None)
    for bar in relevant:
        while next_break is not None and bar.start_ms >= next_break:
            prepared = 0
            next_break = next(breaks, None)
        prepared += 1
        if prepared >= 60 and first <= bar.end_ms < last:
            candidates.append(bar.end_ms)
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
    if full_ticks:
        # Full executable coverage for the whole period, in bounded windows the
        # bridge can verify. Unverified windows are recorded, never silently empty.
        at = first
        while at < last:
            window_end = min(at + 10 * MINUTE, last)
            try:
                reply = await source.quotes(symbol, at, window_end)
            except (RuntimeError, ValueError):
                reply = {}
            if reply.get("covered") is True:
                for tick in reply.get("ticks", ()):
                    if at <= tick[0] < window_end:
                        ticks.setdefault(tuple(tick), None)
            else:
                warnings.add(f"Executable tick coverage could not be verified for {at}..{window_end}")
            coverage.append((at, window_end))
            at = window_end
    elif include_ticks:
        for a, b in _tick_windows(candidates, 5 if request.timeframe == "1" else 1):
            async for start_ms, end_ms, chunk in _entry_quotes(source, symbol, a, b, warnings):
                # Preserve native ordering inside a tick timestamp. Do not copy
                # a boundary tick into a minute whose coverage is unverified.
                for tick in chunk:
                    if start_ms <= tick[0] < end_ms:
                        ticks.setdefault(tuple(tick), None)
                coverage.append((start_ms, end_ms))
    check = await source.account()
    if not account.get("account_id") or check.get("account_id") != account["account_id"]:
        raise RuntimeError("Demo account changed during history import")
    instrument = {k: info[k] for k in (
        "point", "trade_tick_size", "trade_stops_level", "digits", "trade_contract_size", "trade_calc_mode",
        "currency_profit", "volume_min", "volume_max", "volume_step", "swap_mode", "swap_long", "swap_short",
        "swap_monday", "swap_tuesday", "swap_wednesday", "swap_thursday", "swap_friday", "swap_saturday", "swap_sunday",
    ) if k in info}
    if account.get("currency"):
        instrument["account_currency"] = account["currency"]
    return Dataset(request, str(account.get("server", "")), str(basis.get("timezone", "UTC")), point, frames,
                    tuple(sorted(ticks, key=lambda x: x[0])), tuple(coverage), tuple(candidates), tuple(gaps), tuple(sorted(warnings)),
                    start, end, instrument, clock_breaks=tuple(sorted(clock_breaks)),
                    market_id="mt5:" + hashlib.sha256(account["account_id"].encode()).hexdigest()[:20]).sealed()
