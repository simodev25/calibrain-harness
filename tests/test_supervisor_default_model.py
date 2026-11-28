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


def test_preferred_model_cannot_call_openrouter_before_qualification():
    async def check():
        # No HTTP interface: reaching it instead of rejecting the model fails.
        client = OpenRouterSupervisorClient(object(), lambda: "fixture-key")
        with pytest.raises(ModelUnavailable, match="^model_unavailable$"):
            await client.analyze(DEEPSEEK, {})
    asyncio.run(check())
