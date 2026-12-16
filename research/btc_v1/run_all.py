"""BTC V1 research — run every analysis phase in order, once the trade cache exists.

Sequential on purpose: the replay is CPU-bound and the phases share the cache.
Logs each phase to research/btc_v1/<phase>.log.
Run:  .venv/bin/python -B -m research.btc_v1.run_all
"""
from __future__ import annotations

import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HERE = Path("research/btc_v1")
TRADES = HERE / "trades.json"

PHASES = [
    ("analyze", ["-m", "research.btc_v1.analyze"]),
    ("regimes", ["-m", "research.btc_v1.regimes"]),
    ("fill_realism", ["-m", "research.btc_v1.fill_realism", "--all"]),
    ("tick_density", ["-m", "research.btc_v1.tick_density", "--stride", "10"]),
    ("gate_replay_2026h2", ["-m", "research.btc_v1.gate_replay", "--first", "2026-09-01", "--last", "2026-12-11"]),
    ("gate_replay_2025", ["-m", "research.btc_v1.gate_replay", "--first", "2025-06-01", "--last", "2025-09-30"]),
    ("sensitivity", ["-m", "research.btc_v1.sensitivity", "--stride", "5"]),
    ("ablation_h05", ["-m", "research.btc_v1.ablation", "--stride", "4"]),
]


def wait_for(path: Path, timeout_s: int = 5400) -> bool:
    deadline = time.monotonic() + timeout_s
    while time.monotonic() < deadline:
        if path.exists() and path.stat().st_size > 0:
            return True
        time.sleep(20)
    return False


def main() -> None:
    if not wait_for(TRADES):
        print("trade cache never appeared; aborting", file=sys.stderr)
        raise SystemExit(1)
    for name, argv in PHASES:
        log = HERE / f"{name}.log"
        print(f"[{time.strftime('%H:%M:%S')}] {name} -> {log}", flush=True)
        with log.open("w") as fh:
            rc = subprocess.call([sys.executable, "-B", *argv], cwd=ROOT, stdout=fh, stderr=subprocess.STDOUT)
        print(f"[{time.strftime('%H:%M:%S')}] {name} exit={rc}", flush=True)
    print("all phases done", flush=True)


if __name__ == "__main__":
    main()
