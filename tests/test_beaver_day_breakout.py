from collections import Counter
from datetime import datetime, timezone


def day(y, m, d):
    return int(datetime(y, m, d, tzinfo=timezone.utc).timestamp())


def test_first_nearby_tick_is_allowed_once_for_each_side_in_broker_day():
    from research.ea_analysis.beaver.day_breakout import BreakoutRule, candidates

    prior, current = day(2026,11,6), day(2026,11,9)
    quotes = [(prior+10,10000,10002), (prior+20,10400,10402),
              (current,10200,10201), (current+20,10300,10301),
              (current+40,10400,10401), (current+59,10099,10101),
              (current+60,10099,10100)]
    found = candidates(quotes, current, current+86400, BreakoutRule())
    assert found == Counter({(current+20,1):1,(current+60,-1):1})


def test_calendar_ablation_blocks_first_friday_but_not_later_fridays():
    from research.ea_analysis.beaver.day_breakout import BreakoutRule, candidates

    thu, first, later = day(2026,11,5), day(2026,11,6), day(2026,11,13)
    quotes = [(thu,10000,10001),(thu+20,10300,10302),(first,10150,10151),
              (first+20,10200,10201),(later,10000,10001),(later+20,10300,10301)]
    found = candidates(quotes, first, later+86400, BreakoutRule(friday='first'))
    assert found == Counter({(later+20,1):1,(later,-1):1})


def test_one_per_day_is_not_same_as_one_per_side():
    from research.ea_analysis.beaver.day_breakout import BreakoutRule, candidates

    t = day(2026,11,9)
    quotes = [(t-3600,10000,10002),(t-20,10400,10402),(t,10200,10201),
              (t+20,10300,10302),(t+40,10050,10052)]
    found = candidates(quotes, t, t+60, BreakoutRule(latch='day'))
    assert found == Counter({(t+20,1):1})


def test_signal_on_execution_quotes_can_precede_liquidation_quote_touch():
    from research.ea_analysis.beaver.day_breakout import BreakoutRule, candidates
    t = day(2026,11,9)
    quotes = [(t-60,10000,10002),(t-20,10400,10403),(t,10250,10256),
              (t+20,10295,10301),(t+40,10100,10105),(t+59,10095,10099)]
    assert candidates(quotes,t,t+60,BreakoutRule(buy_quote='ask',sell_quote='bid')) == Counter({(t+20,1):1,(t+40,-1):1})
