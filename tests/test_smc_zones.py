from ctb.smc.inputs import Candle
from ctb.smc.zones import zones


def C(t, o, h, l, c):
    return Candle(t, o, h, l, c)


def flat(n, start=0, p=10.0):
    return [C(start + i, p, p + 0.5, p - 0.5, p) for i in range(n)]


def test_bull_fvg_bounds():
    c = flat(3) + [C(3, 10, 10.2, 9.8, 10), C(4, 10, 12, 10, 12), C(5, 12, 13, 11.5, 12.5)]
    z = [x for x in zones(c, [], "15m") if x["type"] == "fvg"]
    assert len(z) == 1
    assert z[0]["bias"] == "bull" and z[0]["bottom"] == 10.2 and z[0]["top"] == 11.5
    assert z[0]["time"] == 4 and z[0]["timeframe"] == "15m" and z[0]["primary"] is False


def test_fvg_filled_is_dropped():
    c = flat(3) + [C(3, 10, 10.2, 9.8, 10), C(4, 10, 12, 10, 12), C(5, 12, 13, 11.5, 12.5),
                   C(6, 12.5, 12.6, 10.0, 10.5)]
    assert [x for x in zones(c, [], "15m") if x["type"] == "fvg"] == []


def test_tiny_gap_ignored():
    c = flat(16) + [C(16, 10, 10.5, 9.5, 10), C(17, 10, 10.6, 10, 10.6), C(18, 10.6, 10.9, 10.52, 10.8)]
    assert [x for x in zones(c, [], "15m") if x["type"] == "fvg"] == []


def _ob_candles():
    return [
        C(0, 10, 10.5, 9.5, 10), C(1, 10, 10.2, 9.0, 9.2),   # swing-low area
        C(2, 9.2, 9.6, 9.1, 9.5),
        C(3, 9.5, 9.7, 9.3, 9.4),                              # last bearish
        C(4, 9.4, 11.0, 9.4, 10.9),                            # break candle
    ]


BRK = [{"kind": "bos", "time": 4, "price": 10.5, "bias": "bull", "fromTime": 0, "label": "BOS"}]


def test_ob_is_last_opposite_candle_before_break():
    z = [x for x in zones(_ob_candles(), BRK, "1H") if x["type"] == "ob"]
    assert len(z) == 1
    assert (z[0]["bias"], z[0]["top"], z[0]["bottom"], z[0]["time"]) == ("bull", 9.7, 9.3, 3)


def test_mitigated_ob_dropped():
    c = _ob_candles() + [C(5, 10.9, 11, 9.0, 9.1)]
    assert [x for x in zones(c, BRK, "1H") if x["type"] == "ob"] == []


def test_ob_deduplicated_when_breaks_share_pivot():
    brk = BRK + [{"kind": "bos", "time": 4, "price": 10.2, "bias": "bull", "fromTime": 1, "label": "BOS"}]
    z = [x for x in zones(_ob_candles(), brk, "1H") if x["type"] == "ob"]
    assert len(z) == 1


def test_oversized_fvg_ignored():
    c = flat(16) + [C(16, 10, 10.5, 9.5, 10), C(17, 10, 20, 10, 20), C(18, 20, 21, 19.5, 20.5)]
    assert [x for x in zones(c, [], "15m") if x["type"] == "fvg"] == []


def test_fvg_mitigated_at_consequent_encroachment_bull():
    base = flat(3) + [C(3, 10, 10.2, 9.8, 10), C(4, 10, 12, 10, 12), C(5, 12, 13, 11.5, 12.5)]
    assert len([x for x in zones(base + [C(6, 12.5, 12.6, 11.0, 12.4)], [], "15m") if x["type"] == "fvg"]) == 1
    assert [x for x in zones(base + [C(6, 12.5, 12.6, 10.8, 12.4)], [], "15m") if x["type"] == "fvg"] == []


def test_fvg_mitigated_at_consequent_encroachment_bear():
    base = flat(3) + [C(3, 10, 10.2, 9.8, 10), C(4, 10, 10, 8, 8), C(5, 8, 8.5, 7, 7.5)]
    assert len([x for x in zones(base + [C(6, 7.5, 9.0, 7.4, 7.6)], [], "15m") if x["type"] == "fvg"]) == 1
    assert [x for x in zones(base + [C(6, 7.5, 9.2, 7.4, 7.6)], [], "15m") if x["type"] == "fvg"] == []
