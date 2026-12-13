def test_anchor_does_not_use_current_or_right_unconfirmed_bar():
    from research.ea_analysis.beaver.levels import Bars
    b = Bars(60)
    for i, px in enumerate([10, 22, 15, 51, 12, 19]):
        b.add(i*60, px, px-3)
    b.seal()
    assert b.features(120, 1, 10, windows=(2,), strengths=(1,))['roll2'] == 22
    assert b.features(120, 1, 10, windows=(2,), strengths=(1,))['pivot1'] is None
    assert b.features(180, 1, 10, windows=(2,), strengths=(1,))['pivot1'] == 22
    assert b.features(240, 1, 10, windows=(2,), strengths=(1,))['pivot1'] == 22
    assert b.features(300, 1, 10, windows=(2,), strengths=(1,))['pivot1'] == 51


def test_signature_offset_is_signed_and_fitted_on_training_labels_only():
    from research.ea_analysis.beaver.levels import Order, fit, predict
    orders = [Order(i*86400,-1,900,200,1400,1200) for i in (1,2,3)]
    frames = [{'M15/roll8': 925}, {'M15/roll8': 925}, {'M15/roll8': 930}]
    rule = fit(orders, frames)[orders[0].key]
    assert rule['offset'] == 25 and predict(rule, -1, {'M15/roll8': 975}) == 950


def test_price_memory_excludes_same_second_and_counts_rearms_separately():
    from research.ea_analysis.beaver.levels import Order, memory
    orders = [Order(t,1,p,190,1500,1000) for t,p in [(100,1100),(100,1150),(160,1100),(86400,1100)]]
    last, first = memory(orders)
    assert last == [None,None,1150,1100]
    assert first == [True,True,False,True]
