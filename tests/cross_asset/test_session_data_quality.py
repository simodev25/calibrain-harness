from dataclasses import replace
from datetime import datetime, timezone

import pytest

from ctb.broker.mt5_clock import BrokerClock, ClockConversionError
from ctb.cross_asset.data import Instrument, MarketData
from ctb.cross_asset.sessions import SessionCalendar

from test_quant import bars


def test_holiday_differs_from_missing_expected_bar():
    c=SessionCalendar.parse({"version":1,"basis":"UTC","provenance":"Synthetic fixture with explicit closed interval",
                             "instruments":{"bb":[[0,1200],[2400,3600]]}})
    out=c.bar_quality("bb",step=300,begin=0,stop=3600,observed=((300,305),(900,960),(2700,2702),(3000,3001)),max_lag=45)
    assert out == {"expected_bars":8,"closed_bars":4,"on_time_bars":3,"late_bars":1,"missing_bars":4,
                   "unexpected_bars":0}


def test_dst_fold_does_not_invent_an_interval():
    clock=BrokerClock("Europe/Warsaw","fixture")
    raw=int(datetime(2026,10,25,2,30,tzinfo=timezone.utc).timestamp())
    with pytest.raises(ClockConversionError,match="ambiguous"):
        clock.to_utc(raw)


def test_provider_revision_does_not_backdate_availability(tmp_path):
    store=MarketData(tmp_path/"journal.sqlite3")
    first=replace(bars([.02])[0],ingested=320)
    revision=replace(first,close=first.close*.99,ingested=900)
    inst=Instrument("aa","forex","USD","AA","CFD")
    assert store.ingest("demo",inst,5,[first])==1
    with pytest.raises(ValueError,match="revision"):
        store.ingest("demo",inst,5,[revision])
    assert store.bars("demo","aa",5,0,319,observed=True)==[]
    assert store.bars("demo","aa",5,0,950,observed=True)==[first]


def test_planned_input_warmup_and_other_instrument_closure_are_not_data_gaps():
    from ctb.cross_asset.quant import Condition, Rule
    from ctb.cross_asset.validation import _planned_closes

    c=SessionCalendar.parse({"version":1,"basis":"UTC","provenance":"Synthetic staggered hours",
        "instruments":{"aa":[[0,12000]],"bb":[[0,12000]],"cc":[[600,6000],[8100,12000]]}})
    rule=Rule(("aa",),"bb",5,1,1,(Condition("aa","return_zscore",">",1.5),))
    stamps=_planned_closes(c,rule,("cc",),0,12000)
    assert stamps[0]==8700
    assert stamps[-1]==11400


def test_runtime_status_never_calls_a_configured_but_unreadable_calendar_verified(tmp_path):
    import asyncio
    from ctb.cross_asset.research import Journal
    from ctb.cross_asset.runtime import Runtime

    p=tmp_path/"missing-calendar.json"
    runtime=Runtime(Journal(tmp_path/"quality.sqlite3"),(),mode="SHADOW",shadow_calendar=p)
    runtime.market="test"
    runtime.collection={"instruments":{}}
    assert runtime.overview()["calendar_status"]=="CONFIGURED_NOT_READ"
    asyncio.run(runtime._shadow_step())
    assert runtime.overview()["calendar_status"]=="INVALID_OR_UNREADABLE"


def test_uncovered_quarter_blocks_holdout_before_any_embargo(tmp_path):
    import random
    import time
    from ctb.cross_asset.research import Agent, Journal, Protocol
    from ctb.cross_asset.validation import HoldoutVault, seal_campaign

    n=2500; rng=random.Random(1)
    leader=[rng.gauss(0,.002) for _ in range(n)]
    sample={"aa":bars(leader),"bb":bars([0.,0.]+leader[:-2]),"cc":bars([rng.gauss(0,.002) for _ in leader])}
    j=Journal(tmp_path/"market.sqlite3")
    spec=Protocol("demo",5,0,n*300+8,tuple(sample),budget=1,
                  control_policy={"bb":[["cc","Control chosen before observing this synthetic market"]]})
    for s,values in sample.items():
        j.store.ingest("demo",Instrument(s,"forex","USD",s.upper(),"CFD"),5,values)
    run=j.start("fixture",spec)
    for _ in range(3):
        Agent(j).advance(run,sample)
    assert j.experiments(run)[0]["decision"]=="CANDIDATE"
    start=int(time.time())+600; stop=start+960_000
    limited=SessionCalendar.parse({"version":1,"basis":"UTC","provenance":"Synthetic partial coverage",
        "instruments":{s:[[start,start+240_000],[start+480_000,stop]] for s in sample}})
    vault=HoldoutVault(tmp_path/"vault.sqlite3")
    with pytest.raises(ValueError,match="every quarter"):
        seal_campaign(vault,j.path,run,start,stop,calendar=limited)
    with j.store.connect() as db:
        assert db.execute("SELECT count(*) FROM research_embargo").fetchone()[0]==0
