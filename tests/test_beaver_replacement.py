def test_buy_slots_move_down_sell_slots_move_up_without_erasing_twins():
    from research.ea_analysis.beaver.replacement import ReplaceBook
    b=ReplaceBook('inward')
    assert b.place(0,1,10500,True,())==(10300,10400,10400)
    assert b.place(300,1,10700,True,())==()
    assert b.place(600,1,10200,True,())==(10000,10100,10100)
    assert b.place(600,-1,8000,True,())==(8200,8100,8100)
    assert b.place(900,-1,7800,True,())==()
    assert b.place(1200,-1,8500,True,())==(8700,8600,8600)
    assert b.stats['replaced']==6 and len(b.active)==6


def test_no_ttl_no_deletion_outside_zone_or_on_unchanged_anchor():
    from research.ea_analysis.beaver.replacement import ReplaceBook
    b=ReplaceBook('inward');b.place(0,1,10300,True,());b.expire(365*86400)
    assert b.place(365*86400,1,10300,True,())==()
    assert b.place(365*86400,1,9900,False,())==()
    assert len(b.active)==3


def test_rejected_proposals_are_secondary_and_cannot_also_be_accepted_hits():
    from collections import Counter
    from research.ea_analysis.beaver.rejected import categorize
    k=(10,1,150); q=(15,-1,90)
    d=categorize(Counter({k:2,q:3}),Counter({k:1}),Counter({k:12,q:1}))
    assert d=={'predictions':5,'accepted':1,'rejected_only_remaining':2,'unexplained':2}
