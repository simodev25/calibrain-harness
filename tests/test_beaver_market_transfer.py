def test_retry_is_on_tick_after_crossing_and_not_on_confirmation_tick():
    from research.ea_analysis.beaver.market_transfer import retry_times

    # Both sides of the boundary are observed, including a touch at equality.
    ticks = [(0,9998,10000),(20,9996,9998),(40,9998,10000),
             (59,9999,10001),(60,10000,10002),(80,9996,9998)]
    assert retry_times(ticks,0,81,1,10000) == [40,59]
    assert retry_times(ticks,0,81,1,10000,mode='towards_break') == [59]


def test_right_strength_independent_of_left_strength_and_ignores_open_h4():
    from research.ea_analysis.beaver.levels import Bars
    from research.ea_analysis.beaver.market_transfer import confirmed

    f=Bars(14400)
    for i in range(17):f.add(i*14400,51000 if i==8 else 50000,48000)
    assert confirmed(f,14,1,8,6,48) == ()
    assert confirmed(f,15,1,8,6,48) == ((51000, 8*14400, 15*14400),)


def test_first_order_metric_does_not_reward_late_retry_as_first():
    from research.ea_analysis.beaver.market_transfer import first_by_stop

    assert first_by_stop([(80,1,30000),(0,-1,30000),(20,1,30000)]) == {(0,-1,30000),(20,1,30000)}


def test_common_calendar_exclusion_only_affects_signals_on_the_event_date():
    from datetime import datetime, timezone
    from research.ea_analysis.beaver.market_transfer import calendar_filter
    day=int(datetime(2026,10,28,tzinfo=timezone.utc).timestamp())
    keys=[(day-1,1,30000),(day,-1,30000),(day+86400,1,30000)]
    assert calendar_filter(keys,('2026.10.28',)) == {keys[0],keys[2]}
