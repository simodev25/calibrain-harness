from array import array


def _bars(t, o, h, l, c):
    return array('q', t), array('i', o), array('i', h), array('i', l), array('i', c)


def test_olhc_survives_a_spike_but_ohlc_is_stopped_by_the_same_bar_low():
    from research.ea_analysis.beaver.exits_tick import simulate
    # one minute: open 100000, low 100000, high 101300, close 101300
    t = [0]; o = [100000]; h = [101300]; l = [100000]; c = [101300]
    bars = _bars(t, o, h, l, c)
    # buy, stop 99700 (300 below entry 100000), trail 80
    # OLHC: open, low(=100000), high(101300) -> stop trails to 101220; still open -> None
    assert simulate(1, 100000, 99700, None, 0, 0, bars, order='OLHC') is None
    # OHLC: open, high(101300) -> stop 101220 then low(100000)<=stop -> exit at 101220
    assert simulate(1, 100000, 99700, None, 0, 0, bars, order='OHLC') == 101220
