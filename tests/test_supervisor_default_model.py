import asyncio

import pytest

from ctb.config import Settings
from ctb.supervisor.provider import OpenRouterSupervisorClient
from ctb.supervisor.worker import ModelUnavailable
from scripts.supervisor_benchmark import CANDIDATES


DEEPSEEK = "deepseek/deepseek-v4.1-flash"


def test_deepseek_flash_is_preferred_without_enabling_observation_or_changing_jev(monkeypatch):
    for name in ("CTB_SUPERVISOR_ENABLED", "CTB_SUPERVISOR_MODEL", "CTB_OPENROUTER_MODEL"):
        monkeypatch.delenv(name, raising=False)
    settings = Settings()
    assert settings.supervisor_model_id == DEEPSEEK
    assert settings.supervisor_enabled is False
    assert settings.model_id == "typesafe/jev-1.14"
    assert CANDIDATES[0].id == DEEPSEEK

    monkeypatch.setenv("CTB_SUPERVISOR_MODEL", "fixture/previously-selected")
    assert Settings().supervisor_model_id == "fixture/previously-selected"
    monkeypatch.setenv("CTB_SUPERVISOR_MODEL", "")
    assert Settings().supervisor_model_id is None


def test_real_selector_offers_the_qualified_preference_without_making_a_request():
    client = OpenRouterSupervisorClient(object(), lambda: "fixture-key")
    assert [(m.id, m.label) for m in client.catalogue] == [(DEEPSEEK, "DeepSeek V4.1 Flash")]


def test_unqualified_economy_candidate_cannot_call_openrouter():
    async def check():
        # No HTTP interface: reaching it instead of rejecting the model fails.
        client = OpenRouterSupervisorClient(object(), lambda: "fixture-key")
        with pytest.raises(ModelUnavailable, match="^model_unavailable$"):
            await client.analyze("google/gemini-2.5-flash-lite", {})
    asyncio.run(check())
