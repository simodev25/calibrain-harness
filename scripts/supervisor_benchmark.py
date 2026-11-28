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
from ctb.models import DEFAULT_SUPERVISOR_MODEL
from ctb.supervisor.contract import PositionSnapshot, parse_proposal, validate_proposal
from ctb.supervisor.provider import OpenRouterSupervisorClient, SupervisorModel
from ctb.supervisor.worker import ModelUnavailable

CANDIDATES = (
    SupervisorModel(DEFAULT_SUPERVISOR_MODEL, "DeepSeek V4.1 Flash"),
    SupervisorModel("openai/gpt-5.4-mini", "GPT-5.4 Mini"),
    SupervisorModel("anthropic/claude-sonnet-4.6", "Claude Sonnet 4.6"),
)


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
        p = PositionSnapshot("fixture", i+1, i+1, f"SYNTH-{i+1}", item["side"], .1, 1000, 1500,
                             100 if long else 110, 104 if long else 106, 120 if long else 90,
                             item.get("bid", 110 if long else item.get("ask", 100)-1),
                             item.get("ask", item.get("bid", 110)+1 if long else 100),
                             1099, 1, 1, 2, 2, 10, "EUR", 10)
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
            action, status = None, "error"
            try:
                response = await client.analyze(m.id, case.dossier.model_payload())
                latencies.append(response.latency_ms)
                if response.cost_usd is not None:
                    costs.append(response.cost_usd)
                try:
                    parsed = parse_proposal(response.payload)
                    status = validate_proposal(parsed, case.dossier, case.dossier.snapshot, now=1100).status
                    action = parsed.action
                except ValueError:
                    status = "invalid"
            except ModelUnavailable:
                pass
            valid = status in ("accepted", "abstain")
            outcomes.append({"case":case.label, "status":status, "action":action, "valid":valid,
                             "useful": valid and action in case.expected})
        report.append({"model_id":m.id, "calls":len(fixtures), "valid":sum(r["valid"] for r in outcomes),
                       "useful":sum(r["useful"] for r in outcomes), "known_cost_usd":sum(costs) if costs else None,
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
