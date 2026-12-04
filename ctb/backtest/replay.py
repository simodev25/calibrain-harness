"""Advance the simulated clock; forecast labels only enter policy after maturity."""
from __future__ import annotations

import hashlib
import asyncio
from dataclasses import asdict, replace
from bisect import bisect_left
from itertools import repeat

from ..analytics import MarketModels
from ..calibration import fit_brackets
from ..config import Settings
from ..costs import bracket_ev
from ..evaluation.labeler import label_decision
from ..evaluation.validation import drift, pair_scores
from ..kairos.questions import QUESTION_SET_VERSION, build_questions
from ..policy import decide
from .context import build_replay_context
from .execution import Signal, occupancy_release_ms, simulate_entry, simulate_exit
from .history import MINUTE, canonical
from .journal import BacktestJournal, JobError
from .provider import CallInput
from .report import forecast_verdict, make_report


POLICY_VERSION = "mt5-replay-v2"

PROFILE_FIELDS = (
    "bracket_mode", "horizon_bars", "atr_tf", "sl_atr", "tp_atr", "max_sl_bp", "min_sl_bp", "min_sl_bp_vol",
    "sl_sigma", "reward_risk", "max_cost_r", "auto_horizon", "max_horizon_mult",
    "allow_short", "min_edge_r", "min_setup_quality", "trade_trigger",
    "min_direction_margin", "max_spread_bp", "max_testnet_spread_bp", "allowed_regimes",
    "max_venue_divergence_bp", "min_depth_mult", "min_flow_score", "direction_source",
    "exploration_mode", "explore_min_lean_r", "require_big_move", "big_move_margin",
    "require_validated", "drift_action", "mt5_commission_bp", "slippage_bp", "stop_slip_bp", "time_exit_slip_bp",
    "taker_fee_bp",
)


def make_manifest(settings, tf: str, *, control_ms=None, calendar=(), calendar_mode="strict"):
    profile = replace(settings)
    if profile.decision_tf != tf:
        profile.apply_tf_profile(tf)
    if calendar_mode == "disabled":
        calendar = ()
        calendar_context = "economic calendar filter disabled for simulation; not the live strategy"
    else:
        calendar_context = "archived economic calendar" if calendar else "no archived economic calendar; market veto retained"
    return {"model": profile.model_id, "profile": {k: getattr(profile, k) for k in PROFILE_FIELDS},
             "control_ms": control_ms, "policy_version": POLICY_VERSION, "questions_version": QUESTION_SET_VERSION,
             "calendar": calendar, "calendar_mode": calendar_mode,
            "context": ["market-only model inputs; no position, mirror, ensemble, archived news or macro",
                         "UTC MT5 quotes for entry; later M1 with bar spread, time stop at first M1 open at/after deadline",
                         "unknown exits have no P&L; the position slot is released at the first usable M1 open at/after deadline",
                         calendar_context,
                        "reference uses historical EV without model-only filters"]}


def _costs(data, at, s):
    series = data.bars.get(s.decision_tf, ())
    j = bisect_left(series, at, key=lambda x: x.end_ms)
    bar = series[j] if j < len(series) and series[j].end_ms == at else None
    spread = 10_000 * data.point * bar.spread_points / bar.close if bar and bar.spread_points is not None else None
    shared = (s.mt5_commission_bp or 0) + (spread or 0) + s.slippage_bp
    return {"commission_known": s.mt5_commission_bp is not None, "spread_bp": spread,
            "target_bp": shared, "stop_bp": shared + s.stop_slip_bp, "time_bp": shared + s.time_exit_slip_bp,
            "reference_bp": shared + s.stop_slip_bp / 2}


def _forecast(data, at, meta, answer, costs):
    horizon = meta["horizon_min"]
    bars = data.bars.get("1", ())
    i = bisect_left(bars, at, key=lambda x: x.start_ms)
    path = [(b.start_ms, b.open, b.high, b.low, b.close) for b in bars[i:i+horizon]]
    row = {"symbol": data.request.symbol, "ts": at / 1000, "horizon_min": horizon,
           "price": meta["price"], "sl_bp": meta["sl_bp"], "tp_bp": meta["tp_bp"],
           "parsed_json": answer, "decision_json": {"meta": {"costs": costs, "base_rates": meta.get("base_rates")}}}
    row["label_json"] = label_decision(row, path)
    scores = pair_scores("bracket", [row])
    return row, ([sum(x[0] for x in scores), sum(x[1] for x in scores)] if scores else None)


def _reference(meta, settings, costs, *, occupied):
    base = meta.get("base_rates")
    if not base:
        return None
    if (occupied or (meta.get("calendar_risk") or {}).get("blocked") is not False or
            costs.get("commission_known") is False or meta.get("quote_stale") or
            (costs.get("spread_bp") or 0) > settings.max_spread_bp or
            (settings.trade_trigger == "events" and not meta.get("events")) or
            (settings.allowed_regimes and meta.get("regime") and meta["regime"] not in settings.allowed_regimes)):
        return "flat"
    ev = {}
    for side in ("long", "short") if settings.allow_short else ("long",):
        x = base[f"{side}_bracket"]
        ev[side] = bracket_ev(x["target_first"], x["stop_first"], meta["tp_bp"] / meta["sl_bp"], meta["sl_bp"], costs)
    best = max(ev, key=ev.get)
    return best if ev[best] >= settings.min_edge_r and len(set(ev.values())) == len(ev) else "flat"


def _trade(data, at, meta, side, latency, s, *, recover_occupancy):
    if side is None:
        return {"status": "unavailable"}
    if side == "flat":
        return {"status": "no_trade"}
    signal = Signal(at, side, meta["sl_bp"], meta["tp_bp"], meta["horizon_min"],
                    fee_bp=s.mt5_commission_bp or 0, slip_bp=s.slippage_bp,
                    stop_slip_bp=s.stop_slip_bp, time_slip_bp=s.time_exit_slip_bp)
    entry = simulate_entry(data, signal, latency)
    outcome = {**asdict(simulate_exit(data, entry, signal)), "entry": asdict(entry), "side": side}
    if recover_occupancy and outcome["status"] == "indeterminate":
        outcome["release_ms"] = occupancy_release_ms(data, entry, signal)
    return outcome


def _fitting_rows(rows, cutoff):
    selected, free = [], 0
    for row in rows:
        mature = row.get("mature_ms")
        if mature is None or mature > cutoff or row["at_ms"] < free:
            continue
        free = mature
        if row.get("score") is not None:
            selected.append(row)
    return selected


def calendar_at(rows, symbol, at_ms):
    eligible = [r for r in rows if r["symbol"] == symbol and r["start_ms"] <= at_ms < r["end_ms"] and
                r["published_ms"] <= at_ms]
    return _calendar_risk(eligible)


def _calendar_risk(eligible):
    if not eligible:
        return {"blocked": True, "available": False, "status": "unavailable",
                "reason": "historical economic calendar unavailable", "context_version": "backtest-v1"}
    # Conflicting same-time snapshots fail closed rather than choosing an arbitrary order.
    recent = max(r["published_ms"] for r in eligible)
    latest = [r for r in eligible if r["published_ms"] == recent]
    blocked = any(r.get("blocked") is not False for r in latest)
    return {"blocked": blocked, "available": True, "status": "healthy" if not blocked else "blocked",
            "reason": "historical economic calendar veto" if blocked else "archived calendar clear",
            "sources": sorted({r["source"] for r in latest}), "published_ms": recent,
             "context_version": "backtest-v1"}


def calendar_timeline(rows, symbol, candidates):
    """Same as calendar_at, with a forward cursor for increasing timestamps."""
    starts = sorted((max(r["start_ms"], r["published_ms"]), i, r)
                    for i, r in enumerate(rows) if r["symbol"] == symbol)
    cursor, eligible = 0, []
    for at in candidates:
        eligible = [r for r in eligible if at < r["end_ms"]]
        while cursor < len(starts) and starts[cursor][0] <= at:
            r = starts[cursor][2]
            if at < r["end_ms"]:
                eligible.append(r)
            cursor += 1
        yield _calendar_risk(eligible)


def in_tuning_window(at, mature, control):
    return control is None or at >= control or mature < control


async def replay(service, run, *, context_builder=None):
    db, ident = service.journal, run["id"]
    dataset, manifest, bound = db.preview(run["preview_id"])
    if manifest.get("model") != service.worker_provider.tariff.model:
        raise JobError("model_manifest_mismatch")
    s = Settings(venue="mt5", decision_tf=dataset.request.timeframe, entry_mode="taker",
                 **{k: v for k, v in manifest.get("profile", {}).items() if k in PROFILE_FIELDS})
    control = manifest.get("control_ms")
    recover_occupancy = manifest.get("policy_version") == POLICY_VERSION
    chosen_context = context_builder or build_replay_context
    rows = db.steps(ident)
    pristine = None
    if control is not None:
        pristine = db.run_control(ident, dataset.request.symbol, control, dataset.request.period.end_ms)
    free = {"original": 0, "positive_explore": 0, "reference": 0}
    region = None

    def apply_occupancy(row):
        nonlocal region
        current = control is not None and row["at_ms"] >= control
        if current != region:
            free.update(dict.fromkeys(free, 0))
            region = current
        for key, outcome in row.get("outcomes", {}).items():
            if outcome["status"] == "closed":
                free[key] = outcome["exit_ms"]
            elif outcome["status"] == "indeterminate":
                release = outcome.get("release_ms")
                free[key] = release if release is not None else float("inf")

    status = "completed"
    for row in rows:
        apply_occupancy(row)
    fitted_count, fit, verdict, drift_state = -1, None, None, None
    remaining = dataset.candidates[len(rows):]
    calendar_disabled = manifest.get("calendar_mode") == "disabled"
    calendars = (repeat(None) if calendar_disabled else
                 calendar_timeline(manifest.get("calendar", ()), dataset.request.symbol, remaining))
    for ordinal, (at, calendar) in enumerate(zip(remaining, calendars), start=len(rows)):
        state = db.get(ident)["status"]
        if state != "running":
            status = "stopped" if state == "stopping" else state
            break
        apply_occupancy({"at_ms": at})
        cutoff = min(at, control) if control is not None else at
        # Refresh only as the mature sample grows; never consult the live calibrator.
        eligible = _fitting_rows(rows, cutoff)
        if len(eligible) != fitted_count:
            fitted_count = len(eligible)
            forecasts = [r["forecast"] for r in eligible[-600:]]
            fit = fit_brackets(forecasts)
            drift_state = drift(forecasts)
            verdict = forecast_verdict([tuple(r["score"]) for r in eligible])
        weights = {k: fit["weights"] for k in ("long_bracket", "short_bracket")}
        costs = _costs(dataset, at, s)
        context = await asyncio.to_thread(chosen_context, dataset, at, s, position=None, costs=costs,
                                          calendar_risk=calendar, models_factory=MarketModels)
        out = {"at_ms": at, "action": None, "model_status": "skipped_context"}
        if context:
            state_payload, meta = context
            meta["costs"] = costs
            # Keep the bypass in simulation policy only, not in the model input.
            meta["calendar_risk"] = ({"available": False, "status": "disabled", "blocked": False}
                                     if calendar_disabled else meta.get("calendar_risk", calendar))
            meta["validated"] = {"ok": verdict["verdict"] == "skill", "why": verdict["verdict"]}
            meta["drift"] = drift_state
            mature = at + meta["horizon_min"] * MINUTE
            out["mature_ms"] = mature
            if not in_tuning_window(at, mature + MINUTE, control):
                out["model_status"] = "skipped_boundary"
            else:
                questions = build_questions(meta["sl_bp"], meta["tp_bp"], meta["horizon_min"])
                payload = CallInput(state_payload, questions)
                out["input_digest"] = hashlib.sha256(canonical([manifest["model"], manifest.get("questions_version"),
                                                                state_payload, questions])).hexdigest()
                reply = await service.answer(ident, ordinal, payload)
                if reply is None:
                    status = "stopped" if db.get(ident)["status"] == "stopping" else "budget_reached"
                    break
                out["model_status"] = reply.status
                baseline = _reference(meta, s, costs, occupied=at < free["reference"])
                outcomes = {"reference": _trade(dataset, at, meta, baseline, 0, s, recover_occupancy=recover_occupancy)}
                out["outcomes"] = outcomes
                if reply.status == "ok":
                    out["forecast"], out["score"] = _forecast(dataset, at, meta, reply.parsed, costs)
                    for side_key in ("original", "positive_explore"):
                        occupied = at < free[side_key]
                        d = decide(reply.parsed, meta, s, has_position=occupied, weights=weights)
                        action, why = d.action, d.reason
                        ev = d.ev_long_r if action == "long" else d.ev_short_r
                        if side_key == "positive_explore" and d.exploration and ev is not None and ev <= 0:
                            action, why = "flat", "Explore requires strictly positive net EV"
                        if side_key == "original":
                            out.update(action=action, reason=why, decision=d.as_dict())
                        outcomes[side_key] = {**_trade(dataset, at, meta, action, reply.latency_ms, s,
                                                       recover_occupancy=recover_occupancy),
                                              "action": action, "decision_reason": why}
                else:
                    out["reason"] = reply.error
                if reply.charge_microusd is not None and reply.charge_microusd > bound:
                    status = "price_bound_exceeded"
        db.step(ident, ordinal, out)
        rows.append(out)
        apply_occupancy(out)
        if status != "completed":
            break
    if status == "completed" and db.get(ident)["status"] == "stopping":
        status = "stopped"
    report = make_report(rows, control, len(dataset.candidates), candidates=dataset.candidates)
    if pristine is not None:
        report["pristine_control"] = pristine
        if not pristine:
            report["segments"]["control"]["forecast"]["verdict"] = "previously_used_control"
    db.finish(ident, status, report)


def compare_rules(journal: BacktestJournal, run_id: str) -> dict:
    """V1 precomputes the only supported alternate policy using identical market-only input."""
    run = journal.get(run_id)
    if run["report"] is None:
        raise JobError("report_unavailable")
    result = display_report(journal, run)
    return {"status": "partial" if result["partial"] else "cached", "new_calls": 0,
            "variant": "positive_explore", "segments": result["segments"],
            "note": "The alternate rule used the same saved replies; no additional calls."}


def display_report(journal: BacktestJournal, run: dict, summary=None, manifest=None):
    """Reconstruct legacy displays from persisted steps without rewriting results."""
    report = run["report"]
    if report is None or all("total" in section for section in report["segments"].values()):
        return report
    if summary is None or manifest is None:
        summary, manifest = journal.summary(run["preview_id"])
    candidates = summary["candidates"]
    control = manifest.get("control_ms")
    report = make_report(journal.steps(run["id"]), control, len(candidates), candidates=candidates)
    if control is not None:
        pristine = journal.run_control(run["id"], summary["symbol"], control, summary["end_ms"], historical=True)
        report["pristine_control"] = pristine
        if not pristine:
            report["segments"]["control"]["forecast"]["verdict"] = "previously_used_control"
    return report
