import asyncio

from ctb.backtest.provider import CallInput, JevProvider, Tariff
from ctb.kairos.client import KairosError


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
