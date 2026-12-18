# Choice Margin Targeted Shadow Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a locked, read-only prospective observer that samples eventful Forex states, asks only `choice-margin-v1`, records a live 240-minute label, and evaluates Choice against the frozen historical baseline.

**Architecture:** Reuse the qualified loopback observer and dated TypeSafe transport, but give this study its own one-call budget, SQLite journal, runner, maturity observer, and evaluator. Selection occurs outside the trading engine; model drift is recorded but not used as a shadow exclusion. No trading component reads the study files.

**Tech Stack:** Python 3, asyncio/aiohttp, SQLite, pytest.

**Spec:** `docs/superpowers/specs/2026-12-18-choice-margin-targeted-shadow-design.md`

## Global Constraints

- OANDA TMS demo identity must be reverified before and after each read window; a real or different account blocks the run.
- Universe is the 17 Forex `.pro` symbols routed to `typesafe/jev-1.14`; paid calls use only `typesafe/jev-1.14-20261014`, TypeSafe, no fallback.
- Study dates are the 20 UTC sessions from 4–29 January 2027; last eligible close is 17:30 UTC.
- Only on-time M15 snapshots with a market event, clear operational hard gates, valid quote, and no open 240-minute window for the pair are eligible.
- Model drift and quality gates are persisted as diagnostics and do not exclude an otherwise eligible shadow snapshot.
- Maximum 1,700 calls and 1.70 USD at 0.001 USD per call; unknown or excessive billing permanently halts new reservations.
- The shadow must never import an MT5 order client, modify `ctb.db`, change configuration, or affect a decision.
- Implementation and free qualification are distinct from paid collection; no paid collection starts as part of this plan.

## Review Focus

- A valid event with model drift remains eligible, while any operational hard gate still excludes it — pinned in Task 3.
- A restart with an unresolved reservation never resends the request and latches the budget closed — pinned in Tasks 1 and 2.
- A maturity quote outside `[close + 240 min, close + 240 min + 30 s]` never creates a label — pinned in Task 4.
- A response from a fallback provider, wrong model, retry, malformed Choice payload, or unknown bill is invalid and halts future spend — pinned in Task 3.
- Evaluation never reports “promising” before all windows mature or when coverage/scored-day requirements fail — pinned in Task 5.

---

## File Structure

- `research/jev_choice_shadow.py`: immutable snapshot/result records and private SQLite journal.
- `research/jev_choice_budget.py`: single-call durable reservation and cost latch.
- `research/jev_choice_runner.py`: eligibility, one-question dispatch, session orchestration, and locked CLI.
- `research/jev_choice_outcomes.py`: live maturity quote capture and directional labels.
- `research/jev_choice_evaluation.py`: coverage, Brier/log-loss, day-block bootstrap, calibration, and verdict.
- `tests/test_jev_choice_*.py`: isolated unit and integration tests for each boundary.
- `docs/superpowers/specs/2026-12-18-choice-margin-targeted-shadow-manifest.md`: unsealed run identity and operational checklist.

### Task 1: Private Choice Journal

**Files:**
- Create: `research/jev_choice_shadow.py`
- Create: `tests/test_jev_choice_shadow.py`

**Interfaces:**
- Produces: `ChoiceSnapshot`, `ChoicePrediction`, `ChoiceOutcome`, `ChoiceOpportunity`.
- Produces: `ChoiceShadowStore(path: Path, *, resume: bool = False)`.
- Produces store methods `reserve(run_id: str, snapshot: ChoiceSnapshot, deadline: datetime) -> bool`, `finish(run_id: str, snapshot_id: str, prediction: ChoicePrediction) -> None`, `label(run_id: str, snapshot_id: str, outcome: ChoiceOutcome) -> None`, `recover_interrupted(run_id: str) -> None`, and `read(run_id: str) -> list[ChoiceOpportunity]`.

- [ ] **Step 1: Write failing journal tests**

Add tests proving: a new file is mode `0600`; an unrelated or wrong-application-id database is never migrated; identical reservations are idempotent; conflicting snapshots fail; `pending` becomes `interrupted` on explicit recovery and cannot return to pending; prediction and label are each write-once; timestamps are normalized to UTC; non-finite probabilities/prices and naive datetimes are rejected.

- [ ] **Step 2: Run the tests and verify failure**

Run: `.venv/bin/pytest -q tests/test_jev_choice_shadow.py`

Expected: FAIL because `research.jev_choice_shadow` does not exist.

- [ ] **Step 3: Implement the records and store**

Use a new SQLite `application_id`, foreign keys, `BEGIN IMMEDIATE` for state transitions, canonical JSON with `allow_nan=False`, and no schema migration path. Persist the sanitized prompt state, baseline, reference price, event names, hard gates, quality diagnostics, model-drift flag, first-seen time, deadline, prediction metadata, and maturity outcome.

- [ ] **Step 4: Run the journal tests**

Run: `.venv/bin/pytest -q tests/test_jev_choice_shadow.py`

Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add research/jev_choice_shadow.py tests/test_jev_choice_shadow.py
git commit -m "feat(jev): add private Choice shadow journal"
```

### Task 2: One-Call Budget and Non-Overlap Guard

**Files:**
- Create: `research/jev_choice_budget.py`
- Create: `tests/test_jev_choice_budget.py`

**Interfaces:**
- Consumes: `FX` from `research.jev_forex_observer`.
- Produces: `SESSION_DATES`, `MAX_CALLS = 1700`, `PER_CALL_USD = Decimal("0.001")`.
- Produces: `ChoiceBudgetLedger(path: Path, *, cap_calls: int = MAX_CALLS, resume: bool = False)`.
- Produces methods `reserve(symbol: str, close: datetime) -> bool`, `settle(symbol: str, close: datetime, cost: Decimal | None) -> bool`, and `summary() -> dict[str, object]`.

- [ ] **Step 1: Write failing budget tests**

Test one reserved row per opportunity; rejection within `abs(bar-prior) < 14_400` seconds for the same pair; acceptance exactly 14,400 seconds later; the 20 frozen dates and 17:30 UTC cutoff; rejection of naive/off-grid closes and unknown symbols; exact 1,700-call ceiling; permanent halt on missing, negative, non-finite, or `>0.001` cost; resume with unresolved cost halts without resending; unrelated SQLite files remain untouched.

- [ ] **Step 2: Run the tests and verify failure**

Run: `.venv/bin/pytest -q tests/test_jev_choice_budget.py`

Expected: FAIL because `research.jev_choice_budget` does not exist.

- [ ] **Step 3: Implement `ChoiceBudgetLedger`**

Use a study-specific SQLite `application_id`, exclusive creation unless `resume=True`, a guard row sealing `cap_calls`, and one durable call row keyed by `(symbol, bar)`. A failed or uncertain settlement must leave an audit row and latch `halted=1`.

- [ ] **Step 4: Run the budget tests**

Run: `.venv/bin/pytest -q tests/test_jev_choice_budget.py`

Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add research/jev_choice_budget.py tests/test_jev_choice_budget.py
git commit -m "feat(jev): seal single-call Choice budget"
```

### Task 3: Target Selection and Choice-Only Dispatch

**Files:**
- Create: `research/jev_choice_runner.py`
- Create: `tests/test_jev_choice_runner.py`
- Modify: `research/jev_forex_observer.py:251-278`
- Modify: `tests/test_jev_forex_observer.py`

**Interfaces:**
- Consumes: `ChoiceShadowStore`, `ChoiceBudgetLedger`, `HttpSource`, `Journal`, `Study`, `provider_client`, `_CHOICE_REAL`, and `_choice_probability`.
- Produces: `snapshot_for(row: dict, close: datetime, market_id: str) -> ChoiceSnapshot`.
- Produces: `dispatch_choice(row: dict, close: datetime, store: ChoiceShadowStore, book: ChoiceBudgetLedger, run_id: str, ask, *, clock=time.time) -> str | None`.
- Produces: `require_qualified(journal: Journal, bars: list[int]) -> bool`.
- Produces locked CLI environment variable `JEV_CHOICE_SHADOW_APPROVED`.

- [ ] **Step 1: Extend observer tests for diagnostics**

Add assertions that `_extract` exports immutable event names, hard gates, quality gates, and `model_drift`; drift alone leaves the observation admissible, while a hard calendar/liquidity gate, missing event, late state, invalid prompt state, or invalid quote makes dispatch ineligible.

- [ ] **Step 2: Run the observer tests and verify failure**

Run: `.venv/bin/pytest -q tests/test_jev_forex_observer.py`

Expected: FAIL on missing diagnostic fields.

- [ ] **Step 3: Add diagnostics to `_extract` without changing production decisions**

Read `decision_json.gate_kinds` and copy only JSON-safe strings into the observer record. Keep `admissible` independent of quality gates; do not modify `ctb/engine.py` or `ctb/forex_choice.py`.

- [ ] **Step 4: Write failing runner tests**

Test one `residual_direction` question and no `direction` question; sanitized state and frozen prompt; valid model/provider/request-id/single-attempt identity; conversion to `p_choice`; raw response metadata, latency, usage, and cost persistence; drift-eligible selection; quote and hard-gate rejection; duplicate/non-overlap rejection; deadline behavior; malformed/fallback/retried/unknown-bill responses; three-close `>=16/17` qualification; and a CLI that refuses to start without `JEV_CHOICE_SHADOW_APPROVED=1`.

- [ ] **Step 5: Run runner tests and verify failure**

Run: `.venv/bin/pytest -q tests/test_jev_choice_runner.py`

Expected: FAIL because `research.jev_choice_runner` does not exist.

- [ ] **Step 6: Implement selection, dispatch, and locked orchestration**

Validate the payload before reserving; reserve store and budget once; perform one POST with a deadline at close +30 seconds; never retry; settle every known bill; mark uncertain attempts as errors and halt spend; then persist `ChoicePrediction`. Recheck demo identity before and after each observed close through the existing observer.

- [ ] **Step 7: Run focused observer and runner tests**

Run: `.venv/bin/pytest -q tests/test_jev_forex_observer.py tests/test_jev_choice_runner.py`

Expected: PASS.

- [ ] **Step 8: Commit**

```bash
git add research/jev_forex_observer.py research/jev_choice_runner.py tests/test_jev_forex_observer.py tests/test_jev_choice_runner.py
git commit -m "feat(jev): dispatch targeted Choice shadow"
```

### Task 4: Prospective 240-Minute Labels

**Files:**
- Create: `research/jev_choice_outcomes.py`
- Create: `tests/test_jev_choice_outcomes.py`

**Interfaces:**
- Consumes: pending `ChoiceOpportunity` rows and the existing loopback `HttpSource`.
- Produces: `label_from_quote(snapshot: ChoiceSnapshot, payload: dict, seen_at: datetime) -> ChoiceOutcome | None`.
- Produces: `capture_due(source, store: ChoiceShadowStore, study: Study, run_id: str, *, clock=time.time, wait=asyncio.sleep) -> dict[str, int]`.

- [ ] **Step 1: Write failing maturity tests**

Test that the first valid MT5 bid/ask quote seen from exactly `close+240m` through `+30s` yields `direction = int(midpoint > reference_price)`; equal price yields `0`; stale, crossed, wrong-symbol, disconnected, pre-maturity, late, naive, or non-finite quotes produce no label. Test identity before and after capture, write-once labels, restart idempotence, and no historical/backfill endpoint calls.

- [ ] **Step 2: Run the tests and verify failure**

Run: `.venv/bin/pytest -q tests/test_jev_choice_outcomes.py`

Expected: FAIL because `research.jev_choice_outcomes` does not exist.

- [ ] **Step 3: Implement live maturity capture**

Poll only the current loopback market endpoint during the 30-second maturity window, use the snapshot's frozen `state.last_price` as `reference_price`, and persist the source timestamp, first-seen timestamp, bid, ask, midpoint, and binary direction. Missing windows remain explicitly unlabelled and are never reconstructed later.

- [ ] **Step 4: Run maturity tests**

Run: `.venv/bin/pytest -q tests/test_jev_choice_outcomes.py`

Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add research/jev_choice_outcomes.py tests/test_jev_choice_outcomes.py
git commit -m "feat(jev): capture prospective Choice outcomes"
```

### Task 5: Frozen Evaluation and Verdict

**Files:**
- Create: `research/jev_choice_evaluation.py`
- Create: `tests/test_jev_choice_evaluation.py`

**Interfaces:**
- Consumes: `Sequence[ChoiceOpportunity]`.
- Produces: `FrozenChoiceRun(id: str, session_dates: tuple[date, ...], closes_at: datetime, min_response_coverage: float = 0.90, min_label_coverage: float = 0.90, min_scored_days: int = 15, bootstrap_draws: int = 10_000, seed: int = 18122026)`.
- Produces: `evaluate(run: FrozenChoiceRun, rows: Sequence[ChoiceOpportunity], *, as_of: datetime) -> ChoiceEvaluation`.
- Verdicts: `"not_ready"`, `"non_interpretable"`, `"promising"`, `"neutral"`, `"degrading"`.

- [ ] **Step 1: Write failing evaluation tests**

Test paired Brier delta `Choice−base`, paired log-loss delta with clipped probabilities, 10,000-draw UTC-day block bootstrap, response/label coverage, at least 15 scored days, threshold crossings at 0.47/0.53, calibration deciles, errors/latency/cost summaries, and duplicate/foreign/out-of-window rejection. Pin verdicts: upper 95% Brier-delta bound `<0` is promising; lower bound `>0` is degrading; an interval containing zero is neutral; insufficient coverage is non-interpretable; unmatured windows are not-ready.

- [ ] **Step 2: Run the tests and verify failure**

Run: `.venv/bin/pytest -q tests/test_jev_choice_evaluation.py`

Expected: FAIL because `research.jev_choice_evaluation` does not exist.

- [ ] **Step 3: Implement the frozen evaluator**

Pair Choice and baseline only within each opportunity, block-resample whole UTC days, and keep diagnostic segment tables out of the verdict. Reject non-finite inputs rather than silently dropping malformed persisted rows.

- [ ] **Step 4: Run evaluation tests**

Run: `.venv/bin/pytest -q tests/test_jev_choice_evaluation.py`

Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add research/jev_choice_evaluation.py tests/test_jev_choice_evaluation.py
git commit -m "feat(jev): evaluate targeted Choice shadow"
```

### Task 6: Unsealed Manifest, Safety Audit, and Verification

**Files:**
- Create: `docs/superpowers/specs/2026-12-18-choice-margin-targeted-shadow-manifest.md`
- Modify: `docs/superpowers/specs/2026-12-18-choice-margin-targeted-shadow-design.md`

**Interfaces:**
- Consumes all study constants and CLI names from Tasks 1–5.
- Produces an explicitly **unsealed** manifest with account fingerprint, model, provider, symbols, dates, eligibility, label rule, budget, unlock, journal paths, hashes, qualification requirement, stop conditions, and evaluation thresholds.

- [ ] **Step 1: Write the unsealed manifest**

Mark paid collection forbidden until the source passes three consecutive closes at `>=16/17`, file hashes are recorded, the demo identity is reverified, and the operator separately sets `JEV_CHOICE_SHADOW_APPROVED=1`. Include commands for free qualification, dry inspection, later launch, maturity capture, halt, and evaluation; do not execute the paid command.

- [ ] **Step 2: Run import and focused safety checks**

Run:

```bash
.venv/bin/python -B -c "import research.jev_choice_shadow, research.jev_choice_budget, research.jev_choice_runner, research.jev_choice_outcomes, research.jev_choice_evaluation"
.venv/bin/pytest -q tests/test_jev_choice_shadow.py tests/test_jev_choice_budget.py tests/test_jev_choice_runner.py tests/test_jev_choice_outcomes.py tests/test_jev_choice_evaluation.py tests/test_jev_forex_observer.py
```

Expected: imports produce no files/network activity; all focused tests PASS.

- [ ] **Step 3: Prove no trading dependency or database mutation path**

Run static searches showing the new modules contain no order/position methods, no write connection to `ctb.db`, and no import of MT5 execution clients. Record the commands and zero-match results in the manifest.

- [ ] **Step 4: Run the full suite**

Run: `.venv/bin/pytest -q`

Expected: all tests PASS with only the repository's documented skips.

- [ ] **Step 5: Review the final diff**

Run: `git diff --check` and `git status --short`.

Expected: no whitespace errors; only the planned files and pre-existing unrelated user files appear.

- [ ] **Step 6: Commit documentation**

```bash
git add docs/superpowers/specs/2026-12-18-choice-margin-targeted-shadow-design.md docs/superpowers/specs/2026-12-18-choice-margin-targeted-shadow-manifest.md
git commit -m "docs(jev): freeze targeted Choice shadow protocol"
```

## Self-Review

- Spec coverage: selection, drift exception, 20 sessions, 240-minute non-overlap, one-call budget, qualification, live labels, evaluation, stop conditions, and non-intervention each map to a task.
- Type consistency: Tasks 3–5 consume the records and store methods defined in Task 1; budget settlement is single-call throughout.
- Statistical boundary: the label rule and minimum coverage are now explicit; secondary diagnostics cannot change the primary verdict.
- Operational boundary: implementation does not set the unlock or start paid collection.
- Proportion: implementation details are limited to fixed interfaces, invariants, and testable outcomes; algorithms remain for the implementer.
