import asyncio
import json

from aiohttp import web
from aiohttp.test_utils import TestClient, TestServer

from ctb.backtest.provider import CallInput, JevProvider, Tariff
from ctb.backtest.runtime import configured_tariff
from ctb.kairos.client import KairosError, SystemOneClient
from ctb.models import get


def test_a_transport_timeout_is_one_uncertain_paid_attempt():
    class Client:
        model = "typesafe/jev-1.14"
        configured = True
        max_retries = 0

        def __init__(self):
            self.sends = []

        async def ask(self, state, questions):
            self.sends.append((state, questions))
            raise KairosError("transport", "details not for the journal")

    client = Client()
    provider = JevProvider(client, Tariff(client.model, 80, "fixture"))
    result = asyncio.run(provider.ask(CallInput({"price": 1}, {"test": {}})))
    assert (result.status, result.charge_microusd, result.error) == ("error", None, "transport")
    assert len(client.sends) == 1


def test_documented_systemone_price_is_bounded_at_the_provider(monkeypatch):
    for k in ("CTB_BACKTEST_TARIFF_MODEL", "CTB_BACKTEST_TARIFF_EVIDENCE", "CTB_BACKTEST_MAX_CALL_MICROUSD"):
        monkeypatch.delenv(k, raising=False)
    monkeypatch.setenv("OPENROUTER_API_KEY", "fixture")
    tariff = configured_tariff("typesafe/jev-1.14")
    assert tariff.max_microusd == 11011
    expected = {"prompt": "0.042", "completion": "0", "request": "0", "image": "0", "audio": "0"}

    async def run():
        async def handler(req):
            body = json.loads(await req.text())
            assert body["provider"]["max_price"] == expected
            assert body["provider"]["allow_fallbacks"] is False
            return web.json_response({"answers": {}, "usage": {"cost": .000000042}})
        app = web.Application()
        app.router.add_post("/v1/systemone", handler)
        async with TestClient(TestServer(app)) as c:
            client = SystemOneClient(get(tariff.model), c.session, max_retries=0,
                                     provider_preferences=tariff.provider_preferences)
            client.url = str(c.make_url("/v1/systemone"))
            provider = JevProvider(client, tariff)
            out = await provider.ask(CallInput({"price": 1}, {"test": {}}))
            assert out.charge_microusd == 1
    asyncio.run(run())
