"""Pure scoring and calendar-time diagnostics for the frozen G01 protocol."""

from __future__ import annotations

from collections.abc import Iterable
from datetime import date, timedelta
from itertools import combinations
from math import e, fsum, isfinite, sqrt, ulp
from random import Random
from statistics import NormalDist, fmean, quantiles, stdev
from typing import TypedDict


_DAYS_PER_YEAR = 252
_BLOCK_WEEKS = 4
_CSCV_BLOCKS = 8
_MIN_DSR_WEEKS = 8
_EULER_GAMMA = 0.5772156649015329


class DailyRow(TypedDict):
    day: str
    side: int | None
    net: float | None
    notional: float | None


def _iso_day(value: str) -> date:
    day = date.fromisoformat(value)
    if day.isoformat() != value:
        raise ValueError(f"Expected YYYY-MM-DD, got {value!r}")
    return day


def _check_finite(value: float | None) -> None:
    if value is not None and not isfinite(value):
        raise ValueError("Use None for unknown observations; numbers must be finite")


def _monday(day: date) -> date:
    return day - timedelta(days=day.weekday())


def _dated_rows(rows: Iterable[DailyRow], capital: float) -> list[tuple[date, DailyRow]]:
    if not isfinite(capital) or capital <= 0:
        raise ValueError("capital must be positive and finite")
    dated = []
    for row in rows:
        day = _iso_day(row["day"])
        if dated and day <= dated[-1][0]:
            raise ValueError("Rows must have unique, ascending dates")
        _check_finite(row["net"])
        _check_finite(row["notional"])
        if row["side"] not in (None, -1, 0, 1) or (
            row["notional"] is not None and row["notional"] < 0
        ):
            raise ValueError("Invalid side or negative entry notional")
        dated.append((day, row))
    return dated


def _curve(dated: list[tuple[date, DailyRow]], capital: float) -> list[list[str | float | None]]:
    pnl = peak_pnl = 0.0
    points = []
    for _, row in dated:
        net = row["net"]
        if net is None:
            points.append([row["day"], None, None])
            continue
        pnl += net
        peak_pnl = max(peak_pnl, pnl)
        drawdown = (peak_pnl - pnl) / (capital + peak_pnl)
        points.append([row["day"], capital + pnl, drawdown])
    return points


def curve(rows: Iterable[DailyRow], capital: float = 100_000) -> list[list[str | float | None]]:
    """Dated closed-equity points. After each null gap, resume the observed ledger only."""
    return _curve(_dated_rows(rows, capital), capital)


def metrics(rows: Iterable[DailyRow], capital: float = 100_000) -> dict[str, float | int | None]:
    """Score known scheduled opportunities, including abstentions, at fixed capital.

    Sharpe uses sample volatility, and Sortino uses the RMS shortfall below zero
    across all observations; both scale by sqrt(252). Calmar uses a simple
    252-opportunity return over observed closed-equity drawdown, not CAGR.
    Turnover is twice known entry notional, including entries without a known
    exit, over capital. This approximates exit notional; absent required fill
    metadata makes turnover unavailable and other unknowns can understate it.
    """
    dated = _dated_rows(rows, capital)
    observed = [row["net"] for _, row in dated if row["net"] is not None]
    active = [(day, row) for day, row in dated if row["side"] in (-1, 1)]
    closed = [(day, row["net"]) for day, row in active if row["net"] is not None]
    n = len(observed)
    net = fsum(observed) if n else None
    mean = net / n if net is not None else None
    winners = fsum(value for _, value in closed if value > 0)
    losses = -fsum(value for _, value in closed if value < 0)
    vol = stdev(observed) if n > 1 else 0.0
    downside = sqrt(fsum(min(value, 0.0) ** 2 for value in observed) / n) if n else 0.0
    max_dd = max((dd for _, _, dd in _curve(dated, capital) if dd is not None), default=None)
    notionals = [row["notional"] for _, row in active if row["notional"] is not None]
    missing_notional = any(row["net"] is not None and row["notional"] is None for _, row in active)
    return {
        "net_usd": net,
        "mean_usd": mean,
        "net_return": net / capital if net is not None else None,
        "trades": len(closed),
        "expectancy_usd": fsum(value for _, value in closed) / len(closed) if closed else None,
        "profit_factor": winners / losses if losses else None,
        "sharpe": sqrt(_DAYS_PER_YEAR) * mean / vol if vol else None,
        "sortino": sqrt(_DAYS_PER_YEAR) * mean / downside if downside else None,
        "calmar": _DAYS_PER_YEAR * mean / capital / max_dd if max_dd else None,
        "max_drawdown": max_dd,
        "active_weeks": len({_monday(day) for day, _ in closed}),
        "observations": n,
        "coverage": n / len(dated) if dated else 0.0,
        "turnover": 2 * fsum(notionals) / capital if (n or notionals) and not missing_notional else None,
    }


def _dated_values(values: dict[str, float | None]) -> dict[date, float | None]:
    dated = {}
    for day, value in sorted(values.items()):
        _check_finite(value)
        dated[_iso_day(day)] = value
    return dated


def _week_axis(days: Iterable[date]) -> list[date]:
    days = list(days)
    if not days:
        return []
    first, last = _monday(min(days)), _monday(max(days))
    return [first + timedelta(weeks=i) for i in range((last - first).days // 7 + 1)]


def block_test(
    values: dict[str, float | None], *, seed: int = 0, draws: int = 2000,
) -> dict[str, float | int | str | None]:
    """Estimate paired mean net USD per observed opportunity against H0: mean <= 0.

    Supply exact-date candidate-minus-reference differences; None is unpaired.
    Sample overlapping four-ISO-week windows with replacement, retaining empty
    weeks and trimming the last draw to the original calendar length. Recompute
    the mean per paired day (not per week) inside each draw. The CI is percentile
    and p uses the bootstrap mean minus the observed mean as the null statistic,
    with a Monte Carlo +1 correction. `blocks` counts overlapping start positions,
    not independent samples. At least two block lengths of observed weeks are
    required. Empty resamples or a point-mass distribution invalidate inference.
    """
    if draws < 2:
        raise ValueError("At least two bootstrap draws are required")
    dated = _dated_values(values)
    weeks = _week_axis(dated)
    weekly: dict[date, list[float]] = {}
    for day, value in dated.items():
        if value is not None:
            weekly.setdefault(_monday(day), []).append(value)
    known = [value for week in weekly.values() for value in week]
    n = len(known)
    mean = fsum(known) / n if n else None
    n_weeks = len(weeks)
    n_blocks = max(n_weeks - _BLOCK_WEEKS + 1, 0)
    result = {
        "mean_usd": mean, "low": None, "high": None, "p": None,
        "weeks": n_weeks, "observations": n, "observed_weeks": len(weekly),
        "blocks": n_blocks, "block_weeks": _BLOCK_WEEKS,
        "draws": draws, "draws_used": 0, "reason": None,
    }
    if mean is None:
        return {**result, "reason": "no_observations"}
    if len(weekly) < 2 * _BLOCK_WEEKS:
        return {**result, "reason": "insufficient_observed_weeks"}
    if min(known) == max(known):
        return {**result, "reason": "degenerate_bootstrap"}

    # Cache each window's paired sum and observation count. For the last draw,
    # take the prefix of a full moving window, not a new shorter-window grid.
    sums = [fsum(weekly.get(week, ())) for week in weeks]
    counts = [len(weekly.get(week, ())) for week in weeks]
    whole, tail = divmod(n_weeks, _BLOCK_WEEKS)
    lengths = [_BLOCK_WEEKS] * whole + ([tail] if tail else [])
    windows = {
        length: [(fsum(sums[i:i + length]), sum(counts[i:i + length])) for i in range(n_blocks)]
        for length in set(lengths)
    }
    rng = Random(seed)
    sampled_means = []
    for _ in range(draws):
        sample = [windows[length][rng.randrange(n_blocks)] for length in lengths]
        count = sum(count for _, count in sample)
        if count:
            sampled_means.append(fsum(total for total, _ in sample) / count)
    result["draws_used"] = len(sampled_means)
    if len(sampled_means) < draws:
        return {**result, "reason": "empty_resample"}
    # Nested sums followed by division can make an exact point mass appear a
    # few rounding units wide when the number of paired days varies by draw.
    if max(sampled_means) - min(sampled_means) <= 8 * ulp(max(abs(value) for value in known)):
        return {**result, "reason": "degenerate_bootstrap"}
    cutoffs = quantiles(sampled_means, n=40, method="inclusive")
    exceed = sum(value - mean >= mean for value in sampled_means)
    return {**result, "low": cutoffs[0], "high": cutoffs[-1], "p": (exceed + 1) / (draws + 1)}


def holm(p_values: dict[str, float | None]) -> dict[str, float | None]:
    """Holm step-down adjusted p-values; unavailable slots remain in the family."""
    for value in p_values.values():
        if value is not None and not 0 <= value <= 1:
            raise ValueError("p-values must be in [0, 1] or None")
    adjusted = dict(p_values)
    bound = 0.0
    ranked = sorted(p_values.items(), key=lambda item: 1.0 if item[1] is None else item[1])
    for rank, (key, value) in enumerate(ranked):
        bound = max(bound, min(1.0, (len(ranked) - rank) * (1.0 if value is None else value)))
        if value is not None:
            adjusted[key] = bound
    return adjusted


def _complete_weekly_totals(
    panels: dict[str, dict[date, float | None]],
    schedule: dict[date, list[date]],
) -> dict[str, dict[date, float]]:
    weekly = {}
    for key, panel in panels.items():
        totals = {}
        for week, days in schedule.items():
            observed = [value for day in days if (value := panel.get(day)) is not None]
            if len(observed) == len(days):
                totals[week] = fsum(observed)
        weekly[key] = totals
    return weekly


def _tied_sharpe(a: float, b: float) -> bool:
    return abs(a - b) <= 8 * ulp(max(abs(a), abs(b)))


def _deflated_sharpes(weekly: dict[str, dict[date, float]], trial_count: int) -> dict[str, object]:
    normal = NormalDist()
    sharpes: dict[str, float] = {}
    sampling: dict[str, float] = {}
    reasons: dict[str, str | None] = dict.fromkeys(weekly)
    dsr: dict[str, float | None] = dict.fromkeys(weekly)
    for key, series in weekly.items():
        values = list(series.values())
        n = len(values)
        if n < _MIN_DSR_WEEKS:
            reasons[key] = "insufficient_complete_weeks"
            continue
        vol = stdev(values)
        if not vol:
            reasons[key] = "zero_weekly_variance"
            continue
        mean = fmean(values)
        sharpe = sharpes[key] = mean / vol
        # Standardized central moments use population scaling and Pearson
        # kurtosis (normal = 3), not excess kurtosis.
        pop_scale = sqrt((n - 1) / n)
        z = [(value - mean) / vol / pop_scale for value in values]
        skew = fmean(v ** 3 for v in z)
        kurtosis = fmean(v ** 4 for v in z)
        variance = 1 - skew * sharpe + (kurtosis - 1) * sharpe ** 2 / 4
        if isfinite(variance) and variance > 0:
            sampling[key] = sqrt(variance / (n - 1))
        else:
            reasons[key] = "undefined_dsr_sampling_variance"

    # Bailey–López de Prado expected maximum under the zero-skill null.
    # Use the raw frozen family size, not the number of finite Sharpes.
    benchmark = None
    if len(sharpes) >= 2 and not _tied_sharpe(min(sharpes.values()), max(sharpes.values())):
        benchmark = stdev(sharpes.values()) * (
            (1 - _EULER_GAMMA) * normal.inv_cdf(1 - 1 / trial_count)
            + _EULER_GAMMA * normal.inv_cdf(1 - 1 / (trial_count * e))
        )
    for key, error in sampling.items():
        if benchmark is None:
            reasons[key] = "insufficient_trial_sharpes" if len(sharpes) < 2 else "zero_trial_sharpe_dispersion"
        else:
            dsr[key] = normal.cdf((sharpes[key] - benchmark) / error)
    return {
        "dsr": dsr, "dsr_reasons": reasons, "dsr_benchmark": benchmark,
        "weekly_sharpe": {key: sharpes.get(key) for key in weekly},
    }


def _cscv(weekly: dict[str, dict[date, float]], weeks: list[date], trial_count: int) -> dict[str, object]:
    common = set(weeks).intersection(*(series.keys() for series in weekly.values())) if weekly else set()
    size, remainder = divmod(len(weeks), _CSCV_BLOCKS)
    blocks = []
    offset = 0
    for index in range(_CSCV_BLOCKS):
        stop = offset + size + (index < remainder)
        # Remove unobserved weeks after binning, so a gap cannot move data
        # between contiguous calendar blocks.
        blocks.append([week for week in weeks[offset:stop] if week in common])
        offset = stop

    block_ids = range(_CSCV_BLOCKS)
    allocations = list(combinations(block_ids, _CSCV_BLOCKS // 2))
    result = {
        "pbo": None, "pbo_reason": None, "common_weeks": len(common),
        "cscv_block_weeks": [len(block) for block in blocks],
        "cscv_splits_total": len(allocations), "cscv_splits": 0, "cscv_undefined_splits": {},
    }
    if len(weekly) != trial_count:
        return {**result, "pbo_reason": "incomplete_trial_family"}
    if trial_count < 2:
        return {**result, "pbo_reason": "insufficient_trials"}
    if len(weeks) < _CSCV_BLOCKS:
        return {**result, "pbo_reason": "insufficient_calendar_weeks"}
    if not all(blocks):
        return {**result, "pbo_reason": "empty_cscv_block"}

    scores: dict[tuple[int, ...], list[float]] = {}
    for ids in allocations:
        dates = [week for index in ids for week in blocks[index]]
        half = []
        for series in weekly.values():
            values = [series[week] for week in dates]
            vol = stdev(values)
            if not vol:
                break
            half.append(fmean(values) / vol)
        if len(half) == trial_count:
            scores[ids] = half

    degenerate = ties = overfit = valid = 0
    for ids in allocations:
        complement = tuple(index for index in block_ids if index not in ids)
        if ids not in scores or complement not in scores:
            degenerate += 1
            continue
        ins, outs = scores[ids], scores[complement]
        best = max(ins)
        if sum(_tied_sharpe(value, best) for value in ins) != 1:
            ties += 1
            continue
        value = outs[ins.index(best)]
        tied = [_tied_sharpe(v, value) for v in outs]
        rank = 1 + sum(v < value and not tie for v, tie in zip(outs, tied)) + (sum(tied) - 1) / 2
        # Logit(rank / (trials + 1)) <= 0, without needing to take logs.
        overfit += rank <= (trial_count + 1) / 2
        valid += 1

    result["cscv_undefined_splits"] = {"zero_split_variance": degenerate, "tied_is_winners": ties}
    result["cscv_splits"] = valid
    if valid != len(allocations):
        return {**result, "pbo_reason": "undefined_cscv_splits"}
    return {**result, "pbo": overfit / valid}


def selection_diagnostics(
    panels: dict[str, dict[str, float | None]], *, trial_count: int,
) -> dict[str, object]:
    """Approximate DSR and 8-block CSCV over the frozen candidate family, not controls.

    Each panel contains dated net USD (a constant scale cancels in Sharpe).
    Include the scheduled keys even when outcomes are None: completeness is
    judged against their union. A missing week is not a zero-return week.
    Use complete weekly totals per trial for DSR and common complete weeks
    for CSCV. CSCV partitions the full calendar axis and ranks by weekly
    unannualized Sharpe; undefined or ambiguous IS winners are not discarded
    to make a PBO estimate possible. OOS ties receive midranks.
    """
    if type(trial_count) is not int or trial_count < 1 or trial_count < len(panels):
        raise ValueError("trial_count must be a positive integer covering every supplied panel")
    dated = {key: _dated_values(panel) for key, panel in panels.items()}
    days = sorted({day for panel in dated.values() for day in panel})
    schedule: dict[date, list[date]] = {}
    for day in days:
        schedule.setdefault(_monday(day), []).append(day)
    weekly = _complete_weekly_totals(dated, schedule)
    weeks = _week_axis(days)
    return {
        "trial_count": trial_count, "weeks": len(weeks),
        "complete_weeks": {key: len(series) for key, series in weekly.items()},
        **_deflated_sharpes(weekly, trial_count), **_cscv(weekly, weeks, trial_count),
        "limitations": [
            "DSR uses at least eight complete weeks and an IID moment approximation, "
            "without correcting for serial dependence or correlated variants.",
            "DSR uses the raw trial count but estimates Sharpe dispersion only from estimable "
            "trials; complete weeks can differ by trial and missingness can bias the estimate.",
            "CSCV uses common complete weeks and dependent retrospective splits. "
            "Neither diagnostic is independent prospective evidence.",
        ],
    }
