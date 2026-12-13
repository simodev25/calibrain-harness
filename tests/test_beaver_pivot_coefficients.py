def test_centime_bounds_include_correct_endpoint_on_both_sides():
    from research.ea_analysis.beaver import pivot_coefficients as c
    # 4,000.00 × 0.00050125 = 2.005. Half-up rounds the final price,
    # not the distance: a buy's 3997.995 rounds UP to 3998.00.
    assert c.project(400000, 1, 501250) == 399800
    assert c.project(400000, -1, 501250) == 400201
    assert c.coefficient_bounds(400000, 399800, 1) == (498751, 501250)
    assert c.coefficient_bounds(400000, 400200, -1) == (498750, 501249)


def test_fit_counts_distinct_anchor_level_pairs_not_retries():
    from research.ea_analysis.beaver import pivot_coefficients as c
    pairs = [(400000, 399800)] * 40 + [(400000, 399804), (420000, 419794), (440000, 439785)]
    ppb, support, windows = c.fit_ppb(pairs, 1, 500000)
    assert support == 3
    assert len(windows) == 1
    assert [c.project(z, 1, ppb) for z in (400000, 420000, 440000)] == [399804, 419794, 439785]


def test_feature_model_does_not_select_nearest_pivot_using_the_native_price():
    from research.ea_analysis.beaver import pivot_coefficients as c
    recent = ((401000, 90), (400000, 80), (399999, 70))
    assert c.select(recent, 399000, 1, 500000, 'recent') == 400800
    assert c.select(recent, 399000, 1, 500000, 'nearest') == 399799
    assert c.select(recent, 400100, 1, 500000, 'nearest') == 400800


def test_compatibility_includes_any_interval_overlap_not_only_the_implied_center():
    from research.ea_analysis.beaver.pivot_coefficients import compatible
    assert compatible(401000, 400793, 1, 500000)
    assert not compatible(401000, 400792, 1, 500000)
