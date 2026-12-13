def test_level_is_relative_to_anchor_and_sell_offset_changes_sign():
    from research.ea_analysis.beaver.scales import scaled_price
    assert scaled_price(200000, 195000, 1, 'anchor', -500) == 199900
    assert scaled_price(200000, 205000, -1, 'anchor', -500) == 200100
    assert scaled_price(200000, 180000, 1, 'quote', -500) == 199910


def test_fit_transfer_same_fraction_to_new_price_regime():
    from research.ea_analysis.beaver.levels import Order
    from research.ea_analysis.beaver.scales import fit_scaled, forecast
    # Include a large enough anchor to distinguish neighbouring ppm after rounding.
    prices=(100000,140000,180000,220000,1000000)
    oo=[Order(i*86400,1,p-p//2000,200,1500,p-300) for i,p in enumerate(prices)]
    frames=[{'high':p} for p in prices]
    rule=fit_scaled(oo,frames)[oo[0].key]
    assert forecast(rule,Order(8*86400,1,0,200,1500,240000),{'high':260000})==259870
