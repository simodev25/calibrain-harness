"""Jev exit search — sweep the stop width on the SAME decisions, at the REAL cost.

The labels carry the horizon return and the maximum favourable / adverse
excursion (MFE/MAE). That is enough to evaluate a bounded exit policy:

- a stop at ``k * sl_bp``; the trade is counted as stopped when the adverse
  excursion reaches it (conservative: the order of the excursions is unknown,
  so any adverse excursion that deep is treated as a stop);
- otherwise the position is closed at the horizon and pays the horizon return.

The cost is the LIVE spread, which is what actually gets paid. A policy is only
interesting if the lower bound of its block-bootstrap CI is above zero.

Run:  .venv/bin/python -B -m research.jev_exit_search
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
SPREADS = Path("research/cost_screen.json")
OUT = Path("research/jev_exit_search.json")
CRYPTO = {"BTCUSD", "ETHUSD", "SOLUSD", "LINKUSD", "ADAUSD", "DOGEUSD", "LTCUSD", "BNBUSD"}
WIDTHS = (0.5, 1.0, 1.5, 2.0, 3.0, 5.0, 10.0, 999.0)   # k * sl_bp; 999 = no stop


def live_spreads() -> dict[str, float]:
    data = json.loads(SPREADS.read_text(encoding="utf-8"))
    return {r["symbol"]: r["live_spread_bp"] for r in data["rows"] if r.get("live_spread_bp")}


def load(spread: dict[str, float]) -> list[dict]:
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    out = []
    for r in con.execute(
            "SELECT symbol, ts, sl_bp, decision_json, label_json FROM decisions "
            "WHERE label_json IS NOT NULL AND decision_json IS NOT NULL AND decision_json <> '{}' "
            "AND sl_bp > 0"):
        if r["symbol"] in CRYPTO or r["symbol"] not in spread:
            continue
        dj = json.loads(r["decision_json"])
        el, es = dj.get("ev_long_r"), dj.get("ev_short_r")
        if el is None or es is None:
            continue
        lj = json.loads(r["label_json"])
        if lj.get("return_pct") is None or lj.get("max_down_pct") is None:
            continue
        out.append({
            "symbol": r["symbol"], "sl_bp": r["sl_bp"], "sign": 1 if el > es else -1,
            "ev_gap": abs(el - es),
            "day": dt.datetime.fromtimestamp(r["ts"], dt.timezone.utc).strftime("%Y-%m-%d"),
            "ret_bp": lj["return_pct"] * 100,
            "mfe_bp": lj["max_up_pct"] * 100, "mae_bp": lj["max_down_pct"] * 100,
            "cost_bp": spread[r["symbol"]],
        })
    con.close()
    return out


def realised(row: dict, k: float) -> float:
    """R net of the live spread for a stop at k*sl and a horizon exit."""
    sl = row["sl_bp"]
    stop_bp = k * sl
    adverse = -row["mae_bp"] if row["sign"] == 1 else row["mfe_bp"]
    if adverse >= stop_bp:
        return -k - row["cost_bp"] / sl
    return row["sign"] * row["ret_bp"] / sl - row["cost_bp"] / sl


def ci(rows: list[dict], k: float):
    blocks = defaultdict(list)
    for r in rows:
        blocks[(r["symbol"], r["day"])].append(realised(r, k))
    keys = list(blocks)
    rng = random.Random(20261216)
    means = []
    for _ in range(20_000):
        picked = rng.choices(keys, k=len(keys))
        vals = [v for key in picked for v in blocks[key]]
        if vals:
            means.append(sum(vals) / len(vals))
    means.sort()
    return [round(means[int(0.025 * len(means))], 4), round(means[int(0.975 * len(means))], 4)]


def main() -> None:
    spread = live_spreads()
    rows = load(spread)
    report = {"decisions": len(rows), "symbols": len({r["symbol"] for r in rows}), "policies": []}
    for k in WIDTHS:
        vals = [realised(r, k) for r in rows]
        entry = {"stop": "none" if k > 100 else f"{k} R", "mean_r": round(st.mean(vals), 4),
                 "ci95": ci(rows, k),
                 "win_pct": round(100 * sum(v > 0 for v in vals) / len(vals), 1),
                 "stopped_pct": round(100 * sum((-r["mae_bp"] if r["sign"] == 1 else r["mfe_bp"]) >= k * r["sl_bp"]
                                                for r in rows) / len(rows), 1)}
        report["policies"].append(entry)
        print(json.dumps(entry), flush=True)
    OUT.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()
