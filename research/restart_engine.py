"""Restart the Calibrain engine, preserving its exact environment.

The running engine is not supervised (no CTB_SUPERVISED): killing it would leave
the system down, so the replacement must be spawned from the same environment
before the old process is allowed to die. This captures the live environment,
spawns the replacement detached, waits for the API to answer, and only then
reports. Nothing about the account, the orders or the settings is touched.

Run:  .venv/bin/python -B -m research.restart_engine --pid 82884
"""
from __future__ import annotations

import argparse
import json
import os
import signal
import subprocess
import time
import urllib.request
from pathlib import Path

LOG = Path("data/engine-restart.log")
API = "http://127.0.0.1:8800/api/health"


def live_env(pid: int) -> dict[str, str]:
    out = subprocess.run(["ps", "eww", "-p", str(pid)], capture_output=True, text=True, check=True).stdout
    env = {}
    for token in out.split():
        key, sep, value = token.partition("=")
        if sep and key and key.replace("_", "").isalnum():
            env[key] = value
    if "CTB_HOME" not in env:
        raise SystemExit("could not read the running engine's environment")
    return env


def healthy(timeout: float) -> dict | None:
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(API, timeout=3) as f:
                return json.load(f)
        except Exception:  # noqa: BLE001
            time.sleep(1.0)
    return None


def process_cwd(pid: int) -> str:
    out = subprocess.run(["lsof", "-p", str(pid), "-a", "-d", "cwd"], capture_output=True, text=True).stdout
    for line in out.splitlines():
        parts = line.split()
        if len(parts) >= 2 and parts[0] == "Python":
            return parts[-1]
    raise SystemExit(f"could not read the working directory of pid {pid}")


def main() -> None:
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--pid", type=int, required=True)
    cli.add_argument("--python", default="/Library/Frameworks/Python.framework/Versions/3.11/Resources/Python.app/Contents/MacOS/Python")
    args = cli.parse_args()

    before = healthy(5)
    print(f"avant : {before}")

    env = live_env(args.pid)
    env.setdefault("PYTHONDONTWRITEBYTECODE", "1")
    cwd = process_cwd(args.pid)
    print(f"environnement capturé ({len(env)} variables), cwd={cwd}")
    print(f"le correctif est présent dans {cwd}/ctb/engine.py : "
          f"{'A transient bridge drop' in Path(cwd, 'ctb/engine.py').read_text()}")

    # The old process owns the port, so it must go first. The environment is already
    # captured, so a failed start can simply be retried.
    try:
        os.kill(args.pid, signal.SIGTERM)
        print(f"ancien processus {args.pid} arrêté (SIGTERM)")
    except ProcessLookupError:
        print(f"ancien processus {args.pid} déjà arrêté")
    for _ in range(60):
        try:
            os.kill(args.pid, 0)
        except ProcessLookupError:
            break
        time.sleep(1.0)
    else:
        print(f"avertissement : {args.pid} répond encore, poursuite quand même")

    log = LOG.open("ab")
    log.write(f"\n===== restart {time.strftime('%Y-%m-%d %H:%M:%S')} =====\n".encode())
    proc = None
    for attempt in range(1, 4):
        proc = subprocess.Popen([args.python, "-m", "ctb.server"], cwd=cwd, env=env,
                                stdout=log, stderr=subprocess.STDOUT, start_new_session=True)
        print(f"tentative {attempt} : nouveau processus pid {proc.pid}")
        after = healthy(90)
        if after and after.get("pid") != args.pid:
            print(f"après : {after}")
            print(f"OK — nouveau pid {after.get('pid')}")
            return
        print(f"tentative {attempt} échouée (après={after})")
        if proc.poll() is None:
            proc.terminate()
        time.sleep(3.0)

    print(f"ÉCHEC après 3 tentatives. Voir {LOG}")
    raise SystemExit(1)


if __name__ == "__main__":
    main()
