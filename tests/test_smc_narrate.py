import asyncio
import json

import pytest

from ctb.smc.narrate import NarrationUnavailable, SmcNarrator, cited_prices_ok

RESULT = {"id": "r1", "price": 3692.62, "entry": 3700.5, "stopLoss": 3710.0, "takeProfit1": 3680.0,
          "takeProfit2": 3670.25, "riskReward": 2.1, "confidence": 70, "decimals": 2,
          "setupName": "x", "headline": "x", "insights": [], "recommendationDetail": "x",
          "levels": [{"kind": "entry", "price": 3700.5}],
          "marketStatus": {"title": "t", "headline": "h", "detail": "d", "waitingFor": "w", "drawPrice": 3650.0}}
GOOD = {"setupName": "Sell retest", "headline": "Price 3,692.62 below entry 3700.50",
        "insights": ["a", "b"], "recommendationDetail": "SL 3710.00 about 70%",
        "marketStatus": {"title": "t", "headline": "h", "detail": "d", "waitingFor": "w"}}


class Content:
    def __init__(self, data):
        self.data = data

    async def iter_chunked(self, n):
        for i in range(0, len(self.data), n):
            yield self.data[i:i+n]


class Response:
    def __init__(self, status, payload, exc=None):
        self.status, self.exc = status, exc
        self.content = Content(json.dumps(payload).encode())

    async def __aenter__(self):
        if self.exc:
            raise self.exc
        return self

    async def __aexit__(self, *a):
        return False


class FakeSession:
    def __init__(self, status=200, payload=None, exc=None):
        self.calls, self.status, self.payload, self.exc = [], status, payload, exc

    def post(self, url, **kw):
        self.calls.append((url, kw))
        return Response(self.status, self.payload, self.exc)


def reply(texts, finish="stop"):
    return {"choices": [{"finish_reason": finish, "message": {"content": json.dumps(texts)}}]}


def run(session, key="k"):
    return asyncio.run(SmcNarrator(session, lambda: key).narrate(RESULT))


def test_valid_reply_returns_texts():
    assert run(FakeSession(payload=reply(GOOD))) == GOOD


def test_invented_price_rejected():
    bad = {**GOOD, "headline": "Target 3,700.00 next"}
    with pytest.raises(NarrationUnavailable) as e:
        run(FakeSession(payload=reply(bad)))
    assert e.value.reason == "invented_price"


def test_timeout_raises():
    with pytest.raises(NarrationUnavailable) as e:
        run(FakeSession(exc=asyncio.TimeoutError()))
    assert e.value.reason == "provider_timeout"


def test_missing_key_raises_without_http():
    s = FakeSession(payload=reply(GOOD))
    with pytest.raises(NarrationUnavailable) as e:
        run(s, key="")
    assert e.value.reason == "model_key_missing" and s.calls == []


def test_truncated_and_bad_status():
    with pytest.raises(NarrationUnavailable) as e:
        run(FakeSession(payload=reply(GOOD, "length")))
    assert e.value.reason == "provider_output_truncated"
    with pytest.raises(NarrationUnavailable) as e:
        run(FakeSession(status=429, payload={}))
    assert e.value.reason == "provider_rate_limited"


def test_request_body_uses_deepseek_flash_no_reasoning():
    s = FakeSession(payload=reply(GOOD))
    run(s)
    url, kw = s.calls[0]
    body = kw["json"]
    assert body["model"] == "deepseek/deepseek-v4.1-flash"
    assert body["reasoning"] == {"effort": "none"} and body["max_tokens"] == 900
    assert body["provider"]["max_price"] == {"prompt": .15, "completion": .70}
    assert body["response_format"]["json_schema"]["name"] == "smc_narration"
    assert body["response_format"]["json_schema"]["strict"] is True
    user = json.loads(body["messages"][1]["content"])
    assert "headline" not in user and "insights" not in user and "setupName" not in user
    assert "headline" not in user["marketStatus"] and user["marketStatus"]["drawPrice"] == 3650.0
    assert kw["headers"]["Authorization"] == "Bearer k"


def test_cited_prices_percent_and_small_numbers_exempt():
    t = {"headline": "RR 2 with 85% confidence, 3 targets, price 3,692.62 and 3692"}
    assert cited_prices_ok(t, RESULT)
    assert not cited_prices_ok({"headline": "1.07820"}, RESULT)
