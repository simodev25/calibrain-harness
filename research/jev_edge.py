"""Jev edge audit — does its own EV ranking predict the realised R?

Every decision is labelled by the forward path with a per-outcome cost model
(``target_bp``/``stop_bp``/``time_bp``), so ``long_r`` and ``short_r`` are already
net of costs. If Jev's EV ranking has skill, the side it prefers must beat the
other side. That difference is the edge, and the control is free: the same
decision, the opposite side.

Read-only, no orders. Block bootstrap by (symbol, day) for the CI, because
co-exposures and same-day clustering make an i.i.d. CI optimistic.

Run:  .venv/bin/python -B -m research.jev_edge
"""
from __future__ import annotations

import datetime as dt
import json
import random
import sqlite3
import statistics as st
from collections import defaultdict
from pathlib import Path

DB = Path("data/ctb.db")
OUT = Path("research/jev_edge.json")
CRYPTO = {"BTCUSD", "ETHUSD", "SOLUSD", "LINKUSD", "ADAUSD", "DOGEUSD", "LTCUSD", "BNBUSD"}


def load() -> list[dict]:
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    out = []
    for r in con.execute(
            "SELECT symbol, ts, action, decision_json, label_json FROM decisions "
            "WHERE label_json IS NOT NULL AND decision_json IS NOT NULL AND decision_json <> '{}'"):
        dj = json.loads(r["decision_json"])
        el, es = dj.get("ev_long_r"), dj.get("ev_short_r")
        if el is None or es is None:
            continue
        lj = json.loads(r["label_json"])
        lr, sr = lj.get("long_r"), lj.get("short_r")
        if lr is None or sr is None:
            continue
        preferred_long = el > es
        out.append({
            "symbol": r["symbol"], "ts": r["ts"], "action": r["action"],
            "day": dt.datetime.fromtimestamp(r["ts"], dt.timezone.utc).strftime("%Y-%m-%d"),
            "ev_long": el, "ev_short": es, "ev_best": max(el, es), "ev_gap": abs(el - es),
            "preferred_r": lr if preferred_long else sr,
            "opposite_r": sr if preferred_long else lr,
            "preferred_long": preferred_long,
        })
    con.close()
    return out


def block_ci(rows: list[dict], field: str, *, draws: int = 20_000, seed: int = 20261215):
    """Cluster bootstrap over (symbol, day) blocks of the mean of ``field``."""
    if len(rows) < 20:
        return None
    blocks = defaultdict(list)
    for r in rows:
        blocks[(r["symbol"], r["day"])].append(r[field])
    keys = list(blocks)
    rng = random.Random(seed)
    means = []
    for _ in range(draws):
        picked = rng.choices(keys, k=len(keys))
        vals = [v for k in picked for v in blocks[k]]
        if vals:
            means.append(sum(vals) / len(vals))
    means.sort()
    return [round(means[int(0.025 * len(means))], 4), round(means[int(0.975 * len(means))], 4)]


def summarize(rows: list[dict], label: str) -> dict:
    pref = [r["preferred_r"] for r in rows]
    opp = [r["opposite_r"] for r in rows]
    diff = [r["preferred_r"] - r["opposite_r"] for r in rows]
    return {
        "label": label, "decisions": len(rows),
        "mean_preferred_r": round(st.mean(pref), 4) if pref else None,
        "mean_opposite_r": round(st.mean(opp), 4) if opp else None,
        "mean_difference_r": round(st.mean(diff), 4) if diff else None,
        "ci95_difference_r": _diff_ci(rows),
        "win_pct_preferred_beats_opposite": round(100 * sum(d > 0 for d in diff) / len(diff), 1) if diff else None,
        "share_positive_preferred_pct": round(100 * sum(x > 0 for x in pref) / len(pref), 1) if pref else None,
    }


def _diff_ci(rows: list[dict]):
    blocks = defaultdict(list)
    for r in rows:
        blocks[(r["symbol"], r["day"])].append(r["preferred_r"] - r["opposite_r"])
    if len(rows) < 20:
        return None
    keys = list(blocks)
    rng = random.Random(20261215)
    means = []
    for _ in range(20_000):
        picked = rng.choices(keys, k=len(keys))
        vals = [v for k in picked for v in blocks[k]]
        if vals:
            means.append(sum(vals) / len(vals))
    means.sort()
    return [round(means[int(0.025 * len(means))], 4), round(means[int(0.975 * len(means))], 4)]


def main() -> None:
    rows = load()
    fx = [r for r in rows if r["symbol"] not in CRYPTO]
    traded = [r for r in rows if r["action"] in ("long", "short")]

    report = {
        "all_decisions": summarize(rows, "all symbols"),
        "fx_only": summarize(fx, "FX and metals only (crypto excluded)"),
        "actually_traded": summarize(traded, "decisions where Jev sent an order"),
        "by_symbol": {},
        "calibration_by_ev_gap": {},
    }
    by_sym = defaultdict(list)
    for r in fx:
        by_sym[r["symbol"]].append(r)
    for sym, rs in sorted(by_sym.items(), key=lambda kv: -len(kv[1])):
        if len(rs) >= 100:
            report["by_symbol"][sym] = summarize(rs, sym)

    # Calibration: does a bigger EV gap mean a bigger realised edge?
    buckets = [(0.0, 0.1), (0.1, 0.25), (0.25, 0.5), (0.5, 1.0), (1.0, 99.0)]
    for lo, hi in buckets:
        part = [r for r in fx if lo <= r["ev_gap"] < hi]
        if part:
            report["calibration_by_ev_gap"][f"{lo}-{hi}"] = summarize(part, f"ev_gap {lo}-{hi}")

    OUT.write_text(json.dumps(report, indent=2), encoding="utf-8")
    for key in ("all_decisions", "fx_only", "actually_traded"):
        print(json.dumps(report[key]))
    print("--- by symbol ---")
    for sym, s in report["by_symbol"].items():
        print(json.dumps(s))
    print("--- calibration by EV gap ---")
    for k, s in report["calibration_by_ev_gap"].items():
        print(json.dumps(s))
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()
