import pytest


def test_tape_rows_are_monotonic_and_bounded():
    from research.lab.tape import collect

    seq = [dict(bid=1.0, ask=1.0001, time_ms=1000, stale=False, age_s=.1),
           dict(bid=1.0, ask=1.0001, time_ms=1000, stale=False, age_s=.1),
           dict(bid=1.0001, ask=1.0002, time_ms=1001, stale=False, age_s=.1),
           dict(bid=1.0001, ask=1.0002, time_ms=1001, stale=False, age_s=.1)]
    it = iter(seq)
    clock = [0.0]

    def now():
        return clock[0]

    def sleep(x):
        clock[0] += x

    rows = collect(lambda: next(it), 'EURUSD.pro', seconds=999, max_rows=3, poll_s=.05, now=now, sleep=sleep)
    assert len(rows) == 3
    assert [r['recv_ms'] for r in rows] == sorted(r['recv_ms'] for r in rows)
    assert all(set(r) >= {'symbol', 'recv_ms', 'broker_ms', 'bid', 'ask', 'age_s', 'stale'} for r in rows)


def test_tape_stops_on_duration():
    from research.lab.tape import collect

    clock = [0.0]

    def now():
        return clock[0]

    def sleep(x):
        clock[0] += x

    quote = dict(bid=1.0, ask=1.0001, time_ms=1, stale=False, age_s=0.0)
    rows = collect(lambda: quote, 'EURUSD.pro', seconds=1.0, max_rows=10_000, poll_s=.25, now=now, sleep=sleep)
    assert len(rows) <= 5 and clock[0] >= 1.0


def test_tape_rejects_invalid_and_crossed_quotes():
    from research.lab.tape import tape_row

    with pytest.raises(ValueError, match='bid'):
        tape_row('EURUSD.pro', dict(bid=1.2, ask=1.1, time_ms=1, age_s=0.0), recv_ms=1)
    with pytest.raises(ValueError, match='quote'):
        tape_row('EURUSD.pro', dict(bid=None, ask=1.1, time_ms=1, age_s=0.0), recv_ms=1)


def test_validate_tape_flags_out_of_order_or_degenerate():
    from research.lab.tape import validate_tape

    good = [dict(symbol='X', recv_ms=1, broker_ms=1, bid=1., ask=1.1, age_s=0., stale=False),
            dict(symbol='X', recv_ms=2, broker_ms=1, bid=1., ask=1.1, age_s=0., stale=False)]
    validate_tape(good)
    with pytest.raises(ValueError, match='order'):
        validate_tape([good[1], good[0]])


def test_tape_aborts_if_identity_changes():
    from research.lab.tape import collect

    clock = [0.0]
    guard_calls = [0]

    def guard():
        guard_calls[0] += 1
        return 'A' if guard_calls[0] == 1 else 'B'

    quote = dict(bid=1.0, ask=1.0001, time_ms=1, stale=False, age_s=0.0)
    with pytest.raises(RuntimeError, match='identity'):
        collect(lambda: quote, 'EURUSD.pro', seconds=999, max_rows=100, poll_s=.1,
                now=lambda: clock[0], sleep=lambda x: clock.__setitem__(0, clock[0] + x), guard=guard)


def test_tape_report_summarizes_cadence_and_staleness():
    from research.lab.tape import tape_report

    rows = [dict(symbol='X', recv_ms=i * 100, broker_ms=i * 100, bid=1., ask=1.0002, age_s=0.1, stale=False) for i in range(5)]
    rows[0].update(stale=True)
    report = tape_report(rows)
    assert report['rows'] == 5 and report['stale_rows'] == 1
    assert report['median_interarrival_ms'] == 100
    assert report['median_spread_bp'] > 0
