from dataclasses import replace

import pytest

from ctb.cross_asset.quant import Rule, features, rows_for
from ctb.cross_asset.sessions import SessionCalendar

from test_quant import bars


def calendar(*rows):
    return SessionCalendar.parse({"version":1,"basis":"UTC","provenance":"fixture exchange schedule",
                                  "instruments":{s:[list(row) for row in rows] for s in ("aa", "bb", "cc")}})


def test_calendar_is_exactly_utc_and_cannot_join_across_a_break():
    c=calendar((0,3600),(7200,10800))
    assert c.decision_closes("bb",300,2,0,11000)==tuple(range(600,3001,300))+tuple(range(7800,10201,300))
    assert c.contains("bb", 8700, 9600, step=300)
    assert not c.contains("bb", 3300, 7500, step=300)
    assert not c.contains("bb", 8750, 9650, step=300)
    with pytest.raises(ValueError,match="overlap"):
        calendar((0,3600),(3000,5000))


def test_scheduled_coverage_counts_inputs_even_if_target_bar_is_absent():
    raw=bars([.001,-.002,.004,-.001]*20)
    target=raw[:32]+raw[33:]
    leader=raw.copy()
    leader[24]=replace(leader[24],ingested=leader[25].end+46)
    c=calendar((0,80*300))
    rule=Rule(("aa",),"bb",5,1,1)
    closes=c.decision_closes("bb",300,2,0,80*300+46)
    result={}
    rows=rows_for(features({"aa":leader,"bb":target},5),rule,observed=True,decision_delay=45,
                  outcome_stop=80*300+46,coverage=result,decision_closes=closes)
    assert result["target_decisions"] == 77
    assert result["missing_target_decisions"] == 1
    assert result["missing_or_late_inputs"] == 4  # late source and its next return; gap and next target return
    assert result["eligible_triggers"] == 73
    assert result["missing_target_paths"] == 2
    assert len(rows)==71


def test_fresh_quote_is_not_enough_when_the_forecast_crosses_market_close(tmp_path):
    from ctb.cross_asset.shadow import ShadowRunner
    from test_shadow import fixture

    store, _, spec = fixture(tmp_path)
    runner = ShadowRunner(store)
    assert runner.tick("market", 5, [spec], {"bb":9013}, now=9015,
                       calendar=calendar((0,9300)), require_calendar=True) == "MARKET_SCHEDULE_BLOCKED"
    assert not runner.predictions("market")
    assert runner.tick("market", 5, [spec], {"bb":9013}, now=9015,
                       calendar=calendar((0,12000)), require_calendar=True) == "SHADOW_FORECAST"


def test_immediate_reaction_diagnostic_is_directed_and_has_no_execution_contract():
    import random
    from ctb.cross_asset.lead_lag import timing_diagnostics

    r = random.Random(237)
    x=[r.gauss(0,.002) for _ in range(260)]
    y=[0]+[-v+r.gauss(0,.0001) for v in x[:-1]]
    target=bars(y)
    p=features({"aa":bars(x),"bb":target[:200]+target[201:]},5)
    data=timing_diagnostics(p,5,as_of=80_000)
    a,b=({row["reaction_bars"]:row for row in data if row["source"]==s} for s in ("aa","bb"))
    assert a[1]["correlation"] < -.97 and abs(b[1]["correlation"]) < .2
    assert a[1]["n"] == 256
    assert a[1]["scope"] == "DESCRIPTIVE_NOT_EXECUTABLE"
    assert a[-1]["correlation"] == pytest.approx(b[1]["correlation"])


def test_memory_uses_only_completed_nonoverlapping_earlier_research(tmp_path):
    import time
    from ctb.cross_asset.research import Journal, Protocol

    j=Journal(tmp_path/"research.sqlite3")
    signature=Rule(("aa",),"bb",5,1,1).signature
    def prior(key, start, stop):
        run=j.start(key,Protocol("demo",5,start,stop,("aa","bb","cc")))
        assert j.claim(run,"writer",now=int(time.time()))
        j.plan(run,"writer",{},[{"signature":signature}])
        j.record(run,"writer",signature,{"challenge":["NO_ROBUST_INCREMENTAL_SKILL"],"n":230},"REJECTED")
        j.finish(run,"writer","EXPERIMENT",{})
        j.release(run,"writer")
        return run
    before=prior("before",0,60_000)
    prior("overlap",50_000,120_000)
    prior("future",210_000,300_000)
    current=Protocol("demo",5,100_000,200_000,("aa","bb","cc"))
    assert j.prior_evidence(current)[signature] == {"count":1,"last_run":before,"last_decision":"REJECTED",
                                                    "last_stop":60_000,"challenge":["NO_ROBUST_INCREMENTAL_SKILL"]}


def test_economic_controls_are_frozen_in_plan_and_exclude_sources():
    import random
    from ctb.cross_asset.research import Protocol, _make_plans

    r=random.Random(38)
    x=[r.gauss(0,.002) for _ in range(1800)]
    y=[0,0]+x[:-2]
    panel=features({"aa":bars(x),"bb":bars(y),"cc":bars(x[::-1]),"dd":bars([r.gauss(0,.002) for _ in x])},5)
    p=Protocol("demo",5,0,1800*300+10,tuple(panel),budget=2,
               control_policy={"bb":[["dd","independent risk proxy declared before testing"]]})
    plans,_=_make_plans(panel,p,())
    plan=next(f for f in plans if f["rule"]["sources"]==["aa"] and f["rule"]["target"]=="bb")
    assert plan["controls"]==["dd"] and plan["control_basis"]=="DECLARED"
    assert plan["control_rationale"]=="independent risk proxy declared before testing"


def test_pooled_gain_cannot_revalidate_if_skill_has_reversed_in_later_half():
    import random
    from ctb.cross_asset.quant import Sample
    from ctb.cross_asset.validation import _verdict, score_models

    r=random.Random(82222)
    rows=[]
    for cell in range(160):
        for offset in range(8):
            t=(cell*64+3+offset*7)*60
            y=.0005 + (.00068 if cell<80 else -.000045) + r.gauss(0,.00048)
            rows.append(Sample(t,t+60,t+120,0.,0.,(0.,),True,y))
    frozen={"last_training_label":-300,"common":(0.,[],[],[]),"full":(.001,[],[],[])}
    proof=score_models("synthetic",frozen,rows,begin=0,end=160*64*60,step=60,seed=19)
    assert proof.skill > .1 and proof.p <= .05
    assert _verdict(proof,proof.p,proof.p) == "REJECTED"


def test_shadow_publication_is_signed_time_bound_and_cannot_roll_back(tmp_path):
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
    from ctb.cross_asset.research import Journal
    from ctb.cross_asset.release import sign_publication, read_publication

    journal=Journal(tmp_path/"runtime.sqlite3")
    key=Ed25519PrivateKey.generate()
    revoked={"schema":1,"market":"demo","issued_at":120,"expires_at":180,"rules":[]}
    original={**revoked,"issued_at":100}
    old=sign_publication(original,key)
    new=sign_publication(revoked,key)
    assert read_publication(old,key.public_key(),journal.store,"demo",now=130)==[]
    assert read_publication(new,key.public_key(),journal.store,"demo",now=130)==[]
    with pytest.raises(ValueError,match="rollback"):
        read_publication(old,key.public_key(),journal.store,"demo",now=131)
    with pytest.raises(ValueError,match="signature"):
        read_publication({**new,"body":{**new["body"],"issued_at":130}},key.public_key(),journal.store,"demo",now=134)
    with pytest.raises(ValueError,match="expired"):
        read_publication(new,key.public_key(),journal.store,"demo",now=180)


def test_fast_screen_matches_causal_rows_across_gaps_and_all_directions():
    import random
    from ctb.cross_asset.quant import screen
    from ctb.quant import correlation

    r=random.Random(599)
    raw=bars([r.gauss(0,.002) for _ in range(400)])
    delayed=raw[:90]+raw[91:230]+raw[233:]
    p=features({"aa":raw,"bb":delayed,"cc":raw[:-8]},5)
    for item in screen(p,5,lags=(1,3),horizons=(1,3)):
        rows=rows_for(p,Rule((item["source"],),item["target"],5,item["lag_bars"],item["horizon_bars"]))
        assert item["n"] == len(rows)
        assert item["correlation"] == pytest.approx(correlation([r.sources[0] for r in rows],[r.y for r in rows]))


def test_registry_marks_a_suspended_version_degraded_not_a_graph_edge(tmp_path):
    import time
    from ctb.cross_asset.research import Journal
    from ctb.cross_asset.runtime import Runtime
    from ctb.cross_asset.validation import EvidenceCheck, HoldoutVault

    now = int(time.time())
    store=Journal(tmp_path/"runtime.sqlite3")
    vault=HoldoutVault(tmp_path/"vault.sqlite3")
    rule=Rule(("aa",),"bb",5,1,1)
    seal=vault.seal("demo","run",now-2000,now-1000,[{"signature":rule.signature,"rule":rule.document()}],now=now-3000)
    vault.evaluate(seal,lambda *_:[EvidenceCheck(rule.signature,700,.1,[.001,.002],.01,40)],now=now-900)
    rt=Runtime(store,(),vault=vault.path,mode="SHADOW")
    rt.market="demo"
    assert rt.relationships()[0]["state"]=="VALIDATED"
    with store.store.connect() as db:
        db.execute("INSERT INTO shadow_suspensions VALUES (?,?,?,?,?)",("demo",rule.signature,seal,now,"SHADOW_LOSS_DEGRADATION"))
    rel,=rt.relationships()
    assert rel["state"]=="DEGRADED" and rel["reason"]=="SHADOW_LOSS_DEGRADATION" and not rel["active"]
