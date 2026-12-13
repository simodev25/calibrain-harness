import asyncio
import json

from aiohttp import web
from aiohttp.test_utils import TestClient, TestServer

from ctb.cross_asset.data import Bar, DEFAULT_INSTRUMENTS
from ctb.cross_asset.research import Journal


MARKET = "archive-fixture"
FX = DEFAULT_INSTRUMENTS[:2]


def add_bar(journal, index, close=1.0, inst=FX[0]):
    end = index * 300
    # Archived bars were received later; the replay uses modeled availability.
    journal.store.ingest(MARKET, inst, 5, [Bar(end-300, end, end+5, end+900, close, close, close, close)])


def test_step_cannot_change_when_a_future_bar_is_added(tmp_path):
    from ctb.cross_asset.replay import ReplayArchive, explanation_context

    j = Journal(tmp_path / "archive.sqlite3")
    add_bar(j, 1)
    replay = ReplayArchive(j, MARKET, FX)
    before = replay.snapshot(FX[0].instrument_id, 300)
    context = explanation_context(before)
    add_bar(j, 2, 2.0)
    assert replay.snapshot(FX[0].instrument_id, 300) == before
    assert explanation_context(replay.snapshot(FX[0].instrument_id, 300)) == context
    assert [b["end"] for b in before["bars"]] == [300]
    assert before["as_of"] == 305
    assert before["facts"][0]["status"] == "INSUFFICIENT_HISTORY"
    assert replay.bounds()["symbols"][0] == {"id": FX[0].instrument_id, "symbol": "EURUSD.pro", "first": 300, "last": 600}


def test_embargo_is_excluded_and_a_hole_is_not_a_neutral_bar(tmp_path):
    from ctb.cross_asset.replay import ReplayArchive

    j = Journal(tmp_path / "archive.sqlite3")
    for i in (1, 2, 4, 5):
        add_bar(j, i)
    with j.store.connect() as db:
        db.execute("INSERT INTO research_embargo VALUES (?,?,?)", (MARKET, 301, 601))
    replay = ReplayArchive(j, MARKET, FX)
    reserved = replay.snapshot(FX[0].instrument_id, 600)
    assert [b["end"] for b in reserved["bars"]] == [300]
    assert reserved["facts"][0]["status"] == "NO_BAR"
    step = replay.snapshot(FX[0].instrument_id, 900)
    assert [b["end"] for b in step["bars"]] == [300]
    assert step["facts"][0]["status"] == "NO_BAR"
    assert replay.snapshot(FX[0].instrument_id, 1200)["facts"][0]["change_pct"] is None


def test_replay_marks_an_observed_shock_without_an_order(tmp_path):
    from ctb.cross_asset.replay import ReplayArchive

    j = Journal(tmp_path / "archive.sqlite3")
    close = 1.0
    for i in range(1, 27):
        close *= 1.0002 if i % 2 else 0.9998
        add_bar(j, i, close)
    add_bar(j, 27, close * 1.01)
    replay = ReplayArchive(j, MARKET, FX)
    assert replay.snapshot(FX[0].instrument_id, 7800)["facts"][0]["status"] == "OBSERVED"
    shock = replay.snapshot(FX[0].instrument_id, 8100)
    assert shock["facts"][0]["status"] == "SHOCK"
    assert shock["facts"][0]["change_pct"] > 0.99
    assert shock["policy"] == "NOT_QUALIFIED"


def test_explicit_model_call_is_bounded_cached_and_not_issued_by_get(tmp_path):
    from ctb.cross_asset.replay import REPLAY_PATH, ReplayArchive, register_replay

    async def scenario():
        seen = []
        key = "fixture-key"
        started = asyncio.Event()
        release = asyncio.Event()

        async def model(req):
            seen.append(await req.json())
            started.set()
            await release.wait()
            return web.json_response({"choices": [{"finish_reason": "stop", "message": {
                "content": json.dumps({"explanation": "La bougie seule ne suffit pas."})}}], "usage": {"cost": .00001}})

        provider = web.Application()
        provider.router.add_post("/v1/chat/completions", model)
        j = Journal(tmp_path / "archive.sqlite3")
        add_bar(j, 2, 1.0)
        add_bar(j, 3, 987654.0)
        archive = ReplayArchive(j, MARKET, FX)
        app = web.Application()
        async with TestServer(provider) as service:
            register_replay(app, archive, lambda: key, base=str(service.make_url("")).rstrip("/"))
            async with TestClient(TestServer(app)) as cli:
                origin = str(cli.make_url("")).rstrip("/")
                body = {"symbol": FX[0].instrument_id, "at": 600}
                assert (await cli.get(REPLAY_PATH + "/step", params=body)).status == 200
                assert not seen
                assert (await cli.post(REPLAY_PATH + "/explain", json=body, headers={"Origin": "http://external.test"})).status == 403
                assert not seen
                requested = asyncio.create_task(cli.post(REPLAY_PATH + "/explain", json=body, headers={"Origin": origin}))
                await asyncio.wait_for(started.wait(), 2)
                duplicate = await cli.post(REPLAY_PATH + "/explain", json=body, headers={"Origin": origin})
                assert (await duplicate.json())["status"] == "PENDING"
                release.set()
                original = await (await requested).json()
                key = ""
                cached = await (await cli.post(REPLAY_PATH + "/explain", json=body, headers={"Origin": origin})).json()
                assert original == cached == {"status": "EXPLAINED", "text": "La bougie seule ne suffit pas.", "cost_usd": .00001}
                new_step = await cli.post(REPLAY_PATH + "/explain", json={**body, "at": 900}, headers={"Origin": origin})
                assert await new_step.json() == {"status": "NOT_CONFIGURED"}
        sent, = seen
        assert sent["model"] == "deepseek/deepseek-v4.1-flash" and sent["max_tokens"] == 320 and "tools" not in sent
        assert "987654" not in json.dumps(sent) and MARKET not in json.dumps(sent)

    asyncio.run(scenario())
