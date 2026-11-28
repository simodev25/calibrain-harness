import asyncio
import json

from aiohttp import ClientSession, web
from aiohttp.test_utils import TestServer
import pytest

from ctb.supervisor.provider import OpenRouterSupervisorClient, SupervisorModel
from ctb.supervisor.worker import ModelUnavailable
from scripts.supervisor_benchmark import cases, compare_models
from test_supervisor_contract import raw

MODELS = (SupervisorModel("fixture/reasoning", "Fixture reasoning"),)


class RoutedSession:
    """Real HTTP serialization/streaming, with a loopback-only upstream."""
    def __init__(self, session, server):
        self.session, self.server = session, server

    def post(self, url, **kwargs):
        assert url == "https://openrouter.ai/api/v1/chat/completions"
        assert kwargs["allow_redirects"] is False
        return self.session.post(self.server.make_url("/chat"), **kwargs)


def reply(content, *, finish="stop", **extra):
    return {"choices":[{"finish_reason":finish, "message":{"content":content, **extra}}],
            "usage":{"cost":.001}}


async def against_upstream(handler, check):
    app = web.Application()
    app.router.add_post("/chat", handler)
    async with TestServer(app) as endpoint, ClientSession() as session:
        client = OpenRouterSupervisorClient(RoutedSession(session, endpoint), lambda: "fixture-secret", catalogue=MODELS)
        await check(client)


def test_provider_uses_only_approved_model_with_strict_schema():
    received = []

    async def handler(request):
        assert request.headers["Authorization"] == "Bearer fixture-secret"
        body = await request.json()
        received.append(body)
        assert body["model"] == "fixture/reasoning" and "fixture-secret" not in str(body)
        assert body["provider"] == {"require_parameters":True, "allow_fallbacks":False}
        assert body["response_format"]["json_schema"]["strict"] is True
        assert body["response_format"]["json_schema"]["schema"]["additionalProperties"] is False
        assert body["max_tokens"] == 1500
        assert not any(k in body for k in ("tools", "models", "transforms"))
        return web.json_response(reply(json.dumps(raw())))

    async def check(client):
        with pytest.raises(ModelUnavailable, match="model_unavailable"):
            await client.analyze("other/model", {})
        result = await client.analyze("fixture/reasoning", {"position":{"symbol":"TEST"}})
        assert result.payload == raw() and result.attempts == 1 and result.cost_usd == .001
        assert len(received) == 1
    asyncio.run(against_upstream(handler, check))


@pytest.mark.parametrize("status,body,reason", [
    (429, "secret in throttling response", "provider_rate_limited"),
    (503, "upstream diagnostic", "provider_unavailable"),
    (302, "", "provider_refused"),
    (200, "x"*100_000, "provider_response_too_large"),
    (200, "not json", "provider_invalid_response"),
    (200, reply("{bad}"), "provider_invalid_response"),
    (200, reply(json.dumps(raw()), refusal="no"), "provider_invalid_response"),
    (200, reply(json.dumps(raw()), tool_calls=[{}]), "provider_invalid_response"),
    (200, reply(json.dumps(raw()), finish="length"), "provider_invalid_response"),
    (200, None, "provider_timeout"),
])
def test_provider_refuses_errors_oversized_or_incomplete_outputs(status, body, reason):
    count = 0

    async def handler(request):
        nonlocal count
        count += 1
        if body is None:
            await asyncio.sleep(.05)
        return web.json_response(body, status=status) if isinstance(body, dict) else web.Response(
            text=body or "", status=status, headers={"Location":"/unexpected"} if status == 302 else None)

    async def check(client):
        client.timeout_s = .01 if body is None else 2
        with pytest.raises(ModelUnavailable, match=f"^{reason}$"):
            await client.analyze("fixture/reasoning", {})
        assert count == 1
    asyncio.run(against_upstream(handler, check))


def test_benchmark_uses_only_synthetic_dossiers_and_reports_validity_and_cost():
    async def handler(request):
        body = await request.json()
        compact = json.loads(body["messages"][1]["content"])
        assert compact["position"]["symbol"].startswith("SYNTH")
        return web.json_response(reply(json.dumps(raw(action="hold", sl=None))))

    async def check(client):
        fixtures = cases()
        assert len(fixtures) == 12 and {x.dossier.snapshot.side for x in fixtures} == {"long", "short"}
        report = (await compare_models(client, MODELS, fixtures))[0]
        assert report["valid"] == 12 and report["calls"] == 12
        assert 0 < report["useful"] < 12
        assert report["known_cost_usd"] == pytest.approx(.012)
    asyncio.run(against_upstream(handler, check))
