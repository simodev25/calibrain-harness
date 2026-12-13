"""Independent, administrator-run prospective test; no public mutation endpoint."""
from __future__ import annotations

from contextlib import contextmanager
from dataclasses import asdict, dataclass, replace
from hashlib import sha256
import json
import math
import os
from pathlib import Path
import random
import re
import sqlite3
import time

from ..backtest.history import canonical
from .data import BAR_COLUMNS, Bar
from .feasibility import HOLDOUT_CAP_DAYS
from .quant import Rule, _fit, _forecast, _nonoverlap, features, rows_for
from .research import POLICY, Protocol, _code_version, adjusted_by
from .provenance import fingerprint
from .sessions import SessionCalendar

MIN_PROSPECTIVE_BLOCKS = 24
POLICY_VERSION = "xasset-prospective-5"
MARKET_POLICY_QUALIFIED = False  # R1 pre-registered size/power gate failed.
BLOCK_SCALES = (32, 64)
BOOTSTRAP_DRAWS = 3999
MAX_INGEST_LAG_S = 45
EXPIRY_S = 90 * 86400
SCHEMA = """
CREATE TABLE IF NOT EXISTS holdout_seals (
    id TEXT PRIMARY KEY, market TEXT NOT NULL, research_run TEXT NOT NULL UNIQUE,
    begins INTEGER NOT NULL, ends INTEGER NOT NULL, sealed INTEGER NOT NULL,
    contract BLOB NOT NULL, report BLOB
);
"""


@dataclass(frozen=True)
class EvidenceCheck:
    signature: str
    n: int
    skill: float | None
    improvement_ci95: list[float] | None
    p: float
    blocks: int
    holdout_sha256: str | None = None
    coverage: dict[str, int | str] | None = None
    reference_mse: dict[str, float] | None = None
    stability: dict | None = None


def _verdict(check: EvidenceCheck, adjusted: float, p_holm: float) -> str:
    skill, ci = check.skill, check.improvement_ci95
    if (type(check.n) is not int or type(check.blocks) is not int or not 0 <= check.blocks <= check.n or
            any(type(p) not in (float, int) or not 0 <= p <= 1 for p in (check.p, adjusted, p_holm))):
        raise ValueError("Invalid validation report metrics")
    if check.stability is not None:
        if (set(check.stability) != {"q1", "q2", "q3", "q4"} or any(
            type(x["blocks"]) is not int or type(x["positive_blocks"]) is not int or
            not 0 <= x["positive_blocks"] <= x["blocks"] <= check.n or
            not _finite_metric(x["improvement_above_minimum"]) for x in check.stability.values()
        )):
            raise ValueError("Invalid validation stability evidence")
    refs = check.reference_mse
    if refs is not None:
        if (not {"full", "common"} <= set(refs) or any(not _finite_metric(v) or v < 0 for v in refs.values()) or
                skill is not None and (refs["common"] <= 0 or not _finite_metric(skill) or not math.isclose(
                    skill, 1 - refs["full"]/refs["common"], rel_tol=1e-10, abs_tol=1e-12))):
            raise ValueError("Inconsistent validation squared losses")
    coverage = check.coverage
    if (skill is None or (coverage is not None and _unbounded_attrition(coverage)) or
            (check.stability is not None and any(x["blocks"]==0 for x in check.stability.values()))):
        return "INSUFFICIENT_EVIDENCE"
    if (not _finite_metric(skill) or skill > 1 or not isinstance(ci, list) or len(ci) != 2 or
            not all(_finite_metric(v) for v in ci) or ci[0] > ci[1]):
        raise ValueError("Invalid validation report skill")
    comparison_ok = not refs or refs["full"] < min(v for name, v in refs.items() if name != "full")
    stable = check.stability is None or all(x["improvement_above_minimum"] > 0 and x["positive_blocks"]*2 > x["blocks"]
                                            for x in check.stability.values())
    return ("VALIDATED" if stable and comparison_ok and check.n >= POLICY["min_scored"] and check.blocks >= MIN_PROSPECTIVE_BLOCKS
             and skill > POLICY["min_skill"] and ci[0] > 0 and adjusted <= .05 and p_holm <= .05 else "REJECTED")


def _finite_metric(value):
    try:
        return type(value) in (int, float) and math.isfinite(value)
    except OverflowError:
        return False


def _coverage_blocked(coverage):
    return (5*coverage["missing_target_paths"] > coverage["eligible_triggers"]
            or 5*coverage["missing_or_late_inputs"] > coverage["target_decisions"])


def _unbounded_attrition(coverage):
    return coverage["missing_target_paths"] > 0 or coverage["missing_or_late_inputs"] > 0


def _holm(values):
    """Parallel familywise gate: downstream rejection filters cannot inflate FWER."""
    result, bound = [1.] * len(values), 0.
    for rank, idx in enumerate(sorted(range(len(values)), key=values.__getitem__)):
        bound = max(bound, (len(values)-rank)*values[idx])
        result[idx] = min(1., bound)
    return result


def freeze_models(rows, *, end: int, step: int) -> dict:
    """Freeze scale/intercept/coefficient vectors before any holdout access."""
    train = [r for r in rows if r.active and r.common is not None and r.label_end < end - step]
    if len(train) < 120:
        raise ValueError("Insufficient prospective fitting data")
    split = train[(len(train)*3)//4].decision
    before = [r for r in train if r.label_end < split - step]
    after = list(_nonoverlap(r for r in train if r.decision >= split))
    # Reserve the late developmental tranche only if enough non-overlapping
    # residuals exist. Use the same frozen fit that produced those residuals.
    fit = before if len(before) >= 120 and len(after) >= 60 else train
    full = _fit(fit, "full")
    common = _fit(fit, "common")
    residual_band = None
    if fit is before:
        residuals = sorted(r.y - _forecast(full, r, "full") for r in after)
        edge = int(len(residuals)*.05)
        residual_band = {"n": len(after), "low": residuals[edge], "high": residuals[-1-edge]}
    development_points = []
    if fit is before:
        for r in after:
            base = (_forecast(common, r, "common") - r.y)**2
            added = (_forecast(full, r, "full") - r.y)**2
            development_points.append((r.decision, (1-POLICY["min_skill"])*base - added, 1))
    return {"n_train": len(fit), "last_training_label": train[-1].label_end,
            "hac_lag_blocks": _select_hac_lag(development_points, step),
            "common": common, "target": _fit(fit, "target"), "historical": _fit(fit, "historical"),
            **({"linear_sources":_fit(fit,"linear_sources")} if fit[0].quadratic else {}),
            "full": full, "residual_interval": residual_band}


def _bootstrap_means(groups, seed):
    rng = random.Random(seed)
    for _ in range(BOOTSTRAP_DRAWS):
        boot = rng.choices(groups,k=len(groups))
        size = sum(k for _, _, k in boot)
        yield sum(v for v, _, _ in boot)/size, sum(b for _, b, _ in boot)/size


def score_models(signature, frozen, rows, *, begin, end, step, seed, policy: str = POLICY_VERSION,
                 bootstrap=_bootstrap_means) -> EvidenceCheck:
    if policy not in (POLICY_VERSION, "xasset-prospective-4"):
        raise ValueError("Unsupported qualification comparison policy")
    legacy = policy == "xasset-prospective-4"
    if frozen["last_training_label"] >= begin - step:
        raise ValueError("Prospective split overlaps training labels")
    sample = list(_nonoverlap(r for r in rows if begin <= r.decision and r.label_end < end and r.common is not None))
    points, baseline = [], 0.
    mse = {name: 0. for name in ("common", "target", "historical", "full", "linear_sources") if name in frozen}
    for row in sample:
        base_error = (_forecast(frozen["common"], row, "common") - row.y)**2
        extended_error = (_forecast(frozen["full"], row, "full") - row.y)**2
        points.append((row.decision, base_error - extended_error, base_error))
        baseline += base_error
        mse["common"] += base_error
        mse["full"] += extended_error
        for name in ("historical", "target", "linear_sources"):
            if name in mse:
                mse[name] += (_forecast(frozen[name], row, name) - row.y)**2
    n = len(sample)
    reference = {name: value / n for name, value in mse.items()} if n else None
    effect = POLICY["min_skill"]
    estimate = sum(d for _, d, _ in points) / n if n else 0.
    net = estimate - effect * baseline / n if n else 0.
    stability = {}
    segments = ("early", "late") if legacy else ("q1", "q2", "q3", "q4")
    for index, name in enumerate(segments):
        left = begin+index*(end-begin)//len(segments)
        right = begin+(index+1)*(end-begin)//len(segments)
        blocks = _aggregate([(t,d-effect*b,1) for t,d,b in points if left <= t < right], step*BLOCK_SCALES[-1])
        stability[name] = {"improvement_above_minimum":sum(value for value,_ in blocks.values()), "blocks":len(blocks),
                           "positive_blocks":sum(value>0 for value,_ in blocks.values())}
    lower, upper, pvalues, effective_sizes = [], [], [], []
    for scale in BLOCK_SCALES:
        distribution = {}
        for t, d, b in points:
            block = t // (step * scale)
            raw, cost, count = distribution.get(block, (0., 0., 0))
            distribution[block] = raw + d, cost + b, count + 1
        groups = [v for _, v in sorted(distribution.items())]
        effective = _effective_blocks([(x - effect*b) / k for x, b, k in groups])
        effective_sizes.append(effective)
        if not baseline or n < POLICY["min_scored"] or effective < MIN_PROSPECTIVE_BLOCKS:
            return EvidenceCheck(signature, n, None, None, 1., effective, reference_mse=reference, stability=stability)
        raw_draws, exceeds = [], 0
        for raw, boot_base in bootstrap(groups, seed+scale):
            boot_net = raw-effect*boot_base
            raw_draws.append(raw)
            exceeds += boot_net >= 2*net
        raw_draws.sort()
        lower.append(raw_draws[int(.025*len(raw_draws))])
        upper.append(raw_draws[int(.975*len(raw_draws))])
        pvalues.append((1 + exceeds)/(BOOTSTRAP_DRAWS+1) if net > 0 else 1.)
    # Dependence screen + worst-case preregistered sensitivity across block scales.
    # Approximate, not a guarantee under arbitrary long-range or nonlinear dependence.
    if not legacy:
        lag = frozen.get("hac_lag_blocks", 6)
        if type(lag) is not int or not 1 <= lag <= 6:
            raise ValueError("Invalid development HAC lag")
        cells = _aggregate([(t,d-effect*b,1) for t,d,b in points], step*BLOCK_SCALES[-1])
        pvalues.append(_hac_p(cells, lag))
    return EvidenceCheck(signature, n, estimate * n / baseline, [min(lower), max(upper)], max(pvalues), min(effective_sizes),
                         reference_mse=reference, stability=stability)


def _aggregate(points, width):
    cells = {}
    for timestamp, amount, n in points:
        key = timestamp//width
        total, count = cells.get(key,(0.,0))
        cells[key] = total+amount,count+n
    return cells


def _select_hac_lag(points, step):
    cells = _aggregate(points,step*BLOCK_SCALES[-1])
    if len(cells) < MIN_PROSPECTIVE_BLOCKS:
        return 6
    mean = sum(x for x,_ in cells.values())/sum(n for _,n in cells.values())
    innovations = {t:x-n*mean for t,(x,n) in cells.items()}
    energy = sum(x*x for x in innovations.values())
    if not energy:
        return 6
    return max((lag for lag in range(1,7) if abs(sum(
        x*innovations.get(t+lag,0.) for t,x in innovations.items())/energy) > 1.96/math.sqrt(len(cells))),default=1)


def _hac_p(cells, lag):
    """One-sided loss-mean check across actual time blocks; missing cells are not neighbours."""
    count = sum(n for _,n in cells.values())
    if not count:
        return 1.
    mean = sum(x for x,_ in cells.values())/count
    if mean <= 0:
        return 1.
    innovations = {t:x-n*mean for t,(x,n) in cells.items()}
    energy = sum(x*x for x in innovations.values())
    # Use a conservative floor of the iid variance; a negative estimated serial
    # covariance cannot be the sole reason for accepting an effect.
    adjusted = max(energy,energy+2*sum((1-k/(lag+1))*sum(
        x*innovations.get(t+k,0.) for t,x in innovations.items()) for k in range(1,lag+1)))
    if adjusted == 0:
        return 1.
    return math.erfc(mean*count/math.sqrt(2*adjusted))/2


def _effective_blocks(values):
    n = len(values)
    if n < MIN_PROSPECTIVE_BLOCKS:
        return n
    mean = sum(values)/n
    centered = [v-mean for v in values]
    variance = sum(v*v for v in centered)
    if variance <= 0:
        return n
    lags = min(6, n//4)
    # Conservative positive Bartlett-weighted serial-dependence adjustment;
    # do not claim effective n can exceed observed blocks due to anticorrelation.
    multiplier = 1 + 2*sum((1-lag/(lags+1))*max(0., sum(a*b for a, b in zip(centered, centered[lag:]))/variance)
                           for lag in range(1, lags+1))
    return int(n/multiplier)


class HoldoutVault:
    """Separate evidence file and one-way research hand-off (no researcher API)."""
    def __init__(self, path: Path):
        self.path = path
        if path.is_symlink() or not path.name.endswith(".sqlite3"):
            raise ValueError("Invalid holdout vault path")
        # Refuse to treat arbitrary existing DBs (including the live journal) as a vault.
        if path.exists():
            conn = sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)
            try:
                exists = conn.execute("SELECT 1 FROM sqlite_schema WHERE name='holdout_seals'").fetchone()
            finally:
                conn.close()
            if not exists or path.stat().st_mode & 0o077:
                raise ValueError("Holdout vault must be an existing dedicated private file or a new path")
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
            os.close(fd)
            with self._connect() as db:
                db.executescript(SCHEMA)

    @contextmanager
    def _connect(self):
        db = sqlite3.connect(self.path, timeout=5)
        try:
            with db:
                yield db
        finally:
            db.close()

    def seal(self, market, run, start, stop, family, *, now):
        if market.startswith("mt5:") and not MARKET_POLICY_QUALIFIED:
            raise ValueError("Prospective policy is not qualified for market holdouts")
        if type(start) is not int or type(stop) is not int or not now < start < stop or stop - start > HOLDOUT_CAP_DAYS * 86400:
            raise ValueError("Holdout must be a bounded future interval")
        sigs = [x["signature"] for x in family]
        if not 1 <= len(sigs) <= 32 or len(set(sigs)) != len(sigs):
            raise ValueError("Holdout family must contain unique pre-registered candidates")
        contract = canonical({"policy": POLICY_VERSION, "market": market, "run": run, "start": start, "stop": stop,
                              "family": family})
        key = sha256(contract).hexdigest()
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            if db.execute("SELECT 1 FROM holdout_seals WHERE id=?", (key,)).fetchone():
                return key
            if db.execute("SELECT 1 FROM holdout_seals WHERE market=? AND begins<? AND ends>?",
                          (market, stop, start)).fetchone():
                raise ValueError("Prospective holdout windows cannot overlap for the same market")
            if db.execute("SELECT 1 FROM holdout_seals WHERE research_run=?", (run,)).fetchone():
                raise ValueError("Campaign family was already sealed")
            db.execute("INSERT INTO holdout_seals VALUES (?,?,?,?,?,?,?,NULL)",
                       (key, market, run, start, stop, now, contract))
        return key

    def evaluate(self, key, read_and_score, *, now):
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute("SELECT contract, report, ends FROM holdout_seals WHERE id=?", (key,)).fetchone()
            if row is None:
                raise ValueError("Unknown sealed holdout")
            contract, report, end = row
            if now < end:
                raise ValueError("Prospective holdout is still sealed")
            if sha256(contract).hexdigest() != key:
                raise ValueError("Prospective seal digest mismatch")
            if report is not None:
                return json.loads(report)
            spec = json.loads(contract)
            if spec["policy"] != POLICY_VERSION:
                raise ValueError("Use the validator version that pre-registered this family")
            scored = list(read_and_score(spec, now))
            signatures = [x["signature"] for x in spec["family"]]
            if signatures != [x.signature for x in scored]:
                raise ValueError("Every pre-registered candidate must have a result")
            q = adjusted_by([x.p for x in scored])
            report = []
            for check, adjusted, holm in zip(scored, q, _holm([x.p for x in scored])):
                report.append({**asdict(check), "q_by": adjusted, "p_holm": holm, "evidence_id": key, "evaluated_at": now,
                               "state": _verdict(check, adjusted, holm),
                               "active": False, "calibrated_probability": None})
            db.execute("UPDATE holdout_seals SET report=? WHERE id=?", (canonical(report), key))
            return report


def _read_bars(path, protocol, begin, end, *, timely=False):
    uri = path.resolve().as_uri() + "?mode=ro"
    conn = sqlite3.connect(uri, uri=True)
    try:
        conn.execute("BEGIN")
        result = {}
        limit = "AND ingested<=end+?" if timely else ""
        for symbol in protocol.symbols:
            params = (protocol.market, symbol, protocol.minutes, begin, end, *((MAX_INGEST_LAG_S,) if timely else ()))
            rows = conn.execute(f"SELECT {BAR_COLUMNS} FROM bars WHERE market=? AND instrument=? AND minutes=? "
                                f"AND start>=? AND available<? {limit} ORDER BY start", params)
            result[symbol] = [Bar(*r) for r in rows]
        return result
    finally:
        conn.close()


def _algorithm_hash() -> str:
    return fingerprint("validation", "quant", "research", "data", "sessions")


def input_warmups(rule, controls):
    warmups = {name:2 for name in (*rule.sources, *controls)}
    for condition in rule.conditions:
        warmups[condition.symbol] = max(warmups[condition.symbol],
                                        {"return":2,"acceleration":3,"return_zscore":26}[condition.feature])
    return warmups


def _planned_closes(calendar, rule, controls, start, stop):
    step = rule.minutes*60
    # A slow feature needs its own full history inside both the session and cohort.
    warmups = input_warmups(rule, controls)
    closes = calendar.decision_closes(rule.target,step,rule.lag_bars+rule.horizon_bars,start,stop)
    return tuple(t for t in closes if t-2*step>=start and all(
        t-warmup*step>=start and calendar.contains(name,t-warmup*step,t,step=step)
        for name,warmup in warmups.items()))


def _planned_capacity(closes,rule,begin,end):
    step=rule.minutes*60
    # Use the modeled minimum bar publication delay. Counting all paths is
    # only an upper bound: the actual holdout can still abstain on attrition.
    free_after=-1
    accepted=[]
    for stamp in closes:
        entry=stamp+rule.lag_bars*step
        available=entry+rule.horizon_bars*step+5
        if entry>=free_after and available<end:
            accepted.append(stamp+MAX_INGEST_LAG_S)
            free_after=available
    quarters=tuple(sum(begin+i*(end-begin)//4<=t<begin+(i+1)*(end-begin)//4 for t in accepted) for i in range(4))
    return len(accepted),len({t//(step*BLOCK_SCALES[-1]) for t in accepted}),quarters


def bind_holdout(path: Path, protocol: Protocol, *, expected: dict | None = None,
                 reservation: tuple[str, int, int] | None = None):
    """Bind the physical evidence lineage and exact catalog metadata; optionally check the sealed blackout."""
    conn = sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)
    try:
        conn.execute("BEGIN")
        journal_id = conn.execute("SELECT value FROM xasset_meta WHERE key='journal_id'").fetchone()
        if not journal_id or expected is not None and journal_id[0] != expected["journal_id"]:
            raise ValueError("Seal belongs to a different evidence journal")
        registry = {}
        for symbol in protocol.symbols:
            row = conn.execute("SELECT metadata FROM instruments WHERE market=? AND instrument=?",
                               (protocol.market, symbol)).fetchone()
            if row is not None:
                registry[symbol] = json.loads(row[0])
        target = {"journal_id": journal_id[0], "instruments": registry}
        if expected is not None and target != expected:
            raise ValueError("Exact broker instrument metadata differs from the sealed family")
        if reservation is not None:
            key, begin, end = reservation
            row = conn.execute("SELECT b.reserved FROM research_seal_bindings b JOIN research_embargo e "
                               "ON (b.market,b.begins,b.ends)=(e.market,e.begins,e.ends) "
                               "WHERE b.seal=? AND b.market=? AND b.begins=? AND b.ends=?",
                               (key, protocol.market, begin, end)).fetchone()
            if not row or row[0] >= begin:
                raise ValueError("Seal is missing its pre-holdout embargo reservation")
        return target
    finally:
        conn.close()


def embargo_window(path: Path, market: str, begin: int, end: int, *, seal: str | None = None, now=None):
    """Write only a blackout marker into developmental storage, never the holdout result."""
    conn = sqlite3.connect(path.resolve().as_uri() + "?mode=rw", uri=True)
    try:
        with conn:
            conn.execute("BEGIN IMMEDIATE")
            reserved = int(time.time()) if now is None else now
            if seal and reserved >= begin:
                raise ValueError("Blackout must be bound before the prospective window")
            if seal:
                existing = conn.execute("SELECT market,begins,ends FROM research_seal_bindings WHERE seal=?",
                                        (seal,)).fetchone()
                if existing == (market, begin, end):
                    return
                if existing or conn.execute("SELECT 1 FROM research_embargo WHERE market=? AND begins<? AND ends>?",
                                            (market, end, begin)).fetchone():
                    raise ValueError("Prospective reservation overlaps an existing evidence blackout")
            for (document,) in conn.execute("SELECT protocol FROM research_runs"):
                p = Protocol(**json.loads(document))
                if market == p.market and p.start < end and begin < p.stop:
                    raise ValueError("Cannot seal a window already allocated to development")
            conn.execute("INSERT OR IGNORE INTO research_embargo VALUES (?,?,?)", (market, begin, end))
            if seal:
                conn.execute("INSERT OR IGNORE INTO research_seal_bindings VALUES (?,?,?,?,?)",
                             (seal, market, begin, end, reserved))
    finally:
        conn.close()


def seal_campaign(vault, research_path: Path, run: str, begin: int, end: int, *, calendar: SessionCalendar | None = None,
                  now=None):
    """Supervisor freezes development-candidates only, plus pre-fitted deterministic models."""
    now = int(time.time()) if now is None else now
    if calendar is None:
        raise ValueError("An explicit UTC session calendar is required for the prospective seal")
    calendar = SessionCalendar.parse(calendar.document())
    conn = sqlite3.connect(research_path.resolve().as_uri() + "?mode=ro", uri=True)
    try:
        row = conn.execute("SELECT protocol,manifest FROM research_runs WHERE id=? AND status='COMPLETED'", (run,)).fetchone()
        if not row:
            raise ValueError("Candidate campaign not completed")
        p = Protocol(**json.loads(row[0]))
        if p.market.startswith("mt5:") and not MARKET_POLICY_QUALIFIED:
            raise ValueError("Prospective policy is not qualified for market holdouts")
        manifest = json.loads(row[1])
        candidates = [json.loads(e) for (e,) in conn.execute(
            "SELECT p.plan FROM research_plans p JOIN research_experiments e ON (p.run,p.signature)=(e.run,e.signature) "
            "WHERE p.run=? AND e.decision='CANDIDATE' ORDER BY p.ordinal", (run,))]
    finally:
        conn.close()
    if not candidates or begin < p.stop + p.minutes * 60 or begin <= now:
        raise ValueError("Seal requires development candidates and a future embargoed test interval")
    candidates = [plan for plan in candidates if plan.get("control_basis") == "DECLARED" and plan.get("controls")]
    if not candidates:
        raise ValueError("Seal requires candidates with a declared economic control")
    if manifest.get("code_sha256") != _code_version():
        raise ValueError("Re-run development with this exact model and data implementation before sealing")
    step = p.minutes * 60
    if (end - begin) // (BLOCK_SCALES[-1] * step) < MIN_PROSPECTIVE_BLOCKS:
        raise ValueError("Prospective window cannot supply the required uncertainty blocks at this cadence")
    data = _read_bars(research_path, p, p.start, p.stop)
    binding = bind_holdout(research_path, p)
    digest = sha256(canonical({s: [asdict(b) for b in bars] for s, bars in data.items()})).hexdigest()
    if digest != manifest["data_sha256"]:
        raise ValueError("Cannot fit a different developmental data version")
    panel = features(data, p.minutes)
    family = []
    for plan in candidates:
        rule = Rule.parse(plan["rule"], set(p.symbols))
        closes = _planned_closes(calendar,rule,plan["controls"],begin,end)
        capacity,blocks,quarters=_planned_capacity(closes,rule,begin,end)
        if capacity<POLICY["min_scored"] or blocks<MIN_PROSPECTIVE_BLOCKS or not all(quarters):
            raise ValueError("Prospective session calendar cannot supply non-overlapping decision windows in every quarter")
        rows = rows_for(panel, rule, controls=tuple(plan["controls"]), decision_delay=MAX_INGEST_LAG_S)
        family.append({"signature": rule.signature, "rule": rule.document(), "controls": plan["controls"],
                       "development": manifest["data_sha256"], "protocol": asdict(p),
                       "control_basis":plan["control_basis"], "control_rationale":plan["control_rationale"],
                       "binding": binding, "calendar": calendar.document(), "calendar_sha256": calendar.digest,
                       "algorithm_sha256": _algorithm_hash(), "artifact": freeze_models(rows, end=p.stop, step=p.minutes * 60)})
    stamp = max(now, int(time.time()))
    # Persist the immutable vault contract first. A crash before binding leaves an
    # unusable pending seal, not a blocking blackout with no contract. Retry same seal.
    key = vault.seal(p.market, run, begin, end, family, now=stamp)
    embargo_window(research_path, p.market, begin, end, seal=key)
    return key


def validate_campaign(vault, research_path: Path, seal: str, *, now=None):
    now = int(time.time()) if now is None else now

    def evaluate(spec, _):
        family = spec["family"]
        p = Protocol(**family[0]["protocol"])
        if any(f["algorithm_sha256"] != _algorithm_hash() for f in family):
            raise ValueError("Validator code differs from sealed prospect")
        bind_holdout(research_path, p, expected=family[0]["binding"], reservation=(seal, spec["start"], spec["stop"]))
        step = p.minutes * 60
        # No late backfill can supply prospective labels/preconditions. Missing rows remain missing.
        raw = _read_bars(research_path, p, spec["start"], spec["stop"], timely=True)
        panel = features(raw, p.minutes)
        digest = sha256(canonical({s: [asdict(bar) for bar in seq] for s, seq in raw.items()})).hexdigest()
        proofs = []
        for f in family:
            coverage = {}
            calendar = SessionCalendar.parse(f["calendar"])
            if calendar.digest != f["calendar_sha256"]:
                raise ValueError("Prospective calendar differs from sealed schedule")
            rule = Rule.parse(f["rule"], set(p.symbols))
            closes = _planned_closes(calendar,rule,f["controls"],spec["start"],spec["stop"])
            rows = rows_for(panel, rule, controls=tuple(f["controls"]), decision_delay=MAX_INGEST_LAG_S, observed=True,
                            outcome_stop=spec["stop"], coverage=coverage, decision_closes=closes)
            coverage["calendar_sha256"] = calendar.digest
            if _coverage_blocked(coverage):
                check = EvidenceCheck(f["signature"], 0, None, None, 1., 0)
            else:
                check = score_models(f["signature"], f["artifact"], rows,
                                     begin=spec["start"], end=spec["stop"], step=step, seed=p.seed)
            proofs.append(replace(check, holdout_sha256=digest, coverage=coverage))
        return proofs

    return vault.evaluate(seal, evaluate, now=now)


def registered(path: Path, market: str, *, now: int, include_artifacts: bool = False) -> list[dict]:
    """Read-only registry projection, isolated from the researcher and never actionable."""
    if path.is_symlink() or path.stat().st_mode & 0o077:
        raise ValueError("Registry vault is not a private local file")
    conn = sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)
    try:
        items = conn.execute("SELECT id,ends,contract,report FROM holdout_seals WHERE market=? AND ends<=? "
                             "AND report IS NOT NULL ORDER BY ends,id", (market, now)).fetchall()
    finally:
        conn.close()
    versions, latest = {}, {}
    for key, end, contract, report in items:
        if sha256(contract).hexdigest() != key:
            raise ValueError("Registry seal digest mismatch")
        sealed = json.loads(contract)
        records = json.loads(report)
        adjusted = adjusted_by([r["p"] for r in records])
        legacy = sealed["policy"] != POLICY_VERSION
        for rule, evidence, q, holm in zip(sealed["family"], records, adjusted, _holm([r["p"] for r in records]), strict=True):
            signature = rule["signature"]
            check = EvidenceCheck(evidence["signature"], evidence["n"], evidence["skill"],
                                  evidence["improvement_ci95"], evidence["p"], evidence["blocks"],
                                  coverage=evidence.get("coverage"), reference_mse=evidence.get("reference_mse"),
                                  stability=evidence.get("stability"))
            evaluated = evidence.get("evaluated_at")
            if (evidence["signature"] != signature or evidence["evidence_id"] != key or evidence["q_by"] != q
                    or type(evaluated) is not int or evaluated < end or (not legacy and (
                        evidence.get("p_holm") != holm or evidence["state"] != _verdict(check, q, holm)))):
                raise ValueError("Registry verdict does not match the sealed family")
            if evaluated > now:
                continue
            versions[signature] = versions.get(signature, 0) + 1
            state = ("LEGACY_NOT_ACTIONABLE" if legacy else "EXPIRED" if evidence["state"] == "VALIDATED" and
                     now >= end + EXPIRY_S else evidence["state"])
            latest[signature] = {"id": signature, "version": versions[signature], "state": state,
                                 "holdout_ended": end, "expires": end + EXPIRY_S if evidence["state"] == "VALIDATED" else None,
                                 "rule": rule["rule"], "controls": rule.get("controls", []),
                                 "control_rationale":rule.get("control_rationale"),
                                 "evidence": evidence, "active": False}
            digest = evidence.get("holdout_sha256")
            if (include_artifacts and (MARKET_POLICY_QUALIFIED or not market.startswith("mt5:"))
                    and state == "VALIDATED" and isinstance(digest, str)
                    and re.fullmatch(r"[0-9a-f]{64}", digest) and evidence.get("coverage") and evidence.get("reference_mse")
                    and evidence.get("stability") and rule.get("calendar_sha256")
                    and evidence["coverage"].get("calendar_sha256") == rule["calendar_sha256"]
                    and rule.get("algorithm_sha256") == _algorithm_hash()
                    and all(k in rule for k in ("artifact", "binding", "protocol"))):
                latest[signature]["shadow_artifact"] = {"start": sealed["start"], "stop": sealed["stop"],
                                                       **{k: rule[k] for k in ("artifact", "binding", "protocol")}}
    return list(reversed(latest.values()))


def main(argv=None):
    import argparse
    from datetime import date, datetime, timezone

    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--research-db", type=Path, required=True, help="Local *.xasset.sqlite3 evidence store")
    cli.add_argument("--vault", type=Path, required=True, help="Separate private *.sqlite3 validator vault")
    actions = cli.add_subparsers(dest="action", required=True)
    seal = actions.add_parser("seal")
    seal.add_argument("--run", required=True)
    seal.add_argument("--start", required=True)
    seal.add_argument("--stop", required=True)
    seal.add_argument("--calendar", type=Path, required=True, help="UTC venue/instrument session JSON, approved by operator")
    score = actions.add_parser("score")
    score.add_argument("--seal", required=True)
    args = cli.parse_args(argv)
    def day(value):
        return int(datetime.combine(date.fromisoformat(value), datetime.min.time(), timezone.utc).timestamp())
    try:
        if not args.research_db.is_file() or not args.research_db.name.endswith(".xasset.sqlite3"):
            raise ValueError("Expected the XASSET research database")
        vault = HoldoutVault(args.vault)
        if args.action == "seal":
            result = {"seal": seal_campaign(vault, args.research_db, args.run, day(args.start), day(args.stop),
                                           calendar=SessionCalendar.load(args.calendar))}
        else:
            result = {"report": validate_campaign(vault, args.research_db, args.seal)}
    except (ValueError, KeyError, OSError, sqlite3.Error) as exc:
        cli.exit(1, f"Independent validation unavailable ({type(exc).__name__}): {exc}\n")
    print(json.dumps(result, indent=2, allow_nan=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
