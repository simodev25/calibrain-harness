from datetime import datetime
from zoneinfo import ZoneInfo

from ctb.market.store import Bar
from ctb.smc.inputs import (
    HTF,
    SUPPORTED_TF,
    Candle,
    aggregate_daily,
    candles_from_bars,
    last_sessions,
    next_session,
    pip_size,
    session_of,
)

NY = ZoneInfo("America/New_York")
UTC = ZoneInfo("UTC")


def utc(y, m, d, h, mi=0):
    return int(datetime(y, m, d, h, mi, tzinfo=UTC).timestamp())


def ny(y, m, d, h, mi=0):
    return int(datetime(y, m, d, h, mi, tzinfo=NY).timestamp())


def test_pip_table():
    assert pip_size("EURUSD.pro", 5, 1e-5) == 1e-4
    assert pip_size("USDJPY.pro", 3, 1e-3) == 0.01
    assert pip_size("GOLD.pro", 2, 0.01) == 0.1
    assert pip_size("OILWTI.pro", 2, 0.01) == 0.01
    assert pip_size("US100.pro", 1, 0.1) == 1.0
    assert pip_size("FOO", 4, 1e-4) == 1e-3


def test_tf_maps():
    assert SUPPORTED_TF == {"15": "15m", "60": "1H", "240": "4H"}
    assert HTF == {"15": "240", "60": "240", "240": "1D"}


def _six(opens):
    return [
        Candle(t, 10 + i, 20 + i, 5 + i, 12 + i)
        for i, t in enumerate(opens)
    ]


def _check_split(opens, day_open):
    out = aggregate_daily(_six(opens))
    assert len(out) == 2
    first, second = out
    assert first.time == day_open - 86400
    assert second.time == day_open
    assert (first.open, first.high, first.low, first.close) == (10, 21, 5, 13)
    assert (second.open, second.high, second.low, second.close) == (12, 25, 7, 17)


def test_daily_rollover_17_ny():
    # winter: 17:00 NY = 22:00 UTC
    opens = [utc(2026, 12, 14, 14), utc(2026, 12, 14, 18)] + [
        utc(2026, 12, 14, 22), utc(2026, 12, 15, 2), utc(2026, 12, 15, 6), utc(2026, 12, 15, 10)
    ]
    _check_split(opens, utc(2026, 12, 14, 22))
    # summer: 17:00 NY = 21:00 UTC
    opens = [utc(2026, 7, 14, 13), utc(2026, 7, 14, 17)] + [
        utc(2026, 7, 14, 21), utc(2026, 7, 15, 1), utc(2026, 7, 15, 5), utc(2026, 7, 15, 9)
    ]
    _check_split(opens, utc(2026, 7, 14, 21))


def test_sessions():
    assert session_of(utc(2026, 12, 15, 14)) == "NY"
    assert session_of(utc(2026, 12, 15, 9)) == "LO"
    assert session_of(utc(2026, 12, 15, 1)) == "AS"
    assert session_of(utc(2026, 12, 15, 22, 30)) is None
    assert session_of(ny(2026, 12, 15, 3)) == "LO"
    assert session_of(ny(2026, 12, 15, 19)) == "AS"
    assert next_session(utc(2026, 12, 15, 22, 30)) == "Asia"
    assert next_session(utc(2026, 12, 15, 9)) == "New York"
    assert next_session(utc(2026, 12, 15, 14)) == "Asia"
    assert next_session(utc(2026, 12, 15, 1)) == "London"


def test_candles_skip_open_bar():
    bars = [
        Bar(t=1_000_000, o=1, h=2, l=0.5, c=1.5, v=1, turnover=None, closed=True),
        Bar(t=2_000_000, o=1, h=2, l=0.5, c=1.5, v=1, turnover=None, closed=False),
    ]
    assert candles_from_bars(bars) == [Candle(1000, 1, 2, 0.5, 1.5)]


def test_last_sessions_completed_only():
    now = ny(2026, 12, 15, 10)  # NY in progress
    cs = [
        Candle(ny(2026, 12, 14, 20), 1, 5, 1, 2),   # Asia
        Candle(ny(2026, 12, 15, 1), 2, 7, 0.5, 3),  # Asia
        Candle(ny(2026, 12, 15, 4), 3, 9, 2, 4),    # London
        Candle(ny(2026, 12, 15, 9), 4, 99, 3, 5),   # NY in progress: excluded
    ]
    out = last_sessions(cs, now)
    assert out["AS"] == (7, ny(2026, 12, 15, 1), 0.5, ny(2026, 12, 15, 1))
    assert out["LO"] == (9, ny(2026, 12, 15, 4), 2, ny(2026, 12, 15, 4))
    assert "NY" not in out
