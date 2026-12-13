"""Prepare and run a capped, isolated comparison of fixed Jev weights on frozen demo history."""

import argparse
import asyncio
from bisect import bisect_left
from collections import Counter, defaultdict
from dataclasses import replace
from datetime import datetime, timezone
import gzip
import hashlib
import json
from pathlib import Path
import random
import sqlite3
import statistics
import sys
import urllib.request
import zlib

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from aiohttp import ClientSession

from ctb.analytics import MarketModels
from ctb.backtest.context import build_replay_context
from ctb.backtest.history import DAY, MINUTE
from ctb.backtest.journal import BacktestJournal, Budget, _dataset
from ctb.backtest.provider import CallInput, JevProvider
from ctb.backtest.replay import PROFILE_FIELDS, _costs, _forecast
from ctb.backtest.runtime import configured_tariff
from ctb.backtest.service import BacktestService
from ctb.calibration import bracket_vector
from ctb.config import Settings
from ctb.kairos.client import SystemOneClient
from ctb.kairos.questions import QUESTION_SET_VERSION, build_questions
from ctb.models import get
from scripts.jev_eurusd_calibration_study import MODEL, REFERENCE, SIDES, SYMBOL, TF, _read_only, _window


START = int(datetime(2026, 9, 14, tzinfo=timezone.utc).timestamp() * 1000)
WEEKS = 10
FORWARD_START = int(datetime(2026, 12, 7, tzinfo=timezone.utc).timestamp() * 1000)
FORWARD_WEEKS = 8
FORWARD_MIN_WEEKS = 5
FORWARD_WEIGHT = .10
PER_WEEK = 6
MAX_CALLS = PER_WEEK * WEEKS
MAX_MICROUSD = 660_660
MIN_WINDOWS = 30


def complete_minutes(series, at, n):
    i = bisect_left(series, at, key=lambda b: b.start_ms)
    window = series[i:i+n]
    return n > 0 and len(window) == n and all(
        (b.start_ms, b.end_ms) == (at+j*MINUTE, at+(j+1)*MINUTE) for j, b in enumerate(window))


def _week(at):
    return datetime.fromtimestamp(at / 1000, timezone.utc).strftime("%G-W%V")


def _history(source):
    with gzip.open(source, "rb") as f:
        dataset = _dataset(zlib.compress(f.read()))
    if dataset.digest != dataset.sealed().digest or (dataset.request.symbol, dataset.request.timeframe) != (SYMBOL, TF):
        raise ValueError("Invalid frozen EURUSD.pro M15 history")
    return dataset


def forward_readiness(now):
    elapsed = (int(now.timestamp() * 1000) - FORWARD_START) // (7 * DAY)
    weeks = max(0, min(FORWARD_WEEKS, elapsed))
    return {"start_utc": "2026-12-07T00:00:00Z", "deadline_utc": "2027-02-01T00:00:00Z",
            "completed_weeks": weeks, "enough_calendar_weeks": weeks >= FORWARD_MIN_WEEKS,
            "minimum_sampled_weeks": FORWARD_MIN_WEEKS, "minimum_windows": MIN_WINDOWS,
            "reference_weight": 0., "jev_weight": FORWARD_WEIGHT}


def prepare_forward(history, original_journal, plan, *, now=None):
    readiness = forward_readiness(now or datetime.now(timezone.utc))
    if not readiness["enough_calendar_weeks"]:
        raise ValueError("Forward preparation needs five completed UTC weeks before checking coverage")
    prepare(history, original_journal, plan, first=FORWARD_START, weeks=readiness["completed_weeks"],
            minimum_weeks=FORWARD_MIN_WEEKS, forward=True)


def prepare(history, original_journal, plan, *, first=START, weeks=WEEKS, minimum_weeks=1, forward=False):
    dataset = _history(history)
    if (dataset.request.period.start_ms > first or dataset.request.period.end_ms < first + weeks * 7 * DAY):
        raise ValueError("Frozen price archive does not cover the complete sampling period")
    with _read_only(original_journal) as db:
        raw, = db.execute("SELECT p.manifest FROM previews p JOIN runs r ON r.preview_id=p.id WHERE r.id=?",
                          (REFERENCE,)).fetchone()
    manifest = json.loads(raw)
    if (manifest["model"], manifest.get("calendar_mode"), manifest["questions_version"], manifest["control_ms"]) != (
            MODEL, "disabled", QUESTION_SET_VERSION, None):
        raise ValueError("Unexpected original replay profile")
    if manifest.get("calendar"):
        raise ValueError("Archived calendar not allowed for this experiment")
    s = Settings(venue="mt5", decision_tf=TF, entry_mode="taker",
                 **{k: v for k, v in manifest["profile"].items() if k in PROFILE_FIELDS})
    bars = dataset.bars["1"]
    result, count_by_week, represented = [], {}, 0
    for week in range(weeks):
        start, end = first + week * 7 * DAY, first + (week + 1) * 7 * DAY
        free, daily, total = start, Counter(), 0
        for at in dataset.candidates:
            if not start <= at < end or at < free or daily[at // DAY] >= 2:
                continue
            if not complete_minutes(bars, at, s.horizon_bars * int(TF)):
                continue
            costs = _costs(dataset, at, s)
            ctx = build_replay_context(dataset, at, s, position=None, costs=costs,
                                       calendar_risk=None, models_factory=MarketModels)
            if ctx is None:
                continue
            state, meta = ctx
            h = meta["horizon_min"]
            mature = at + h * MINUTE
            rates = meta.get("base_rates") or {}
            if (mature >= end or not complete_minutes(bars, at, h) or
                    any(bracket_vector(rates.get(k + "_bracket")) is None for k in SIDES)):
                continue
            questions = build_questions(meta["sl_bp"], meta["tp_bp"], h)
            result.append({"at": at, "mature": mature, "meta": {k: meta[k] for k in
                           ("price", "sl_bp", "tp_bp", "horizon_min", "base_rates")}, "costs": costs,
                           "input": {"state": state, "questions": questions}})
            daily[at // DAY] += 1
            total += 1
            free = mature
            if total == PER_WEEK:
                break
        count_by_week[_week(start)] = total
        print(_week(start), total, flush=True)
        represented += bool(total)
        if forward and represented >= minimum_weeks and len(result) >= MIN_WINDOWS:
            break
    if len(result) < MIN_WINDOWS or represented < minimum_weeks:
        raise ValueError(f"Only {len(result)} candidate windows over {represented} weeks; do not make new paid calls")
    plan.parent.mkdir(exist_ok=True, parents=True)
    with plan.open("x") as f:
        document = {"history_digest": dataset.digest, "manifest": manifest, "weeks": count_by_week, "windows": result}
        if forward:
            document.update(study="forward-0-vs-10", jev_weight=FORWARD_WEIGHT)
        json.dump(document, f, ensure_ascii=False, allow_nan=False)
    print({"prepared": len(result), "weeks": count_by_week, "cap_microusd": len(result)*configured_tariff(MODEL).max_microusd},
          flush=True)


def _demo():
    with urllib.request.urlopen("http://127.0.0.1:8800/api/overview", timeout=8) as f:
        data = json.load(f)
    if data["mt5"].get("mode") != "demo" or not data["mt5"].get("connected"):
        raise RuntimeError("The connected account is not a verified demo")
    return data["mt5"]["market_id"], data["settings"]["model_id"], data["settings"]["trading_enabled"]


async def run(history, plan, isolated):
    dataset = _history(history)
    data = json.loads(plan.read_bytes())
    windows = data["windows"]
    ats = tuple(w["at"] for w in windows)
    if (data["history_digest"] != dataset.digest or not MIN_WINDOWS <= len(ats) <= MAX_CALLS or
            any(b["at"] < a["mature"] for a, b in zip(windows, windows[1:]))):
        raise ValueError("Invalid frozen sampling plan")
    _study_weight(data)
    manifest = data["manifest"]
    if manifest.get("model") != MODEL or manifest.get("calendar_mode") != "disabled" or manifest.get("calendar"):
        raise ValueError("Invalid frozen model/calendar mode")
    active = _demo()
    if active[:2] != (dataset.market_id, MODEL):
        raise RuntimeError("Demo scope or active model does not match the sampled market")
    # Reserve a fresh, separate file once. A failed/interrupted job is never sent again automatically.
    with isolated.open("xb"):
        pass
    dataset = replace(dataset, candidates=ats).sealed()
    tariff = configured_tariff(MODEL)
    cap = min(MAX_MICROUSD, len(windows) * tariff.max_microusd)
    if cap != len(windows) * tariff.max_microusd:
        raise ValueError("Price verification exceeds the fixed experiment cap")

    async def worker(svc, work):
        failures, status = 0, "completed"
        for i, win in enumerate(windows):
            provider_result = await svc.answer(work["id"], i, CallInput(**win["input"]))
            if provider_result is None:
                status = "budget_reached"
                break
            svc.journal.step(work["id"], i, {"at_ms": win["at"], "model_status": provider_result.status})
            failures = failures + 1 if provider_result.status != "ok" else 0
            if (i + 1) % 10 == 0 or provider_result.status != "ok":
                print("attempt", i + 1, provider_result.status, provider_result.error, flush=True)
            if svc.journal.get(work["id"])["status"] == "price_bound_exceeded":
                return
            if failures >= 3:
                status = "error"
                break
        svc.journal.finish(work["id"], status)

    async with ClientSession() as session:
        provider = JevProvider(SystemOneClient(get(MODEL), session, max_retries=0,
                               provider_preferences=tariff.provider_preferences), tariff)
        store = BacktestJournal(isolated)
        svc = BacktestService(store, lambda request: asyncio.sleep(0, result=dataset), provider,
                              worker=worker, max_calls=MAX_CALLS, max_cost_microusd=MAX_MICROUSD)
        try:
            p = await svc.preview(dataset.request, manifest=manifest)
            if not p["launchable"]:
                raise RuntimeError(p["blockers"])
            job = await svc.launch(p["id"], "fixed-jev-weights-v1", Budget(len(windows), cap))
            print({"job": job["id"], "attempt_cap": len(windows), "cost_cap_microusd": cap,
                   "auto_trade_observed": active[2]}, flush=True)
            await svc.task
            final = store.get(job["id"])
            print({"status": final["status"], "usage": final["usage"],
                   "same_active_demo_model_settings": _demo() == active}, flush=True)
        finally:
            await svc.close()


def score(history, plan, isolated, out):
    dataset = _history(history)
    raw_plan = plan.read_bytes()
    data = json.loads(raw_plan)
    if dataset.digest != data["history_digest"]:
        raise ValueError("Wrong scoring history")
    weight = _study_weight(data)
    with _read_only(isolated) as db:
        job, = db.execute("SELECT id,status,max_cost_microusd FROM runs").fetchall()
        calls = {i: (json.loads(inp), json.loads(raw) if raw else {}, cap)
                 for i, inp, raw, cap in db.execute("SELECT ordinal,input,outcome,bound FROM calls WHERE run_id=?", (job[0],))}
    cohorts, excluded = defaultdict(list), Counter()
    for i, win in enumerate(data["windows"]):
        if i not in calls:
            excluded["not_attempted"] += 1
            continue
        inp, reply, _ = calls[i]
        if inp != win["input"]:
            raise ValueError("Logged input differs from frozen sampling plan")
        if reply.get("status") != "ok":
            excluded["failed_or_invalid_response"] += 1
            continue
        f, _ = _forecast(dataset, win["at"], win["meta"], reply["parsed"], win["costs"])
        row, reason = _window(win["at"], win["mature"], f["label_json"], win["meta"]["base_rates"],
                              reply["parsed"], {k+"_bracket": .5 for k in SIDES})
        if row is None:
            excluded[reason] += 1
            continue
        cohorts[_week(row.start)].append(tuple(statistics.mean(p.brier(w) for p in row.pair) for w in (0., weight)))
    candidate_key = "half_jev_brier" if weight == .5 else "candidate_brier"
    gain_key = "gain_with_half_jev" if weight == .5 else "gain_with_candidate"
    def summary(rows):
        return {"windows": len(rows), "historical_brier": statistics.mean(r[0] for r in rows),
                candidate_key: statistics.mean(r[1] for r in rows),
                gain_key: statistics.mean(r[0]-r[1] for r in rows)}
    by_week = {week: summary(rows) for week, rows in cohorts.items()}
    all_rows = [r for rows in cohorts.values() for r in rows]
    band = None
    if len(cohorts) >= 5:
        rng = random.Random(7)
        blocks = list(cohorts.values())
        vals = sorted(statistics.mean(a-b for block in rng.choices(blocks, k=len(blocks)) for a, b in block)
                      for _ in range(5000))
        band = [vals[250], vals[4749]]
    charged = [r.get("charge_microusd") for _, r, _ in calls.values()]
    result = {"status": job[1], "frozen_plan_sha256": hashlib.sha256(raw_plan).hexdigest(),
              "attempts": len(calls), "cost_cap_microusd": job[2], "confirmed_microusd": sum(v or 0 for v in charged),
              "uncertain_microusd": sum(cap for _, r, cap in calls.values() if r.get("charge_microusd") is None),
              "excluded": dict(excluded), "aggregate": summary(all_rows) if all_rows else None,
              "by_week": by_week, "weekly_block_interval_90": band,
              "stable_signal": bool(len(all_rows) >= MIN_WINDOWS and band and (band[0] > 0 or band[1] < 0)),
              "execution": "not tested"}
    if weight == FORWARD_WEIGHT:
        result.update(reference_weight=0., jev_weight=weight)
    with out.open("x") as f:
        json.dump(result, f, indent=2, allow_nan=False)
        f.write("\n")
    print(json.dumps(result, indent=2, allow_nan=False), flush=True)


def _study_weight(data):
    if data.get("study") is None and "jev_weight" not in data:
        return .5
    if data.get("study") != "forward-0-vs-10" or data.get("jev_weight") != FORWARD_WEIGHT:
        raise ValueError("Forward study must keep the original fixed weight")
    readiness = forward_readiness(datetime.now(timezone.utc))
    end = FORWARD_START + readiness["completed_weeks"] * 7 * DAY
    windows = data["windows"]
    counts = Counter(_week(w["at"]) for w in windows)
    days = Counter(w["at"] // DAY for w in windows)
    if (not readiness["enough_calendar_weeks"] or len(counts) < FORWARD_MIN_WEEKS or
            not MIN_WINDOWS <= len(windows) <= PER_WEEK * FORWARD_WEEKS or
            max(counts.values(), default=0) > PER_WEEK or max(days.values(), default=0) > 2 or
            any(not FORWARD_START <= w["at"] < w["mature"] < end or _week(w["at"]) != _week(w["mature"])
                for w in windows)):
        raise ValueError("Forward plan fails date, independence or coverage requirements")
    return FORWARD_WEIGHT


def main():
    p = argparse.ArgumentParser(description=__doc__)
    subs = p.add_subparsers(dest="mode", required=True)
    subs.add_parser("forward-status")
    for mode, keys in (("prepare", ("history", "original_journal", "plan")),
                       ("prepare-forward", ("history", "original_journal", "plan")), ("run", ("history", "plan", "isolated")),
                       ("score", ("history", "plan", "isolated", "out"))):
        command = subs.add_parser(mode)
        for key in keys:
            command.add_argument(key, type=Path)
    args = vars(p.parse_args())
    mode = args.pop("mode")
    if mode == "run":
        asyncio.run(run(**args))
    elif mode == "forward-status":
        print(json.dumps(forward_readiness(datetime.now(timezone.utc)), indent=2))
    else:
        {"prepare": prepare, "prepare-forward": prepare_forward, "score": score}[mode](**args)


if __name__ == "__main__":
    main()
