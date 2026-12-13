def test_breakout_only_uses_previous_closed_bars_and_last_tick():
    from research.ea_analysis.beaver.market_branches import crosses

    assert crosses(1, 99, 101, 100)
    assert not crosses(1, 101, 110, 100)  # still beyond, not a fresh break
    assert crosses(-1, 101, 99, 100)
    assert not crosses(-1, 101, 100, 100)  # a touch isn't a break


def test_market_signature_is_relative_to_opposite_side_of_the_fill():
    from research.ea_analysis.beaver.market_branches import raw_kind

    assert raw_kind(1, 10000, 10005, 9600, 15100) == '4/51'
    assert raw_kind(-1, 10000, 10005, 10405, 4905) == '4/51'
    assert raw_kind(1, 10000, 10005, 9605, 15105) == 'other'
    assert raw_kind(-1, 10000, 10005, 12405, 0) == 'no_tp'
