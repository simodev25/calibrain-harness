"""Optional fixed-size OpenRouter supervisor benchmark; synthetic cases only."""
from __future__ import annotations

import argparse
import asyncio
from dataclasses import dataclass
import json
import os
from pathlib import Path
from statistics import median
import sys

import aiohttp

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from ctb.supervisor.context import Dossier, build_dossier
from ctb.supervisor.contract import PositionSnapshot, parse_proposal, validate_proposal
from ctb.supervisor.provider import DEEPSEEK_FLASH, GEMINI_LITE, OpenRouterSupervisorClient
from ctb.supervisor.worker import ModelUnavailable

CANDIDATES = (DEEPSEEK_FLASH, GEMINI_LITE)


@dataclass(frozen=True)
class Case:
    label: str
    dossier: Dossier
    expected: tuple[str, ...]


def cases() -> list[Case]:
    scenarios = json.loads((ROOT/"tests/fixtures/supervisor/benchmark.json").read_text(encoding="utf-8"))
    result = []
    for i, item in enumerate(scenarios):
        long = item["side"] == "long"
        entry = 100 if long else 110
        bid = item.get("bid", 110 if long else item.get("ask", 100)-1)
        ask = item.get("ask", bid+1)
        p = PositionSnapshot("fixture", i+1, i+1, f"SYNTH-{i+1}", item["side"], .1, 1000, 1500,
                             entry, item.get("sl", 104 if long else 106), 120 if long else 90,
                             bid, ask, 1099, 1, 1, 2, 2, bid-entry if long else entry-ask, "EUR", 10)
        if "closes" in item:
            bars = [{"at":1030+20*j, "close":v} for j,v in enumerate(item["closes"])]
        else:
            bars = [{"at":1040, "close":105}, {"at":1090, "close":item["close"]}] if "close" in item else []
        headlines = [{"at":1095, "title":item["news"], "source":"Synthetic"}] if "news" in item else []
        d = build_dossier(p, now=1100, decision=None, bars=bars, events=[], headlines=headlines, calendar=None)
        result.append(Case(item["case"], d, tuple(item["expected"])))
    return result


async def compare_models(client, models, fixtures: list[Case]) -> list[dict]:
    report = []
    for m in models:
        costs, latencies, outcomes = [], [], []
        for case in fixtures:
            action, status, error_code = None, "error", None
            try:
                response = await client.analyze(m.id, case.dossier.model_payload())
                latencies.append(response.latency_ms)
                if response.cost_usd is not None:
                    costs.append(response.cost_usd)
                try:
                    parsed = parse_proposal(response.payload)
                    verdict = validate_proposal(parsed, case.dossier, case.dossier.snapshot, now=1100)
                    status = verdict.status
                    if status not in ("accepted", "abstain"):
                        error_code = verdict.reason
                    action = parsed.action
                except ValueError:
                    status = "invalid"
            except ModelUnavailable as exc:
                error_code = exc.args[0]
                if exc.latency_ms is not None:
                    latencies.append(exc.latency_ms)
                if exc.cost_usd is not None:
                    costs.append(exc.cost_usd)
            valid = status in ("accepted", "abstain")
            outcomes.append({"case":case.label, "status":status, "action":action, "valid":valid,
                             "useful": valid and action in case.expected, "error_code":error_code})
        valid = sum(r["valid"] for r in outcomes)
        useful = sum(r["useful"] for r in outcomes)
        abstained = {r["case"] for r in outcomes if r["status"] == "abstain"}
        qualified = (len(outcomes) == valid == 12 and len({r["case"] for r in outcomes}) == 12
                     and useful >= 9 and {"long missing evidence", "short missing evidence"} <= abstained)
        report.append({"model_id":m.id, "calls":len(fixtures), "valid":valid, "useful":useful,
                       "qualified":qualified, "known_cost_usd":sum(costs) if costs else None,
                       "priced_responses":len(costs), "median_latency_ms":median(latencies) if latencies else None,
                       "cases":outcomes})
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--confirm-paid", action="store_true", help="Authorize up to 12 paid synthetic cases per selected model")
    parser.add_argument("--model", action="append", choices=[m.id for m in CANDIDATES])
    args = parser.parse_args()
    fixtures = cases()
    if not args.confirm_paid:
        print(json.dumps({"mode":"preview", "cases":len(fixtures), "candidates":[m.id for m in CANDIDATES]}))
        return
    if not args.model:
        parser.error("explicitly select one or more benchmark models")
    from ctb.config import load_dotenv
    load_dotenv()
    key = os.environ.get("OPENROUTER_API_KEY", "").strip()
    if not key:
        parser.error("OPENROUTER_API_KEY is required")
    models = [m for m in CANDIDATES if m.id in args.model]

    async def run():
        async with aiohttp.ClientSession() as session:
            client = OpenRouterSupervisorClient(session, lambda: key, catalogue=models)
            print(json.dumps(await compare_models(client, models, fixtures), indent=2))
    asyncio.run(run())


if __name__ == "__main__":
    main()
