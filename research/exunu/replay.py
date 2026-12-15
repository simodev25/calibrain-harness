"""Replay our engine at each capture's EXUNU ``createdAt`` and compare (read-only GETs).

Reproduces the "after" column of README.md: bars come from the running backend, cut at
the time EXUNU produced its analysis; the price is the last closed 15m close.
"""
from __future__ import annotations

import json
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import capture  # noqa: E402
import compare  # noqa: E402
from ctb.market.store import Bar  # noqa: E402
from ctb.smc.engine import analyze  # noqa: E402


def replay(cap: dict, raw: dict) -> dict:
    sym = capture.PAIRS[cap["exunu"]["symbol"]]
    tf = capture.TF[cap["exunu"]["timeframe"]]
    now = datetime.fromisoformat(cap["exunu"]["createdAt"].replace("Z", "+00:00")).timestamp()
    bars = {k: [Bar(b["time"] * 1000, b["open"], b["high"], b["low"], b["close"], 0, None)
                for b in raw[sym, k]["bars"] if b["time"] + int(k) * 60 <= now]
            for k in ("15", "60", "240")}
    info = raw[sym, "15"]["instrument"]
    return analyze(sym, tf, bars, bars["15"][-1].c, info["digits"], info["point"], int(now), "replay")


def main(paths: list[Path]) -> int:
    raw = {(s, k): capture._get(f"/api/market/{s}?tf={k}")
           for s in capture.PAIRS.values() for k in ("15", "60", "240")}
    ok = matched = total = 0
    for p in paths:
        cap = json.loads(p.read_text())
        c = compare.compare(cap["exunu"], replay(cap, raw))
        ok += compare.meets(c)
        matched += c["liquidity_matched"]
        total += c["liquidity_total"]
        print(p.name, c)
    print(f"liquidity {matched}/{total}; criterion met {ok}/{len(paths)}")
    return 0


if __name__ == "__main__":
    args = [Path(a) for a in sys.argv[1:]]
    sys.exit(main(args or sorted(capture.CAPTURES.glob("*.json"))))
