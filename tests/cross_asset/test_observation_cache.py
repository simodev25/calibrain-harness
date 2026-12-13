import asyncio

from ctb.cross_asset.data import Instrument
from ctb.cross_asset.research import Journal
from ctb.cross_asset.runtime import Runtime

from test_quant import bars


def test_identical_observation_requests_share_work_without_blocking_the_next_refresh(tmp_path,monkeypatch):
    import ctb.cross_asset.runtime as runtime_module

    async def scenario():
        j=Journal(tmp_path/"observation.sqlite3")
        universe=(Instrument("aa","forex","USD","AA","CFD"),Instrument("bb","forex","USD","BB","CFD"))
        for inst in universe:
            j.store.ingest("fixture",inst,5,bars([.001,-.002]*100))
        r=Runtime(j,universe)
        actual=runtime_module.observation
        calls=[]
        def spy(*args,**kw):
            calls.append(kw)
            return actual(*args,**kw)
        monkeypatch.setattr(runtime_module,"observation",spy)
        args=dict(market="fixture",minutes=5,window=160,method="pearson",now=60060)
        data=await asyncio.gather(*(r.observation_snapshot(**args) for _ in range(8)))
        assert len(calls)==1
        assert all(x==data[0] for x in data) and len(data[0]["quality"])==2
        await r.observation_snapshot(**{**args,"now":60066})
        assert len(calls)==2
    asyncio.run(scenario())


def test_dashboard_only_computes_timing_when_requested_and_shares_the_same_panel(tmp_path, monkeypatch):
    import ctb.cross_asset.runtime as runtime_module

    async def scenario():
        journal = Journal(tmp_path / "radar.sqlite3")
        universe = tuple(Instrument(s, "forex", "USD", s.upper(), "CFD") for s in ("aa", "bb"))
        for inst in universe:
            journal.store.ingest("fixture", inst, 5, bars([.001,-.002]*100))
        runtime = Runtime(journal, universe)
        observe, timing = runtime_module.observation, runtime_module.timing_diagnostics
        calls = {"observe":0, "timing":0}

        def record(kind, fn):
            def run(*args, **kwargs):
                calls[kind] += 1
                return fn(*args, **kwargs)
            return run

        monkeypatch.setattr(runtime_module, "observation", record("observe", observe))
        monkeypatch.setattr(runtime_module, "timing_diagnostics", record("timing", timing))
        options = dict(market="fixture", minutes=5, window=80, method="pearson", now=60010)
        before = await runtime.observation_snapshot(**options)
        assert "timing" not in before and calls == {"observe":1,"timing":0}
        expected = observe(journal, "fixture", universe, 5, 60010, window=80, include_timing=True)["timing"]
        calls["timing"] = 0
        results = await asyncio.gather(*(runtime.observation_snapshot(**options, include_timing=True) for _ in range(3)))
        assert all(x["timing"] == expected for x in results)
        assert calls == {"observe":1,"timing":1}
        assert "timing" not in await runtime.observation_snapshot(**options)
        await runtime.close()

    asyncio.run(scenario())


def test_radar_mirrors_the_same_pairs_without_recomputing_or_flipping_direction(monkeypatch):
    import random
    import ctb.cross_asset.lead_lag as radar
    from ctb.cross_asset.quant import features

    rng = random.Random(85)
    a = [rng.gauss(0,.002) for _ in range(80)]
    panel = features({"aa":bars(a), "bb":bars([0.]+[-x for x in a[:-1]])[5:]}, 5)
    corr = radar.correlation
    calls = []

    def counted(left, right):
        calls.append(len(left))
        return corr(left,right)

    monkeypatch.setattr(radar, "correlation", counted)
    rows = radar.timing_diagnostics(panel,5,as_of=24010)
    pairs = {(r["source"],r["target"],r["reaction_bars"]):r for r in rows}
    assert len(rows)==6 and len(calls)==3
    forward, reverse = pairs["aa","bb",1],pairs["bb","aa",-1]
    assert forward["n"] == reverse["n"] == 74
    assert forward["correlation"] < -.999999 and forward["correlation"] == reverse["correlation"]
    assert abs(pairs["aa","bb",-1]["correlation"]) < .3
