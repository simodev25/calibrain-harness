from research.ea_analysis.beaver.week import signature, evaluate


def test_signature_reports_signed_sl_and_tp_distances():
    assert signature(3702.49, 'buy', 3699.49, 3712.49) == '3.00/10.00'
    assert signature(3558.69, 'sell', 3561.69, 3548.69) == '3.00/10.00'
    assert signature(3702.39, 'buy', 3700.19, 3716.39) == '2.20/14.00'


def test_evaluate_matches_buy_at_high_minus_one_or_two():
    anchors = {0: (3704.49, 3608.63)}
    placements = [(0, 'buy', 3703.49, 3700.49, 3713.49),   # H-1
                  (0, 'buy', 3702.49, 3699.49, 3712.49),   # H-2
                  (0, 'buy', 3700.00, 3697.00, 3710.00)]   # off
    out = evaluate(placements, anchors)
    assert out['matched'] == 2 and out['by_offset'][1] == 1 and out['by_offset'][2] == 1
    assert len(out['misses']) == 1


def test_evaluate_matches_sell_at_low_plus_one_or_two():
    anchors = {0: (3677.55, 3570.99)}
    placements = [(0, 'sell', 3571.99, 3574.99, 3561.99),  # L+1
                  (0, 'sell', 3572.99, 3575.99, 3562.99)]  # L+2
    out = evaluate(placements, anchors)
    assert out['matched'] == 2 and out['rate'] == 1.0
