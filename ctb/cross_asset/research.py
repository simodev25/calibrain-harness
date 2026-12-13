"""Bounded developmental research; no holdout or promotion capability is given to the agent."""
from __future__ import annotations

from dataclasses import asdict, dataclass
from hashlib import sha256
import json
from pathlib import Path
import re
import time
from uuid import uuid4

from ..backtest.history import canonical
from .data import FRAMES, MAX_BARS, Bar, MarketData
from .quant import Condition, Rule, _nonoverlap, features, rows_for, screen, walk_forward
from .provenance import fingerprint

VERSION = "xasset-dev-v3"
MAX_JOBS = 8
STANDARD_GRID = "standard"
EXTENDED_M5_GRID = "m5-extended-v1"
POLICY = {"version": VERSION, "min_scored": 200, "min_folds": 4, "embargo_bars": 1,
          "require_common_factor": True, "min_skill": .001, "promotion": "DISABLED_NO_INDEPENDENT_HOLDOUT"}
SCHEMA = """
CREATE TABLE IF NOT EXISTS research_runs (
    id TEXT PRIMARY KEY, request_key TEXT NOT NULL UNIQUE,
    protocol TEXT NOT NULL, status TEXT NOT NULL, stage TEXT NOT NULL, created INTEGER NOT NULL,
    manifest TEXT, summary TEXT, lease TEXT, lease_until INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS research_plans (
    run TEXT NOT NULL REFERENCES research_runs(id), ordinal INTEGER NOT NULL,
    signature TEXT NOT NULL, plan TEXT NOT NULL,
    PRIMARY KEY (run, signature), UNIQUE (run, ordinal)
);
CREATE TABLE IF NOT EXISTS research_experiments (
    run TEXT NOT NULL, signature TEXT NOT NULL, decision TEXT NOT NULL, evidence TEXT NOT NULL,
    PRIMARY KEY (run, signature), FOREIGN KEY (run, signature) REFERENCES research_plans(run, signature)
);
CREATE TABLE IF NOT EXISTS research_audit (
    id INTEGER PRIMARY KEY, run TEXT NOT NULL REFERENCES research_runs(id), stamp INTEGER NOT NULL,
    action TEXT NOT NULL, state TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS research_trial_index (
    trial TEXT PRIMARY KEY, run TEXT NOT NULL, signature TEXT NOT NULL,
    FOREIGN KEY (run,signature) REFERENCES research_experiments(run,signature)
);
CREATE TABLE IF NOT EXISTS research_trial_reuse (
    run TEXT NOT NULL, signature TEXT NOT NULL, trial TEXT NOT NULL REFERENCES research_trial_index(trial),
    PRIMARY KEY (run,signature), FOREIGN KEY (run,signature) REFERENCES research_experiments(run,signature)
);
CREATE TABLE IF NOT EXISTS research_seal_bindings (
    seal TEXT PRIMARY KEY, market TEXT NOT NULL, begins INTEGER NOT NULL, ends INTEGER NOT NULL,
    reserved INTEGER NOT NULL,
    FOREIGN KEY (market,begins,ends) REFERENCES research_embargo(market,begins,ends)
);
"""


@dataclass(frozen=True)
class Protocol:
    market: str
    minutes: int
    start: int
    stop: int
    symbols: tuple[str, ...]
    budget: int = 12
    seed: int = 42
    control_policy: tuple = ()
    research_grid: str = STANDARD_GRID

    def __post_init__(self):
        if (not isinstance(self.market, str) or not re.fullmatch(r"[a-zA-Z0-9:_-]{1,60}", self.market)
                or type(self.minutes) is not int or self.minutes not in FRAMES
                or type(self.start) is not int or type(self.stop) is not int
                or not 0 <= self.start < self.stop <= 2**40
                or self.stop - self.start > min(93 * 86400, MAX_BARS * self.minutes * 60)
                or not 2 <= len(self.symbols) <= 16 or len(set(self.symbols)) != len(self.symbols)
                or any(not re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,47}", s) for s in self.symbols)
                or type(self.budget) is not int or not 1 <= self.budget <= 32
                or type(self.seed) is not int or not 0 <= self.seed < 2**32
                or self.research_grid not in (STANDARD_GRID, EXTENDED_M5_GRID)
                or self.research_grid == EXTENDED_M5_GRID and self.minutes != 5):
            raise ValueError("Invalid research protocol")
        entries = self.control_policy.items() if isinstance(self.control_policy, dict) else self.control_policy
        normalized = {}
        try:
            for target, choices in entries:
                if target not in self.symbols or target in normalized or not 1 <= len(choices) <= 5:
                    raise ValueError
                checked = {}
                for control, rationale in choices:
                    if (control not in self.symbols or control == target or control in checked or
                            not isinstance(rationale, str) or not 10 <= len(rationale.strip()) <= 160):
                        raise ValueError
                    checked[control] = rationale.strip()
                normalized[target] = tuple(checked.items())
        except (ValueError, TypeError) as exc:
            raise ValueError("Expected bounded policy of canonical target/controls and rationale") from exc
        object.__setattr__(self, "control_policy", tuple(sorted(normalized.items())))


def _encoded(value) -> str:
    return canonical(value).decode()


def _digest(value) -> str:
    return sha256(canonical(value)).hexdigest()


def _code_version() -> str:
    return fingerprint("data", "quant", "research", "lead_lag")


class AutomaticScheduleBlocked(ValueError):
    """Expected scheduling refusal; it must not create another run."""


class Journal:
    def __init__(self, path: Path):
        self.path = path
        self.store = MarketData(path)
        with self.store.connect() as db:
            db.executescript(SCHEMA)

    @staticmethod
    def _audit(db, run, action, state):
        db.execute("INSERT INTO research_audit(run,stamp,action,state) VALUES (?,?,?,?)",
                   (run, int(time.time()), action, state))

    def start(self, key: str, protocol: Protocol, *, automatic: bool = False) -> str:
        if not isinstance(key, str) or not re.fullmatch(r"[\w-]{1,64}", key, re.ASCII):
            raise ValueError("Expected bounded idempotency key")
        document = {**asdict(protocol), "symbols": sorted(protocol.symbols)}
        if not protocol.control_policy:
            document.pop("control_policy")  # Keep existing request keys and archives idempotent.
        if protocol.research_grid == STANDARD_GRID:
            document.pop("research_grid")  # Keep standard campaigns byte-identical.
        encoded = _encoded(document)
        with self.store.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            self._assert_not_embargoed(db, protocol)
            old = db.execute("SELECT id,protocol FROM research_runs WHERE request_key=?", (key,)).fetchone()
            if old:
                if not automatic and old[1] != encoded:
                    raise ValueError("Idempotency key already belongs to another protocol")
                return old[0]
            if automatic:
                self._automatic_coverage(db, protocol)
            old = db.execute("SELECT id FROM research_runs WHERE protocol=? AND status NOT IN ('FAILED','CANCELLED')",
                             (encoded,)).fetchone()
            if old:
                return old[0]
            if db.execute("SELECT count(*) FROM research_runs WHERE status IN ('RUNNING','PAUSED')").fetchone()[0] >= MAX_JOBS:
                raise ValueError("Research queue is full")
            run = uuid4().hex
            db.execute("INSERT INTO research_runs(id,request_key,protocol,status,stage,created) VALUES (?,?,?,?,?,?)",
                       (run, key, encoded, "RUNNING", "OBSERVE", int(time.time())))
            self._audit(db, run, "start", "RUNNING")
            return run

    @staticmethod
    def _automatic_coverage(db, p):
        for (record, status) in db.execute("SELECT protocol,status FROM research_runs"):
            old = Protocol(**json.loads(record))
            if old.market != p.market:
                continue
            if status in ("RUNNING", "PAUSED"):
                raise AutomaticScheduleBlocked("OUTSTANDING_CAMPAIGN")
            if old.minutes == p.minutes and old.start < p.stop and old.stop > p.start:
                raise AutomaticScheduleBlocked("WINDOW_ALREADY_ATTEMPTED")
        for symbol in p.symbols:
            count, first, last = db.execute("SELECT count(*),min(start),max(end) FROM bars WHERE market=? AND "
                                           "instrument=? AND minutes=? AND start>=? AND available<?",
                                           (p.market, symbol, p.minutes, p.start, p.stop)).fetchone()
            if count < max(240, (p.stop-p.start)//(p.minutes*60*3)) or first > p.start+3*86400 or last < p.stop-3*86400:
                raise AutomaticScheduleBlocked("INSUFFICIENT_COVERAGE")

    @staticmethod
    def _assert_not_embargoed(db, protocol):
        if db.execute("SELECT 1 FROM research_embargo WHERE market=? AND begins<? AND ends>?",
                      (protocol.market, protocol.stop, protocol.start)).fetchone():
            raise PermissionError("Research interval overlaps a reserved holdout")

    def require_development(self, protocol):
        with self.store.connect() as db:
            self._assert_not_embargoed(db, protocol)

    def run(self, run: str) -> dict | None:
        with self.store.connect() as db:
            row = db.execute("SELECT id,protocol,status,stage,created,manifest,summary FROM research_runs WHERE id=?",
                             (run,)).fetchone()
        if row is None:
            return None
        key, protocol, status, stage, created, manifest, summary = row
        return {"id": key, "status": status, "stage": stage, "created": created, "protocol": json.loads(protocol),
                "manifest": json.loads(manifest or "null"), "summary": json.loads(summary or "null")}

    def runs(self, *, status: str | None = None) -> list[dict]:
        with self.store.connect() as db:
            query, params = ("WHERE status=?", (status,)) if status else ("", ())
            order = "ASC" if status else "DESC"
            ids = db.execute(f"SELECT id FROM research_runs {query} ORDER BY created {order}, rowid {order} LIMIT 40",
                             params).fetchall()
        return [self.run(run) for (run,) in ids]

    def next_runnable(self, market: str, *, now: int) -> dict | None:
        """Select an eligible campaign; the worker still has to win an atomic claim."""
        with self.store.connect() as db:
            row = db.execute("SELECT id FROM research_runs WHERE status='RUNNING' "
                             "AND json_extract(protocol,'$.market')=? AND (lease IS NULL OR lease_until<=?) "
                             "ORDER BY created,rowid LIMIT 1", (market, now)).fetchone()
        return self.run(row[0]) if row else None

    def command(self, run: str, action: str) -> str:
        desired = {"pause": "PAUSED", "resume": "RUNNING", "cancel": "CANCELLED"}[action]
        with self.store.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute("SELECT status FROM research_runs WHERE id=?", (run,)).fetchone()
            if row is None:
                raise KeyError(run)
            current, = row
            if current == desired:
                return current
            if current not in ("RUNNING", "PAUSED"):
                raise ValueError("Terminal research run")
            db.execute("UPDATE research_runs SET status=?,lease=NULL,lease_until=0 WHERE id=?", (desired, run))
            self._audit(db, run, action, desired)
            return desired

    def claim(self, run: str, worker: str, *, now: int) -> bool:
        with self.store.connect() as db:
            return db.execute("UPDATE research_runs SET lease=?, lease_until=? WHERE id=? AND status='RUNNING' "
                              "AND (lease IS NULL OR lease_until<=?)", (worker, now + 300, run, now)).rowcount == 1

    def release(self, run: str, worker: str):
        with self.store.connect() as db:
            db.execute("UPDATE research_runs SET lease=NULL, lease_until=0 WHERE id=? AND lease=?", (run, worker))

    @staticmethod
    def _held(db, run, worker, stage):
        return db.execute("SELECT 1 FROM research_runs WHERE id=? AND lease=? AND lease_until>? "
                          "AND stage=? AND status='RUNNING'", (run, worker, int(time.time()), stage)).fetchone() is not None

    def plans(self, run: str, *, pending=False) -> list[dict]:
        with self.store.connect() as db:
            where = "AND e.run IS NULL" if pending else ""
            rows = db.execute("SELECT p.plan FROM research_plans p LEFT JOIN research_experiments e "
                              f"ON (p.run,p.signature)=(e.run,e.signature) WHERE p.run=? {where} ORDER BY p.ordinal",
                              (run,)).fetchall()
        return [json.loads(payload) for (payload,) in rows]

    def plan(self, run, worker, manifest, plans):
        with self.store.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            if self._held(db, run, worker, "OBSERVE"):
                db.executemany("INSERT INTO research_plans VALUES (?,?,?,?)",
                               ((run, idx, p["signature"], _encoded(p)) for idx, p in enumerate(plans)))
                db.execute("UPDATE research_runs SET manifest=?,stage='EXPERIMENT' WHERE id=?",
                           (_encoded(manifest), run))
                self._audit(db, run, "plan_frozen", "EXPERIMENT")

    def trial(self, digest):
        with self.store.connect() as db:
            return self._recorded_trial(db,digest)

    @staticmethod
    def _recorded_trial(db,digest):
        return db.execute("SELECT i.run,e.decision,e.evidence FROM research_trial_index i JOIN research_experiments e "
                          "ON e.run=i.run AND e.signature=i.signature WHERE i.trial=?",(digest,)).fetchone()

    def record(self, run, worker, signature, evidence, decision, *, trial=None):
        if decision not in ("CANDIDATE", "REJECTED"):
            raise PermissionError("The researcher cannot promote relationships")
        with self.store.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            if self._held(db, run, worker, "EXPERIMENT"):
                existing = self._recorded_trial(db,trial) if trial is not None else None
                if existing:
                    _, decision, text = existing
                else:
                    # Callers may skip computation on an exact cache hit only.
                    if evidence is None:
                        raise ValueError("Missing experiment evidence")
                    text = _encoded(evidence)
                db.execute("INSERT INTO research_experiments VALUES (?,?,?,?)",(run,signature,decision,text))
                if existing:
                    db.execute("INSERT INTO research_trial_reuse VALUES (?,?,?)",(run,signature,trial))
                    self._audit(db,run,"exact_trial_reused",decision)
                elif trial is not None:
                    db.execute("INSERT INTO research_trial_index VALUES (?,?,?)",(trial,run,signature))

    def finish(self, run, worker, stage, summary, *, failed=False):
        with self.store.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            if self._held(db, run, worker, stage):
                status = "FAILED" if failed else "COMPLETED"
                db.execute("UPDATE research_runs SET status=?,stage=?,summary=? WHERE id=?",
                           (status, "LEARN" if not failed else stage, _encoded(summary), run))
                self._audit(db, run, "complete", status)

    def fail_unrunnable(self, run: str, reason: str):
        """Close a deterministic input failure without stealing another worker's lease."""
        worker = uuid4().hex
        if not self.claim(run, worker, now=int(time.time())):
            return
        try:
            row = self.run(run)
            if row:
                self.finish(run, worker, row["stage"], {"reason": reason}, failed=True)
        finally:
            self.release(run, worker)

    def audit(self, run) -> list[dict]:
        with self.store.connect() as db:
            rows = db.execute("SELECT stamp,action,state FROM research_audit WHERE run=? ORDER BY id", (run,)).fetchall()
        return [{"stamp": t, "action": a, "state": s} for t, a, s in rows]

    def experiments(self, run) -> list[dict]:
        with self.store.connect() as db:
            rows = db.execute("SELECT p.plan,e.decision,e.evidence,i.run,c.trial FROM research_experiments e JOIN research_plans p "
                              "ON (p.run,p.signature)=(e.run,e.signature) LEFT JOIN research_trial_reuse c ON "
                              "(c.run,c.signature)=(e.run,e.signature) LEFT JOIN research_trial_index i ON i.trial=c.trial "
                              "WHERE e.run=? ORDER BY p.ordinal",(run,)).fetchall()
        return [{**json.loads(p),"decision":d,"evidence":json.loads(e),
                 **({"reused_from":{"run":origin,"trial":trial}} if origin else {})}
                for p,d,e,origin,trial in rows]

    def prior_evidence(self, protocol: Protocol) -> dict:
        """Use only completed, entirely earlier DEVELOPMENT runs. No vault or overlapping outcomes."""
        with self.store.connect() as db:
            rows = db.execute("""
                SELECT r.id, json_extract(r.protocol, '$.stop'), e.signature, e.decision, e.evidence
                FROM research_runs r JOIN research_experiments e ON e.run = r.id
                WHERE r.status='COMPLETED' AND json_extract(r.protocol,'$.market')=?
                  AND json_extract(r.protocol,'$.minutes')=? AND json_extract(r.protocol,'$.stop')<=?
                  AND NOT EXISTS (SELECT 1 FROM research_trial_reuse x WHERE x.run=e.run AND x.signature=e.signature)
                ORDER BY json_extract(r.protocol,'$.stop') DESC, r.created DESC, r.id DESC
                LIMIT 512
                """, (protocol.market, protocol.minutes, protocol.start)).fetchall()
        result = {}
        for run, until, sig, decision, evidence in rows:
            if sig not in result:
                result[sig] = {"count":0,"last_run":run,"last_stop":until,"last_decision":decision,
                               "challenge":json.loads(evidence).get("challenge", [])}
            result[sig]["count"] += 1
        return result

    def relationships(self) -> list[dict]:
        # No validation writer or fake registry promotions in developmental mode.
        return []


def adjusted_by(values: list[float]) -> list[float]:
    """Benjamini–Yekutieli for a frozen family; not applied to adaptive screening scores."""
    m = len(values)
    if any(type(x) not in (int, float) or not 0 <= x <= 1 for x in values):
        raise ValueError("Invalid family p-values")
    harmonic = sum(1 / i for i in range(1, m + 1))
    result, best = [1.] * m, 1.
    for rank, i in reversed(list(enumerate(sorted(range(m), key=values.__getitem__), 1))):
        best = min(best, values[i] * m * harmonic / rank)
        result[i] = round(best, 14)
    return result


def grid_offsets(research_grid: str, minutes: int) -> tuple[tuple[int,...], tuple[int,...]]:
    if research_grid == EXTENDED_M5_GRID and minutes == 5:
        return (1,3,6,12), (1,3,6,12,24)
    if research_grid != STANDARD_GRID:
        raise ValueError("Unsupported XASSET research grid for this timeframe")
    standard = (1,3) if minutes <= 60 else (1,)
    return standard, standard


def _make_plans(panel, p, suggestions, prior=None, *, preview_coverage=False):
    discovery_end = (p.start + p.stop) // 2
    pre = {s: {t: f for t, f in v.items() if f.bar.available < discovery_end} for s, v in panel.items()}
    lags, horizons = grid_offsets(p.research_grid, p.minutes)
    grid = screen(pre, p.minutes, lags=lags, horizons=horizons)
    prior = prior or {}
    policy = dict(p.control_policy)

    def priority(x):
        sig = Rule((x["source"],), x["target"], p.minutes, x["lag_bars"], x["horizon_bars"]).signature
        old = prior.get(sig, {})
        # Re-evaluation is allowed on distinct data, but repeated negatives are not
        # allowed to monopolize the prefix of the discovery budget.
        weight = .7 if old.get("last_decision") == "REJECTED" and "INSUFFICIENT_OBSERVATIONS" not in old["challenge"] else 1.
        return -weight * abs(x["correlation"])

    ranked = sorted((x for x in grid if x["n"] >= 120 and x["correlation"] is not None), key=priority)
    plans, seen = [], set()

    def add(rule, origin, score=None):
        if rule.signature not in seen and len(plans) < p.budget:
            eligible = {s for s in panel if s not in {*rule.sources, rule.target} and len(pre[s]) >= 120}
            declared = next(((s, why) for s, why in policy.get(rule.target, ()) if s in eligible), None)
            if declared:
                controls, basis, rationale = [declared[0]], "DECLARED", declared[1]
            elif rule.target in policy:
                controls, basis, rationale = [], "DECLARED_UNAVAILABLE", None
            else:
                controls, basis, rationale = sorted(eligible)[:1], "EXPLORATORY_PROXY", None
            seen.add(rule.signature)
            plan = {"signature": rule.signature, "rule": rule.document(), "origin": origin,
                    "screen": score, "controls": controls, "policy": POLICY, "control_basis":basis,
                    "control_rationale":rationale, "prior_development":prior.get(rule.signature)}
            if preview_coverage and origin == "model-proposal":
                # Count possible cases, not fit quality. Neither the selection
                # of the plan nor the test depends on this discovery diagnostic.
                rows = rows_for(pre, rule, controls=tuple(controls), outcome_stop=discovery_end)
                plan["discovery_coverage"] = {"nonoverlapping_n": sum(1 for _ in _nonoverlap(rows)),
                                              "min_scored": POLICY["min_scored"]}
            plans.append(plan)

    # Reserve part of the budget for reverse directions and asymmetric two-factor events.
    screen_slots = max(1, p.budget // 2)
    automatic = ranked[:screen_slots]
    if p.research_grid == EXTENDED_M5_GRID and ranked:
        # Don't let the entire half-budget be dominated by one horizon. Only
        # use eligible first-half scores; keep space for the normal LLM phase.
        automatic = [ranked[0]]
        for horizon in horizons[2:]:
            if len(automatic) == screen_slots:
                break
            if not any(x["horizon_bars"] == horizon for x in automatic):
                item = next((x for x in ranked if x["horizon_bars"] == horizon), None)
                if item is not None:
                    automatic.append(item)
        remaining = [x for x in ranked if x not in automatic]
        automatic.extend(remaining[:screen_slots-len(automatic)])
    for x in automatic:
        add(Rule((x["source"],), x["target"], p.minutes, x["lag_bars"], x["horizon_bars"]), "screen", x)
    for item in suggestions[:min(3, p.budget // 4)]:
        try:
            rule = Rule.parse(item, set(panel))
        except ValueError:
            continue
        if rule.minutes == p.minutes:
            add(rule, "model-proposal")
    # Pre-allocated alternative model, not a decision chosen on the scored fold.
    # It cannot turn a descriptive immediate reaction into an entry contract.
    for x in ranked[:p.budget//8]:
        add(Rule((x["source"],),x["target"],p.minutes,x["lag_bars"],x["horizon_bars"],model="quadratic"),
            "nonlinear-paired-sensitivity",x)
    for x in ranked[:max(1, p.budget // 4)]:
        extra = next((s for s in sorted(panel) if s not in (x["source"], x["target"]) and len(pre[s]) >= 120), None)
        if extra is None:
            continue
        for side in (-1, 1):
            add(Rule((x["source"], extra), x["target"], p.minutes, x["lag_bars"], x["horizon_bars"], (
                Condition(x["source"], "return_zscore", ">" if side > 0 else "<", side * 1.5),
                Condition(extra, "return_zscore", "<" if side > 0 else ">", 0),
            )), "conditional-shock", x)
    lookup = {(x["source"], x["target"], x["lag_bars"], x["horizon_bars"]): x for x in grid}
    for x in ranked:
        opposite = lookup[(x["target"], x["source"], x["lag_bars"], x["horizon_bars"])]
        add(Rule((x["target"],), x["source"], p.minutes, x["lag_bars"], x["horizon_bars"]), "reverse", opposite)
        add(Rule((x["source"],), x["target"], p.minutes, x["lag_bars"], x["horizon_bars"]), "screen", x)
        if len(plans) == p.budget:
            break
    return plans, grid


def _challenge(evidence, rolling):
    ci, skill = evidence.get("improvement_ci95"), evidence.get("mse_skill")
    reasons = []
    if evidence["n"] < POLICY["min_scored"] or evidence["folds_scored"] < POLICY["min_folds"]:
        reasons.append("INSUFFICIENT_OBSERVATIONS")
    if evidence.get("comparison") != "target_and_common":
        reasons.append("MISSING_COMMON_FACTOR_BASELINE")
    if not ci or ci[0] <= 0 or skill is None or skill <= POLICY["min_skill"]:
        reasons.append("NO_ROBUST_INCREMENTAL_SKILL")
    if any(part.get("mse_full") is not None and any(
        part[key] is not None and part["mse_full"] >= part[key]
        for key in ("mse_historical", "mse_target_only")
    ) for part in (evidence, rolling)):
        reasons.append("NO_INCREMENTAL_SKILL_VS_OTHER_BASELINES")
    if (rolling["folds_scored"] < POLICY["min_folds"] or (rolling.get("mse_skill") or 0) <= 0 or
             any(sum(f["mse_improvement"] > 0 for f in part.get("folds", ())) < POLICY["min_folds"]
                 for part in (evidence, rolling))):
        reasons.append("UNSTABLE_ACROSS_WINDOWS")
    return reasons


class Agent:
    def __init__(self, journal: Journal):
        self.journal = journal
        self._cached = None

    def advance(self, run: str, series: dict[str, list[Bar]], *, suggestions=(), preview_coverage: bool = False):
        worker = uuid4().hex
        if not self.journal.claim(run, worker, now=int(time.time())):
            return
        try:
            state = self.journal.run(run)
            if state is None or state["status"] != "RUNNING":
                return
            p = Protocol(**state["protocol"])
            self.journal.require_development(p)
            # Cut even caller-supplied data before the researcher sees features.
            filtered = {s: [b for b in series.get(s, ()) if p.start <= b.start and b.available < p.stop]
                        for s in p.symbols}
            digest = _digest({s: [asdict(b) for b in bars] for s, bars in filtered.items()})
            if state["stage"] == "OBSERVE":
                panel = features(filtered, p.minutes)
                prior = self.journal.prior_evidence(p)
                plans, grid = _make_plans(panel, p, suggestions, prior, preview_coverage=preview_coverage)
                manifest = {"data_sha256": digest, "code_sha256": _code_version(), "bar_counts": {s: len(b) for s, b in filtered.items()},
                             "screen_trials": len(grid), "screen_results": grid, "version": VERSION,
                             "prior_rule_signatures":len(prior), "plan_revisits":sum(x["prior_development"] is not None for x in plans),
                            "discovery_end": (p.start + p.stop) // 2, "independent_holdout": False}
                self.journal.plan(run, worker, manifest, plans)
                return
            if (state["manifest"]["data_sha256"], state["manifest"]["code_sha256"]) != (digest, _code_version()):
                self.journal.finish(run, worker, "EXPERIMENT", {"reason": "FROZEN_MANIFEST_MISMATCH"}, failed=True)
                return
            pending = self.journal.plans(run, pending=True)
            if not pending:
                attempts = self.journal.experiments(run)
                self.journal.finish(run, worker, "EXPERIMENT", {
                    "attempted": sum("reused_from" not in a for a in attempts),
                    "reused": sum("reused_from" in a for a in attempts),
                    "rejected": sum(a["decision"] == "REJECTED" for a in attempts),
                    "reason": "INDEPENDENT_HOLDOUT_REQUIRED" if attempts else "INSUFFICIENT_COVERAGE", "active": 0})
                return
            plan = pending[0]
            if not self._cached or self._cached[0] != (digest, p.minutes):
                self._cached = (digest, p.minutes), features(filtered, p.minutes)
            rule = Rule.parse(plan["rule"], set(p.symbols))
            rows = rows_for(self._cached[1], rule, controls=tuple(plan["controls"]))
            # The manifest still fingerprints the full input snapshot. An experiment
            # is identified by its aligned statistical sample, not unused bars.
            trial = _digest({"market":p.market,"timeframe":p.minutes,"period":[p.start,p.stop],
                              "sample":[asdict(row) for row in rows if row.active],
                              "code":state["manifest"]["code_sha256"],"rule":plan["signature"],
                              "controls":plan["controls"],"policy":plan["policy"]})
            if self.journal.trial(trial):
                self.journal.record(run,worker,plan["signature"],None,"REJECTED",trial=trial)
                return
            # Repeating a run with a different campaign seed must not resample an
            # identical statistical hypothesis until a favorable CI appears.
            args = {"start": p.start, "stop": p.stop, "step": p.minutes * 60, "seed":int(trial[:8],16)}
            evidence = walk_forward(rows, **args)
            rolling = walk_forward(rows, **args, expanding=False)
            reasons = _challenge(evidence, rolling)
            evidence.update({"rolling": rolling, "challenge": reasons, "independent": False,
                             "calibrated_probability": None, "validation_evidence_id": None})
            self.journal.record(run,worker,rule.signature,evidence,"REJECTED" if reasons else "CANDIDATE",trial=trial)
        finally:
            self.journal.release(run, worker)
