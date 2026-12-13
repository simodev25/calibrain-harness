def test_direction_classifies_inward_outward_and_mixed():
    from research.ea_analysis.beaver.sweep import direction
    assert direction(1, 100.0, [99.0, 98.0]) == 'inward'      # buy levels move down
    assert direction(-1, 100.0, [101.0, 102.0]) == 'inward'   # sell levels move up
    assert direction(1, 100.0, [101.0, 102.0]) == 'outward'
    assert direction(1, 100.0, [99.0, 101.0]) == 'mixed'
