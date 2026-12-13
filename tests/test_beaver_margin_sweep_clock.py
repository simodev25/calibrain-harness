from decimal import Decimal as D

from research.ea_analysis.beaver.margin_sweep_clock import Event, Order, State, replay_second


def test_sweep_is_directional_strict_and_repeats_until_budget_fits():
    state = State(D(1000))
    # Reserve = 5 * lots * requested price. Other side exactly fits $950.
    for k, side, price in [(1, 'buy', 190), (2, 'sell', 140), (3, 'sell', 140), (4, 'sell', 130)]:
        state.apply(Event(1, k, 'add', (k, Order(side, D(1), D(price)))))
    assert state.snapshot().prediction(95) == ((), (3, 2))


def test_native_fill_and_placement_at_boundary_do_not_leak_into_pre_second():
    state = State(D(1000))
    order = Order('buy', D(1), D(100))
    state.apply(Event(10, 1, 'add', (2, order)))
    state.apply(Event(10, 2, 'quote', (D(100), D(101))))
    changes = [Event(15, 3, 'end', (2,)), Event(15, 4, 'open', (2, order)),
               Event(15, 5, 'quote', (D(99), D(100))), Event(15, 6, 'add', (3, order))]
    pre, post = replay_second(state, changes)
    assert (pre.free, pre.quote_time, pre.prediction(95)) == (1000, 10, ((), ()))
    # Prior fill consumes $500 margin, $100 floating loss; the new ticket breaches.
    assert (post.free, post.quote_time, post.prediction(95)) == (400, 15, ((3,), ()))


def test_surviving_short_bounds_free_even_with_stale_quote_and_moves_with_stop():
    state = State(D(1000))
    state.apply(Event(1, 1, 'quote', (D(149), D(150))))
    state.apply(Event(10, 2, 'open', (7, Order('sell', D(1), D(100)))))
    state.apply(Event(10, 3, 'bracket', (7, D(103), D(90))))
    # Required $500; floating P&L between -$300 at SL and +$1,000 at TP.
    assert state.free_bounds() == (200, 1500)
    state.apply(Event(20, 4, 'bracket', (7, D(99), D(90))))
    assert state.free_bounds() == (600, 1500)
    # Native fill ticks can produce a revised SL beyond the TP before the next tick.
    state.apply(Event(30, 5, 'bracket', (7, D(88), D(90))))
    assert state.free_bounds() is None
