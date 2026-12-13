"""Scientific and reliability regressions independently reproduced during the audit."""
import asyncio
from dataclasses import replace
import random

import pytest

from ctb.cross_asset.data import Bar, Instrument, collect
from ctb.cross_asset.quant import Condition, Rule, Sample, features, rows_for, walk_forward
from ctb.cross_asset.research import Journal, Protocol
from ctb.cross_asset.runtime import Runtime, next_collection
from ctb.cross_asset.shadow import ShadowRunner, ShadowSpec
from ctb.cross_asset.validation import score_models

from test_quant import bars


@pytest.mark.parametrize("conditional", [False, True])
def test_observed_design_never_uses_a_dependency_ingested_after_decision(conditional):
    base = bars([.001,-.002,.004,-.001]*25)
    leader = base.copy()
    t = leader[43].end
    # The current bar is timely, but either its predecessor or a z-score warmup bar is not.
    i = 39 if conditional else 42
    leader[i] = replace(leader[i], ingested=t+46)
    condition = (Condition("aa", "return_zscore", ">", -10),) if conditional else ()
    rule = Rule(("aa",), "bb", 5, 1, 1, condition)
    rows = rows_for(features({"aa":leader,"bb":base},5), rule, decision_delay=45, observed=True)
    stamps = {r.decision for r in rows}
    assert t+45 not in stamps
    assert t+300+45 in stamps


def test_two_ids_cannot_resolve_to_same_physical_symbol_across_imports(tmp_path):
    store = Journal(tmp_path/"audit.sqlite3").store
    store.ingest("mt5-demo", Instrument("aa", "forex", "USD", "EURUSD.pro", "CFD"), 5, [])
    with pytest.raises(ValueError, match="already mapped"):
        store.ingest("mt5-demo", Instrument("bb", "forex", "USD", "EURUSD.pro", "CFD"), 5, [])


def test_bad_candle_payload_does_not_interrupt_other_instruments(tmp_path):
    class Source:
        async def account(self):
            return {"mode":"demo", "read_only":True, "server":"demo", "account_id":"demo:fixture"}

        async def symbols(self):
            return [{"symbol":"AA"},{"symbol":"BB"},{"symbol":"CC"}]

        async def candles(self, name, *_):
            if name=="AA": return {"result":"malformed"}
            if name=="CC": return []
            return ["bad row", {"time":0,"close_time":300,"open":5.,"high":5.,"low":5.,"close":5.}]

    journal = Journal(tmp_path/"audit.sqlite3")
    universe = tuple(Instrument(s,"forex","USD",s.upper(),"CFD") for s in ("aa","bb","cc"))
    result = asyncio.run(collect(Source(),journal.store,universe,5,0,400,clock=lambda:405))
    stats=result["instruments"]
    assert stats["aa"]["status"]=="PARTIAL"
    assert stats["bb"]["inserted"]==1 and stats["bb"]["invalid"]==1
    assert stats["cc"]["status"]=="NO_DATA"


def test_actual_off_grid_h4_close_can_emit_a_shadow_forecast(tmp_path):
    store = Journal(tmp_path/"audit.sqlite3").store
    step=14400; offset=3600
    current = offset+30*step
    for s in ("aa","bb","cc"):
        vals=[]
        for ix,b in enumerate(bars([.001]*30)):
            begin=offset+ix*step
            vals.append(Bar(begin,begin+step,begin+step+5,begin+step+7,b.open,b.high,b.low,b.close))
        store.ingest("demo",Instrument(s,"forex","USD",s.upper(),"CFD"),240,vals)
    spec = ShadowSpec("fixture",1,current+5*step,Rule(("aa",),"bb",240,1,1),("cc",),{
        "common":(0.,[0.,0.],[1.,1.],[0.,0.]),"full":(0.,[0.,0.,0.],[1.,1.,1.],[0.,0.,2.])})
    engine=ShadowRunner(store)
    assert engine.tick("demo",240,[spec],{"bb":current+13},now=current+15)=="SHADOW_FORECAST"
    item,=engine.predictions("demo")
    assert item["bar_end"]==current and item["entry"]==current+step


def test_failure_of_one_campaign_does_not_block_the_next(tmp_path):
    async def scenario():
        journal=Journal(tmp_path/"audit.sqlite3")
        broken=journal.start("broken",Protocol("demo",1,0,2_000_000,("aa","bb")))
        good=journal.start("good",Protocol("demo",5,0,100_000,("aa","bb")))
        runtime=Runtime(journal,())
        runtime.market="demo"
        await runtime._work_once(None)
        assert journal.run(broken)["status"]=="FAILED"
        await runtime._work_once(None)
        assert journal.run(good)["stage"]=="EXPERIMENT"
    asyncio.run(scenario())


def test_affine_duplicate_source_does_not_improve_ridge_shrinkage():
    rng = random.Random(215)
    rows = []
    for i in range(2400):
        x, z = rng.gauss(0,.002), rng.gauss(0,.002)
        source = x+z
        t=300*i
        rows.append(Sample(t+5,t+300,t+605,x,z,(source,),True,source+rng.gauss(0,.00003)))
    result = walk_forward(rows,start=0,stop=2400*300+8,step=300)
    assert abs(result["mse_skill"]) < 1e-10


def test_persistent_equal_skill_null_is_not_independent_evidence():
    rng=random.Random(41027)
    score=[]
    for _ in range(24):
        u=rng.gauss(0,.00035)
        rows=[]
        for block in range(128):
            u=.97*u+(1-.97**2)**.5*rng.gauss(0,.00035)
            for i in range(8):
                t=(block*32+i*4+1)*60
                y=.0005+u+rng.gauss(0,.00003)
                rows.append(Sample(t,t+60,t+120,0.,0.,(0.,),True,y))
        frozen={"last_training_label":-1000,"common":(0.,[],[],[]),"full":(.001,[],[],[])}
        proof=score_models("null",frozen,rows,begin=0,end=128*32*60,step=60,seed=42)
        score.append(proof)
    assert sum(p.skill is not None and p.skill > .001 and p.p <= .05 and p.improvement_ci95[0]>0 for p in score) <= 2


def test_collector_wakes_at_native_h4_close_in_warsaw():
    import calendar
    t=calendar.timegm((2026,12,11,22,0,0))
    assert next_collection(t, 240, "Europe/Warsaw") == t + 3600 + 15
    summer=calendar.timegm((2026,7,10,17,0,0))
    assert next_collection(summer,240,"Europe/Warsaw")==summer+3600+15


def test_bad_xasset_startup_is_not_reported_as_disabled(tmp_path, monkeypatch):
    from unittest.mock import AsyncMock
    from aiohttp.test_utils import TestClient, TestServer
    from ctb.config import Settings
    from ctb.engine import Engine
    from ctb.server import make_app

    async def scenario():
        monkeypatch.setenv("CTB_XASSET_MODE", "RESEARCH")
        monkeypatch.setenv("CTB_XASSET_MINUTES", "2")
        e=Engine(Settings(db_path=tmp_path/"live.sqlite3",venue="mt5",symbols=["EURUSD.pro"]))
        e.start, e.stop=AsyncMock(),AsyncMock()
        async with TestClient(TestServer(make_app(e))) as client:
            info=await (await client.get("/api/cross-asset/v1/overview")).json()
            assert info["mode"] == "UNAVAILABLE" and info["signal_status"] == "STARTUP_FAILED"
            assert (await client.get("/api/health")).status == 200
    asyncio.run(scenario())


def test_explicit_llm_off_beats_override_and_no_vault_is_distinct(tmp_path, monkeypatch):
    from aiohttp import web
    from aiohttp.test_utils import TestClient, TestServer
    from ctb.config import Settings
    from ctb.cross_asset.runtime import register_routes

    async def scenario():
        monkeypatch.setenv("CTB_XASSET_MODE", "RESEARCH")
        monkeypatch.setenv("CTB_XASSET_LLM_MODEL", "deepseek/deepseek-v4.1-flash")
        monkeypatch.setenv("CTB_XASSET_LLM_ENABLED", "0")
        monkeypatch.delenv("CTB_XASSET_VALIDATION_VAULT", raising=False)
        rt=Runtime.open(Settings(db_path=tmp_path/"live.sqlite3"))
        assert rt.model is None
        app=web.Application(); register_routes(app,lambda:rt)
        async with TestClient(TestServer(app)) as cli:
            report=await (await cli.get("/api/cross-asset/v1/relationships")).json()
            assert report=={"items":[],"status":"REGISTRY_NOT_CONFIGURED"}
    asyncio.run(scenario())


def test_validation_counts_missing_future_labels_without_filling_the_gap():
    base=bars([.001,-.002,.004,-.001]*25)
    target=base[:55]+base[56:]
    window=base[54].end+45
    p=features({"aa":base,"bb":target},5)
    coverage={}
    rows=rows_for(p,Rule(("aa",),"bb",5,1,1),observed=True,decision_delay=45,
                  outcome_stop=base[-1].ingested+1,coverage=coverage)
    assert window not in {q.decision for q in rows}
    assert coverage["missing_target_paths"]==2
    assert coverage["fitting_paths"]+coverage["missing_target_paths"]==coverage["eligible_triggers"]


def test_observed_labels_arriving_at_holdout_end_are_not_scored():
    base=bars([.001,-.002,.004,-.001]*25)
    panel=features({"aa":base,"bb":base},5)
    coverage={}
    samples=rows_for(panel,Rule(("aa",),"bb",5,1,1),observed=True,decision_delay=45,
                     outcome_stop=base[-1].ingested,coverage=coverage)
    assert coverage["missing_target_paths"] == 1
    assert samples[-1].label_end < base[-1].ingested
