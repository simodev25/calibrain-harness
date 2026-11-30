import asyncio
import json

from aiohttp import ClientSession, web
from aiohttp.test_utils import TestServer
import pytest

from ctb.supervisor.provider import OpenRouterSupervisorClient, SupervisorModel
from ctb.supervisor.worker import ModelUnavailable
from scripts.supervisor_benchmark import CANDIDATES, cases, compare_models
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


async def against_upstream(handler, check, models=MODELS):
    app = web.Application()
    app.router.add_post("/chat", handler)
    async with TestServer(app) as endpoint, ClientSession() as session:
        client = OpenRouterSupervisorClient(RoutedSession(session, endpoint), lambda: "fixture-secret", catalogue=models)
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
        assert "reasoning" not in body
        assert not any(k in body for k in ("tools", "models", "transforms"))
        return web.json_response(reply(json.dumps(raw())))

    async def check(client):
        with pytest.raises(ModelUnavailable, match="model_unavailable"):
            await client.analyze("other/model", {})
        result = await client.analyze("fixture/reasoning", {"position":{"symbol":"TEST"}})
        assert result.payload == raw() and result.attempts == 1 and result.cost_usd == .001
        assert len(received) == 1
    asyncio.run(against_upstream(handler, check))


def test_deepseek_reserves_its_economy_budget_for_the_visible_answer():
    model = SupervisorModel("deepseek/deepseek-v4.1-flash", "DeepSeek V4.1 Flash")
    async def handler(request):
        body = await request.json()
        # The real provider truncated even at low effort with a 6144-token ceiling.
        if body.get("reasoning", {}).get("effort") != "none" or body["max_tokens"] > 1500:
            return web.json_response(reply(None, finish="length"))
        return web.json_response(reply(json.dumps(raw())))

    async def check(client):
        result = await client.analyze(model.id, cases()[0].dossier.model_payload())
        assert result.payload == raw() and result.attempts == 1
    asyncio.run(against_upstream(handler, check, (model,)))


def test_truncated_paid_reply_keeps_diagnostic_cost_and_latency_without_retry():
    calls = []
    async def handler(request):
        calls.append(request.path)
        return web.json_response(reply(None, finish="length", reasoning="private reasoning"))

    async def check(client):
        report, = await compare_models(client, MODELS, cases()[:1])
        assert calls == ["/chat"] and report["valid"] == 0
        assert report["cases"][0].get("error_code") == "provider_output_truncated"
        assert report["known_cost_usd"] == .001 and report["median_latency_ms"] > 0
        assert "private reasoning" not in json.dumps(report)
    asyncio.run(against_upstream(handler, check))


@pytest.mark.parametrize("model_id,cap", [
    ("google/gemini-2.5-flash-lite", {"prompt": .10, "completion": .40}),
    ("deepseek/deepseek-v4.1-flash", {"prompt": .15, "completion": .70}),
])
def test_economy_candidates_reject_pricier_routes(model_id, cap):
    async def handler(request):
        routing = (await request.json())["provider"]
        assert routing["allow_fallbacks"] is False and routing["require_parameters"] is True
        return web.json_response(reply(json.dumps(raw())) if routing.get("max_price") == cap else {},
                                 status=200 if routing.get("max_price") == cap else 402)

    async def check(client):
        assert (await client.analyze(model_id, {})).attempts == 1
    asyncio.run(against_upstream(handler, check, CANDIDATES))


@pytest.mark.parametrize("status,body,reason", [
    (429, "secret in throttling response", "provider_rate_limited"),
    (503, "upstream diagnostic", "provider_unavailable"),
    (302, "", "provider_refused"),
    (200, "x"*100_000, "provider_response_too_large"),
    (200, "not json", "provider_invalid_response"),
    (200, reply("{bad}"), "provider_invalid_response"),
    (200, reply(json.dumps(raw()), refusal="no"), "provider_invalid_response"),
    (200, reply(json.dumps(raw()), tool_calls=[{}]), "provider_invalid_response"),
    (200, reply(json.dumps(raw()), finish="length"), "provider_output_truncated"),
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
        assert report["qualified"] is False
        assert report["known_cost_usd"] == pytest.approx(.012)
    asyncio.run(against_upstream(handler, check))


@pytest.mark.parametrize("side,sign", [("long", 1), ("short", -1)])
def test_adverse_benchmark_paths_show_giveback_at_the_executable_quote(side, sign):
    # A label is not evidence. Giveback must actually be visible to the model,
    # and prices must describe a still-open position, including on the short side.
    observed = {}
    for label in ("deteriorates", "fast reversal"):
        case = next(c for c in cases() if c.label == f"{side} {label}")
        payload = case.dossier.model_payload()
        p = payload['position']
        price = p['bid'] if sign == 1 else p['ask']
        bars = [e['data']['close'] for e in payload['evidence'] if e['type'] == 'bar']
        # MT5 bars are Bid; compare the short's exit with Ask, not Bid.
        marks = [v if sign == 1 else v + p['spread'] for v in bars] + [price]
        gains = [sign*(v-p['entry']) for v in marks]
        assert len(bars) >= 3 and gains[-3] > gains[-2] > gains[-1] > 0
        assert all(sign*(v-p['sl']) > 0 and sign*(p['tp']-v) > 0 for v in marks)
        observed[label] = (max(gains)-gains[-1])/max(gains)
        assert case.label not in json.dumps(payload)
    assert 0 < observed['deteriorates'] < observed['fast reversal']


@pytest.mark.parametrize("count,miss,qualified", [(12,None,True), (12,6,False), (11,None,False)])
def test_qualification_requires_full_suite_and_abstention_without_evidence(count, miss, qualified):
    fixtures = cases()[:count]
    async def handler(request):
        payload = json.loads((await request.json())["messages"][1]["content"])
        index = int(payload['position']['symbol'].split('-')[1])
        case = fixtures[index-1]
        action = 'hold' if miss == index else case.expected[0]
        sl = (105 if case.dossier.snapshot.side == 'long' else 103) if action == 'adjust' else None
        return web.json_response(reply(json.dumps(raw(action=action, sl=sl))))

    async def check(client):
        report, = await compare_models(client, MODELS, fixtures)
        assert report['valid'] == count
        assert report['qualified'] is qualified
    asyncio.run(against_upstream(handler, check))
