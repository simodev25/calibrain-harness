"""Keep the Wine MetaTrader 5 terminal alive, independently of the MCP bridge clients.

Why: the MT5 Python clients call `mt5.initialize(path)`, which *launches* the terminal when it is
absent, and `mt5.shutdown()` on exit. As several clients come and go (engine bridge, depth client,
harness bridge), the terminal was repeatedly started and shut down, and could stay absent for long
windows — during which the app cannot reconnect. A dedicated keeper starts the terminal detached
(owned by launchd, not by a transient client) and never shuts it down.

Probe is non-destructive: `mt5.initialize()` with no path attaches to a running terminal and fails
otherwise, so probing never launches one.
"""
from __future__ import annotations

import os
import subprocess
import sys
import time
from pathlib import Path

UP_MARK = "MT5_KEEPER_UP"
DEFAULT_REPO = Path(__file__).resolve().parents[1]
DEFAULT_WINE = "/Applications/MetaTrader 5.app/Contents/SharedSupport/wine/bin/wine"


def classify(returncode: int, stdout: str) -> str:
    """'up' when the probe attached to a running terminal, else 'down'."""
    return "up" if returncode == 0 and UP_MARK in stdout else "down"


def run_once(*, present, probe, launch, log=print) -> str:
    """One keeper pass. Returns 'launched', 'up' or 'present'.

    Presence is checked first and the probe runs only when a terminal process exists, so the
    probe can never be the thing that launches a terminal (which would then be owned by the
    keeper's transient process)."""
    if not present():
        launch()
        log("MT5 keeper: no terminal process, launched detached")
        return "launched"
    rc, out = probe()
    if classify(rc, out) == "up":
        return "up"
    log("MT5 keeper: terminal process present but not serving (still starting or hung)")
    return "present"


def _probe_command(wine: str, python_exe: str, prefix: str) -> list[str]:
    code = ("import MetaTrader5 as m;"
            "ok=m.initialize(timeout=3000);"
            f"print('{UP_MARK}' if ok else 'DOWN');"
            "m.shutdown()")
    return [wine, python_exe, "-c", code]


def main() -> int:
    wine = os.environ.get("MT5_WINE", DEFAULT_WINE)
    runtime = Path(os.environ.get("MT5_RUNTIME_ROOT", str(DEFAULT_REPO.parent)))
    python_exe = os.environ.get("MT5_WIN_PYTHON", str(runtime / ".runtime" / "python-windows" / "python.exe"))
    prefix = os.environ.get("MT5_WINEPREFIX", str(Path.home() / "Library/Application Support/net.metaquotes.wine.metatrader5"))
    if not (Path(wine).exists() and Path(python_exe).exists()):
        print("MT5 keeper: Wine runtime missing; nothing to do", file=sys.stderr)
        return 0

    env = {**os.environ, "WINEDEBUG": "-all", "WINEPREFIX": prefix}

    def probe():
        try:
            r = subprocess.run(_probe_command(wine, python_exe, prefix), env=env,
                               capture_output=True, text=True, timeout=25)
            return r.returncode, r.stdout
        except Exception as exc:  # noqa: BLE001
            return 1, f"probe error: {exc}"

    def launch():
        # Detached: owned by launchd, survives the transient bridge clients.
        subprocess.run(["open", "-a", "MetaTrader 5"], check=False)

    def present():
        # A terminal process exists (possibly still starting up): do not stack another one.
        try:
            return subprocess.run(["pgrep", "-f", "terminal64"], capture_output=True).returncode == 0
        except Exception:  # noqa: BLE001
            return False

    run_once(probe=probe, launch=launch, present=present,
             log=lambda m: print(f"{time.strftime('%Y-%m-%d %H:%M:%S')} {m}"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
