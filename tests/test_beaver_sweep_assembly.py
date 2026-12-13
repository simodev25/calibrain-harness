from collections import Counter


def test_timer_withdraws_only_after_placement_and_newest_tied_ticket_first():
    from research.ea_analysis.beaver.sweep_assembly import replay

    # Four 0.12-lot pending orders at 4000 reserve 9,600 of the free 10,000.
    # Order 4 is the last of the upper-price pair and is dropped at :15,
    # before the next tick at :20 can fill the surviving three.
    batch = [(945,1,399999,300,1000),(946,1,399999,300,1000),
             (947,1,400000,300,1000),(948,1,400000,300,1000)]
    market = [(0,399990,399995,batch),(20,400004,400005,[])]
    placed, fills, dropped, metrics = replay(market, ({},{}), sweep=True)
    assert placed.total() == 4
    assert dropped == Counter({(15,1,300,1000,400000):1})
    assert fills == Counter({(20,1,399999):2,(20,1,400000):1})
    assert set(metrics['by_magic']) == {945,946,947}


def test_book_uses_pre_second_tick_before_same_second_actions():
    from research.ea_analysis.beaver.sweep_assembly import replay

    batch = [(m,1,400000,300,1000) for m in (945,946,947,948)]
    market = [(0,399990,399995,batch),(15,400003,400004,[])]
    _,fills,dropped,_ = replay(market, ({},{}), sweep=True)
    assert fills.total() == 3
    assert dropped.total() == 1
    assert not replay(market, ({},{}), sweep=False)[2]


def test_timer_does_not_clip_last_quarter_of_a_quoted_date():
    from research.ea_analysis.beaver.sweep_assembly import replay

    batch = [(m,1,400000,300,1000) for m in (945,946,947,948)]
    market = [(86380,399990,399995,batch),(86400,400003,400004,[])]
    _, _, dropped, _ = replay(market, ({},{}), sweep=True)
    assert dropped == Counter({(86385,1,300,1000,400000):1})
