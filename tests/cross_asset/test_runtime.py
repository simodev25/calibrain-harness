import asyncio

from aiohttp import web
from aiohttp.test_utils import TestClient, TestServer

from ctb.cross_asset.research import Journal, Protocol
from ctb.cross_asset.runtime import Runtime, register_routes


def test_xasset_paid_opt_in_defaults_to_deepseek_without_changing_trading_model(tmp_path, monkeypatch):
    from ctb.config import Settings

    monkeypatch.setenv("CTB_XASSET_MODE", "RESEARCH")
    monkeypatch.delenv("CTB_XASSET_LLM_MODEL", raising=False)
    monkeypatch.delenv("CTB_XASSET_LLM_ENABLED", raising=False)
    settings = Settings(db_path=tmp_path / "live.sqlite3")
    before = settings.model_id
    assert Runtime.open(settings).model is None
    monkeypatch.setenv("CTB_XASSET_LLM_ENABLED", "1")
    assert Runtime.open(settings).model == "deepseek/deepseek-v4.1-flash"
    assert settings.model_id == before


def test_disabled_endpoint_never_opens_store_or_accepts_writes():
    async def scenario():
        app = web.Application()
        register_routes(app, lambda: None)
        async with TestClient(TestServer(app)) as client:
            response = await client.get("/api/cross-asset/v1/overview")
            assert response.status == 200 and (await response.json())["mode"] == "DISABLED"
            response = await client.post("/api/cross-asset/v1/research/runs", json={})
            assert response.status == 409
    asyncio.run(scenario())


def test_archive_research_form_records_the_configured_grid_without_extra_inputs(tmp_path):
    from ctb.cross_asset.data import DEFAULT_INSTRUMENTS
    from ctb.cross_asset.runtime import BASE

    async def scenario():
        rt = Runtime(Journal(tmp_path/"archive.sqlite3"),DEFAULT_INSTRUMENTS,allow_control=True,
                     research_grid="m5-extended-v1")
        rt.market = "archive-fixture"
        app = web.Application()
        register_routes(app,lambda:rt)
        async with TestClient(TestServer(app)) as cli:
            res = await cli.post(BASE+"/research/runs",json={"request_key":"expanded", "days":26, "budget":32})
            assert res.status==202
            key = (await res.json())["id"]
            assert rt.journal.run(key)["protocol"]["research_grid"]=="m5-extended-v1"

    asyncio.run(scenario())


def test_full_archive_and_days_use_public_archive_bounds_not_today(tmp_path, monkeypatch):
    import time
    from ctb.cross_asset.data import DEFAULT_INSTRUMENTS
    from ctb.cross_asset.runtime import BASE
    from test_quant import bars

    async def scenario():
        from dataclasses import replace
        day = 86400
        start = 45*day+60*300
        close = 70*day+180*300
        journal = Journal(tmp_path/"full-archive.sqlite3")
        fx = DEFAULT_INSTRUMENTS[:2]
        v, = bars([.01])
        for inst in fx:
            def shift(to):
                return replace(v,start=to,end=to+300,available=to+305,ingested=98*day)
            journal.store.ingest("fixture", inst, 5, [shift(start),shift(close-300),
                                                        replace(shift(101*day),ingested=102*day)])
            journal.store.ingest("other-market", inst, 5, [shift(day)])
        rt = Runtime(journal,fx,allow_control=True,research_grid="m5-extended-v1")
        rt.market = "fixture"
        rt.collection = {"status":"ARCHIVE_ONLY"}
        app = web.Application()
        register_routes(app,lambda:rt)
        async with TestClient(TestServer(app)) as cli:
            monkeypatch.setattr(time,"time",lambda:100*day)
            res = await (await cli.get(BASE+"/overview")).json()
            assert res["archive_research"] == {"first_start":start,"last_close":close,"full_available":True}

            async def launch(key, **scope):
                res = await cli.post(BASE+"/research/runs",json={"request_key":key,"budget":8,**scope})
                assert res.status==202, await res.text()
                return (await res.json())["id"]

            whole = await launch("full",scope="archive")
            long = await launch("days60",days=60)
            assert whole==long
            p=journal.run(whole)["protocol"]
            assert (p["start"],p["stop"]) == (start,close+6)
            short = await launch("days1",days=1)
            p=journal.run(short)["protocol"]
            assert (p["start"],p["stop"]) == (close+6-day,close+6)

            # Inject a historical blackout with the same storage constraint the
            # journal enforces. Its newest bar must not become an archive bound.
            with journal.store.connect() as db:
                db.execute("INSERT INTO research_embargo VALUES (?,?,?)",("fixture",close-300,close+300))
            revised = await (await cli.get(BASE+"/overview")).json()
            assert revised["archive_research"]["last_close"] == start+300
            with journal.store.connect() as db:
                db.execute("INSERT INTO research_embargo VALUES (?,?,?)",("fixture",start+600,close-600))
                inst = fx[0]
            journal.store.ingest("fixture",inst,5,[shift(close+day)])
            revised = await (await cli.get(BASE+"/overview")).json()
            assert not revised["archive_research"]["full_available"]
            refused = await cli.post(BASE+"/research/runs",json={"request_key":"reserved","budget":8,"scope":"archive"})
            assert refused.status==409
            rt.collection = {"status":"CONNECTED"}
            refused = await cli.post(BASE+"/research/runs",json={"request_key":"not-archive","budget":8,"scope":"archive"})
            assert refused.status==400

    asyncio.run(scenario())


def test_observation_only_api_has_no_signals_and_commands_require_loopback_origin(tmp_path):
    async def scenario():
        runtime = Runtime(Journal(tmp_path / "xa.sqlite3"), (), allow_control=True)
        run = runtime.journal.start("test", Protocol("demo", 5, 0, 480006, ("aa", "bb")))
        app = web.Application()
        register_routes(app, lambda: runtime)
        async with TestClient(TestServer(app)) as client:
            for name in ("relationships", "predictions"):
                response = await client.get("/api/cross-asset/v1/" + name)
                assert (await response.json())["items"] == []
            path = f"/api/cross-asset/v1/research/runs/{run}/pause"
            response = await client.post(path, json={}, headers={"Origin": "https://external.invalid"})
            assert response.status == 403
            response = await client.post(path, json={})
            assert (await response.json())["status"] == "PAUSED"
            assert runtime.journal.audit(run)[-1]["action"] == "pause"
    asyncio.run(scenario())


def test_collection_ticks_while_research_is_waiting_on_model(tmp_path):
    async def scenario():
        runtime = Runtime(Journal(tmp_path / "xa.sqlite3"), (), settings=object())
        entered, another_collection = asyncio.Event(), asyncio.Event()
        async def collect(_):
            if entered.is_set():
                another_collection.set()
            runtime.next_collect = 0  # elapsed cadence for test; do not wait a full M5 bar
        async def work(_):
            entered.set()
            await asyncio.Event().wait()  # simulated pending model response
        runtime._collect, runtime._work_once = collect, work
        runtime.start()
        try:
            await asyncio.wait_for(another_collection.wait(), 4)
        finally:
            await runtime.close()
    asyncio.run(scenario())


def test_archive_api_shows_discovery_coverage_before_experiments_only_on_proposals(tmp_path):
    from ctb.cross_asset.data import DEFAULT_INSTRUMENTS
    from ctb.cross_asset.proposer import DEFAULT_MODEL
    from ctb.cross_asset.quant import Rule
    from ctb.cross_asset.runtime import BASE
    from test_quant import bars

    async def scenario():
        instruments = DEFAULT_INSTRUMENTS[:3]
        symbols = tuple(i.instrument_id for i in instruments)
        rule = Rule(symbols[:2], symbols[2], 5, 1, 2)

        class FixtureModel:
            configured = True
            model = DEFAULT_MODEL

            async def propose(self, _context):
                return [rule.document()], None

        for label, local_controls in (("ARCHIVE_ONLY", True), ("CONNECTED", True), ("ARCHIVE_ONLY", False)):
            journal = Journal(tmp_path / f"{label}-{local_controls}.sqlite3")
            for inst in instruments:
                journal.store.ingest("fixture", inst, 5, bars([.001, -.002] * 160))
            proto = Protocol("fixture", 5, 0, 96_010, symbols, budget=8)
            run = journal.start("preview-test", proto)
            runtime = Runtime(journal, instruments, allow_control=local_controls)
            runtime.market = "fixture"
            runtime.collection = {"status": label}
            app = web.Application()
            register_routes(app, lambda: runtime)
            await runtime._work_once(FixtureModel())
            async with TestClient(TestServer(app)) as client:
                response = await client.get(f"{BASE}/research/runs/{run}")
                assert response.status == 200
                detail = await response.json()
            assert detail["run"]["stage"] == "EXPERIMENT" and not detail["experiments"]
            proposals = [h for h in detail["hypotheses"] if h["origin"] == "model-proposal"]
            assert len(proposals) == 1
            assert any(h["origin"] == "screen" for h in detail["hypotheses"])
            for h in detail["hypotheses"]:
                expected = label == "ARCHIVE_ONLY" and local_controls and h["origin"] == "model-proposal"
                assert ("discovery_coverage" in h) == expected

    asyncio.run(scenario())


def test_shadow_api_exposes_observed_forecast_without_an_order_or_probability(tmp_path):
    from test_shadow import fixture
    from ctb.cross_asset.shadow import ShadowRunner

    async def scenario():
        store, names, spec = fixture(tmp_path)
        runtime = Runtime(Journal(store.path), tuple(names.values()), mode="SHADOW")
        runtime.market = "market"
        ShadowRunner(store).tick("market", 5, [spec], {"bb": 9013}, now=9015)
        app = web.Application()
        register_routes(app, lambda: runtime)
        async with TestClient(TestServer(app)) as client:
            response = await client.get("/api/cross-asset/v1/predictions")
            item, = (await response.json())["items"]
            assert item["status"] == "PENDING" and item["calibrated_probability"] is None
            assert item["execution"] == "NONE"
            response = await client.get("/api/cross-asset/v1/performance")
            item, = (await response.json())["items"]
            assert item["issued"] == 1 and item["scored"] == 0
    asyncio.run(scenario())
def test_ablation_maturity_count_is_not_limited_by_display_groups(tmp_path):
    import asyncio
    from aiohttp import web
    from aiohttp.test_utils import TestClient, TestServer
    from ctb.cross_asset.research import Journal
    from ctb.cross_asset.runtime import BASE, Runtime, register_routes

    journal = Journal(tmp_path / "runtime.sqlite3")
    runtime = Runtime(journal, ())
    runtime.market = "fixture"
    with journal.store.connect() as db:
        for i in range(103):
            key = str(i)
            db.execute("INSERT INTO shadow_predictions VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
                       (key,"fixture",5,key,"ev",1,"bb",300,305,600,900,0.,0.))
            if i < 102:
                status = "SCORED" if i < 101 else "MISSING_PATH"
                db.execute("INSERT INTO shadow_outcomes VALUES (?,?,?,?)",
                           (key,945,status,0. if status == "SCORED" else None))

    async def fetch():
        app = web.Application()
        register_routes(app, lambda: runtime)
        async with TestClient(TestServer(app)) as cli:
            assert len((await (await cli.get(BASE+"/performance")).json())["items"]) == 100
            result = await (await cli.get(BASE+"/ablation")).json()
            assert result["status"] == "BLOCKED" and result["shadow_scored"] == 101

    asyncio.run(fetch())
