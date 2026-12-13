from collections import Counter


def test_active_order_suppresses_duplicate_until_touch_or_expiry():
    from research.ea_analysis.beaver.pending import Book
    b=Book('memory',600)
    assert b.place(0,1,10000,True,(9900,9800))==(9900,9800)
    assert b.place(300,1,10000,True,(9900,9800))==()
    b.touches(9850,9700)
    assert b.place(300,1,10000,True,(9900,9800))==(9800,)
    b.expire(600)
    assert b.place(600,1,10000,True,(9900,9800))==(9900,)
    # A book filter cannot invent a placement when V3 did not propose one.
    assert b.place(660,-1,8000,True,())==()


def test_three_slots_preserve_twin_orders_and_stay_on_old_level():
    from research.ea_analysis.beaver.pending import Book
    b=Book('slots',600)
    assert b.place(0,-1,10000,True,())==(10200,10100,10100)
    assert b.place(300,-1,9800,True,())==()
    b.touches(10500,10150)  # only closer sell-stop 10200 is crossed
    assert b.place(300,-1,9800,True,())==(10000,)
    assert b.place(300,1,13000,False,())==()
    b.expire(600)
    assert b.place(600,-1,9800,True,())==(9900,9900)
    assert b.stats['filled_proxy']==1 and b.stats['expired']==2


def test_comparison_accounts_for_native_duplicates_and_moved_predictions():
    from research.ea_analysis.beaver.pending import contrast
    k=(8,1,100);z=(15,-1,200);q=(5,1,110)
    native=Counter({k:2,z:1})
    base=Counter({k:1,q:3})
    model=Counter({k:2,z:1,q:1})
    d=contrast(model,base,native)
    assert (d['new_matches'],d['lost_matches'],d['false_removed'],d['matched'])==(2,0,2,3)


def test_native_diagnostic_uses_only_orders_alive_before_observation():
    from research.ea_analysis.beaver.pending import native_context
    # key=10 -> t=600. An old ticket closes inside that minute; a new ticket
    # placed at t=600 cannot be evidence that this level was already occupied.
    a=(10,1,100); b=(10,1,200); c=(11,1,100)
    d=native_context(Counter({a:1,b:1,c:1}),Counter({b:1}),[(100,620,1,100),(600,800,1,200)])
    assert d['false']['same_price']==1 and d['true']['same_price']==0
    assert d['false']['same_side_resolution_in_minute']==1
