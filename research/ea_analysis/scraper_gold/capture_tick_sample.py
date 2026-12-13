"""Read-only GOLD.pro tape qualification from the dedicated portable demo terminal."""

import argparse
from contextlib import contextmanager
from dataclasses import astuple
from datetime import datetime, timezone
import gzip
import hashlib
import json
from pathlib import Path, PureWindowsPath
import site
import sys

from ctb.broker.mt5_bridge import Mt5Bridge
from ctb.broker.mt5_clock import BrokerClock
from ctb.scraper_gold_ticks import Tick, TickSampler

TERMINAL = PureWindowsPath(r"C:\MT5-sg")
SERVER = "OANDATMS-MT5"
ZONE = "Europe/Warsaw"


@contextmanager
def attach(sdk, login):
    """Caller must verify MT5-sg is already running. Never fall back to another terminal."""
    if not sdk.initialize(str(TERMINAL / "terminal64.exe"), portable=True, timeout=5000):
        raise RuntimeError(f"Unable to attach MT5-sg; SDK error {sdk.last_error()[0]}")
    try:
        terminal = sdk.terminal_info()
        if (terminal is None or not terminal.connected or PureWindowsPath(terminal.path) != TERMINAL
                or PureWindowsPath(terminal.data_path) != TERMINAL):
            raise RuntimeError("SDK did not attach to the exact portable MT5-sg terminal")
        bridge = Mt5Bridge(sdk, allow_trading=False, timezone_name=ZONE, timezone_server=SERVER)
        account = bridge.account()
        if (account["mode"] != "demo" or not account["read_only"]
                or account["account_id"] != f"{SERVER}:{login}"):
            raise RuntimeError("Dedicated OANDA demo identity not verified")
        yield bridge
        if bridge.account()["mode"] != "demo":
            raise RuntimeError("Demo mode changed during capture")
    finally:
        sdk.shutdown()


def wall_bound(iso):
    wall = datetime.fromisoformat(iso)
    if wall.tzinfo is not None:
        raise ValueError("Bounds are MT5 wall-clock labels, without time zone")
    return round(BrokerClock(ZONE, SERVER).to_utc(wall.replace(tzinfo=timezone.utc).timestamp()) * 1000)


def capture(sdk, login, start, end, folder):
    """One bounded interval, with a mid-sample reconnect and independent repeat."""
    if not 60_000 < end - start <= 16 * 3_600_000:
        raise ValueError("Sample interval must exceed one minute and be at most 16 hours")
    if not folder.is_dir():
        raise ValueError("Destination must already exist")
    cursor = TickSampler()
    reconnect_at = min(start + (end - start) // 2, end - 1)
    calls = 0
    counts = dict(ticks=0, same_ms=0, identical_consecutive=0)
    digest = hashlib.sha256()
    prior = None
    page_ms, overlap_ms = 55_000, 7_000

    def collect(bridge, stop, stream):
        nonlocal calls, prior
        while cursor.end_ms is None or cursor.end_ms < stop:
            left = start if cursor.end_ms is None else max(start, cursor.end_ms - overlap_ms)
            right = min(stop, left + page_ms)
            calls += 1
            for tick in cursor.accept(bridge.scraper_gold_ticks(left, right)):
                data = (json.dumps(astuple(tick), separators=(",", ":"), allow_nan=False) + "\n").encode()
                stream.write(data)
                digest.update(data)
                counts["ticks"] += 1
                if prior:
                    counts["same_ms"] += tick.time_msc == prior.time_msc
                    counts["identical_consecutive"] += tick == prior
                prior = tick

    target = folder / "ticks.jsonl.gz"
    with gzip.open(target, "xb") as out:
        with attach(sdk, login) as bridge:
            collect(bridge, reconnect_at, out)
            last_end = cursor.end_ms
        # A fresh SDK handle must reproduce the pre-detach overlap for accept().
        with attach(sdk, login) as bridge:
            collect(bridge, end, out)
    # Repeat the complete last sample with a fresh connection, comparing
    # exact ordered rows including flags, raw times, and duplicate occurrences.
    again_start = max(start, end - overlap_ms)
    with gzip.open(target, "rt", encoding="utf-8") as data:
        expected = [tuple(row) for line in data if (row := json.loads(line))[0] >= again_start]
    with attach(sdk, login) as bridge:
        repeat = TickSampler().accept(bridge.scraper_gold_ticks(again_start, end))
        if [astuple(tick) for tick in repeat] != expected:
            raise RuntimeError("The final independent sample disagrees with the archive")
    manifest = dict(symbol="GOLD.pro", server=SERVER, time_zone=ZONE, demo=True, read_only=True,
                    start_ms=start, end_ms=end, reconnect_ms=last_end,
                    counts=counts, calls=calls + 1, tick_columns=list(Tick.__dataclass_fields__),
                    ordered_rows_sha256=digest.hexdigest(),
                    file_sha256=hashlib.sha256(target.read_bytes()).hexdigest())
    with (folder / "manifest.json").open("x", encoding="utf-8") as out:
        json.dump(manifest, out, sort_keys=True, indent=2)
    return manifest


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("start", help="MT5 wall-clock ISO date and time")
    cli.add_argument("end", help="exclusive MT5 wall-clock ISO date and time")
    cli.add_argument("folder", type=Path)
    cli.add_argument("--demo-login", required=True, type=int)
    args = cli.parse_args()
    site.addsitedir(str(Path(sys.executable).parent / "site-packages"))
    import MetaTrader5 as sdk
    result = capture(sdk, args.demo_login, wall_bound(args.start), wall_bound(args.end), args.folder)
    print(json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    main()
