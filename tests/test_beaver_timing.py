def test_crossing_change_and_reset_are_the_only_rearm_events():
    from research.ea_analysis.beaver.timing import Armer
    a=Armer(2000)
    assert a.step(0,1,10500,9000)==()
    assert a.step(300,1,10500,8500)==(10400,10300)
    assert a.step(600,1,10500,8400)==()
    assert a.step(900,1,10550,8400)==(10450,10350)
    assert a.step(1200,-1,8000,10100)==(8100,8200)
    assert a.step(86400,1,10550,8400)==(10450,10350)


def test_extreme_uses_only_finished_quarters_not_current_minute():
    from research.ea_analysis.beaver.timing import opportunities
    rows=[(i*60,10000,10100,9950,10000,10,1) for i in range(15)]
    rows.append((900,10003,20000,4000,15000,300,1))
    assert list(opportunities(iter(rows),lookback=1))==[(900,10100,9950,10013,10003)]


def test_match_counts_false_orders_and_preserves_multiplicity():
    from collections import Counter
    from research.ea_analysis.beaver.timing import score
    m=score(Counter({(5,1,100):2,(10,-1,99):1}),Counter({(5,1,100):1,(20,-1,99):3}))
    assert (m['matched'],m['false_proposals'],m['missed_native'])==(1,2,3)
