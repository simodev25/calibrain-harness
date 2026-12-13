from array import array


def test_prediction_uses_the_initial_distance_below_activation():
    from research.ea_analysis.beaver.exits_sim import predict
    # buy, entry 1000 cents, favourable extreme only +0.50 -> below act 100
    assert predict(1, 1000, 1050, initial_dist=250, distance=80, act=100) == 750
    # sell, entry 1000, favourable extreme 1050 is adverse by 50 -> still initial
    assert predict(-1, 1000, 1050, initial_dist=250, distance=80, act=100) == 1250


def test_prediction_trails_the_extreme_once_profit_reaches_activation():
    from research.ea_analysis.beaver.exits_sim import predict
    assert predict(1, 1000, 1200, initial_dist=250, distance=80, act=150) == 1120
    assert predict(-1, 1000, 800, initial_dist=250, distance=80, act=150) == 880


def test_prediction_never_loosens_the_stop_as_the_extreme_advances():
    from research.ea_analysis.beaver.exits_sim import predict
    buy = [predict(1, 1000, f, 250, 80, 100) for f in range(1000, 1300, 7)]
    sell = [predict(-1, 1000, f, 250, 80, 100) for f in range(1000, 700, -7)]
    assert buy == sorted(buy)
    assert sell == sorted(sell, reverse=True)


def test_summary_counts_exact_within_and_all_edit_matches():
    from research.ea_analysis.beaver.exits_sim import summarize
    rows = [(0, 0), (0, 1), (10, 0), (11, -5)]
    out = summarize(rows)
    assert out['edits'] == 4 and out['exact'] == 2 and out['within_10'] == 3
