from array import array


def test_occupied_side_is_not_replaced_until_touched_or_expired():
    from research.ea_analysis.beaver.calendar import replay
    times = array('q', [0, 60, 120, 300])
    highs = array('i', [100500, 100500, 100500, 100500])  # never reaches the 101900 buy-stop
    lows = array('i', [100000, 100000, 100000, 100000])
    slotmap = {0: (102100, 99800, 100000, 99900), 300: (102100, 99800, 100000, 99900)}
    # No lifetime: the two buy-stops stay live, so the later open adds nothing.
    assert replay(slotmap, times, highs, lows, ttl_s=0).total() == 2
    # A one-second lifetime frees the side, so the later open places a new batch.
    assert replay(slotmap, times, highs, lows, ttl_s=1).total() == 4


def test_a_touched_order_frees_its_side():
    from research.ea_analysis.beaver.calendar import replay
    times = array('q', [0, 60, 300])
    highs = array('i', [100500, 102000, 100500])  # second bar touches 102000 (not 101900? it does both)
    lows = array('i', [100000, 100000, 100000])
    slotmap = {0: (102100, 99800, 100000, 99900), 300: (102100, 99800, 100000, 99900)}
    assert replay(slotmap, times, highs, lows, ttl_s=0).total() == 4


def test_side_is_only_placed_when_far_enough_from_the_extreme():
    from research.ea_analysis.beaver.calendar import replay
    times = array('q', [0])
    highs = array('i', [100000]); lows = array('i', [100000])
    close = {0: (100100, 99900, 100000, 99900)}   # distance 100 < 2000
    assert replay(close, times, highs, lows).total() == 0
    far = {0: (102100, 97800, 100000, 99900)}  # both sides far enough -> two orders per side
    assert replay(far, times, highs, lows).total() == 4
