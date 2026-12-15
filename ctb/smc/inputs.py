from dataclasses import dataclass
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from ctb.market.store import Bar

NY = ZoneInfo("America/New_York")

SUPPORTED_TF = {"15": "15m", "60": "1H", "240": "4H"}
HTF = {"15": "240", "60": "240", "240": "1D"}

# session -> (start hour, end hour) in New York time; Asia starts the previous evening
_SESSIONS = {"AS": (19, 3), "LO": (3, 8), "NY": (8, 17)}
_NEXT = {"AS": "London", "LO": "New York", "NY": "Asia", None: "Asia"}


@dataclass(frozen=True)
class Candle:
    time: int  # open, unix s
    open: float
    high: float
    low: float
    close: float


def candles_from_bars(bars: list[Bar]) -> list[Candle]:
    return [Candle(b.t // 1000, b.o, b.h, b.l, b.c) for b in bars if b.closed]


def _ny(ts: int) -> datetime:
    return datetime.fromtimestamp(ts, NY)


def _day_open(ts: int) -> int:
    local = _ny(ts)
    day = local.date() if local.hour >= 17 else local.date() - timedelta(days=1)
    return int(datetime(day.year, day.month, day.day, 17, tzinfo=NY).timestamp())


def aggregate_daily(h4: list[Candle]) -> list[Candle]:
    days: dict[int, list[Candle]] = {}
    for c in sorted(h4, key=lambda c: c.time):
        days.setdefault(_day_open(c.time), []).append(c)
    return [
        Candle(
            day,
            cs[0].open,
            max(c.high for c in cs),
            min(c.low for c in cs),
            cs[-1].close,
        )
        for day, cs in sorted(days.items())
    ]


def pip_size(symbol: str, digits: int, point: float) -> float:
    s = symbol.upper()
    if s.startswith(("XAU", "GOLD")):
        return 0.1
    if s.startswith(("OIL", "WTI", "BRENT")):
        return 0.01
    if s.startswith(("US", "NAS", "SPX", "GER", "UK", "JP")) and not _is_fx_pair(s):
        return 1.0
    if digits == 5:
        return 1e-4
    if digits == 3:
        return 1e-2
    return point * 10


def _is_fx_pair(s: str) -> bool:
    # USDJPY, USDCHF... start with "US" but are currency pairs
    return len(s) >= 6 and s[:6].isalpha()


def session_of(ts: int) -> str | None:
    hour = _ny(ts).hour
    for name, (start, end) in _SESSIONS.items():
        inside = start <= hour < end if start < end else hour >= start or hour < end
        if inside:
            return name
    return None


def next_session(now: int) -> str:
    return _NEXT[session_of(now)]


def _window(name: str, day, ) -> tuple[int, int]:
    start_h, end_h = _SESSIONS[name]
    end = datetime(day.year, day.month, day.day, end_h, tzinfo=NY)
    start_day = day - timedelta(days=1) if start_h > end_h else day
    start = datetime(start_day.year, start_day.month, start_day.day, start_h, tzinfo=NY)
    return int(start.timestamp()), int(end.timestamp())


def last_sessions(
    candles: list[Candle], now: int
) -> dict[str, tuple[float, int, float, int]]:
    today = _ny(now).date()
    out: dict[str, tuple[float, int, float, int]] = {}
    for name in _SESSIONS:
        for back in range(4):
            start, end = _window(name, today - timedelta(days=back))
            if end > now:
                continue
            inside = [c for c in candles if start <= c.time < end]
            if inside:
                hi = max(inside, key=lambda c: c.high)
                lo = min(inside, key=lambda c: c.low)
                out[name] = (hi.high, hi.time, lo.low, lo.time)
            break
    return out
