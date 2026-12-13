"""Run the standard paired Explore replay in a fresh journal and summarize measured exits."""

import argparse
import asyncio
from collections import Counter
from datetime import datetime, timezone
import json
from pathlib import Path
import sys

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from aiohttp import ClientSession

from ctb.backtest.history import MINUTE
from ctb.backtest.journal import BacktestJournal, Budget
from ctb.backtest.provider import JevProvider
from ctb.backtest.replay import POLICY_VERSION, replay
from ctb.backtest.report import performance
from ctb.backtest.runtime import configured_tariff
from ctb.backtest.service import BacktestService
from ctb.kairos.client import SystemOneClient
from ctb.kairos.questions import QUESTION_SET_VERSION
from ctb.models import get
from scripts.jev_eurusd_calibration_study import MODEL, REFERENCE, _read_only
from scripts.jev_eurusd_fixed_check import _demo, _history, _week


START = int(datetime(2026, 11, 2, tzinfo=timezone.utc).timestamp() * 1000)
END = int(datetime(2026, 11, 21, tzinfo=timezone.utc).timestamp() * 1000)
SCENARIOS = ("original", "positive_explore")
MAX_CALLS = 1500
MAX_MICROUSD = 1_000_000


def scenario_metrics(rows, scenario, *, incomplete=False):
    outcomes = [(r.get("outcomes") or {}).get(scenario) or {"status": "unavailable"} for r in rows]
    metrics = performance(outcomes, incomplete=incomplete)
    metrics.pop("curve")
    signals = [o for o in outcomes if o.get("action") in ("long", "short")]
    entries = lambda o: (o.get("entry") or {}).get("status")
    return {**metrics,
            "signals": len(signals), "filled": sum(entries(o) == "filled" for o in signals),
            "explore_signals": sum((o.get("decision_reason") or "").startswith("EXPLORE") for o in signals),
            "unknown_entry": sum(entries(o) == "indeterminate" for o in signals),
            "unknown_exit": sum(entries(o) == "filled" and o["status"] == "indeterminate" for o in signals),
            "expired": sum(entries(o) == "expired" for o in signals),
            "missing_decision": sum(o["status"] == "unavailable" for o in outcomes),
            "blocked_nonpositive_explore": sum(o.get("decision_reason") == "Explore requires strictly positive net EV"
                                               for o in outcomes),
            "unknown_reasons": dict(Counter(o.get("reason", "unknown") for o in signals if o["status"] == "indeterminate"))}


def _checked_history(history):
    d = _history(history)
    period = d.request.period
    counts = Counter(_week(at) for at in d.candidates)
    cover = set(d.tick_coverage)
    covered = Counter(_week(at) for at in d.candidates if (at, at + MINUTE) in cover)
    if ((period.start_ms, period.end_ms) != (START, END) or len(counts) != 3 or
            not 0 < len(d.candidates) <= MAX_CALLS):
        raise ValueError("Frozen cohort does not match the preregistered period/cap")
    if sum(covered.values()) < .95 * len(d.candidates) or any(covered[k] < .90 * n for k, n in counts.items()):
        raise ValueError("Quote coverage too low to spend API budget")
    return d, {k: {"decisions": n, "covered_entry_minutes": covered[k]} for k, n in counts.items()}


class TrialService(BacktestService):
    failures = 0

    async def answer(self, ident, ordinal, payload):
        outcome = await super().answer(ident, ordinal, payload)
        if outcome is not None:
            self.failures = self.failures + 1 if outcome.status != "ok" else 0
            if self.failures >= 3:
                self.journal.stop(ident)
            if (ordinal + 1) % 120 == 0 or self.failures:
                print({"decision": ordinal + 1, "model_status": outcome.status,
                       "error": outcome.error, "usage": self.journal.get(ident)["usage"]}, flush=True)
        return outcome


async def run(history, reference, isolated):
    dataset, coverage = _checked_history(history)
    with _read_only(reference) as db:
        raw, = db.execute("SELECT p.manifest FROM previews p JOIN runs r ON r.preview_id=p.id WHERE r.id=?",
                          (REFERENCE,)).fetchone()
    manifest = json.loads(raw)
    if ((manifest["model"], manifest["calendar_mode"], manifest["policy_version"], manifest["questions_version"],
         manifest["control_ms"]) != (MODEL, "disabled", POLICY_VERSION, QUESTION_SET_VERSION, None) or
            manifest.get("calendar") or not manifest["profile"]["exploration_mode"]):
        raise ValueError("Unexpected original strategy or calendar archive")
    active = _demo()
    if active[:2] != (dataset.market_id, MODEL):
        raise RuntimeError("The frozen data is not for the active Jev demo scope")
    with isolated.open("xb"):
        pass
    tariff = configured_tariff(MODEL)
    async with ClientSession() as session:
        provider = JevProvider(SystemOneClient(get(MODEL), session, max_retries=0,
                               provider_preferences=tariff.provider_preferences), tariff)
        store = BacktestJournal(isolated)
        svc = TrialService(store, lambda request: asyncio.sleep(0, result=dataset), provider,
                           worker=replay, max_calls=MAX_CALLS, max_cost_microusd=MAX_MICROUSD, delay_s=1.30)
        try:
            p = await svc.preview(dataset.request, manifest=manifest)
            if not p["launchable"]:
                raise RuntimeError(p["blockers"])
            job = await svc.launch(p["id"], "jev-explore-pnl-v1", Budget(len(dataset.candidates), MAX_MICROUSD))
            print({"job": job["id"], "coverage": coverage, "quote_warnings": dataset.warnings,
                   "max_cost_microusd": MAX_MICROUSD, "auto_trade_observed": active[2]}, flush=True)
            await svc.task
            final = store.get(job["id"])
            print({"status": final["status"], "processed": final["processed"], "usage": final["usage"],
                   "same_active_demo_model_settings": _demo() == active}, flush=True)
        finally:
            await svc.close()


def score(history, isolated, out):
    dataset, coverage = _checked_history(history)
    with _read_only(isolated) as db:
        ident, status, bound, report = db.execute("SELECT id,status,max_cost_microusd,report FROM runs").fetchone()
        rows = [json.loads(data) for data, in db.execute("SELECT data FROM steps WHERE run_id=? ORDER BY ordinal", (ident,))]
        calls = [(json.loads(data) if data else {}, reserve) for data, reserve in
                 db.execute("SELECT outcome,bound FROM calls WHERE run_id=?", (ident,))]
    if [r["at_ms"] for r in rows] != list(dataset.candidates[:len(rows)]):
        raise ValueError("Recorded steps do not match frozen candidate order")
    summary = {"run_id": ident, "status": status, "dataset_digest": dataset.digest, "coverage": coverage,
               "model_status_counts": dict(Counter(r.get("model_status") for r in rows)),
               "cost": {"attempts": len(calls), "cap_microusd": bound,
                        "confirmed_microusd": sum(outcome.get("charge_microusd") or 0 for outcome, _ in calls),
                        "uncertain_microusd": sum(cap for outcome, cap in calls if outcome.get("charge_microusd") is None)},
               "calendar": "disabled for simulation only", "weeks": {},
               "overall": {key: scenario_metrics(rows, key, incomplete=status != "completed" or len(rows) < len(dataset.candidates))
                           for key in SCENARIOS}}
    for week, c in coverage.items():
        week_rows = [r for r in rows if _week(r["at_ms"]) == week]
        summary["weeks"][week] = {key: scenario_metrics(week_rows, key, incomplete=len(week_rows)<c["decisions"])
                                  for key in SCENARIOS}
    if report:
        orig = json.loads(report)["segments"]["all"]["scenarios"]
        for key in SCENARIOS:
            assert all(summary["overall"][key][k] == orig[key][k] for k in ("net_r", "drawdown_r", "closed", "indeterminate"))
    text = json.dumps(summary, indent=2, allow_nan=False)
    with out.open("x") as f:
        f.write(text + "\n")
    print(text)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    subs = p.add_subparsers(dest="mode", required=True)
    for mode, keys in (("run", ("history", "reference", "isolated")), ("score", ("history", "isolated", "out"))):
        command = subs.add_parser(mode)
        for key in keys:
            command.add_argument(key, type=Path)
    args = vars(p.parse_args())
    mode = args.pop("mode")
    if mode == "run":
        asyncio.run(run(**args))
    else:
        score(**args)


if __name__ == "__main__":
    main()
