def test_slot_holds_price_when_anchor_moves_away_and_replaces_inward():
    from research.ea_analysis.beaver.anchor_310 import apply_level
    book = {}
    assert apply_level(book, (989, 1), 400000)
    assert not apply_level(book, (989, 1), 400100)
    assert apply_level(book, (989, 1), 399900)
    assert book[989,1] == 399900


def test_relaxed_clock_does_not_repeat_the_same_minute():
    from research.ea_analysis.beaver.anchor_310 import decision_ticks
    ticks = [(3600,390000,390001),(3620,390000,390001),(3720,390000,390001),
             (3920,390000,390001),(3940,390000,390001),(3960,390000,390001),
             (4200,390000,390001),(4220,390000,390001)]
    assert list(decision_ticks(ticks,False)) == [3600,3720,4200]
    assert list(decision_ticks(ticks,True)) == [3600,3720,3920,4200]
