import os
import subprocess
import sys

import pytest


@pytest.mark.parametrize("model", [None, "typesafe/jev-1.14", "typesafe/jev-1.13"])
def test_smoke_uses_openrouter_and_stops_before_network_without_key(model):
    env = {**os.environ, "CTB_ENV_FILE": os.devnull, "CTB_MODEL_PROVIDER": "kairos"}
    env.pop("OPENROUTER_API_KEY", None)
    cmd = [sys.executable, "scripts/kairos_smoke.py", "BTCUSDT"]
    if model:
        cmd += ["--model", model]
    result = subprocess.run(cmd, env=env, text=True, capture_output=True, timeout=10)
    assert result.returncode == 1
    assert "OPENROUTER_API_KEY is not set" in result.stderr
    assert "Traceback" not in result.stderr


@pytest.mark.parametrize("model", ["kairos", "jev", "typesafe/jev-router", "~typesafe/jev-latest"])
def test_smoke_rejects_direct_or_unsupported_models_before_network(model):
    result = subprocess.run([sys.executable, "scripts/kairos_smoke.py", "BTCUSDT", "--model", model],
                            env={**os.environ, "CTB_ENV_FILE": os.devnull}, text=True, capture_output=True, timeout=10)
    assert result.returncode == 2
    assert "invalid choice" in result.stderr
    assert "Traceback" not in result.stderr
