import asyncio
import json

import pytest

from ctb.smc.narrate import INSTRUCTIONS, SCHEMA, NarrationUnavailable, SmcNarrator, cited_prices_ok

RESULT = {"id": "r1", "price": 3692.62, "entry": 3700.5, "stopLoss": 3710.0, "takeProfit1": 3680.0,
          "takeProfit2": 3670.25, "riskReward": 2.1, "confidence": 70, "decimals": 2,
          "setupName": "x", "headline": "x", "insights": [], "recommendationDetail": "x",
          "levels": [{"kind": "entry", "price": 3700.5}],
          "marketStatus": {"title": "t", "headline": "h", "detail": "d", "waitingFor": "w", "drawPrice": 3650.0}}
GOOD = {"setupName": "Sell retest", "headline": "Price 3,692.62 below entry 3700.50",
        "insights": ["Sellers defend the zone", "Liquidity rests below"],
        "recommendationDetail": "SL 3710.00 about 70%",
        "marketStatus": {"title": "Watching sellers", "headline": "Zone is holding",
                         "detail": "Price sits under the zone", "waitingFor": "A retest of the zone"}}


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


def test_invented_price_drops_only_that_field():
    bad = {**GOOD, "headline": "Target 3,700.00 next"}
    out = run(FakeSession(payload=reply(bad)))
    assert "headline" not in out and out["setupName"] == GOOD["setupName"]
    assert out["marketStatus"] == GOOD["marketStatus"]


@pytest.mark.parametrize("text", ["", "   ", "stage awaiting_retrace now", "See the JSON",
                                  "The Engine says wait"])
def test_bad_text_falls_back_per_field(text):
    bad = {**GOOD, "headline": text, "insights": [text, "Liquidity rests below"],
           "marketStatus": {**GOOD["marketStatus"], "detail": text}}
    out = run(FakeSession(payload=reply(bad)))
    assert "headline" not in out and out["setupName"] == GOOD["setupName"]
    assert out["insights"] == ["Liquidity rests below"]
    assert "detail" not in out["marketStatus"] and out["marketStatus"]["title"] == "Watching sellers"


def test_all_fields_rejected_raises():
    bad = {k: "x_y" for k in ("setupName", "headline", "recommendationDetail")}
    bad.update(insights=["x_y"], marketStatus={k: "x_y" for k in GOOD["marketStatus"]})
    with pytest.raises(NarrationUnavailable) as e:
        run(FakeSession(payload=reply(bad)))
    assert e.value.reason == "rejected_text"


def test_schema_min_lengths_and_insight_bounds():
    p = SCHEMA["properties"]
    assert p["headline"]["minLength"] == 3 and p["marketStatus"]["properties"]["title"]["minLength"] == 3
    assert (p["insights"]["minItems"], p["insights"]["maxItems"]) == (1, 3)
    assert p["insights"]["items"]["minLength"] == 3


def test_prompt_sets_voice_and_field_rules():
    for phrase in ("trader", "snake_case", "Title Case", "3-6 words", "wait for", "Bearish FVG Retracement"):
        assert phrase in INSTRUCTIONS, phrase


def test_context_replaces_enum_tokens_with_labels():
    import re
    res = {**RESULT, "htfBias": "bearish", "trend": "sideways", "recommendation": "wait_for_retracement",
           "verdictLabel": "WAIT", "headlineFrom": "engine", "drawnWait": "withheld",
           "zones": [{"type": "fvg", "bias": "bear", "top": 3700.5, "bottom": 3690.0}],
           "liquidityTargets": [{"price": 3650.0, "state": "untapped", "label": "SSL"}],
           "markers": [{"kind": "mss", "bias": "bull", "price": 3700.5}],
           "marketStatus": {**RESULT["marketStatus"], "stage": "awaiting_retrace", "htf": "bearish",
                            "headlineFrom": "engine"}}
    s = FakeSession(payload=reply(GOOD))
    asyncio.run(SmcNarrator(s, lambda: "k").narrate(res))
    user = s.calls[0][1]["json"]["messages"][1]["content"]
    assert not re.search(r"\b[a-z]+_[a-z_]+\b", user)
    assert "engine" not in user.lower()
    for raw in ('"fvg"', '"bear"', '"bearish"', '"mss"', '"WAIT"', '"sideways"'):
        assert raw not in user, raw
    ctx = json.loads(user)
    assert ctx["zones"][0]["type"] == "Fair Value Gap" and ctx["htfBias"] == "Bearish"
    assert ctx["marketStatus"]["stage"] == "Waiting for a retracement into the zone"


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
    t = {"headline": "RR 2 with 85% confidence, 3 targets, price 3,692.62"}
    assert cited_prices_ok(t, RESULT)
    assert not cited_prices_ok({"headline": "1.07820"}, RESULT)


@pytest.mark.parametrize("text", ["Watch 3692", "Stop 3693", "Target 79", "Entry 1", "At 78.9", "Stop at 70"])
def test_reject_rounded_and_unrelated_levels(text):
    assert not cited_prices_ok(text, RESULT)


def test_price_guard_uses_instrument_precision():
    eur = {"decimals": 5, "entry": 1.0782, "stopLoss": 1.0801}
    assert not cited_prices_ok({"h": "Entry near 1.1"}, eur)
    assert not cited_prices_ok({"h": "Entry near 1.078"}, eur)
    assert cited_prices_ok({"h": "Entry 1.07820, stop 1.0801"}, eur)
    jpy = {"decimals": 3, "entry": 150.123, "stopLoss": 150.5}
    assert not cited_prices_ok({"h": "Watch 157"}, jpy)
    assert not cited_prices_ok({"h": "Watch 150.1"}, jpy)
    assert cited_prices_ok({"h": "TP1 and TP2 on the 15m and H4, entry 150.123"}, jpy)
