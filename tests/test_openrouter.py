"""Offline regressions: routing, credentials and the typed OpenRouter contract."""
import asyncio
import json
import os
import subprocess
import sys

import pytest

from ctb.config import Settings
from ctb.kairos.client import KairosError, SystemOneClient
from ctb.models import MODELS, get


def test_openrouter_registry_and_key(monkeypatch):
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)
    monkeypatch.setenv("KAIROS_API_KEY", "old-kairos")
    monkeypatch.setenv("TYPESAFE_API_KEY", "old-typesafe")
    s = Settings()
    assert s.model_provider == "openrouter"
    assert s.model_id == "typesafe/jev-1.14"
    assert set(MODELS) == {"typesafe/jev-1.14", "typesafe/jev-1.13"}
    assert not s.model_spec.api_key
    monkeypatch.setenv("OPENROUTER_API_KEY", "sk-or-example")
    for model_id in MODELS:
        spec = get(model_id)
        assert spec.provider == "openrouter"
        assert spec.api_key == "sk-or-example"
        assert spec.base_url == "https://openrouter.ai/api"
        assert spec.model == model_id
    for unsupported in ("kairos", "jev", "typesafe/jev-router", "~typesafe/jev-latest"):
        with pytest.raises(ValueError):
            get(unsupported)


def test_legacy_settings_cannot_enable_direct_calls():
    env = {**os.environ, "CTB_ENV_FILE": os.devnull, "CTB_MODEL_PROVIDER": "kairos",
           "KAIROS_BASE_URL": "https://minara.cloud", "TYPESAFE_BASE_URL": "https://api.typesafe.ai",
           "KAIROS_API_KEY": "old-kairos", "TYPESAFE_API_KEY": "old-typesafe",
           "CTB_ENSEMBLE": "kairos,jev", "CTB_KAIROS_NEWS": "1",
           "CTB_OPENROUTER_MODEL": "typesafe/jev-1.13"}
    env.pop("OPENROUTER_API_KEY", None)
    out = subprocess.check_output([sys.executable, "-c", """
import json
from ctb.config import Settings
s = Settings()
print(json.dumps([s.model_provider, s.model_spec.model, s.model_spec.base_url,
                  s.model_spec.api_key, s.ensemble, s.kairos_news_enabled]))
"""], env=env, text=True)
    assert json.loads(out) == ["openrouter", "typesafe/jev-1.13", "https://openrouter.ai/api", "", [], False]


class Reply:
    def __init__(self, status, body):
        self.status, self.body = status, body
        self.headers = {"Retry-After": "0"}

    async def __aenter__(self):
        return self

    async def __aexit__(self, *args):
        pass

    async def text(self):
        return self.body if isinstance(self.body, str) else json.dumps(self.body)


class Session:
    """The external HTTP boundary only; client serialization and errors are real."""
    def __init__(self, *replies):
        self.replies = list(replies)
        self.requests = []

    def post(self, url, **kwargs):
        self.requests.append((url, kwargs))
        return self.replies.pop(0)


def test_openrouter_wire_contract(monkeypatch):
    monkeypatch.setenv("OPENROUTER_API_KEY", "sk-or-test-secret")
    session = Session(Reply(200, {
        "id": "gen-test", "provider": "TypeSafe", "model": "typesafe/jev-1.14-20261014",
        "answers": {"up": {"type": "noul", "noul": 0.6}},
        "usage": {"input_tokens": 100, "output_tokens": 0, "cost": 0.0000042},
    }))
    client = SystemOneClient(get("typesafe/jev-1.14"), session)
    questions = {"up": {"type": "noul", "instructions": "Will price rise?"}}
    result = asyncio.run(client.ask({"price": 100}, questions))
    url, req = session.requests[0]
    assert url == "https://openrouter.ai/api/v1/systemone"
    assert req["headers"]["Authorization"] == "Bearer sk-or-test-secret"
    assert json.loads(req["data"]) == {"model": "typesafe/jev-1.14", "state": {"price": 100}, "questions": questions}
    assert result.answers["up"]["noul"] == 0.6
    assert result.usage["cost"] == 0.0000042
    assert result.metadata["request_id"] == "gen-test"
    assert result.metadata["provider"] == "TypeSafe"
    assert result.metadata["model"] == "typesafe/jev-1.14-20261014"


def test_missing_key_never_makes_request(monkeypatch):
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)
    session = Session()
    client = SystemOneClient(get("typesafe/jev-1.14"), session)
    with pytest.raises(KairosError, match="OPENROUTER_API_KEY"):
        asyncio.run(client.ask({}, {"x": {"type": "noul"}}))
    assert session.requests == []


@pytest.mark.parametrize("kwargs", [
    {"base_url": "https://api.typesafe.ai"},
    {"model": "typesafe/jev-router"},
    {"api_key_getter": lambda: "old-secret"},
])
def test_client_rejects_routing_or_key_overrides(kwargs):
    spec = get("typesafe/jev-1.14")
    with pytest.raises(ValueError):
        SystemOneClient(spec, Session(), **kwargs)


@pytest.mark.parametrize("status,kind", [(401, "auth"), (402, "insufficient_credits"), (429, "rate_limited")])
def test_openrouter_http_errors(monkeypatch, status, kind):
    monkeypatch.setenv("OPENROUTER_API_KEY", "sk-or-test")
    session = Session(Reply(status, {"error": {"message": "Request failed", "code": status}}))
    client = SystemOneClient(get("typesafe/jev-1.14"), session, max_retries=0)
    with pytest.raises(KairosError) as exc:
        asyncio.run(client.ask({}, {"x": {"type": "noul"}}))
    assert exc.value.kind == kind
    assert exc.value.status == status
    assert len(session.requests) == 1


def test_retry_budget_is_bounded(monkeypatch):
    monkeypatch.setenv("OPENROUTER_API_KEY", "sk-or-test")
    session = Session(*(Reply(429, {"error": {"message": "slow down"}}) for _ in range(3)))
    client = SystemOneClient(get("typesafe/jev-1.14"), session, max_retries=2)
    with pytest.raises(KairosError, match="rate_limited"):
        asyncio.run(client.ask({}, {"x": {"type": "noul"}}))
    assert len(session.requests) == 3


@pytest.mark.parametrize("body", ["not json", {}, {"answers": []}])
def test_malformed_response_is_an_error(monkeypatch, body):
    monkeypatch.setenv("OPENROUTER_API_KEY", "sk-or-test")
    client = SystemOneClient(get("typesafe/jev-1.14"), Session(Reply(200, body)))
    with pytest.raises(KairosError, match="malformed_response"):
        asyncio.run(client.ask({}, {"x": {"type": "noul"}}))
