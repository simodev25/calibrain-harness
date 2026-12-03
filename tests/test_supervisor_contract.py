from dataclasses import replace

import pytest

from ctb.supervisor.context import build_dossier
from ctb.supervisor.contract import PositionSnapshot, parse_proposal, validate_proposal


def snapshot(**changes):
    return replace(PositionSnapshot(
        market_id="mt5:fixture", trade_id=8, ticket=987654321, symbol="TEST", side="long", qty=.1,
        opened_ts=1000, deadline_ts=1600, entry=100, sl=104, tp=120, bid=110, ask=111,
        quote_ts=1100, tick_size=1, point=1, stops_level=1, freeze_level=2, upnl=10, currency="EUR",
    ), **changes)


def raw(**changes):
    return {"action": "adjust", "sl": 105, "tp": None, "reason": "Protect gains", "evidence_ids": [], **changes}


def dossier(p):
    return build_dossier(p, now=1100, decision=None, bars=[], events=[], headlines=[], calendar=None)


def test_adjustment_dossier_exposes_the_broker_constraints_used_for_validation():
    data = dossier(snapshot(tick_size=.05, point=.01, stops_level=8, freeze_level=12)).model_payload()["position"]
    assert [data.get(k) for k in ("tick_size", "point", "stops_level", "freeze_level")] == [.05,.01,8,12]
    assert "ticket" not in data and "market_id" not in data


def test_us30_review_clock_and_conflicting_numeric_countdown():
    # 10:55:03 open, 11:20:14 review, 12:55:03 time stop, on the same UTC clock.
    p = snapshot(opened_ts=1000, deadline_ts=8200, quote_ts=2511)
    d = build_dossier(p, now=2511, decision=None, bars=[], events=[], headlines=[], calendar=None)
    assert d.model_payload()['position'].get('minutes_remaining') == 95
    assert d.model_payload()['position'].get('minutes_elapsed') == 25
    for reason in ('TP is still far with 25h left.', 'There are 25 hours remaining.'):
        proposal = parse_proposal(raw(action='hold', sl=None, reason=reason))
        assert validate_proposal(proposal, d, p, now=2512).status == 'invalid'
    plain = parse_proposal(raw(action='hold', sl=None, reason='The last 5 minute bar held above the stop.'))
    assert validate_proposal(plain, d, p, now=2512).status == 'accepted'


@pytest.mark.parametrize("side,sl,bid,ask,tp,proposed,verdict,level", [
    ("long", 104, 110, 111, 120, 105, "accepted", 105),
    ("long", 104, 110, 111, 120, 103, "invalid", None),
    ("long", 104, 110, 111, 120, 108.2, "invalid", None),
    ("short", 106, 99, 100, 90, 105.8, "accepted", 105),
    ("short", 106, 99, 100, 90, 101.8, "invalid", None),
    ("short", 106, 99, 100, 90, 107, "invalid", None),
])
def test_adjustment_respects_quote_side_and_tick_grid(side, sl, bid, ask, tp, proposed, verdict, level):
    p = snapshot(side=side, sl=sl, bid=bid, ask=ask, tp=tp)
    result = validate_proposal(parse_proposal(raw(sl=proposed)), dossier(p), p, now=1101)
    assert result.status == verdict
    assert (result.proposal.sl if result.proposal else None) == level


@pytest.mark.parametrize("patch", [
    {"size": .2}, {"ticket": 1}, {"tool_calls": []}, {"sl": True}, {"tp": float("nan")},
    {"reason": "x"*401}, {"sl": None}, {"action": "close"}, {"action": "entry"}, {"action": []},
    {"evidence_ids": ["a", "a"]}, {"evidence_ids": [123]}, {"sl": 10**400},
])
def test_parser_rejects_order_arguments(patch):
    with pytest.raises(ValueError):
        parse_proposal(raw(**patch))


def test_extension_requires_new_unused_evidence():
    p = snapshot()
    d = build_dossier(p, now=1100, decision=None, events=[], calendar=None,
                      bars=[{"at":1000, "close":100}, {"at":1090, "close":109}], headlines=[])
    old, new = [v.id for v in d.evidence]
    for ref, used, expected in [(old, (), "invalid"), ("unknown", (), "invalid"),
                                (new, (new,), "invalid"), (new, (), "accepted")]:
        verdict = validate_proposal(parse_proposal(raw(tp=125, evidence_ids=[ref])), d, p, now=1101,
                                    previously_used_extension_ids=frozenset(used))
        assert verdict.status == expected


def test_deadline_change_cannot_keep_reply_current():
    p = snapshot()
    proposal = parse_proposal(raw())
    assert validate_proposal(proposal, dossier(p), replace(p, deadline_ts=1700), now=1101).status == "stale"
    assert validate_proposal(proposal, dossier(p), replace(p, quote_ts=1220), now=1220).status == "stale"
    assert validate_proposal(proposal, dossier(p), p, now=1131).status == "stale"
    assert validate_proposal(proposal, dossier(p), p, now=1101).expires_at == 1220


def test_tp_only_is_allowed_but_does_not_remove_existing_sl():
    p = snapshot()
    result = validate_proposal(parse_proposal(raw(sl=None, tp=116.7)), dossier(p), p, now=1101)
    assert result.status == "accepted"
    assert result.proposal.sl is None and result.proposal.tp == 116


def test_calendar_refresh_without_new_fact_cannot_extend_tp_again():
    p = snapshot()
    first, refreshed = [build_dossier(p, now=1100, decision=None, bars=[], events=[], headlines=[],
                                      calendar={"at":t, "blocked":False}) for t in (1070, 1090)]
    first_id, second_id = first.evidence[0].id, refreshed.evidence[0].id
    a = validate_proposal(parse_proposal(raw(tp=125, evidence_ids=[first_id])), first, p, now=1101)
    assert a.status == "accepted"
    b = validate_proposal(parse_proposal(raw(tp=126, evidence_ids=[second_id])), refreshed, p,
                          now=1101, previously_used_extension_ids=frozenset([first_id]))
    assert b.status == "invalid"


@pytest.mark.parametrize("blocked", [False, True])
def test_same_calendar_state_in_log_and_snapshot_does_not_count_twice(blocked):
    p = snapshot()
    base = dict(now=1100, decision=None, bars=[], headlines=[])
    log = build_dossier(p, **base, events=[{"at":1060,"kind":"calendar_risk","code":"blocked" if blocked else "clear"}],
                       calendar=None)
    snapshot_only = build_dossier(p, **base, events=[], calendar={"at":1090,"blocked":blocked})
    a, b = log.evidence[0].id, snapshot_only.evidence[0].id
    assert validate_proposal(parse_proposal(raw(tp=125,evidence_ids=[a])), log, p, now=1101).status == "accepted"
    result = validate_proposal(parse_proposal(raw(tp=126,evidence_ids=[b])), snapshot_only, p, now=1101,
                               previously_used_extension_ids=frozenset({a}))
    assert result.status == "invalid"


def test_same_version_of_syndicated_headline_cannot_extend_tp_twice():
    p=snapshot();base=dict(now=1100,decision=None,events=[],calendar=None,bars=[])
    ds=[build_dossier(p,**base,headlines=[{'at':at,'title':'Same market dispatch','source':src,'article_id':'a'*32}])
        for at,src in ((1060,'Original'),(1070,'Syndicator'))]
    first,second=[d.evidence[0].id for d in ds]
    assert validate_proposal(parse_proposal(raw(tp=125,evidence_ids=[second])),ds[1],p,now=1101,
                             previously_used_extension_ids=frozenset({first})).status=='invalid'
