import pytest

from ctb.eth_pilot_signal import EntryGate, Intent, Quote


def signal(ref="pivot-a", armed=1000, side=1):
    return Intent(ref, armed, side, level=100.0, risk=1.0, volume=2.31)


def test_long_is_not_confirmed_by_ask_alone_and_does_not_send_on_confirmation():
    gate = EntryGate(1000)
    assert gate.arm(signal())
    assert not gate.on_quote(Quote(1040, 99.95, 100.03), 1045)
    assert not gate.on_quote(Quote(1100, 100.01, 100.05), 1105)
    assert not gate.on_quote(Quote(1599, 100.03, 100.06), 1600)
    ready, = gate.on_quote(Quote(1600, 100.03, 100.06), 1605)
    assert (ready.kind, ready.intent.volume, ready.confirmed_at_ms) == ("ready", 2.31, 1100)


def test_same_tick_can_emit_all_different_intents_without_an_added_quota():
    gate = EntryGate(1000)
    assert gate.arm(signal("a", side=-1))
    assert gate.arm(signal("b", side=-1))
    assert not gate.arm(signal("a", side=-1))
    assert not gate.on_quote(Quote(1020, 99.91, 99.98), 1020)
    ready = gate.on_quote(Quote(1520, 99.92, 99.97), 1530)
    assert [(r.kind, r.intent.ref) for r in ready] == [("ready", "a"), ("ready", "b")]
    assert not gate.on_quote(Quote(1520, 99.92, 99.97), 1540)
    assert not gate.arm(signal("a", side=-1))


def test_a_failed_requote_never_recovers_to_a_later_trade():
    gate = EntryGate(1000)
    assert gate.arm(signal())
    gate.on_quote(Quote(2000, 100.01, 100.08), 2005)
    failed, = gate.on_quote(Quote(2510, 100.01, 100.25), 2512)
    assert failed.kind == "requote_rejected"
    assert not gate.on_quote(Quote(2630, 100.05, 100.10), 2631)


def test_recently_received_but_old_signal_cannot_be_submitted():
    gate = EntryGate(1000)
    assert gate.arm(signal())
    gate.on_quote(Quote(1200, 100.01, 100.04), 1210)
    failed, = gate.on_quote(Quote(3210, 100.02, 100.04), 3215)
    assert failed.kind == "confirmation_stale"


def test_gap_clears_armed_signals_and_rejects_pre_gap_intents():
    gate = EntryGate(1000)
    assert gate.arm(signal())
    gate.on_quote(Quote(2000, 99.90, 99.98), 2001)
    lost, = gate.on_quote(Quote(32001, 100.01, 100.04), 32010)
    assert lost.kind == "quote_gap"
    assert not gate.arm(signal("replay", armed=3000))
    assert gate.arm(signal("new", armed=32001))
    assert not gate.on_quote(Quote(32001, 100.01, 100.04), 32010)
    assert not gate.on_quote(Quote(32002, 100.01, 100.04), 32010)
    ready, = gate.on_quote(Quote(32502, 100.02, 100.05), 32510)
    assert ready.intent.ref == "new"


def test_a_level_that_never_triggers_expires_after_the_watch_window():
    armed = 10_000_000
    gate = EntryGate(armed)
    assert gate.arm(signal(armed=armed))
    out = []
    for i in range(1, 184):  # 61 minutes of 20-second quotes, no gap over 30 s
        ms = armed + i * 20_000
        out += gate.on_quote(Quote(ms, 99.0, 99.5), ms)
    assert [d.kind for d in out] == ["expired"]
    assert out[0].intent.ref == "pivot-a"


def test_a_lone_entry_crossing_that_never_confirms_is_abandoned():
    gate = EntryGate(1000)
    assert gate.arm(signal())
    out = []
    for i in range(1, 185):  # ask above the level, bid never follows for 61 s
        ms = 1040 + i * 20_000
        out += gate.on_quote(Quote(ms, 99.0, 100.5), ms)
    assert [d.kind for d in out] == ["not_confirmed"]


def test_both_sides_crossing_after_the_confirmation_deadline_is_refused():
    gate = EntryGate(1000)
    assert gate.arm(signal())
    for ms in (1100, 21_100, 41_100, 61_100):
        assert not gate.on_quote(Quote(ms, 99.95, 100.03), ms)
    outcome, = gate.on_quote(Quote(61_101, 100.01, 100.05), 61_101)
    assert outcome.kind == "not_confirmed"


def test_broker_cotations_need_valid_sides_and_current_time():
    gate = EntryGate(1000)
    assert gate.arm(signal())
    lost, = gate.on_quote(Quote(1100, 100.03, 100.02), 1105)
    assert lost.kind == "invalid_quote"
    assert gate.arm(signal("new", armed=1200))
    lost, = gate.on_quote(Quote(1201, 100.02, 100.03), 2300)
    assert lost.kind == "quote_stale"
    with pytest.raises(ValueError):
        gate.arm(Intent("nan", 3000, 1, 100.0, float("nan"), 0.01))
