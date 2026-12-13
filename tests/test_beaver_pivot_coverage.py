from array import array


def test_search_age_is_measured_in_closed_bars():
    from research.ea_analysis.beaver.levels import Bars
    from research.ea_analysis.beaver.pivot_coverage import channel

    frame = Bars(60)
    for i,p in enumerate([900, 1200, 950, 980, 990]):
        frame.add(i*60,p,p-10)
    frame.pivots[1,1] = array('i',[1])
    assert channel(frame,5,1,1,3) == ()
    assert channel(frame,5,1,1,4) == ((1200,60,180),)


def test_first_approach_cannot_reactivate_a_previously_touched_level():
    from research.ea_analysis.beaver.pivot_coverage import untouched
    assert untouched(1000,1,999)
    assert not untouched(1000,1,1000)
    assert untouched(1000,-1,1001)
    assert not untouched(1000,-1,999)
    assert untouched(1000,-1,None)
