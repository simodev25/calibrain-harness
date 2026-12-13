from decimal import Decimal as D

from research.ea_analysis.beaver.margin_sweep_clock import Event, Order, State


def test_server_fills_at_same_tick_consume_room_before_market_admission():
    from research.ea_analysis.beaver.market_gate import room, server_prefix

    state = State(D('10000'))
    order = Order('buy', D('.12'), D('4000'))
    for i in range(1,5):
        state.apply(Event(0,i,'add',(i,order)))
    events = [Event(20,5,'end',(1,)), Event(20,6,'open',(1,order)),
              Event(20,7,'bracket',(1,D(3997),D(4010))),
              Event(20,8,'end',(2,)), Event(20,9,'open',(2,order)),
              Event(20,10,'quote',(D('4000'),D('4000.01')))]
    # Initially the new sell fits against the separate side reservations.
    # Turning buy reservations into positions reduces the free margin itself.
    assert room(state,(20,400000,400001),-1) == D('400')
    assert server_prefix(state,events,{1,2},set()) == 5
    assert room(state,(20,400000,400001),-1) == D('400')
    assert set(state.positions)=={1,2} and set(state.book)=={3,4}
    assert room(state,(20,400000,400001),-1, volume=D('.29')) == D('-600')


def test_server_prefix_stops_at_market_action_without_applying_later_lines():
    from research.ea_analysis.beaver.market_gate import server_prefix

    state=State(D('10000')); sell=Order('sell',D('.12'),D('4000'))
    events=[Event(20,2,'quote',(D('4000'),D('4000.01'))),Event(20,3,'open',(7,sell))]
    assert server_prefix(state,events,set(),set()) == 0
    assert state.positions == {}


def test_threshold_interval_uses_only_quotes_before_the_target_on_broker_day():
    from research.ea_analysis.beaver.market_gate import intervals
    t=86400
    rows=[(t-40,1000,1003),(t-20,1100,1102),(t,950,980),
          (t+20,990,1005),(t+40,1110,1112)]
    assert intervals(rows,{(t+20,1)},'execution') == [(t+20,1,95,119)]
