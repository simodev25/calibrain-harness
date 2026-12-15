from datetime import datetime
from zoneinfo import ZoneInfo

from ctb.smc.inputs import Candle
from ctb.smc.liquidity import Swing, liquidity, swings, sweeps

NY = ZoneInfo("America/New_York")


def cs(highs, lows=None, t0=0, step=900):
    lows = lows or [h - 1 for h in highs]
    return [Candle(t0 + i * step, (h + l) / 2, h, l, (h + l) / 2)
            for i, (h, l) in enumerate(zip(highs, lows))]


def test_fractal_k3():
    h = [10, 10, 10, 11, 11, 11, 12, 15, 12, 12, 12, 11, 11, 11, 11]
    c = cs(h, [x - 1 for x in h])
    hs = [s for s in swings(c, 3) if s.kind == "high"]
    assert [s.index for s in hs] == [7]
    h2 = [10, 10, 10, 11, 11, 11, 12, 15, 15, 12, 12, 11, 11, 11, 11]
    hs = [s for s in swings(cs(h2), 3) if s.kind == "high"]
    assert [s.index for s in hs] == [7]


def _bsl_series(extra_high=None):
    peaks = [26, 24, 22, 20]
    h, idx = [], []
    for p in peaks:
        h += [10, 10, 10, p, 10, 10, 10]
    if extra_high:
        h += [extra_high]
    return cs(h, [x - 1 for x in h], step=900)


def test_swept_level_excluded():
    base = liquidity({"15": _bsl_series()}, "15", 15, 10**9)
    assert {i["price"] for i in base} == {20, 22, 24}
    swept = liquidity({"15": _bsl_series(23)}, "15", 15, 10**9)
    assert 20 not in {i["price"] for i in swept} and 22 not in {i["price"] for i in swept}


def test_caps_and_external():
    out = liquidity({"15": _bsl_series(), "240": _bsl_series()}, "15", 15, 10**9)
    chart = [i for i in out if i["timeframe"] == "15m" and i["label"] == "BSL"]
    assert len(chart) == 3 and sorted(i["price"] for i in chart) == [20, 22, 24]
    h4 = [i for i in out if i["timeframe"] == "4H"]
    assert len(h4) == 2 and all(i["external"] for i in h4)
    assert all(i["side"] == "buy" and i["state"] == "untapped" for i in out)
    assert not any(i["external"] for i in chart)


def test_session_name_overrides_swing():
    t0 = int(datetime(2026, 12, 14, 9, tzinfo=NY).timestamp())
    lows = [100, 100, 100, 90, 100, 100, 100] + [100] * 3
    c = cs([x + 1 for x in lows], lows, t0=t0, step=900)
    now = int(datetime(2026, 12, 14, 18, tzinfo=NY).timestamp())
    out = liquidity({"15": c}, "15", 95, now)
    ssl = [i for i in out if i["label"] == "SSL"]
    assert len(ssl) == 1 and ssl[0]["name"] == "NY L" and ssl[0]["price"] == 90


def test_sweep_detects_wick_and_close_back():
    h = [10, 10, 10, 15, 10, 10, 10]
    c = cs(h + [16], [x - 1 for x in h] + [9])
    c[-1] = Candle(c[-1].time, 10, 16, 9, 12)
    lv = Swing("high", 15, c[3].time, 3)
    r = sweeps(c, [lv])
    assert r == [{"side": "buy", "level": 15, "time": c[-1].time,
                  "extreme": 16, "extreme_time": c[-1].time}]
    c[-1] = Candle(c[-1].time, 10, 16, 9, 16)
    assert sweeps(c, [lv]) == []
