"""Causal price features and exploratory forecasts; no order or promotion capability."""
from __future__ import annotations

from collections import defaultdict, deque
from dataclasses import asdict, dataclass
from hashlib import sha256
from itertools import permutations
import math
import operator
import random
from statistics import median

from ..backtest.history import canonical
from ..quant import correlation
from .data import Bar, DELAY, FRAMES

FEATURES = {"return": "ret", "return_zscore": "return_zscore", "acceleration": "acceleration"}
OPS = {">": operator.gt, ">=": operator.ge, "<": operator.lt, "<=": operator.le}


@dataclass(frozen=True)
class Feature:
    bar: Bar
    ret: float | None
    return_zscore: float | None
    acceleration: float | None
    ret_ready: int | None = None
    z_ready: int | None = None
    acceleration_ready: int | None = None


def features(series: dict[str, list[Bar]], minutes: int, *, window: int = 24) -> dict[str, dict[int, Feature]]:
    if minutes not in FRAMES or not 2 <= window <= 250:
        raise ValueError("Unsupported feature cadence or window")
    panel = {}
    for symbol, bars in series.items():
        history = deque(maxlen=window)
        previous = None
        out = {}
        for bar in bars:
            ret = score = acceleration = ret_ready = z_ready = acceleration_ready = None
            if previous is not None and previous.end == bar.start and previous.available <= bar.available:
                ret = math.log(bar.close) - math.log(previous.close)
                ret_ready = max(bar.available, bar.ingested, previous.available, previous.ingested)
                if history:
                    acceleration = ret - history[-1][0]
                    acceleration_ready = max(ret_ready, history[-1][1])
                if len(history) == window:
                    center = median(x for x, _ in history)
                    mad = median(abs(x - center) for x, _ in history)
                    if mad > 0:
                        score = (ret - center) / (1.4826 * mad)
                        z_ready = max(ret_ready, max(at for _, at in history))
                history.append((ret, ret_ready))
            else:
                history.clear()
            out[bar.end] = Feature(bar, ret, score, acceleration, ret_ready, z_ready, acceleration_ready)
            previous = bar
        panel[symbol] = out
    return panel


@dataclass(frozen=True, order=True)
class Condition:
    symbol: str
    feature: str
    operator: str
    value: float

    def __post_init__(self):
        bound = 20 if self.feature == "return_zscore" else 1
        if (not isinstance(self.symbol, str) or not isinstance(self.feature, str) or self.feature not in FEATURES
                or not isinstance(self.operator, str) or self.operator not in OPS
                or type(self.value) not in (int, float) or not -bound <= self.value <= bound):
            raise ValueError("Invalid feature comparison")


def _canonical_conditions(conditions):
    bounds = defaultdict(dict)
    for c in conditions:
        lower = c.operator.startswith(">")
        group = bounds[c.symbol, c.feature]
        old = group.get(lower)
        if old is None or ((c.value if lower else -c.value), len(c.operator) == 1) > (
                (old.value if lower else -old.value), len(old.operator) == 1):
            group[lower] = c
    for group in bounds.values():
        lower, upper = group.get(True), group.get(False)
        if lower and upper and (lower.value > upper.value or lower.value == upper.value and (
                lower.operator == ">" or upper.operator == "<")):
            raise ValueError("Contradictory XASSET rule conditions")
    return tuple(sorted(c for group in bounds.values() for c in group.values()))


@dataclass(frozen=True)
class Rule:
    sources: tuple[str, ...]
    target: str
    minutes: int
    lag_bars: int
    horizon_bars: int
    conditions: tuple[Condition, ...] = ()
    schema_version: int = 1
    model: str = "linear"

    def __post_init__(self):
        if (not isinstance(self.sources, tuple) or not 1 <= len(self.sources) <= 3
                or not all(isinstance(s, str) for s in (*self.sources, self.target))
                or len(set(self.sources)) != len(self.sources) or self.target in self.sources
                or type(self.minutes) is not int or self.minutes not in FRAMES
                or type(self.schema_version) is not int or self.schema_version != 1
                or self.model not in ("linear","quadratic")
                or type(self.lag_bars) is not int or not 1 <= self.lag_bars <= min(60, max(1, 240 // self.minutes))
                or type(self.horizon_bars) is not int or not 1 <= self.horizon_bars <= min(24, max(1, 240 // self.minutes))
                or not isinstance(self.conditions, tuple) or len(self.conditions) > 3
                or any(not isinstance(c, Condition) or c.symbol not in self.sources for c in self.conditions)):
            raise ValueError("Invalid XASSET rule")
        object.__setattr__(self, "conditions", _canonical_conditions(self.conditions))

    @classmethod
    def parse(cls, raw: dict, universe: set[str]) -> Rule:
        keys = {"sources", "target", "minutes", "lag_bars", "horizon_bars", "conditions", "schema_version"}
        try:
            if not isinstance(raw, dict) or set(raw) not in (keys,keys | {"model"}):
                raise ValueError
            if (not isinstance(raw["sources"], (list, tuple)) or not isinstance(raw["conditions"], (list, tuple))
                    or not 1 <= len(raw["sources"]) <= 3 or len(raw["conditions"]) > 3):
                raise ValueError
            rule = cls(**{**raw, "sources": tuple(raw["sources"]),
                          "conditions": tuple(Condition(**c) for c in raw["conditions"])})
        except (ValueError, TypeError) as exc:
            raise ValueError("Invalid XASSET rule payload") from exc
        if not {rule.target, *rule.sources} <= universe:
            raise ValueError("Rule references unavailable instruments")
        return rule

    def document(self) -> dict:
        doc = asdict(self)
        if self.model == "linear":
            doc.pop("model")  # Existing linear signatures and archives are unchanged.
        return {**doc, "sources": sorted(self.sources),
                "conditions": [{**asdict(c), "value": float(c.value) or 0.0} for c in sorted(set(self.conditions))]}

    @property
    def signature(self) -> str:
        return sha256(canonical(self.document())).hexdigest()

    @property
    def source_width(self) -> int:
        return len(self.sources)*(2 if self.model=="quadratic" else 1)

    def source_vector(self, returns) -> tuple[float, ...]:
        original = tuple(returns[s] for s in sorted(self.sources))
        return original + tuple(x*x for x in original) if self.model=="quadratic" else original


@dataclass(frozen=True)
class Sample:
    decision: int
    entry: int
    label_end: int  # availability, not bar end
    target_ret: float
    common: float | None
    sources: tuple[float, ...]
    active: bool
    y: float
    quadratic: bool = False


def rows_for(panel: dict[str, dict[int, Feature]], rule: Rule, *, controls: tuple[str, ...] = (),
             decision_delay: int = DELAY, observed: bool = False, outcome_stop: int | None = None,
             coverage: dict[str, int] | None = None, decision_closes: tuple[int, ...] | None = None) -> list[Sample]:
    step = rule.minutes * 60
    if not DELAY <= decision_delay < step:
        raise ValueError("Decision must precede the earliest target entry")

    def available(f: Feature) -> int:
        return max(f.bar.available, f.bar.ingested) if observed else f.bar.available

    def ready(f: Feature, key: str, decision: int) -> bool:
        if not observed:
            return f.bar.available <= decision
        timestamp = getattr(f, key)
        return timestamp is not None and timestamp <= decision

    target = panel[rule.target]
    controls = tuple(sorted(set(controls) - {rule.target, *rule.sources}))
    output = []
    total = rule.lag_bars + rule.horizon_bars
    if coverage is not None:
        coverage.update(target_decisions=0, eligible_triggers=0, fitting_paths=0, missing_target_paths=0,
                        missing_target_decisions=0, missing_or_late_inputs=0)
    for stamp in target if decision_closes is None else decision_closes:
        if outcome_stop is not None and stamp + step*total + DELAY >= outcome_stop:
            continue
        if coverage is not None:
            coverage["target_decisions"] += 1
        decision = stamp + decision_delay
        current = target.get(stamp)
        if current is None or current.ret is None or not ready(current, "ret_ready", decision):
            if coverage is not None:
                coverage["missing_target_decisions"] += current is None
                coverage["missing_or_late_inputs"] += 1
            continue
        source = {s: panel[s].get(stamp) for s in rule.sources}
        common = [panel[s].get(stamp) for s in controls]
        if any(f is None or f.ret is None or not ready(f, "ret_ready", decision) for f in (*source.values(), *common)):
            if coverage is not None:
                coverage["missing_or_late_inputs"] += 1
            continue
        clocks = {"return": "ret_ready", "return_zscore": "z_ready", "acceleration": "acceleration_ready"}
        if observed and any(not ready(source[c.symbol], clocks[c.feature], decision) for c in rule.conditions):
            if coverage is not None:
                coverage["missing_or_late_inputs"] += 1
            continue
        values = [getattr(source[c.symbol], FEATURES[c.feature]) for c in rule.conditions]
        if any(v is None for v in values):
            if coverage is not None:
                coverage["missing_or_late_inputs"] += 1
            continue
        active = all(OPS[c.operator](v, c.value) for c, v in zip(rule.conditions, values))
        if active and coverage is not None:
            coverage["eligible_triggers"] += 1
        path = [target.get(stamp + step * offset) for offset in range(1, total + 1)]
        if any(f is None or f.bar.start != stamp + step * offset for offset, f in enumerate(path)) or (
            outcome_stop is not None and any(available(f) >= outcome_stop for f in path)
        ):
            if active and coverage is not None:
                coverage["missing_target_paths"] += 1
            continue
        if active and coverage is not None:
            coverage["fitting_paths"] += 1
        entry, exit_ = path[rule.lag_bars - 1].bar, path[-1].bar
        output.append(Sample(decision, entry.end, max(available(f) for f in path), current.ret,
                             sum(f.ret for f in common) / len(common) if common else None,
                             rule.source_vector({s:f.ret for s,f in source.items()}), active,
                             math.log(exit_.close) - math.log(entry.close),rule.model=="quadratic"))
    return output


def _rank(values: list[float]) -> list[float]:
    order = sorted(range(len(values)), key=values.__getitem__)
    ranks = [0.] * len(values)
    a = 0
    while a < len(order):
        b = a + 1
        while b < len(order) and values[order[a]] == values[order[b]]:
            b += 1
        for i in order[a:b]:
            ranks[i] = (a + b - 1) / 2
        a = b
    return ranks


def simultaneous(panel, *, method: str = "pearson", since: int = 0, until: int = 2**63 - 1,
                 observed: bool = False) -> list[dict]:
    if method not in ("pearson", "spearman"):
        raise ValueError("Unknown correlation method")
    keys = sorted(panel)
    keyed = {s: {t: f.ret for t, f in panel[s].items() if since <= t <= until and f.ret is not None
                 and (ready := f.ret_ready if observed else f.bar.available) is not None and ready <= until}
             for s in keys}
    result = []
    for a in keys:
        for b in keys:
            valid = [(x, keyed[b][t]) for t, x in keyed[a].items() if t in keyed[b]]
            x, y = map(list, zip(*valid)) if valid else ([], [])
            result.append({"source": a, "target": b, "n": len(x), "method": method,
                           "correlation": correlation(_rank(x), _rank(y)) if method == "spearman" else correlation(x, y)})
    return result


def screen(panel, minutes: int, *, lags=(1, 3), horizons=(1, 3)) -> list[dict]:
    keys = sorted(panel)
    step = minutes * 60
    labels = {}
    for symbol in keys:
        series = panel[symbol]
        contiguity = {}
        logs = {t:math.log(f.bar.close) for t,f in series.items()}
        for t in sorted(series,reverse=True):
            following = series.get(t+step)
            contiguity[t] = 1+contiguity[t+step] if following is not None and following.bar.start == t else 0
        for lag in lags:
            for horizon in horizons:
                # Construct future paths once per target and keep the same timestamp
                # order as rows_for. Ranking still uses exactly the pairwise sample.
                labels[symbol,lag,horizon] = [(t,logs[t+step*(lag+horizon)]-logs[t+step*lag])
                    for t,f in series.items() if f.ret is not None and f.bar.available <= t+DELAY
                    and contiguity[t] >= lag+horizon]
    result = []
    for a, b in permutations(keys, 2):
        left = panel[a]
        for lag in lags:
            for horizon in horizons:
                Rule((a,), b, minutes, lag, horizon)  # Apply the same bounded rule contract.
                pairs = [(f.ret,y) for t,y in labels[b,lag,horizon]
                         if (f:=left.get(t)) is not None and f.ret is not None and f.bar.available <= t+DELAY]
                x, y = map(list, zip(*pairs)) if pairs else ([], [])
                result.append({"source": a, "target": b, "lag_bars": lag, "horizon_bars": horizon,
                               "n": len(pairs), "correlation": correlation(x, y)})
    return result


def _inputs(row: Sample, model: str) -> tuple[float, ...]:
    if model == "historical":
        return ()
    xs = (row.target_ret,)
    if model in ("common", "full", "linear_sources") and row.common is not None:
        xs += (row.common,)
    if row.quadratic:
        xs += tuple(x*x for x in xs)
    if model == "full":
        xs += row.sources
    elif model == "linear_sources":
        xs += row.sources[:len(row.sources)//2]
    return xs


def _fit(train: list[Sample], model: str):
    """Centered ridge (λ/N = .01), fitted only on passed training observations."""
    xs = [_inputs(r, model) for r in train]
    n = len(train)
    y = sum(r.y for r in train) / n
    cols = list(zip(*xs))
    center = [sum(col) / n for col in cols]
    scales = [math.sqrt(sum((x - m)**2 for x in col) / n) or 1. for col, m in zip(cols, center)]
    cols = [[(x - m) / s for x in col] for col, m, s in zip(cols, center, scales)]
    # Ridge would otherwise halve the shrinkage of a perfectly duplicated factor,
    # incorrectly crediting the added source with predictive information.
    k = len(cols)
    trans = [[float(i == j) for j in range(k)] for i in range(k)]
    if model in ("full","linear_sources"):
        # Fold-local orthogonalization. Keep the baseline fit unchanged while
        # requiring each new column to contribute information outside its span.
        base_width = len(_inputs(train[0],"common"))
        basis = []
        for i, col in enumerate(cols):
            if i < base_width and any(col == c or all(a == -b for a, b in zip(col, c)) for c in cols[:i]):
                cols[i] = [0.] * n
                continue
            z, transform = list(col), trans[i][:]
            for vector, mapping in basis:
                weight = math.fsum(a*b for a, b in zip(z, vector))
                z = [a-weight*b for a, b in zip(z, vector)]
                transform = [a-weight*b for a, b in zip(transform, mapping)]
            magnitude = math.sqrt(math.fsum(v*v for v in z))
            if magnitude <= 1e-10 * math.sqrt(n):
                if i >= base_width:
                    cols[i] = [0.] * n
                continue
            basis.append(([v/magnitude for v in z], [v/magnitude for v in transform]))
            if i >= base_width:
                cols[i], trans[i] = z, transform
    else:
        for i, col in enumerate(cols):
            if any(col == earlier or all(a == -b for a, b in zip(col, earlier)) for earlier in cols[:i]):
                cols[i] = [0.] * n
    matrix = [[sum(a*b for a, b in zip(left, right)) / n + (.01 if i == j else 0)
               for j, right in enumerate(cols)] + [sum(x*(r.y-y) for x, r in zip(left, train)) / n]
              for i, left in enumerate(cols)]
    for i, row in enumerate(matrix):
        pivot = row[i]
        row[:] = [v / pivot for v in row]
        for j, other in enumerate(matrix):
            if j != i:
                value = other[i]
                other[:] = [a - value*b for a, b in zip(other, row)]
    return y, center, scales, [math.fsum(row[-1]*trans[i][j] for i, row in enumerate(matrix)) for j in range(k)]


def _forecast(fit, row: Sample, model: str) -> float:
    y, center, scales, coeff = fit
    return y + sum(b * (x - m) / s for x, m, s, b in zip(_inputs(row, model), center, scales, coeff))


def _evaluate_fold(train, test) -> list[tuple[int, float, float, float, float]]:
    models = ("historical", "target", "common", "full")
    if train[0].quadratic:
        models += ("linear_sources",)
    fit = [_fit(train, model) for model in models]
    return [(r.decision, *((_forecast(f, r, model) - r.y)**2 for f, model in zip(fit, models))) for r in test]


def _summarize(losses, *, step, seed, folds, common) -> dict:
    if not losses:
        return {"n": 0, "folds_scored": 0, "reason": "INSUFFICIENT_OBSERVATIONS"}
    comparison = 3 if common else 2
    n = len(losses)
    means = [sum(row[i] for row in losses) / n for i in range(1, 5)]
    blocks = defaultdict(list)
    for row in losses:
        blocks[row[0] // (32 * step)].append(row[comparison] - row[4])
    groups = [(sum(vals), len(vals)) for vals in blocks.values()]
    ci = None
    if len(groups) >= 12:
        rng = random.Random(seed)
        scores = []
        for _ in range(400):
            drawn = rng.choices(groups, k=len(groups))
            scores.append(sum(x for x, _ in drawn) / sum(k for _, k in drawn))
        scores.sort()
        ci = [scores[9], scores[389]]
    base = means[comparison - 1]
    results = {"n": n, "folds_scored": len(folds), "folds": folds, "bootstrap_blocks": len(groups),
            "comparison": "target_and_common" if common else "target_only",
            "mse_historical": means[0], "mse_target_only": means[1], "mse_common": means[2] if common else None,
            "mse_full": means[3], "mse_skill": 1 - means[3] / base if base > 0 else None, "improvement_ci95": ci}
    if len(losses[0]) == 6:
        linear = sum(row[5] for row in losses)/n
        results.update(mse_linear_sources=linear, nonlinear_incremental_skill=1-means[3]/linear if linear > 0 else None)
    return results


def _nonoverlap(rows):
    end = -1
    for row in rows:
        if row.active and row.entry >= end:
            yield row
            end = row.label_end


def walk_forward(rows: list[Sample], *, start: int, stop: int, step: int, seed: int = 42,
                 expanding: bool = True) -> dict:
    """Five chronological folds, one-bar embargo and exact label-availability purge."""
    losses, folds = [], []
    common = bool(rows and rows[0].common is not None)
    for fold in range(5, 10):
        lo = start + fold * (stop - start) // 10
        hi = start + (fold + 1) * (stop - start) // 10
        lower = start if expanding else start + (fold - 5) * (stop - start) // 10
        train = [r for r in rows if r.active and lower <= r.decision < lo and r.label_end < lo - step]
        test = list(_nonoverlap(r for r in rows if lo <= r.decision and r.label_end < hi))
        if len(train) < 60 or len(test) < 12:
            continue
        scored = _evaluate_fold(train, test)
        losses.extend(scored)
        index = 3 if common else 2
        folds.append({"from": lo, "to": hi, "train_n": len(train), "test_n": len(test),
                      "last_train_label": train[-1].label_end,
                      "mse_improvement": sum(row[index] - row[4] for row in scored) / len(scored)})
    return _summarize(losses, step=step, seed=seed, folds=folds, common=common)
