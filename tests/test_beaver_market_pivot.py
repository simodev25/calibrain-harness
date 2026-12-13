from research.ea_analysis.beaver.levels import Bars
def test_virtual_target_is_tested_at_fill_instead_of_waiting_for_next_tick():
    from research.ea_analysis.beaver.market_pivot import Signal, simulate

    signal=Signal(60,1,11490,8500,10000,10020,0)
    assert simulate(signal,[(60,11470,11490)]) == ((60,11470,'market'),[])


def test_one_minute_loss_test_occurs_after_stop_change():
    from research.ea_analysis.beaver.market_pivot import Signal, simulate

    signal=Signal(60,-1,9900,12000,10500,10400,0)
    tape=[(60,9900,9902),(80,9901,9904),(120,9909,9911)]
    assert simulate(signal,tape) == ((120,9911,'market'),[(120,11405)])


def test_market_pivot_cannot_arm_with_an_unconfirmed_future_h4():
    from research.ea_analysis.beaver.market_pivot import pick_pivot
    f=Bars(14400)
    peak=9*14400
    for i in range(18):
        f.add(i*14400,10400 if i==9 else 10000,9500)
    f.seal()
    assert pick_pivot(f,17,1,9900,48) is None
    assert pick_pivot(f,18,1,9900,48) == (10400,10395,peak,18*14400)
