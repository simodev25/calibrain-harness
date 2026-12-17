"""Score the frozen Jev fixture comparison, separately from prediction collection."""
from __future__ import annotations

import random
from collections import defaultdict
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import UTC, date, datetime
from statistics import mean
from typing import Literal

from .jev_residual_shadow import HORIZON, HORIZON_MIN, Arm, Opportunity, _aware, _bounded, _finite, _utc

ARMS: tuple[Arm, ...] = ("A", "B", "C")
COMPARISONS: tuple[Arm, ...] = ("A", "C")
GATE_KEYS = ("B", "B-A", "B-C")


@dataclass(frozen=True)
class FrozenRun:
    id: str
    session_dates: tuple[date, ...]
    closes_at: datetime
    min_response_coverage: float
    min_path_coverage: float
    min_scored_days: int
    bootstrap_draws: int = 10_000
    seed: int = 16122026

    def __post_init__(self) -> None:
        if not (
            self.id and len(self.session_dates) == 20
            and tuple(sorted(set(self.session_dates))) == self.session_dates
            and _aware(self.closes_at) and self.closes_at.astimezone(UTC).date() >= self.session_dates[-1]
            and _bounded(self.min_response_coverage, 0, 1)
            and _bounded(self.min_path_coverage, 0, 1)
            and 1 <= self.min_scored_days <= len(self.session_dates)
            and self.bootstrap_draws >= 40
        ):
            raise ValueError("invalid frozen study")
        object.__setattr__(self, "closes_at", _utc(self.closes_at))


@dataclass(frozen=True)
class Outcome:
    """Nominal R already includes costs; no path means both sides are unscorable."""
    available_at: datetime
    direction: int | None
    long_r: float | None
    short_r: float | None

    def __post_init__(self) -> None:
        object.__setattr__(self, "available_at", _utc(self.available_at))


@dataclass(frozen=True)
class Coverage:
    opportunities: int
    valid: dict[Arm, int]
    labels: int
    paths: int
    scored_days: int
    path_pairs: dict[str, int]


@dataclass(frozen=True)
class PairedBrier:
    n: int
    mean: float | None


@dataclass(frozen=True)
class Economics:
    means: dict[Arm, float]
    deltas: dict[str, float]
    lower: dict[str, float]


@dataclass(frozen=True)
class Evaluation:
    status: Literal["not_ready", "inconclusive", "do_not_advance", "advance"]
    coverage: Coverage | None = None
    brier: dict[str, PairedBrier] | None = None
    direction_disagreements: dict[str, int] | None = None
    nominal: Economics | None = None
    stress: Economics | None = None


def _probabilities(row: Opportunity) -> dict[Arm, float | None]:
    result: dict[Arm, float | None] = {}
    for arm in ARMS:
        pred = row.predictions.get(arm)
        p = None
        if (
            pred and pred.status == "ok" and _bounded(pred.p, 0, 1) and _aware(pred.received_at)
            and row.snapshot.available_at <= pred.received_at <= row.deadline
        ):
            p = pred.p
        result[arm] = p
    return result


def _side(p: float | None) -> int:
    if p is None or p == 0.5:
        return 0
    return 1 if p > 0.5 else -1


def _score_economy(
    blocks: dict[date, list[tuple[float, ...]]], *, stress: bool, draws: int, seed: int,
) -> Economics:
    offset = 3 if stress else 0
    days = []
    for _, values in sorted(blocks.items()):
        totals = tuple(sum(row[i + offset] for row in values) for i in range(3))
        days.append((len(values), *totals))
    count = sum(day[0] for day in days)
    a, b, c = (sum(day[i] for day in days) / count for i in (1, 2, 3))
    rng = random.Random(seed)
    dist = {key: [] for key in GATE_KEYS}
    for _ in range(draws):
        sample = rng.choices(days, k=len(days))
        size = sum(day[0] for day in sample)
        x, y, z = (sum(day[i] for day in sample) / size for i in (1, 2, 3))
        for key, v in zip(GATE_KEYS, (y, y - x, y - z)):
            dist[key].append(v)
    # One-sided absolute gate and Bonferroni for the two paired improvements.
    lower = {key: sorted(dist[key])[max(0, int(draws * q) - 1)]
             for key, q in zip(GATE_KEYS, (0.05, 0.025, 0.025))}
    return Economics({"A": a, "B": b, "C": c}, {"B-A": b - a, "B-C": b - c}, lower)


def evaluate(
    run: FrozenRun, rows: Sequence[Opportunity], outcomes: Mapping[str, Outcome], *, as_of: datetime,
) -> Evaluation:
    if not _aware(as_of):
        raise ValueError("evaluation clock must have a timezone")
    as_of = _utc(as_of)
    if as_of < run.closes_at:
        return Evaluation("not_ready")
    seen: set[str] = set()
    sessions = set(run.session_dates)
    for row in rows:
        shot = row.snapshot
        if not (
            row.run_id == run.id and shot.id not in seen and shot.horizon_min == HORIZON_MIN
            and all(_aware(ts) for ts in (shot.bar_close_at, shot.available_at, row.deadline))
            and shot.bar_close_at.astimezone(UTC).date() in sessions
            and shot.bar_close_at <= shot.available_at < run.closes_at and shot.available_at <= row.deadline
            and row.deadline < shot.bar_close_at + HORIZON and _finite(shot.sl_bp) and shot.sl_bp > 0
        ):
            raise ValueError("out-of-window, duplicate, or foreign opportunity")
        seen.add(shot.id)
    if any(row.snapshot.bar_close_at + HORIZON > as_of for row in rows):
        return Evaluation("not_ready")

    valid = dict.fromkeys(ARMS, 0)
    disagreements = {f"B-{arm}": 0 for arm in COMPARISONS}
    brier: dict[str, list[float]] = {key: [] for key in disagreements}
    path_pairs = dict.fromkeys(disagreements, 0)
    blocks: dict[date, list[tuple[float, ...]]] = defaultdict(list)
    labels = paths = 0
    for row in sorted(rows, key=lambda r: r.snapshot.id):
        shot = row.snapshot
        p = _probabilities(row)
        sides = {arm: _side(p[arm]) for arm in ARMS}
        for arm in ARMS:
            valid[arm] += p[arm] is not None
        for arm in COMPARISONS:
            disagreements[f"B-{arm}"] += sides["B"] * sides[arm] == -1
        outcome = outcomes.get(shot.id)
        if not (
            outcome and _aware(outcome.available_at)
            and shot.bar_close_at + HORIZON <= outcome.available_at <= as_of
        ):
            continue
        if type(outcome.direction) is int and outcome.direction in (0, 1):
            labels += 1
            for arm in COMPARISONS:
                if p["B"] is not None and p[arm] is not None:
                    brier[f"B-{arm}"].append((p["B"] - outcome.direction) ** 2 - (p[arm] - outcome.direction) ** 2)
        if not (_finite(outcome.long_r) and _finite(outcome.short_r)):
            continue
        paths += 1
        for arm in COMPARISONS:
            path_pairs[f"B-{arm}"] += p["B"] is not None and p[arm] is not None
        values = {1: outcome.long_r, -1: outcome.short_r, 0: 0.0}
        nominal = tuple(values[sides[arm]] for arm in ARMS)
        stress = tuple(r - (1 / shot.sl_bp if sides[arm] else 0) for arm, r in zip(ARMS, nominal))
        blocks[shot.bar_close_at.astimezone(UTC).date()].append(nominal + stress)

    coverage = Coverage(len(rows), valid, labels, paths, len(blocks), path_pairs)
    measures = {key: PairedBrier(len(values), mean(values) if values else None) for key, values in brier.items()}
    if (
        not rows or len(blocks) < max(2, run.min_scored_days) or paths / len(rows) < run.min_path_coverage
        or min(valid.values()) / len(rows) < run.min_response_coverage
        or not min(path_pairs.values()) or min(path_pairs.values()) / paths < run.min_response_coverage
    ):
        return Evaluation("inconclusive", coverage, measures, disagreements)
    nominal = _score_economy(blocks, stress=False, draws=run.bootstrap_draws, seed=run.seed)
    stress = _score_economy(blocks, stress=True, draws=run.bootstrap_draws, seed=run.seed)
    passed = all(value > 0 for metric in (nominal, stress) for value in metric.lower.values())
    return Evaluation("advance" if passed else "do_not_advance", coverage, measures, disagreements, nominal, stress)
