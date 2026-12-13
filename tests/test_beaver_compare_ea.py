from research.ea_analysis.beaver.short_audit import _ts


def test_parse_journal_groups_entry_edits_exit():
    from research.ea_analysis.beaver.compare_ea import parse_journal

    text = (
        'time;magic;event;side;price;sl;tp\n'
        '2026.11.09 00:00:40;962;entry;buy;103.01;98.95;153.95\n'
        '2026.11.09 00:01:00;962;edit;buy;0;103.21;0\n'
        '2026.11.09 00:01:20;962;exit_sl;buy;103.21;0;0\n')
    q, = parse_journal(text)
    assert q.entry == (_ts('2026.11.09 00:00:40'), 1, 10301, 9895, 15395)
    assert q.edits == ((_ts('2026.11.09 00:01:00'), 10321),)
    assert q.exit == (_ts('2026.11.09 00:01:20'), 10321, 'sl')


def test_parse_journal_keeps_edits_sorted_and_separates_two_positions():
    from research.ea_analysis.beaver.compare_ea import parse_journal

    text = (
        'time;magic;event;side;price;sl;tp\n'
        '2026.11.09 00:00:00;963;entry;sell;100.00;104.99;0\n'
        '2026.11.09 00:02:00;963;edit;sell;0;104.50;0\n'
        '2026.11.09 00:01:00;963;edit;sell;0;104.75;0\n'
        '2026.11.09 00:03:00;963;exit_market;sell;103.00;0;0\n'
        '2026.11.10 00:00:00;962;entry;buy;101.00;97.00;152.00\n')
    q = parse_journal(text)
    assert len(q) == 2
    first = q[0]
    assert first.entry[1] == -1 and first.entry[3] == 10499 and first.entry[4] == 0
    assert [e[1] for e in first.edits] == [10475, 10450]
    assert first.exit[1:] == (10300, 'market')


def test_compare_counts_allowed_extra_separately():
    from research.ea_analysis.beaver.compare_ea import compare
    from research.ea_analysis.beaver.replay_962 import Trade962

    ref = (Trade962((1, 1, 100, 96, 151), (), (5, 96, 'sl')),)
    extra = Trade962((2, 1, 100, 96, 151), (), (5, 96, 'sl'))
    r = compare((ref[0], extra), ref, allowed_extras={(2, 1)})
    assert (r['matched'], r['allowed'], r['extra'], r['missing'], r['ok']) == (1, [(2, 1, 100)], [], [], True)
    bad = compare((ref[0], extra), ref)
    assert bad['ok'] is False and bad['extra'] == [(2, 1, 100)]


def test_parse_journal_rejects_unknown_event_or_missing_entry():
    import pytest
    from research.ea_analysis.beaver.compare_ea import parse_journal

    with pytest.raises(ValueError, match='event'):
        parse_journal('time;magic;event;side;price;sl;tp\n2026.11.09 00:00:00;962;hold;buy;1;0;0\n')
    with pytest.raises(ValueError, match='entry'):
        parse_journal('time;magic;event;side;price;sl;tp\n2026.11.09 00:00:00;962;edit;buy;0;1;0\n')


def test_reference_traces_counts_each_branch_and_period():
    from research.ea_analysis.beaver.compare_ea import reference_traces

    counts = {(branch, period): len(reference_traces(branch, period, 'exploratory_NFP_FOMC'))
              for branch in (962, 963) for period in ('oct', 'nov')}
    assert counts == {(962, 'oct'): 6, (962, 'nov'): 17, (963, 'oct'): 1, (963, 'nov'): 7}


def test_reference_traces_calendar_arm_removes_only_event_days():
    from research.ea_analysis.beaver.compare_ea import reference_traces

    raw = reference_traces(962, 'oct', 'without_calendar')
    cal = reference_traces(962, 'oct', 'exploratory_NFP_FOMC')
    removed = {q.entry[:2] for q in raw} - {q.entry[:2] for q in cal}
    assert removed == {(_ts('2026.10.28 01:02:40'), 1)}
