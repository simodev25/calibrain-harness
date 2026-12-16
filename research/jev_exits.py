"""Jev exit policies — can the directional edge be monetised, at the REAL cost?

The labels already carry the forward path (markouts at 1/5/15 min, the horizon
return, MFE/MAE, and the bracket outcome), so several exit policies can be
compared on the SAME decisions without replaying the model.

Two cost models are applied side by side:

- the decision's own model (``meta.costs``), which is what the published labels
  use; and
- the LIVE spread measured at the broker, which is what actually gets paid.

If the model's cost is far above the real spread, the labelled expectancy is
pessimistic and the conclusion can flip. Read-only, no orders.

Run:  .venv/bin/python -B -m research.jev_exits
"""
from __future__ import annotations

import datetime as dt
import json
import random
import sqlite3
import statistics as st
from collections import defaultdict
from pathlib import Path

from ctb.costs import outcome_cost_bp

DB = Path("data/ctb.db")
SPREADS = Path("research/cost_screen.json")
OUT = Path("research/jev_exits.json")
CRYPTO = {"BTCUSD", "ETHUSD", "SOLUSD", "LINKUSD", "ADAUSD", "DOGEUSD", "LTCUSD", "BNBUSD"}
HORIZONS = (1, 5, 15)


def live_spreads() -> dict[str, float]:
    if not SPREADS.exists():
        return {}
    data = json.loads(SPREADS.read_text(encoding="utf-8"))
    return {r["symbol"]: r["live_spread_bp"] for r in data["rows"] if r.get("live_spread_bp")}


def load() -> list[dict]:
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    out = []
    for r in con.execute(
            "SELECT symbol, ts, sl_bp, tp_bp, decision_json, label_json FROM decisions "
            "WHERE label_json IS NOT NULL AND decision_json IS NOT NULL AND decision_json <> '{}' "
            "AND sl_bp > 0"):
        dj = json.loads(r["decision_json"])
        el, es = dj.get("ev_long_r"), dj.get("ev_short_r")
        if el is None or es is None:
            continue
        lj = json.loads(r["label_json"])
        mk = lj.get("markout_bp") or {}
        costs = (dj.get("meta") or {}).get("costs") or dj.get("cost_bp")
        if not isinstance(costs, dict) or "time_bp" not in costs:
            continue
        out.append({
            "symbol": r["symbol"], "sl_bp": r["sl_bp"], "sign": 1 if el > es else -1,
            "ev_gap": abs(el - es),
            "day": dt.datetime.fromtimestamp(r["ts"], dt.timezone.utc).strftime("%Y-%m-%d"),
            "markout": {int(k): v for k, v in mk.items()},
            "return_pct": lj.get("return_pct"),
            "long_outcome": (lj.get("long") or {}).get("outcome"),
            "short_outcome": (lj.get("short") or {}).get("outcome"),
            "bracket_r": lj.get("long_r") if el > es else lj.get("short_r"),
            "costs": costs,
        })
    con.close()
    return out


def _ci(rows: list[dict], key: str):
    blocks = defaultdict(list)
    for r in rows:
        v = r.get(key)
        if v is not None:
            blocks[(r["symbol"], r["day"])].append(v)
    keys = list(blocks)
    if len(rows) < 20 or len(keys) < 5:
        return None
    rng = random.Random(20261215)
    means = []
    for _ in range(20_000):
        picked = rng.choices(keys, k=len(keys))
        vals = [v for k in picked for v in blocks[k]]
        if vals:
            means.append(sum(vals) / len(vals))
    means.sort()
    return [round(means[int(0.025 * len(means))], 4), round(means[int(0.975 * len(means))], 4)]


def evaluate(rows: list[dict], spread: dict[str, float]) -> dict:
    """Attach one realised R per policy, under the model cost and the live cost."""
    for r in rows:
        sl = r["sl_bp"]
        real = spread.get(r["symbol"])
        model_time = r["costs"]["time_bp"]
        for k in HORIZONS:
            mk = r["markout"].get(k)
            r[f"time{k}_model"] = (r["sign"] * mk - model_time) / sl if mk is not None else None
            r[f"time{k}_real"] = (r["sign"] * mk - real) / sl if mk is not None and real else None
        if r["return_pct"] is not None:
            gross = r["sign"] * r["return_pct"] * 100
            r["horizon_model"] = (gross - model_time) / sl
            r["horizon_real"] = (gross - real) / sl if real else None
        outcome = r["long_outcome"] if r["sign"] == 1 else r["short_outcome"]
        used = outcome_cost_bp(outcome, r["costs"]) if outcome else None
        if r["bracket_r"] is not None and used is not None:
            gross = r["bracket_r"] + used / sl
            r["bracket_model"] = r["bracket_r"]
            r["bracket_real"] = gross - real / sl if real else None
            r["bracket_gross"] = gross
    return rows


def summarize(rows: list[dict]) -> list[dict]:
    policies = [("bracket (SL 1R / TP 1.5R)", "bracket_model", "bracket_real"),
                ("gross, no cost", "bracket_gross", None),
                ("time exit 1 min", "time1_model", "time1_real"),
                ("time exit 5 min", "time5_model", "time5_real"),
                ("time exit 15 min", "time15_model", "time15_real"),
                ("horizon exit 240 min", "horizon_model", "horizon_real")]
    out = []
    for label, mkey, rkey in policies:
        mv = [r[mkey] for r in rows if r.get(mkey) is not None]
        rv = [r[rkey] for r in rows if rkey and r.get(rkey) is not None]
        out.append({
            "policy": label, "n": len(mv),
            "mean_r_model_cost": round(st.mean(mv), 4) if mv else None,
            "ci95_model": _ci(rows, mkey),
            "mean_r_live_cost": round(st.mean(rv), 4) if rv else None,
            "ci95_live": _ci(rows, rkey) if rkey else None,
            "win_pct_live": round(100 * sum(x > 0 for x in rv) / len(rv), 1) if rv else None,
        })
    return out


def main() -> None:
    spread = live_spreads()
    rows = load()
    evaluated = evaluate([dict(r) for r in rows if r["symbol"] not in CRYPTO], spread)
    # Compare the two cost models on the SAME decisions: only symbols whose live
    # spread was actually measured, so neither mean is over a different sample.
    fx = [r for r in evaluated if r.get("bracket_real") is not None]
    dropped = len(evaluated) - len(fx)
    report = {"decisions_all": len(rows), "decisions_fx_evaluated": len(evaluated),
              "decisions_fx_with_live_spread": len(fx), "dropped_no_live_spread": dropped,
              "fx_policies": summarize(fx), "by_symbol": {}}
    by_sym = defaultdict(list)
    for r in fx:
        by_sym[r["symbol"]].append(r)
    for sym, rs in sorted(by_sym.items(), key=lambda kv: -len(kv[1])):
        if len(rs) >= 150:
            report["by_symbol"][sym] = summarize(rs)

    OUT.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps({"decisions_fx": len(fx)}))
    for p in report["fx_policies"]:
        print(json.dumps(p))
    print("--- per symbol, time exit 15 min ---")
    for sym, pols in report["by_symbol"].items():
        p = next(x for x in pols if x["policy"] == "time exit 15 min")
        b = next(x for x in pols if x["policy"] == "bracket (SL 1R / TP 1.5R)")
        print(json.dumps({"symbol": sym, "n": p["n"], "t15_model": p["mean_r_model_cost"],
                          "t15_live": p["mean_r_live_cost"], "t15_ci_live": p["ci95_live"],
                          "bracket_model": b["mean_r_model_cost"]}))
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()
