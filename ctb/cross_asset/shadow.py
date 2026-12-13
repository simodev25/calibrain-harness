"""Prospective close-to-close forecasts for observation only. No broker execution API."""
from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from hashlib import sha256
import math
import sqlite3

from ..backtest.history import canonical
from .data import MarketData
from .quant import FEATURES, OPS, Rule, Sample, _forecast, features
from .research import Protocol
from .sessions import SessionCalendar
from .validation import MAX_INGEST_LAG_S, bind_holdout, input_warmups, registered

QUOTE_MAX_AGE = 20
DRIFT_WINDOWS = 30
COVERAGE_SUSPENSION = "SHADOW_COVERAGE_DEGRADATION"
SCHEMA = """
CREATE TABLE IF NOT EXISTS shadow_predictions (
    id TEXT PRIMARY KEY, market TEXT NOT NULL, minutes INTEGER NOT NULL,
    rule TEXT NOT NULL, evidence TEXT NOT NULL, version INTEGER NOT NULL,
    target TEXT NOT NULL, bar_end INTEGER NOT NULL, issued INTEGER NOT NULL,
    entry INTEGER NOT NULL, exit INTEGER NOT NULL, forecast REAL NOT NULL, baseline REAL NOT NULL,
    UNIQUE(market,minutes,rule,evidence,bar_end)
);
CREATE INDEX IF NOT EXISTS shadow_predictions_lookup ON shadow_predictions(market,target,entry,exit);
CREATE INDEX IF NOT EXISTS shadow_prediction_evidence ON shadow_predictions(market,rule,evidence,exit DESC);
CREATE TABLE IF NOT EXISTS shadow_outcomes (
    id TEXT PRIMARY KEY REFERENCES shadow_predictions(id), measured INTEGER NOT NULL,
    status TEXT NOT NULL, actual REAL
);
CREATE TABLE IF NOT EXISTS shadow_intervals (
    id TEXT PRIMARY KEY REFERENCES shadow_predictions(id), low REAL NOT NULL, high REAL NOT NULL,
    n INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS shadow_suspensions (
    market TEXT NOT NULL, rule TEXT NOT NULL, evidence TEXT NOT NULL, occurred INTEGER NOT NULL,
    reason TEXT NOT NULL, PRIMARY KEY (market,rule,evidence)
);
"""


@dataclass(frozen=True)
class ShadowSpec:
    evidence_id: str
    version: int
    expires: int
    rule: Rule
    controls: tuple[str, ...]
    artifact: dict


def validated_specs(vault, store_path, market, minutes, now) -> list[ShadowSpec]:
    result = []
    for row in registered(vault, market, now=now, include_artifacts=True)[:64]:
        contract = row.get("shadow_artifact")
        if row["state"] != "VALIDATED" or not contract or row["rule"]["minutes"] != minutes:
            continue
        protocol = Protocol(**contract["protocol"])
        if protocol.market != market:
            continue
        bind_holdout(store_path, protocol, expected=contract["binding"], reservation=(
            row["evidence"]["evidence_id"], contract["start"], contract["stop"]))
        rule = Rule.parse(row["rule"], set(protocol.symbols))
        if rule.signature != row["id"]:
            raise ValueError("Shadow rule differs from validated signature")
        result.append(ShadowSpec(row["evidence"]["evidence_id"], row["version"], row["expires"], rule,
                                 tuple(row["controls"]), contract["artifact"]))
    return result


def quote_stamp(raw: object, symbol: str, now: float) -> int | None:
    if not isinstance(raw, dict):
        return None
    stamp = raw.get("time_ms")
    bid, ask = raw.get("bid"), raw.get("ask")
    if (raw.get("symbol") != symbol or raw.get("stale") is not False or type(stamp) is not int
            or not 0 <= now - stamp / 1000 <= QUOTE_MAX_AGE
            or not all(type(v) in (float, int) and math.isfinite(v) and v > 0 for v in (bid, ask)) or ask < bid):
        return None
    return stamp // 1000


class ShadowRunner:
    def __init__(self, store: MarketData):
        self.store = store
        with store.connect() as db:
            db.executescript(SCHEMA)

    def suspensions(self, market: str) -> dict[tuple[str,str], str]:
        with self.store.connect() as db:
            return {(rule,seal):reason for rule,seal,reason in db.execute(
                "SELECT rule,evidence,reason FROM shadow_suspensions WHERE market=?",(market,))}

    def _settle(self, market, now):
        with self.store.connect() as db:
            rows = db.execute("SELECT p.id,p.target,p.minutes,p.bar_end,p.entry,p.exit,p.rule,p.evidence "
                              "FROM shadow_predictions p LEFT JOIN shadow_outcomes o ON p.id=o.id "
                              "WHERE p.market=? AND p.exit<=? AND o.id IS NULL ORDER BY p.exit LIMIT 128",
                              (market, now)).fetchall()
        for key, target, minutes, close, entry, exit_, rule, evidence in rows:
            step = 60 * minutes
            candles = self.store.bars(market, target, minutes, close, min(now, exit_ + MAX_INGEST_LAG_S),
                                      observed=True, public=True, limit=(exit_ - close) // step)
            need = range(close + step, exit_ + 1, step)
            path = {b.end: b for b in candles if b.end <= exit_ and b.ingested <= b.end + MAX_INGEST_LAG_S}
            actual = None
            if all(t in path and path[t].start == t - step for t in need):
                actual = math.log(path[exit_].close) - math.log(path[entry].close)
            elif now < exit_ + MAX_INGEST_LAG_S:
                continue
            with self.store.connect() as db:
                db.execute("BEGIN IMMEDIATE")
                written = db.execute("INSERT OR IGNORE INTO shadow_outcomes VALUES (?,?,?,?)",
                                     (key, now, "SCORED" if actual is not None else "MISSING_PATH", actual))
                if not written.rowcount:
                    continue
                self._check_coverage(db, market, rule, evidence, now)
                if actual is not None:
                    self._check_drift(db, market, rule, evidence, now)

    @staticmethod
    def _check_coverage(db, market, rule, evidence, now):
        outcomes = db.execute("SELECT o.status FROM shadow_predictions p JOIN shadow_outcomes o ON p.id=o.id "
                              "WHERE p.market=? AND p.rule=? AND p.evidence=? ORDER BY p.exit DESC,p.id LIMIT ?",
                              (market, rule, evidence, DRIFT_WINDOWS)).fetchall()
        # Reuse the validator's 20% missing-path ceiling as an operational stop,
        # not as a statistical assertion or a change to the validation gate.
        if len(outcomes) == DRIFT_WINDOWS and 5*sum(s == "MISSING_PATH" for (s,) in outcomes) > len(outcomes):
            db.execute("INSERT OR IGNORE INTO shadow_suspensions VALUES (?,?,?,?,?)",
                       (market, rule, evidence, now, COVERAGE_SUSPENSION))

    @staticmethod
    def _check_drift(db, market, rule, evidence, now):
        rows = db.execute("SELECT p.forecast,p.baseline,o.actual FROM shadow_predictions p JOIN shadow_outcomes o "
                          "ON p.id=o.id WHERE p.market=? AND p.rule=? AND p.evidence=? AND o.status='SCORED' "
                          "ORDER BY p.exit DESC LIMIT ?", (market, rule, evidence, DRIFT_WINDOWS)).fetchall()
        if len(rows) == DRIFT_WINDOWS:
            base = sum((b - y)**2 for _, b, y in rows)
            error = sum((a - y)**2 for a, _, y in rows)
            if error > 1.05 * base:
                db.execute("INSERT OR IGNORE INTO shadow_suspensions VALUES (?,?,?,?,?)",
                           (market, rule, evidence, now, "SHADOW_LOSS_DEGRADATION"))

    def tick(self, market: str, minutes: int, specs: list[ShadowSpec], quotes: dict[str, int], *, now: int, clock=None,
             calendar: SessionCalendar | None = None, require_calendar: bool = False) -> str:
        self._settle(market, now)
        if not specs:
            return "INSUFFICIENT_EVIDENCE"
        if require_calendar and calendar is None:
            return "CALENDAR_UNAVAILABLE"
        step = minutes * 60
        panels = {}
        for spec in specs:
            for name in (*spec.rule.sources, spec.rule.target, *spec.controls):
                if name not in panels:
                    raw = self.store.bars(market, name, minutes, max(0, now-31*step), now,
                                          observed=True, public=True, limit=30)
                    panels[name] = [b for b in raw if b.ingested <= b.end + MAX_INGEST_LAG_S]
        panel = features(panels, minutes)
        candidates = defaultdict(list)
        stale = schedule_blocked = coverage_blocked = False
        suspended = self.suspensions(market)
        for spec in specs:
            rule = spec.rule
            if rule.minutes != minutes or now >= spec.expires or not spec.controls:
                continue
            reason = suspended.get((rule.signature, spec.evidence_id))
            if reason:
                coverage_blocked |= reason == COVERAGE_SUSPENSION
                continue
            stamp = max(panel[rule.target], default=-1)
            if not 0 <= now - stamp <= MAX_INGEST_LAG_S:
                stale = True
                continue
            tick = quotes.get(rule.target)
            keys = (*rule.sources, rule.target, *spec.controls)
            data = {s: panel[s].get(stamp) for s in keys}
            if tick is None or tick < stamp or not 0 <= now - tick <= QUOTE_MAX_AGE or any(
                f is None or f.ret is None for f in data.values()
            ):
                stale = True
                continue
            if not all((value := getattr(data[c.symbol], FEATURES[c.feature])) is not None and
                       OPS[c.operator](value, c.value) for c in rule.conditions):
                continue
            entry = stamp + rule.lag_bars * step
            exit_ = entry + rule.horizon_bars * step
            if calendar and (not calendar.contains(rule.target, stamp-2*step, exit_, step=step) or any(
                not calendar.contains(name, stamp-warmup*step, stamp, step=step)
                for name, warmup in input_warmups(rule, spec.controls).items()
            )):
                schedule_blocked = True
                continue
            row = Sample(now, entry, exit_ + MAX_INGEST_LAG_S, data[rule.target].ret,
                         sum(data[s].ret for s in spec.controls) / len(spec.controls),
                          rule.source_vector({s:data[s].ret for s in rule.sources}), True, 0., rule.model=="quadratic")
            predictions = []
            control_width = 4 if row.quadratic else 2
            for model, dimensions in (("full", control_width + rule.source_width), ("common", control_width)):
                fit = spec.artifact.get(model)
                if not isinstance(fit, (tuple, list)) or len(fit) != 4 or any(
                    not isinstance(v, (tuple, list)) or len(v) != dimensions for v in fit[1:]
                ) or not all(type(v) in (int, float) and math.isfinite(v) for v in (fit[0], *fit[1], *fit[2], *fit[3])
                             ) or any(v <= 0 for v in fit[2]):
                    raise ValueError("Invalid frozen shadow fit")
                predictions.append(_forecast(fit, row, model))
            forecast, base = predictions
            if math.isfinite(forecast) and math.isfinite(base):
                candidates[rule.target].append((spec, entry, exit_, forecast, base, stamp))
        emitted, conflicts = False, False
        with self.store.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            for target, family in candidates.items():
                if len({1 if x[3] > 0 else -1 if x[3] < 0 else 0 for x in family}) > 1:
                    conflicts = True
                    continue
                # Do not add probabilities or stack correlated forecasts. One deterministic representative.
                spec, entry, exit_, forecast, base, stamp = min(family, key=lambda x: (x[2], x[0].rule.signature))
                # Include outcomes recorded before the coverage feature existed,
                # and recheck under the same lock as insertion.
                self._check_coverage(db, market, spec.rule.signature, spec.evidence_id, now)
                frozen = db.execute("SELECT reason FROM shadow_suspensions WHERE market=? AND rule=? AND evidence=?",
                                    (market, spec.rule.signature, spec.evidence_id)).fetchone()
                if frozen:
                    coverage_blocked |= frozen[0] == COVERAGE_SUSPENSION
                    continue
                if db.execute("SELECT 1 FROM research_embargo WHERE market=? AND begins<=? AND ends>?",
                              (market, exit_, stamp - step)).fetchone():
                    continue
                ident = sha256(canonical([market, spec.rule.signature, spec.evidence_id, stamp])).hexdigest()
                existing = db.execute("SELECT id FROM shadow_predictions WHERE market=? AND target=? AND entry<=? AND exit>=?",
                                      (market, target, exit_, entry)).fetchone()
                # Settling pending rows and waiting for SQLite can take time.
                # Timestamp at the insertion boundary and recheck all deadlines.
                wall = clock() if clock is not None else now
                if (not now <= wall <= stamp + MAX_INGEST_LAG_S or wall >= min(entry, spec.expires)
                        or not 0 <= wall - quotes[target] <= QUOTE_MAX_AGE):
                    stale = True
                    continue
                if existing:
                    emitted |= existing[0] == ident
                    continue
                db.execute("INSERT INTO shadow_predictions VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)", (
                    ident, market, minutes, spec.rule.signature, spec.evidence_id, spec.version, target,
                    stamp, int(wall), entry, exit_, forecast, base))
                residuals = spec.artifact.get("residual_interval")
                if isinstance(residuals, dict) and type(residuals.get("n")) is int and residuals["n"] >= 60:
                    low, high = residuals.get("low"), residuals.get("high")
                    if all(type(v) in (float, int) and math.isfinite(v) for v in (low, high)) and low <= high:
                        db.execute("INSERT INTO shadow_intervals VALUES (?,?,?,?)", (
                            ident, forecast + low, forecast + high, residuals["n"]))
                emitted = True
        if emitted:
            return "SHADOW_FORECAST"
        return ("CONTRADICTORY_MODELS" if conflicts else "DATA_STALE" if stale else
                "MARKET_SCHEDULE_BLOCKED" if schedule_blocked else
                "INSUFFICIENT_COVERAGE" if coverage_blocked else "NO_SIGNAL")

    def predictions(self, market):
        with self.store.connect() as db:
            db.row_factory = sqlite3.Row
            rows = db.execute("SELECT p.id,p.rule,p.evidence,p.version,p.target,p.minutes,p.bar_end,p.issued,p.entry,p.exit,"
                              "p.forecast AS forecast_return,p.baseline AS baseline_return,"
                              "coalesce(o.status,'PENDING') AS status,o.measured,o.actual AS actual_return,"
                              "i.low,i.high,i.n AS residual_n "
                              "FROM shadow_predictions p LEFT JOIN shadow_outcomes o ON p.id=o.id "
                              "LEFT JOIN shadow_intervals i ON p.id=i.id "
                              "WHERE p.market=? ORDER BY p.issued DESC,p.id LIMIT 100", (market,)).fetchall()
        result = []
        for row in rows:
            row = dict(row)
            low, high = row.pop("low"), row.pop("high")
            result.append({**row, "empirical_return_interval": [low, high] if low is not None else None,
                           "calibrated_probability": None, "execution": "NONE"})
        return result

    def scored_count(self, market):
        with self.store.connect() as db:
            return db.execute("SELECT count(*) FROM shadow_predictions p JOIN shadow_outcomes o ON p.id=o.id "
                              "WHERE p.market=? AND o.status='SCORED' AND o.actual IS NOT NULL", (market,)).fetchone()[0]

    def performance(self, market):
        with self.store.connect() as db:
            db.row_factory = sqlite3.Row
            rows = db.execute("SELECT p.rule,p.evidence,p.target,p.version,count(*) AS issued,count(o.actual) AS scored,"
                              "sum(CASE WHEN o.status='MISSING_PATH' THEN 1 ELSE 0 END) AS missing,"
                              "avg((p.forecast-o.actual)*(p.forecast-o.actual)) AS mse,"
                              "avg((p.baseline-o.actual)*(p.baseline-o.actual)) AS baseline_mse "
                              "FROM shadow_predictions p LEFT JOIN shadow_outcomes o ON p.id=o.id WHERE p.market=? "
                              "GROUP BY p.rule,p.evidence,p.target,p.version ORDER BY max(p.issued) DESC LIMIT 100",
                              (market,)).fetchall()
            suspended = {tuple(row) for row in db.execute("SELECT rule,evidence FROM shadow_suspensions WHERE market=?", (market,))}
        return [{**dict(r), "mse_skill": 1-r["mse"]/r["baseline_mse"] if r["baseline_mse"] else None,
                 "degraded": (r["rule"], r["evidence"]) in suspended} for r in rows]
