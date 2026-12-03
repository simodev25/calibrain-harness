"""Validation: is there an edge, where does it live, does it survive costs, and is it still there?

All model-quality numbers here use INDEPENDENT windows only (per symbol, a decision counts only if it
starts after the previous counted decision's horizon has ended). On 1m bars with a 30 min horizon,
consecutive decisions share 29 of 30 minutes of outcome, so the raw label count overstates the
evidence by roughly the horizon length.

- per_symbol: Brier skill against the base rates per question group, with a bootstrap 90% interval
  and a verdict (skill / no skill / undecided). The live policy uses it as a validation gate.
- by_hour, by_session, by_regime, by_event: the same split by when and in what market a decision
  was made, plus the hypothetical result of the model's preferred side and real trade P&L.
- drift: Page-Hinkley test on d_t = Brier(model) - Brier(base) in time order; it alarms when the
  model's error rises persistently above its earlier level.
- walk_forward: expanding-window folds; train only on labels available by the first test decision
  across all symbols, then score the same model probabilities and applicable weights out of sample.
- edge_vs_cost: gross edge of the model's side in R and bp, the execution cost charged, the net, and
  the cost at which the edge would break even.
- execution: implementation shortfall against the mainnet decision price, slippage, fees, market
  impact proxy, markouts after entry, and maker fill statistics.
"""

from __future__ import annotations

import math
import random
import statistics
from collections import defaultdict
from typing import Any, Callable, TypeVar

from ..calibration import GROUPS, MIN_FIT, fit_brackets, independent, rows_for
from ..costs import bracket_ev, outcome_cost_bp
from ..db import DB
from ..features import session_of

BOOT = 400
CI = (0.05, 0.95)
PH_DELTA = 0.005
PH_LAMBDA = 1.5
PH_RECOVERY_WINDOWS = 30
MIN_GROUP = 10
T = TypeVar('T')


def _brier(vec: list[float], k: int) -> float:
    return sum((x - (1.0 if i == k else 0.0)) ** 2 for i, x in enumerate(vec))


def load(db: DB, *, run_id: int | None = None, model: str | None = None, decision_tf: str | None = None,
         symbol: str | None = None, since_ts: float | None = None, model_id: str | None = None,
         market_id: str | None = None, qset: str | None = None) -> list[dict[str, Any]]:
    where, params = ["probe IS NULL", "error_kind IS NULL", "parsed_json IS NOT NULL"], []
    for col, val in (("run_id", run_id), ("model_provider", model), ("model_id", model_id), ("market_id", market_id),
                     ("decision_tf", decision_tf), ("symbol", symbol)):
        if val:
            where.append(f"{col}=?")
            params.append(val)
    if qset:
        where.append("qset_version LIKE ?")
        params.append(qset + "%")
    if since_ts is not None:
        where.append("ts>=?")
        params.append(since_ts)
    return db.query(f"SELECT id, ts, symbol, horizon_min, sl_bp, tp_bp, parsed_json, label_json, labeled_at, decision_json, action "
                    f"FROM decisions WHERE {' AND '.join(where)} ORDER BY ts", params)


def labelled(decs: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return [d for d in decs if d.get("label_json") and not d["label_json"].get("unlabelable")]


def pair_scores(question_group: str, decs: list[dict[str, Any]]) -> list[tuple[float, float]]:
    """(Brier of the model, Brier of the base rates) per decision and question in the group."""
    out = []
    for q in GROUPS[question_group]:
        for vecs, base, y in rows_for(q, decs):
            out.append((_brier(vecs[0], y), _brier(base, y)))
    return out


def skill(pairs: list[tuple[float, float]]) -> float | None:
    if not pairs:
        return None
    bb = sum(b for _, b in pairs)
    return 1 - sum(m for m, _ in pairs) / bb if bb else None


def _bootstrap_interval(
    values: list[T], measure: Callable[[list[T]], float | None], seed: int = 7,
) -> tuple[float | None, float | None]:
    """Unrounded paired-window percentile bounds (deterministic on replay)."""
    if len(values) < MIN_GROUP:
        return None, None
    rng = random.Random(seed)
    n = len(values)
    sk = []
    for _ in range(BOOT):
        sample = [values[rng.randrange(n)] for _ in range(n)]
        v = measure(sample)
        if v is not None:
            sk.append(v)
    if not sk:
        return None, None
    sk.sort()
    return sk[int(CI[0] * len(sk))], sk[min(len(sk) - 1, int(CI[1] * len(sk)))]


def bootstrap_ci(pairs: list[tuple[float, float]], seed: int = 7) -> tuple[float | None, float | None]:
    lo, hi = _bootstrap_interval(pairs, skill, seed)
    return round(lo, 4) if lo is not None else None, round(hi, 4) if hi is not None else None


def skill_block(group: str, decs: list[dict[str, Any]]) -> dict[str, Any]:
    # Bootstrap whole decisions. Sum (rather than average) within each decision
    # so the skill ratio still weights every usable forecast equally, even if a side is missing.
    totals = []
    n = 0
    for d in decs:
        pairs = pair_scores(group, [d])
        if pairs:
            totals.append((sum(m for m, _ in pairs), sum(b for _, b in pairs)))
            n += len(pairs)
    sk = skill(totals)
    lo, hi = bootstrap_ci(totals)
    windows = len(totals)
    if windows < MIN_FIT:
        verdict = "not enough data"
    elif lo is None:
        verdict = "undecided"
    elif lo > 0:
        verdict = "skill"
    elif hi < 0:
        verdict = "no skill"
    else:
        verdict = "undecided"
    return {"independent_windows": windows, "skill": round(sk, 4) if sk is not None else None, "ci90": [lo, hi], "verdict": verdict,
             "brier_model": round(sum(m for m, _ in totals) / n, 4) if n else None,
             "brier_base": round(sum(b for _, b in totals) / n, 4) if n else None}


def model_side_r(d: dict[str, Any]) -> float | None:
    """Realised R (net of the labeller's costs) of the side the calibrated EV preferred."""
    dj, lab = d.get("decision_json") or {}, d.get("label_json") or {}
    side = dj.get("model_side")
    if side is None and dj.get("ev_long_r") is not None and dj.get("ev_short_r") is not None:
        side = "long" if dj["ev_long_r"] >= dj["ev_short_r"] else "short"
    return lab.get(f"{side}_r") if side else None


def group_table(decs: list[dict[str, Any]], key: Callable[[dict[str, Any]], Any], trades_by_dec: dict[int, dict[str, Any]],
                order: list[Any] | None = None) -> list[dict[str, Any]]:
    buckets: dict[Any, list[dict[str, Any]]] = defaultdict(list)
    for d in decs:
        k = key(d)
        for kk in (k if isinstance(k, list) else [k]):
            buckets[kk].append(d)
    rows = []
    for k in (order or sorted(buckets, key=str)):
        ds = buckets.get(k, [])
        if not ds:
            continue
        pairs = pair_scores("bracket", ds)
        rs = [r for r in (model_side_r(d) for d in ds) if r is not None]
        tr = [trades_by_dec[d["id"]] for d in ds if d["id"] in trades_by_dec]
        closed = [t for t in tr if t.get("status") == "closed"]
        rows.append({
            "key": k, "independent_windows": len(ds), "bracket_skill": round(skill(pairs), 4) if pairs and skill(pairs) is not None else None,
            "model_side_mean_r": round(statistics.fmean(rs), 4) if rs else None,
            "trades": len(closed), "trade_pnl": round(sum(t["realized_pnl"] or 0 for t in closed), 2),
            "trade_win_rate": round(sum(1 for t in closed if (t["realized_pnl"] or 0) > 0) / len(closed), 3) if closed else None,
            "trade_avg_r": round(statistics.fmean(t["r_mult"] for t in closed if t.get("r_mult") is not None), 3)
                           if any(t.get("r_mult") is not None for t in closed) else None,
        })
    return rows


def page_hinkley(xs: list[float], delta: float = PH_DELTA, lam: float = PH_LAMBDA) -> dict[str, Any]:
    """Replay active episodes on independent windows (model Brier minus base Brier).

    Keep the PH statistic on its original scale across episodes. A breach starts or
    prolongs protection. Clear only after 30 subsequent quiet observations and a
    positive 90% lower bound on the recent mean improvement over the benchmark.
    """
    mean = 0.0
    m = mn = 0.0
    episodes: list[dict[str, int | None]] = []
    active = False
    last_breach = 0  # one-based window indices
    ph = 0.0
    for t, x in enumerate(xs, 1):
        mean += (x - mean) / t
        m += x - mean - delta
        mn = min(mn, m)
        ph = m - mn
        if ph > lam:
            last_breach = t
            if not active:
                episodes.append({'start': t, 'end': None})
                active = True
        elif active and t - last_breach >= PH_RECOVERY_WINDOWS:
            # One paired difference per window; ties offer no evidence of improvement.
            gains = [-x for x in xs[t - PH_RECOVERY_WINDOWS:t]]
            if statistics.fmean(gains) > 0:
                lo = min(gains)
                if lo <= 0:
                    lo, _ = _bootstrap_interval(gains, statistics.fmean)
                if lo is not None and lo > 0:
                    episodes[-1]['end'] = t
                    active = False
    return {"ph": round(ph, 4), "threshold": lam, "alarm": active, "episodes": episodes,
            "alarm_at_window": episodes[0]['start'] if episodes else None,
            "last_breach_at_window": last_breach or None, "recovery_windows_required": PH_RECOVERY_WINDOWS, "n": len(xs)}


def drift(decs: list[dict[str, Any]], window: int = 30) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for group in ("bracket", "direction", "big_move"):
        pairs = []
        for d in decs:  # chronological
            p = pair_scores(group, [d])
            if p:
                pairs.append((statistics.fmean(m for m, _ in p), statistics.fmean(b for _, b in p)))
        diffs = [m - b for m, b in pairs]
        res = page_hinkley(diffs)
        series = []
        ends = list(range(window, len(pairs) + 1, max(1, window // 3)))
        if ends and ends[-1] != len(pairs):
            ends.append(len(pairs))
        for i in ends:
            v = skill(pairs[i - window:i])
            series.append(round(v, 4) if v is not None else None)
        res["rolling_skill"] = series
        res["recent_skill"] = series[-1] if series else None
        out[group] = res
    out["alarm"] = any(out[g]["alarm"] for g in ("bracket", "direction", "big_move"))
    out["questions"] = [q for g in ("bracket", "direction", "big_move") if out[g]["alarm"] for q in GROUPS[g]]
    return out


def _finite(x: Any) -> bool:
    return type(x) in (float, int) and math.isfinite(x)


def _label_available(d: dict[str, Any], cutoff: float) -> bool:
    ts, horizon, recorded = d["ts"], d.get("horizon_min"), d.get("labeled_at")
    # A mature window may have been backfilled later. Only a recorded timestamp establishes availability.
    if not _finite(recorded) or recorded > cutoff or not _finite(horizon) or horizon <= 0 or not _finite(ts):
        return False
    # Match label_decision: first M1 open at/after the decision (millisecond precision).
    first_min = (int(ts * 1000) + 59999) // 60000
    nominal_end = ts + horizon * 60
    return max(nominal_end, (first_min + horizon) * 60) <= cutoff


_BracketPredictions = dict[str, tuple[list[float], list[float], int]]  # side -> (blend, base, outcome index)


def _bracket_predictions(d: dict[str, Any], weight: float) -> _BracketPredictions:
    """The same primary-model rows (including mirror symmetrization) and blend as fit_brackets."""
    predictions = {}
    for q in GROUPS["bracket"]:
        for (model,), base, y in rows_for(q, [d]):
            p = [(1 - weight) * b + weight * m for b, m in zip(base, model)]
            predictions[q.removesuffix("_bracket")] = (p, base, y)
    return predictions


def _policy_returns(d: dict[str, Any], predictions: _BracketPredictions, min_edge_r: float) -> tuple[float | None, float | None] | None:
    """Comparable model/base trades need both sides and their economics, unlike a Brier score."""
    lab = d["label_json"]
    sl, tp = d.get("sl_bp"), d.get("tp_bp")
    if (len(predictions) != 2 or not all(_finite(v) for v in (sl, tp, lab.get("long_r"), lab.get("short_r")))
            or sl <= 0 or tp <= 0):
        return None
    meta = d["decision_json"]["meta"]
    costs = meta.get("costs") or meta.get("cost_bp", 15.0)
    charges = (costs.get(k) for k in ("target_bp", "stop_bp", "time_bp")) if isinstance(costs, dict) else (costs,)
    if not all(_finite(v) for v in charges):
        return None

    def trade(index: int) -> float | None:
        # rows_for uses BRACKET_IDS order: target_first, stop_first, neither.
        ev = {s: bracket_ev(row[index][0], row[index][1], tp / sl, sl, costs) for s, row in predictions.items()}
        side = max(ev, key=ev.get)
        return lab[f"{side}_r"] if ev[side] >= min_edge_r else None

    return trade(0), trade(1)


def walk_forward(decs: list[dict[str, Any]], *, folds: int = 4, min_edge_r: float = 0.15) -> dict[str, Any]:
    """Expanding-window walk-forward on independent labelled decisions, with a global as-of cutoff."""
    n = len(decs)
    if n < (folds + 1) * 8:
        return {"folds": [], "note": f"need at least {(folds + 1) * 8} independent labelled windows, have {n}"}
    size = n // (folds + 1)
    decs = sorted(decs, key=lambda d: d["ts"])
    out_folds, all_trades, all_pairs = [], [], []
    for k in range(1, folds + 1):
        start = k * size
        test = decs[start: (k + 1) * size if k < folds else n]
        cutoff = test[0]["ts"]
        train = [d for d in decs[:start] if _label_available(d, cutoff)]
        res = fit_brackets(train)
        train_n = res["independent_windows"]
        weight = res["weights"]["model"] if train_n else None
        pairs_blend, trades, base_trades = [], [], []
        test_n = policy_n = 0
        for d in test if weight is not None else ():
            predictions = _bracket_predictions(d, weight)
            if not predictions:
                continue
            test_n += 1
            pairs_blend.extend((_brier(p, y), _brier(base, y)) for p, base, y in predictions.values())
            returns = _policy_returns(d, predictions, min_edge_r)
            if returns is not None:
                policy_n += 1
                model_r, base_r = returns
                if model_r is not None:
                    trades.append(model_r)
                if base_r is not None:
                    base_trades.append(base_r)
        all_trades += trades
        all_pairs += pairs_blend
        sk = skill(pairs_blend)
        if not train_n:
            status = "skipped: no usable training windows"
        elif not test_n:
            status = "skipped: no usable test brackets"
        else:
            status = "fitted" if res["fitted"] else "prior"
        out_folds.append({
            "fold": k, "test_start_ts": cutoff, "status": status, "train_windows": train_n, "purged_train_windows": start - len(train),
            "skipped_train_windows": len(train) - train_n, "test_windows": test_n, "skipped_test_windows": len(test) - test_n,
            "test_bracket_rows": len(pairs_blend), "policy_windows": policy_n, "weight_model": weight,
            "oos_bracket_skill": round(sk, 4) if sk is not None else None,
            "policy_trades": len(trades), "policy_mean_r": round(statistics.fmean(trades), 4) if trades else None,
            "base_only_trades": len(base_trades), "base_only_mean_r": round(statistics.fmean(base_trades), 4) if base_trades else None,
        })
    sk = skill(all_pairs)
    return {"folds": out_folds, "scored_folds": sum(f["test_windows"] > 0 for f in out_folds),
            "note": "Training requires the full horizon and final M1 bar to have ended, and the label to have been recorded "
                    "by test start. Windows that fail either check are purged. Labels without labeled_at can be scored "
                    "retrospectively in test folds, but never used for training: they may have been backfilled later. "
                    "Skipped: no usable bracket or no training data. Policy comparisons require both sides and realised returns.",
            "oos_bracket_skill": round(sk, 4) if sk is not None else None,
            "oos_policy_trades": len(all_trades), "oos_policy_mean_r": round(statistics.fmean(all_trades), 4) if all_trades else None,
            "oos_policy_total_r": round(sum(all_trades, 0.0), 3) if any(f["policy_windows"] for f in out_folds) else None}


def _gross(lab: dict[str, Any], side: str, rr: float, sl_bp: float) -> float:
    o = lab[side]["outcome"]
    if o == "target_first":
        return rr
    if o == "stop_first":
        return -1.0
    return (1 if side == "long" else -1) * lab["return_pct"] * 100 / sl_bp


def edge_vs_cost(decs: list[dict[str, Any]], traded_ids: set[int]) -> dict[str, Any]:
    sets = {"model_side_all_bars": [], "policy_signals": [], "traded": []}
    for d in decs:
        dj, lab = d.get("decision_json") or {}, d["label_json"]
        side = dj.get("model_side") or (("long" if dj["ev_long_r"] >= dj["ev_short_r"] else "short") if dj.get("ev_long_r") is not None else None)
        if not side or side not in lab:
            continue
        rr, sl = d["tp_bp"] / d["sl_bp"], d["sl_bp"]
        costs = (dj.get("meta") or {}).get("costs") or (dj.get("meta") or {}).get("cost_bp", 15.0)
        g = _gross(lab, side, rr, sl)
        c = outcome_cost_bp(lab[side]["outcome"], costs) / sl
        row = (g, c, sl)
        sets["model_side_all_bars"].append(row)
        if d.get("action") in ("long", "short"):
            sets["policy_signals"].append(row)
        if d["id"] in traded_ids:
            sets["traded"].append(row)
    out = {}
    for k, rows in sets.items():
        if not rows:
            out[k] = {"n": 0}
            continue
        g = statistics.fmean(r[0] for r in rows)
        c = statistics.fmean(r[1] for r in rows)
        gbp = statistics.fmean(r[0] * r[2] for r in rows)
        cbp = statistics.fmean(r[1] * r[2] for r in rows)
        out[k] = {"n": len(rows), "gross_edge_r": round(g, 4), "cost_r": round(c, 4), "net_r": round(g - c, 4),
                  "gross_edge_bp": round(gbp, 2), "cost_bp": round(cbp, 2), "net_bp": round(gbp - cbp, 2),
                  "break_even_cost_bp": round(max(0.0, gbp), 2)}
    return out


def execution(db: DB, run_id: int | None, decs_by_id: dict[int, dict[str, Any]], *, filtered: bool = False) -> dict[str, Any]:
    where = "WHERE run_id=?" if run_id else ""
    trades = db.query(f"SELECT * FROM trades {where} ORDER BY id", [run_id] if run_id else [])
    if filtered:
        trades = [t for t in trades if t.get("decision_id") in decs_by_id]
    closed = [t for t in trades if t["status"] == "closed"]

    def dist(xs: list[float]) -> dict[str, Any] | None:
        xs = sorted(x for x in xs if x is not None and math.isfinite(x))
        if not xs:
            return None
        return {"n": len(xs), "mean": round(statistics.fmean(xs), 2), "p50": round(xs[len(xs) // 2], 2),
                "p90": round(xs[min(len(xs) - 1, int(0.9 * len(xs)))], 2), "max": round(xs[-1], 2)}

    shortfall, fees_bp, impact, mk = [], [], [], {"1": [], "5": [], "15": []}
    for t in closed:
        side = 1 if t["side"] == "long" else -1
        if t.get("decision_price") and t.get("entry_price"):
            shortfall.append(side * (t["entry_price"] / t["decision_price"] - 1) * 10000)
        if t.get("notional") and t.get("fees") is not None:
            fees_bp.append(t["fees"] / t["notional"] * 10000)
        d = decs_by_id.get(t["decision_id"])
        meta = ((d or {}).get("decision_json") or {}).get("meta") or {}
        if meta.get("depth10_usd") and t.get("notional"):
            impact.append(t["notional"] / meta["depth10_usd"] * 10)  # bp if our size ate the 10 bp band linearly
        for k, v in (((d or {}).get("label_json") or {}).get("markout_bp") or {}).items():
            if k in mk and v is not None:
                mk[k].append(side * v)
    maker = [t for t in trades if t.get("entry_mode") == "maker"]
    m_filled = [t for t in maker if t["status"] not in ("unfilled", "error")]
    missed = [decs_by_id[t["decision_id"]] for t in maker if t["status"] == "unfilled" and t["decision_id"] in decs_by_id]
    missed_r = [(d.get("label_json") or {}).get(f"{d.get('action')}_r") for d in missed]
    missed_r = [r for r in missed_r if r is not None]
    return {
        "trades": len(trades), "closed": len(closed),
        "implementation_shortfall_bp": dist(shortfall),
        "entry_slip_vs_testnet_bp": dist([t["entry_slip_bp"] for t in closed]),
        "stop_exit_slip_bp": dist([t["exit_slip_bp"] for t in closed if (t["close_reason"] or "").startswith("stop")]),
        "fees_bp": dist(fees_bp),
        "impact_proxy_bp": dist(impact),
        "markout_bp_after_entry": {k: dist(v) for k, v in mk.items()},
        "maker": {"orders": len(maker), "filled": len(m_filled), "fill_rate": round(len(m_filled) / len(maker), 3) if maker else None,
                  "wait_ms": dist([t["entry_wait_ms"] for t in m_filled]),
                  "missed_trades": len(missed), "missed_mean_r": round(statistics.fmean(missed_r), 4) if missed_r else None},
        "entry_latency_ms": dist([t["entry_latency_ms"] for t in closed]),
    }


def validated_symbols(per_symbol: dict[str, Any]) -> dict[str, dict[str, Any]]:
    """Gate used by the live policy: a symbol is validated when its bracket skill interval is above 0."""
    out = {}
    for sym, blk in per_symbol.items():
        b = blk.get("bracket") or {}
        ok = b.get("verdict") == "skill"
        why = {"skill": "bracket skill above 0 (90% interval)", "no skill": f"bracket skill {b.get('skill')} below base rates",
               "undecided": f"bracket skill {b.get('skill')}, interval {b.get('ci90')} includes 0"}.get(
            b.get("verdict"), f"only {b.get('independent_windows', 0)} independent windows (need {MIN_FIT})")
        if b.get("verdict") == "undecided" and b.get("skill") is None:
            why = "relative bracket skill undefined: perfect historical benchmark"
        out[sym] = {"ok": ok, "why": why}
    return out


def compute(db: DB, *, run_id: int | None = None, model: str | None = None, decision_tf: str | None = None,
            since_ts: float | None = None, model_id: str | None = None, market_id: str | None = None,
            symbol: str | None = None, qset: str | None = None) -> dict[str, Any]:
    decs = load(db, run_id=run_id, model=model, model_id=model_id, market_id=market_id,
                decision_tf=decision_tf, since_ts=since_ts, symbol=symbol, qset=qset)
    lab = labelled(decs)
    ind = independent(lab)
    where = "WHERE run_id=?" if run_id else ""
    trades = db.query(f"SELECT * FROM trades {where}", [run_id] if run_id else [])
    by_dec = {t["decision_id"]: t for t in trades if t.get("decision_id")}
    symbols = sorted({d["symbol"] for d in ind})
    per_symbol = {}
    for sym in symbols:
        ds = [d for d in ind if d["symbol"] == sym]
        per_symbol[sym] = {g: skill_block(g, ds) for g in ("bracket", "direction", "big_move", "return_distribution")}
    overall = {g: skill_block(g, ind) for g in ("bracket", "direction", "big_move", "return_distribution")}

    def meta(d: dict[str, Any]) -> dict[str, Any]:
        return (d.get("decision_json") or {}).get("meta") or {}

    def hour(d: dict[str, Any]) -> int:
        return meta(d).get("hour_utc") if meta(d).get("hour_utc") is not None else int((d["ts"] % 86400) // 3600)

    return {
        "decisions": len(decs), "labelled": len(lab), "independent_windows": len(ind),
        "method": "independent windows: per symbol, a decision counts only if it starts after the previous counted one's horizon ends",
        "overall": overall,
        "per_symbol": per_symbol,
        "validated": validated_symbols(per_symbol),
        "by_hour_utc": group_table(ind, hour, by_dec, order=list(range(24))),
        "by_session": group_table(ind, lambda d: meta(d).get("session") or session_of(hour(d)), by_dec,
                                  order=["asia", "europe", "us", "late_us"]),
        "by_regime": group_table(ind, lambda d: meta(d).get("regime") or "unknown", by_dec),
        "by_event": group_table(ind, lambda d: meta(d).get("events") or ["none"], by_dec),
        "drift": drift(ind),
        "walk_forward": walk_forward(ind),
        "edge_vs_cost": edge_vs_cost(lab, set(by_dec)),
        "execution": execution(db, run_id, {d["id"]: d for d in decs},
                               filtered=bool(model or model_id or market_id or decision_tf or since_ts is not None or symbol or qset)),
    }
