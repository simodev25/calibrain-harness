from ctb.eth_pilot_planner import PilotPlanner
from ctb.eth_pilot_signal import EntryGate, Quote


class FakeEngine:
    """Returns a fixed trace so the planner's own wiring is what is tested."""

    def __init__(self, trace):
        self.trace = trace
        self.calls = []

    def replay(self, rows, **kwargs):
        self.calls.append(kwargs)
        return self.trace, 0


class FirstSlotEngine(FakeEngine):
    def replay(self, rows, **kwargs):
        ticks = kwargs["observed_ticks"]
        if 1800 in rows and any(ms == 1_800_100 for ms, _, _ in ticks):
            return [(1800, "place_stop", 7, 150000, 100, "C", "buy",
                     140000, 200000, 149000, 149010)], 0
        return [], 0


def planner(engine, factor=2.0):
    return PilotPlanner(model="scraper-eth", symbol="ETHUSD", params={}, session_time=None,
                        factor=factor, start_s=1000, engine=engine,
                        sizer=lambda symbol, lot, f: round(lot * f / 10, 3))


def test_closed_decision_arms_at_receipt_not_at_the_past_slot():
    p = planner(FirstSlotEngine([]))
    ticks = [(1_800_100, 74900, 74910)]
    bar = {1800: (1800, 74900, 74950, 74800, 74900, 10, 1)}
    gate = EntryGate(1_799_900)
    assert not p.live_intents({}, ticks, Quote(1_800_100, 749.0, 749.1))
    gate.on_quote(Quote(1_859_900, 749.0, 749.1), 1_859_900)
    activation = Quote(1_860_200, 749.0, 749.1)
    intent, = p.live_intents(bar, ticks, activation)
    assert intent.armed_ms == 1_860_200 and gate.arm(intent)
    assert not gate.on_quote(activation, 1_860_200)
    assert not gate.on_quote(Quote(1_860_300, 750.1, 750.2), 1_860_300)
    decision, = gate.on_quote(Quote(1_860_800, 750.1, 750.2), 1_860_800)
    assert decision.kind == "ready"


def test_late_snapshot_or_level_already_crossed_does_not_arm():
    ticks = [(1_800_100, 74900, 74910)]
    bar = {1800: (1800, 74900, 74950, 74800, 74900, 10, 1)}
    assert not planner(FirstSlotEngine([])).live_intents(bar, ticks, Quote(1_875_001, 749.0, 749.1))
    p = planner(FirstSlotEngine([]))
    assert not p.live_intents(bar, ticks, Quote(1_860_200, 750.1, 750.2))
    assert not p.live_intents(bar, ticks, Quote(1_860_500, 749.0, 749.1))


def test_no_arming_without_a_tick_observed_during_the_decision_minute():
    p = planner(FirstSlotEngine([]))
    bar = {1800: (1800, 74900, 74950, 74800, 74900, 10, 1)}
    assert not p.live_intents(bar, [(1_860_100, 74900, 74910)], Quote(1_860_200, 749.0, 749.1))


def test_a_level_that_already_crossed_and_receded_is_not_replayed():
    p = planner(FirstSlotEngine([]))
    ticks = [(1_800_100, 74900, 74910), (1_820_000, 75000, 75010)]
    bar = {1800: (1800, 74900, 75010, 74800, 74900, 10, 1)}
    assert not p.live_intents(bar, ticks, Quote(1_860_200, 749.0, 749.1))


def test_a_placement_becomes_a_native_priced_intent_and_ticks_are_scaled_for_the_engine():
    engine = FakeEngine([(1234, "place_stop", 7, 150000, 100, "C", "buy", 140000, 200000, 149000, 149010)])
    got, = planner(engine).intents({}, [(5000, 100, 102)], 2000)
    assert got.ref == "scraper-eth:1234:7"
    assert got.armed_ms == 1_234_000
    assert (got.side, got.level, got.risk) == (1, 750.0, 50.0)
    assert got.volume == 20.0
    assert engine.calls[0]["observed_ticks"] == [(5000, 200, 204)]


def test_a_tick_in_a_missing_decision_minute_is_dropped_before_replay():
    """A broker gap in a decision minute must not make the engine refuse every replay.

    The engine raises when an observed decision slot has no M1 row. The Gold route
    defers; the pilot must drop those ticks, or one bad minute poisons every cycle
    for as long as it stays in the buffer."""
    engine = FakeEngine([])
    rows = {960: (960, 100, 101, 99, 100, 0, 1)}          # minute 900 (a decision slot) is absent
    planner(engine).intents(rows, [(900_000, 100, 101), (960_000, 100, 101)], 2000)
    assert engine.calls[0]["observed_ticks"] == [(960_000, 200, 202)]



def test_a_sell_placement_keeps_its_direction_and_is_armed_only_once_across_cycles():
    engine = FakeEngine([(1234, "place_stop", 7, 150000, 100, "C", "sell", 160000, 200000, 149000, 149010)])
    p = planner(engine)
    assert [i.side for i in p.intents({}, [], 2000)] == [-1]
    assert p.intents({}, [], 2001) == []
    assert len(engine.calls) == 2


def test_a_planned_intent_arms_the_gate_and_clears_it_on_a_confirmed_requote():
    engine = FakeEngine([(1234, "place_stop", 7, 150000, 100, "C", "buy", 140000, 200000, 149000, 149010)])
    gate = EntryGate(1_234_000)
    intent, = planner(engine).intents({}, [], 2000)
    assert gate.arm(intent)
    assert not gate.on_quote(Quote(1_234_100, 749.0, 750.5), 1_234_100)
    assert not gate.on_quote(Quote(1_234_700, 750.2, 750.6), 1_234_700)
    ready, = gate.on_quote(Quote(1_235_200, 750.3, 750.6), 1_235_200)
    assert ready.kind == "ready" and ready.intent.ref == intent.ref
