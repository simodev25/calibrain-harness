from decimal import Decimal as D

from research.ea_analysis.beaver.margin_sweep_clock import Event, Order, State
from research.ea_analysis.beaver.margin_sweep_tape import last_tick, marked_free


def test_strict_timer_keeps_previous_quote_even_when_opening_tick_would_remove_ticket():
    st = State(D(1000))
    st.apply(Event(1,1,'open',(7, Order('sell', D(1), D(100)))))
    st.apply(Event(1,2,'add',(8, Order('buy', D(1), D(90)))))
    # Short marked at ASK. Bid is identical; only the 12:01 opening ask differs.
    ticks = [(59, 9900, 10000), (60, 9900, 10100)]; times = [59, 60]
    assert last_tick(times,ticks,59,False) is None
    strict = last_tick(times,ticks,60,False); inclusive = last_tick(times,ticks,60,True)
    assert (strict[0], inclusive[0]) == (59,60)
    # $450 reserved; $500 vs $400 free. Rules disagree only on the inclusive tick.
    assert (marked_free(st,strict), marked_free(st,inclusive)) == (500,400)
    assert last_tick(times,ticks,75,False) == last_tick(times,ticks,75,True) == ticks[-1]
