"""Score the frozen targeted ``choice-margin-v1`` shadow, separately from collection.

The primary measure is the paired Brier difference ``Choice − baseline`` over the
same opportunities, with a UTC-day block bootstrap. Secondary diagnostics never
change the verdict.
"""

from __future__ import annotations

import argparse
import json
import math
import random
from collections import defaultdict
from collections.abc import Sequence
from dataclasses import asdict, dataclass
from datetime import UTC, date, datetime
from decimal import Decimal
from pathlib import Path
from statistics import mean
from typing import Literal

from .jev_choice_shadow import ChoiceOpportunity, ChoiceShadowStore
from .jev_residual_shadow import HORIZON, _aware, _bounded, _utc

_EPS = 1e-15


@dataclass(frozen=True)
class FrozenChoiceRun:
    id: str
    session_dates: tuple[date, ...]
    closes_at: datetime
    min_response_coverage: float = 0.90
    min_label_coverage: float = 0.90
    min_scored_days: int = 15
    bootstrap_draws: int = 10_000
    seed: int = 18122026

    def __post_init__(self) -> None:
        if not (
            self.id and len(self.session_dates) == 20
            and tuple(sorted(set(self.session_dates))) == self.session_dates
            and _aware(self.closes_at)
            and self.closes_at.astimezone(UTC).date() >= self.session_dates[-1]
            and _bounded(self.min_response_coverage, 0, 1)
            and _bounded(self.min_label_coverage, 0, 1)
            and 1 <= self.min_scored_days <= len(self.session_dates)
            and self.bootstrap_draws >= 40
        ):
            raise ValueError("invalid frozen Choice run")
        object.__setattr__(self, "closes_at", _utc(self.closes_at))


@dataclass(frozen=True)
class Coverage:
    opportunities: int
    answered: int
    labelled: int
    scored_days: int


@dataclass(frozen=True)
class PairedDelta:
    n: int
    mean: float | None
    lower: float | None
    upper: float | None


@dataclass(frozen=True)
class CalibrationBucket:
    decile: int
    count: int
    predicted: float
    observed: float


@dataclass(frozen=True)
class ChoiceEvaluation:
    status: Literal["not_ready", "non_interpretable", "promising", "neutral", "degrading"]
    coverage: Coverage | None = None
    brier: PairedDelta | None = None
    log_loss: PairedDelta | None = None
    crossings: dict[str, int] | None = None
    calibration: tuple[CalibrationBucket, ...] | None = None
    operations: dict[str, object] | None = None


def _log_loss(p: float, y: int) -> float:
    q = min(max(p, _EPS), 1 - _EPS)
    return -(y * math.log(q) + (1 - y) * math.log(1 - q))


def _bootstrap_bounds(days: dict[date, list[float]], run: FrozenChoiceRun) -> tuple[float, float]:
    keys = sorted(days)
    rng = random.Random(run.seed)
    draws = run.bootstrap_draws
    samples = []
    for _ in range(draws):
        chosen = rng.choices(keys, k=len(keys))
        values = [value for key in chosen for value in days[key]]
        samples.append(sum(values) / len(values))
    samples.sort()
    return samples[int(draws * 0.025)], samples[min(draws - 1, int(draws * 0.975))]


def _paired(values: list[float], days: dict[date, list[float]], run: FrozenChoiceRun) -> PairedDelta:
    if not values:
        return PairedDelta(0, None, None, None)
    lower, upper = _bootstrap_bounds(days, run)
    return PairedDelta(len(values), mean(values), lower, upper)


def evaluate(run: FrozenChoiceRun, rows: Sequence[ChoiceOpportunity], *,
             as_of: datetime) -> ChoiceEvaluation:
    if not _aware(as_of):
        raise ValueError("evaluation clock must have a timezone")
    as_of = _utc(as_of)
    if as_of < run.closes_at:
        return ChoiceEvaluation("not_ready")

    seen: set[str] = set()
    sessions = set(run.session_dates)
    for row in rows:
        shot = row.snapshot
        if not (
            row.run_id == run.id and shot.id not in seen
            and all(_aware(ts) for ts in (shot.bar_close_at, shot.available_at, row.deadline))
            and shot.bar_close_at.astimezone(UTC).date() in sessions
            and shot.bar_close_at <= shot.available_at < run.closes_at
            and shot.available_at <= row.deadline
            and row.deadline < shot.bar_close_at + HORIZON
        ):
            raise ValueError("out-of-window, duplicate, or foreign opportunity")
        seen.add(shot.id)
    if any(row.snapshot.bar_close_at + HORIZON > as_of for row in rows):
        return ChoiceEvaluation("not_ready")

    answered = labelled = 0
    brier_values: list[float] = []
    logloss_values: list[float] = []
    brier_days: dict[date, list[float]] = defaultdict(list)
    logloss_days: dict[date, list[float]] = defaultdict(list)
    crossings = {"choice_up": 0, "choice_down": 0, "base_up": 0, "base_down": 0}
    buckets: dict[int, list[float]] = defaultdict(lambda: [0.0, 0.0, 0.0])  # sum_p, count, sum_y
    errors = 0
    latencies: list[float] = []
    cost = Decimal(0)

    for row in sorted(rows, key=lambda r: r.snapshot.id):
        shot, pred = row.snapshot, row.prediction
        if pred.latency_ms is not None:
            latencies.append(pred.latency_ms)
        if pred.cost_usd is not None:
            cost += Decimal(pred.cost_usd)
        if pred.status == "ok":
            if not _bounded(pred.p, 0, 1):
                raise ValueError("answered opportunity carries a non-finite probability")
            answered += 1
        else:
            errors += 1
        outcome = row.outcome
        if not (pred.status == "ok" and _bounded(pred.p, 0, 1) and outcome is not None):
            continue
        if shot.bar_close_at + HORIZON > outcome.observed_at:
            continue
        labelled += 1
        y, base, choice = outcome.direction, shot.p_base, pred.p
        delta = (choice - y) ** 2 - (base - y) ** 2
        brier_values.append(delta)
        logloss_values.append(_log_loss(choice, y) - _log_loss(base, y))
        day = shot.bar_close_at.astimezone(UTC).date()
        brier_days[day].append(delta)
        logloss_days[day].append(logloss_values[-1])
        crossings["choice_up"] += choice >= 0.53
        crossings["choice_down"] += choice <= 0.47
        crossings["base_up"] += base >= 0.53
        crossings["base_down"] += base <= 0.47
        bucket = buckets[min(int(choice * 10), 9)]
        bucket[0] += choice
        bucket[1] += 1
        bucket[2] += y

    coverage = Coverage(len(rows), answered, labelled, len(brier_days))
    total = len(rows)
    if (
        not rows or len(brier_days) < max(2, run.min_scored_days)
        or answered / total < run.min_response_coverage
        or labelled / total < run.min_label_coverage
    ):
        return ChoiceEvaluation("non_interpretable", coverage=coverage)

    brier = _paired(brier_values, brier_days, run)
    log_loss = _paired(logloss_values, logloss_days, run)
    calibration = tuple(
        CalibrationBucket(
            decile,
            int(buckets[decile][1]),
            (buckets[decile][0] / buckets[decile][1]) if buckets[decile][1] else 0.0,
            (buckets[decile][2] / buckets[decile][1]) if buckets[decile][1] else 0.0,
        )
        for decile in range(10)
    )
    operations = {
        "errors": errors,
        "latency_mean_ms": mean(latencies) if latencies else None,
        "cost_usd": str(cost),
    }
    if brier.upper < 0:
        status = "promising"
    elif brier.lower > 0:
        status = "degrading"
    else:
        status = "neutral"
    return ChoiceEvaluation(status, coverage, brier, log_loss, crossings, calibration, operations)


def _report(result: ChoiceEvaluation) -> dict:
    return {
        "status": result.status,
        "coverage": asdict(result.coverage) if result.coverage else None,
        "brier": asdict(result.brier) if result.brier else None,
        "log_loss": asdict(result.log_loss) if result.log_loss else None,
        "crossings": result.crossings,
        "calibration": [asdict(bucket) for bucket in result.calibration] if result.calibration else None,
        "operations": result.operations,
    }


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--store", type=Path, required=True, help="existing JFC3 Choice shadow store")
    parser.add_argument("--session-dates", required=True, help="comma-separated ISO dates of the frozen run")
    parser.add_argument("--closes-at", required=True, help="ISO-8601 UTC instant the last window matures")
    parser.add_argument("--as-of", default=None, help="ISO-8601 UTC evaluation clock; defaults to now")
    args = parser.parse_args(argv)
    sessions = tuple(date.fromisoformat(part) for part in args.session_dates.split(","))
    run = FrozenChoiceRun(args.run_id, sessions, datetime.fromisoformat(args.closes_at))
    as_of = datetime.fromisoformat(args.as_of) if args.as_of else datetime.now(UTC)
    with ChoiceShadowStore(args.store, resume=True) as store:
        rows = store.read(args.run_id)
    print(json.dumps(_report(evaluate(run, rows, as_of=as_of)), default=str), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
