import asyncio
from dataclasses import replace
import json

from aiohttp import web
from aiohttp.test_utils import TestServer
import aiohttp
import pytest

from ctb.cross_asset.proposer import DEFAULT_MODEL, ProposalClient, propose_for_run
from ctb.cross_asset.research import Journal, Protocol


def test_model_can_only_propose_allowlisted_rules_and_call_is_reserved_once(tmp_path):
    async def scenario():
        seen = []
        valid = {"schema_version": 1, "sources": ["aa"], "target": "bb", "minutes": 5, "lag_bars": 1,
                 "horizon_bars": 1, "conditions": []}

        async def handler(request):
            import json
            body = await request.json()
            seen.append(body)
            content = {"rules": [valid, {**valid, "status": "ACTIVE"}, {**valid, "sources": ["unknown"]}]}
            return web.json_response({"choices": [{"finish_reason": "stop",
                "message": {"content": json.dumps(content)}}], "usage": {"cost": .001}})

        app = web.Application()
        app.router.add_post("/v1/chat/completions", handler)
        p = Protocol("demo", 5, 0, 100000, ("aa", "bb"), budget=8)
        journal = Journal(tmp_path / "xa.sqlite3")
        key = journal.start("request", p)
        async with TestServer(app) as service, aiohttp.ClientSession() as session:
            model = ProposalClient(session, lambda: "fixture-not-a-secret", DEFAULT_MODEL,
                                   base=str(service.make_url("")).rstrip("/"))
            evidence = await propose_for_run(journal, key, p, {"aa": [], "bb": []}, model)
            assert list(evidence) == [valid]
            assert list(await propose_for_run(journal, key, p, {}, model)) == [valid]
        assert len(seen) == 1
        assert "tools" not in seen[0]
        assert "fixture-not-a-secret" not in str(seen) and "100000" not in str(seen)
    asyncio.run(scenario())


def test_pause_revokes_paid_response_but_does_not_make_it_retryable(tmp_path):
    async def scenario():
        class Client:
            configured = True
            model = DEFAULT_MODEL

            async def propose(self, _):
                started.set()
                await completed.wait()
                return [{"schema_version": 1, "sources": ["aa"], "target": "bb", "minutes": 5,
                         "lag_bars": 1, "horizon_bars": 1, "conditions": []}], .001

        started, completed = asyncio.Event(), asyncio.Event()
        p = Protocol("demo", 5, 0, 100000, ("aa", "bb"), budget=8)
        journal = Journal(tmp_path / "xa.sqlite3")
        key = journal.start("request", p)
        task = asyncio.create_task(propose_for_run(journal, key, p, {}, Client()))
        await started.wait()
        journal.command(key, "pause")
        journal.command(key, "resume")
        completed.set()
        assert not await task
        assert not await propose_for_run(journal, key, p, {}, Client())
    asyncio.run(scenario())


def test_unrepresentable_cost_does_not_discard_valid_model_document():
    async def scenario():
        async def handler(_):
            return web.json_response({"choices": [{"finish_reason": "stop", "message": {
                "content": '{"explanation":"Exemple"}'}}], "usage": {"cost": 10**400}})

        app = web.Application()
        app.router.add_post("/v1/chat/completions", handler)
        async with TestServer(app) as service, aiohttp.ClientSession() as session:
            client = ProposalClient(session, lambda: "fixture", DEFAULT_MODEL,
                                    base=str(service.make_url("")).rstrip("/"))
            assert await client.request_document({}, prompt="Explain", max_tokens=320) == ({"explanation": "Exemple"}, None)

    asyncio.run(scenario())


def test_archive_can_omit_the_daily_cap_without_repeating_a_proposal(tmp_path):
    from ctb.cross_asset.runtime import Runtime

    async def scenario():
        count = 0

        async def handler(request):
            nonlocal count
            doc = await request.json()
            assert doc["model"] == DEFAULT_MODEL
            count += 1
            return web.json_response({"choices":[{"finish_reason":"stop", "message":{
                "content":json.dumps({"rules":[{"schema_version":1,"sources":["aa"],"target":"bb",
                     "minutes":5,"lag_bars":1,"horizon_bars":1,"conditions":[]}]})}}]})

        journal = Journal(tmp_path / "budget.sqlite3")
        p = Protocol("archive-fixture", 5, 0, 100000, ("aa", "bb"), budget=8)
        app = web.Application()
        app.router.add_post("/v1/chat/completions", handler)
        async with TestServer(app) as service, aiohttp.ClientSession() as session:
            client = ProposalClient(session, lambda: "fixture", DEFAULT_MODEL,
                                    base=str(service.make_url("")).rstrip("/"))
            for i in range(3):
                protocol = replace(p, seed=i)
                run = journal.start(f"run-{i}", protocol)
                assert await propose_for_run(journal, run, protocol, {}, client)
                journal.command(run, "cancel")
            fourth = replace(p, seed=4)
            key = journal.start("run-4", fourth)
            assert not await propose_for_run(journal, key, fourth, {}, client)
            assert count == 3

            preview = Runtime(journal, (), proposal_daily_cap=None)
            preview.market = p.market
            await preview._work_once(client)
            assert journal.run(key)["stage"] == "EXPERIMENT"
            assert [plan["origin"] for plan in journal.plans(key)] == ["model-proposal"]
            assert count == 4
            assert not await propose_for_run(journal, key, fourth, {}, client, daily_cap=None)
            assert count == 4
            assert preview.overview()["research_model_daily_cap"] is None
            assert Runtime(journal, ()).overview()["research_model_daily_cap"] == 3

    asyncio.run(scenario())


def test_uncapped_proposals_cannot_run_on_automatic_cadence(tmp_path):
    from ctb.cross_asset.runtime import Runtime

    journal = Journal(tmp_path / "auto.sqlite3")
    with pytest.raises(ValueError, match="manual"):
        Runtime(journal, (), auto_days=7, proposal_daily_cap=None)
