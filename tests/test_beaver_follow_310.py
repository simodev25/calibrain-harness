from datetime import datetime, timezone


def test_causal_peak_stop_crossed_at_quote_cannot_be_posted():
    from research.ea_analysis.beaver.follow_310 import simulate
    t = 7200
    q = {'t': t, 's': 1, 'px': 10000, 'sl': 9700, 'tp': 11000}
    ticks = [(t, 10200, 10201), (t+19, 10120, 10121)]
    trade, edits = simulate(q, ticks, 80)
    assert edits == [(t, 9900)]
    assert trade == (t+19, 10120, 'market')


def test_server_sl_is_checked_before_virtual_trailing():
    from research.ea_analysis.beaver.follow_310 import simulate
    t = 7200
    q = {'t': t, 's': -1, 'px': 10000, 'sl': 10300, 'tp': 9000}
    ticks = [(t, 9799, 9800), (t+19, 10101, 10102)]
    assert simulate(q, ticks, 80) == ((t+19,10100,'sl'), [(t,10100)])


def test_session_amplitude_looks_back_over_weekend_and_never_at_current_session():
    from research.ea_analysis.beaver.follow_310 import previous_ranges
    friday = int(datetime(2026,11,6,tzinfo=timezone.utc).timestamp())
    monday = friday+3*86400
    bars = [(friday,10000,10100,9900,10010,1,2),(friday+60,10000,10500,9890,10100,2,2),
            (monday,10000,20000,500,10001,1,2)]
    ranges = previous_ranges(bars)
    assert friday//86400 not in ranges
    assert ranges[monday//86400] == 610


def test_causal_management_distinguishes_activation_from_following_distance():
    from research.ea_analysis.beaver.follow_310 import simulate
    t = 7200
    q = {'t': t, 's': 1, 'px': 10000, 'sl': 9700, 'tp': 11000}
    # +1.20 qualifies for an 80-cent activation, but not a 144-cent one.
    ticks = [(t,10120,10121),(t+19,10106,10107),(t+20,9900,9901)]
    assert simulate(q,ticks,144) == (None, [(t,9820)])
    assert simulate(q,ticks,144,activation=80) == ((t+20,9976,'sl'),[(t,9820),(t+19,9976)])
