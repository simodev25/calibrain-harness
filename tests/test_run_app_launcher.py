import json
import os
from pathlib import Path
import subprocess


def test_launcher_keeps_operator_settings_and_uses_one_checkout(tmp_path):
    root = Path(__file__).resolve().parents[1]
    python = tmp_path / "python"
    python.write_text("#!/bin/sh\n"
                      "if [ \"$1\" = -c ]; then echo /unused/mock.pem; exit 0; fi\n"
                      "exec python3 -c 'import json,os; print(json.dumps({"
                      "\"home\": os.environ[\"CTB_HOME\"], \"cwd\": os.getcwd(), "
                      "\"commission\": os.environ[\"CTB_MT5_COMMISSION_BP\"], "
                      "\"scraper\": os.environ[\"CTB_GOLD_EXECUTION\"], "
                      "\"bridge\": os.getenv(\"CTB_MT5_ARGS\")}))'\n")
    python.chmod(0o700)
    env = {**os.environ, "CTB_PYTHON": str(python), "CTB_RELEASE": str(root),
           "CTB_MT5_COMMISSION_BP": "2.5", "CTB_GOLD_EXECUTION": "0"}
    env.pop("CTB_MT5_ARGS", None)
    result = subprocess.run(["bash", root / "scripts/run-app.sh"], env=env, capture_output=True,
                            text=True, check=True)
    settings = json.loads(result.stdout)
    assert settings == {"home": str(root), "cwd": str(root), "commission": "2.5",
                        "scraper": "0", "bridge": None}
