from ctb.smc.inputs import Candle
from ctb.smc.structure import bias, breaks


def mk(rows, t0=0, step=900):
    return [Candle(t0 + i * step, (h + l) / 2, h, l, c) for i, (h, l, c) in enumerate(rows)]


UP = [(10, 8, 9), (12, 9, 11), (11, 8.5, 10), (13, 9.5, 12.5), (12.5, 10, 11.5),
      (12, 9.2, 10), (12.4, 9.8, 12.0), (14, 11, 13.8), (13, 10, 10.5), (12.5, 8.9, 9.0)]


def test_bos_then_mss():
    b = breaks(mk(UP), 1)
    assert [(x["kind"], x["bias"]) for x in b] == [("bos", "bull"), ("bos", "bull"), ("mss", "bear")]
    assert b[0]["price"] == 12 and b[1]["price"] == 13
    assert b[2]["fromTime"] == 5 * 900 and b[2]["time"] == 9 * 900 and b[2]["label"] == "MSS"
    assert bias(mk(UP), 1) == "bearish"


def test_wick_is_not_a_break():
    rows = UP[:3] + [(13, 9.5, 11.5)]
    assert breaks(mk(rows), 1) == []


def test_sideways_when_no_recent_break():
    rows = UP + [(12, 10, 11)] * 60
    assert len(breaks(mk(rows), 1)) == 3
    assert bias(mk(rows), 1) == "sideways"
