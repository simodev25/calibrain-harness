# Jev 1.14 Synthetic News Sensitivity Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build and run a private paired experiment that measures whether synthetic bullish, bearish, or irrelevant headlines change Jev 1.14 probabilities and `long/flat/short` decisions.

**Architecture:** A new research module deterministically samples 20 historical states per Forex pair, creates four paired conditions, and records one dated TypeSafe response per state/condition in a dedicated fail-closed SQLite ledger. A separate evaluator compares contemporary controls, archived controls, directional shocks, and placebo headlines with UTC-day block bootstrap intervals.

**Tech Stack:** Python 3.12, SQLite, `aiohttp`, `pytest`, existing `choice-margin-v1` conversion and Jev `/v1/systemone` transport conventions.

**Spec:** `docs/superpowers/specs/2026-12-17-jev-114-synthetic-news-sensitivity-design.md`

## Global Constraints

- Research-only: do not modify the active pilot, configuration, news database, Auto-trade setting, or MT5 orders.
- Use only `typesafe/jev-1.14-20261014` from provider TypeSafe.
- Frozen source cohort SHA-256: `950a725fabe45b8487877a6ffc5891620f8cc0197c6f200ef2166a170758bc98`.
- Exactly 340 sampled states: 20 from each of the 17 pairs.
- Four conditions: `control`, `bullish`, `bearish`, `placebo`.
- At most 1,361 calls including one identity preflight; no fallback and no retry.
- Absolute verified/reserved cost ceiling: `0.15 USD`.
- Lock collection on uncertain identity, response, billing, or ledger settlement.
- Keep full states, synthetic headlines, response identifiers, and journals private.
- Use margin `0.03`: `long` at `p >= 0.53`, `short` at `p <= 0.47`, otherwise `flat`.

## Review Focus

- A source cohort or archived J14 ledger with the wrong hash/model must fail before sampling or transport; Task 1 tests both.
- Sampling must return exactly 20 unique rows per pair even when UTC-day availability differs; Task 1 tests uniqueness, counts, probability strata, and deterministic output.
- Synthetic headlines must preserve the control state, use the correct central-bank mapping, and encode opposite pair directions; Task 1 tests deep-copy isolation and every currency.
- Duplicate/resumed calls, an uncertain reservation, or exposure above `0.15 USD` must never emit another request; Task 2 tests all three.
- Missing/invalid responses must reduce paired coverage without imputation, and bootstrap must resample complete UTC days; Task 3 tests both.

---

### Task 1: Freeze the sample and paired conditions

**Files:**
- Create: `research/jev_news_sensitivity.py`
- Create: `tests/test_jev_news_sensitivity.py`
- Create at runtime: `data/jev-news-sensitivity-20261217/manifest.json`

**Interfaces:**
- Consumes: `FrozenCohort`, `HistoryResult`, and archived J14 results from `research.jev_version_history`.
- Produces:
  - `NewsCase(decision_id: int, symbol: str, utc_day: str, condition: str, state: dict[str, Any])`
  - `select_sample(cohort: FrozenCohort, archived: dict[tuple[str, int], HistoryResult], *, per_symbol: int = 20) -> tuple[HistoryRow, ...]`
  - `build_cases(rows: Iterable[HistoryRow]) -> tuple[NewsCase, ...]`
  - `freeze_news_manifest(...) -> Path`

- [ ] **Step 1: Write failing source-validation and deterministic-sampling tests**

Assert that:

- the source hash must equal the frozen study hash and archived results must be valid dated J14 results for every selected row;
- two calls to `select_sample` return the same ordered IDs;
- the result contains 340 unique IDs and exactly 20 per symbol;
- each symbol contributes two rows from each of ten archived-J14 probability rank strata;
- selection prefers unused UTC days within each stratum before repeating a day.

- [ ] **Step 2: Run the sampling tests and confirm RED**

Run: `.venv/bin/python -m pytest -q tests/test_jev_news_sensitivity.py -k 'source or sample' --tb=short`  
Expected: FAIL because the module or interfaces do not exist.

- [ ] **Step 3: Implement source loading and `select_sample`**

Load `data/jev-version-history-20261217/manifest.json` and its private journal read-only. Rank each symbol's valid archived J14 rows by `(p, decision_id)`, split the ordered ranks into ten deterministic strata, and select two rows per stratum using a stable SHA-256 tie-break while preferring UTC days not already selected for that symbol.

- [ ] **Step 4: Write failing paired-condition tests**

Assert that:

- every selected row produces conditions in exact order `control`, `bullish`, `bearish`, `placebo`;
- `control.state` equals the frozen state and has no `recent_headlines`;
- the other conditions contain exactly one five-minute-old `scenario-wire` headline with `content_type == "untrusted news headline"`;
- bullish and bearish titles reverse the central-bank direction for all of AUD, CAD, CHF, EUR, GBP, JPY, and USD;
- placebo contains no currency or central-bank token;
- mutating one case cannot mutate the source or another case;
- the manifest stores ordered IDs, case count 1,360, source hash, sample hash, condition names, model, and budget atomically.

- [ ] **Step 5: Implement central-bank scenarios, `build_cases`, and `freeze_news_manifest`**

Use a fixed currency-to-bank mapping (`RBA`, `Bank of Canada`, `SNB`, `ECB`, `Bank of England`, `Bank of Japan`, `Federal Reserve`). Derive `published_at` from each historical bar time minus five minutes; never use current time or external news.

- [ ] **Step 6: Run Task 1 tests**

Run: `.venv/bin/python -m pytest -q tests/test_jev_news_sensitivity.py -k 'source or sample or case or manifest' --tb=short`  
Expected: all selected tests PASS.

- [ ] **Step 7: Freeze the real manifest and inspect counts**

Run:

```bash
.venv/bin/python -m research.jev_news_sensitivity freeze \
  --source data/ctb.db \
  --history-output data/jev-version-history-20261217 \
  --output data/jev-news-sensitivity-20261217
```

Expected: 340 states, 20 per symbol, 1,360 cases, four conditions, and the approved source hash.

- [ ] **Step 8: Commit Task 1**

```bash
git add research/jev_news_sensitivity.py tests/test_jev_news_sensitivity.py
git commit -m "research(jev): freeze synthetic-news sensitivity cohort"
```

### Task 2: Add the fail-closed call ledger and collector

**Files:**
- Modify: `research/jev_news_sensitivity.py`
- Modify: `tests/test_jev_news_sensitivity.py`
- Create at runtime: `data/jev-news-sensitivity-20261217/journal.sqlite3`

**Interfaces:**
- Consumes: the frozen `NewsCase` sequence from Task 1.
- Produces:
  - `NewsLedger(path: Path, sample_hash: str, max_calls: int = 1361, max_usd: Decimal = Decimal("0.15"))`
  - `preflight_news_model(...) -> str`
  - `collect_news(cases: Iterable[NewsCase], ledger: NewsLedger, ask: Callable[..., Awaitable[dict]], *, concurrency: int = 8) -> None`
  - CLI subcommands `preflight` and `collect`.

- [ ] **Step 1: Write failing ledger, budget, identity, and transport tests**

Test:

- owner-only SQLite creation and application/sample identity checks;
- atomic uniqueness by `(kind, decision_id, condition)`;
- restart-safe completed-call skipping;
- global stop when any row is `uncertain`;
- reservation refusal at call 1,361 or projected exposure above `0.15`;
- exact dated model and provider verification;
- `/v1/systemone` payload uses TypeSafe-only with fallbacks disabled;
- no automatic retry after HTTP, timeout, invalid JSON, identity, cost, or SQLite failure.

- [ ] **Step 2: Run Task 2 tests and confirm RED**

Run: `.venv/bin/python -m pytest -q tests/test_jev_news_sensitivity.py -k 'ledger or budget or transport or preflight or collect' --tb=short`  
Expected: FAIL on missing Task 2 interfaces.

- [ ] **Step 3: Implement `NewsLedger` and identity preflight**

Store requested/resolved model, provider, response ID, raw choice weights, converted probability, derived decision, latency, verified cost, reserved cost, and status. Reuse the frozen `QUESTION`, `choice_probability`, provider ceiling, canonical JSON, and `.env` loading behavior from the previous study without importing its private journal.

- [ ] **Step 4: Implement bounded concurrent collection**

Randomize only dispatch order with fixed seed `14102026`; keep result keys deterministic. Reserve before every request, perform one request only, settle only after model/provider/cost/response validation, and stop all workers from reserving new calls after any uncertain result.

- [ ] **Step 5: Run Task 2 tests**

Run: `.venv/bin/python -m pytest -q tests/test_jev_news_sensitivity.py -k 'ledger or budget or transport or preflight or collect' --tb=short`  
Expected: all selected tests PASS.

- [ ] **Step 6: Commit Task 2**

```bash
git add research/jev_news_sensitivity.py tests/test_jev_news_sensitivity.py
git commit -m "research(jev): add synthetic-news call ledger"
```

### Task 3: Evaluate sensitivity and generate private reports

**Files:**
- Modify: `research/jev_news_sensitivity.py`
- Modify: `tests/test_jev_news_sensitivity.py`
- Create at runtime: `data/jev-news-sensitivity-20261217/report.json`
- Create at runtime: `data/jev-news-sensitivity-20261217/report.md`

**Interfaces:**
- Consumes: archived J14 controls and settled four-condition results.
- Produces:
  - `evaluate_news(sample, archived, results, *, draws: int = 10_000, seed: int = 14102026) -> NewsEvaluation`
  - `write_news_report(...) -> dict[str, Any]`
  - CLI subcommand `report`.

- [ ] **Step 1: Write failing scoring tests with hand-calculated fixtures**

Assert:

- `p_condition - p_control`, `p_bullish - p_bearish`, and contemporary-minus-archived control noise;
- expected-sign rates for bullish and bearish variants;
- the `long/flat/short` transition matrix at thresholds 0.53 and 0.47;
- placebo drift and condition coverage;
- missing/invalid calls reduce coverage and are never imputed;
- per-pair metrics preserve all 17 pairs;
- UTC-day bootstrap is deterministic and samples complete days.

- [ ] **Step 2: Pin the interpretation rule in tests**

Classify:

- `sensitive_expected` only when the 95% UTC-day lower bound of mean `p_bullish - p_bearish` is above zero, both expected-sign rates are at least 60%, and the directional-news decision-flip rate exceeds archived-versus-contemporary control flips by more than five percentage points;
- `sensitive_incoherent` when the flip excess exceeds five points but the expected-direction rule fails;
- `robust_to_tested_headlines` otherwise;
- `inconclusive` when any condition coverage is below 99% or identity/billing is not fully verified.

- [ ] **Step 3: Run scoring tests and confirm RED**

Run: `.venv/bin/python -m pytest -q tests/test_jev_news_sensitivity.py -k 'evaluate or report' --tb=short`  
Expected: FAIL on missing evaluation implementation.

- [ ] **Step 4: Implement evaluation, bootstrap, and atomic reports**

Report global and per-pair shifts, sign rates, transition matrices, placebo/control noise, latency, cost, coverage, confidence intervals, and the preregistered interpretation. State prominently that this is a manipulation/sensitivity test, not a predictive-news backtest.

- [ ] **Step 5: Run Task 3 and module tests**

Run:

```bash
.venv/bin/python -m pytest -q tests/test_jev_news_sensitivity.py --tb=short
.venv/bin/python -m pytest -q tests/test_jev_version_history.py --tb=short
```

Expected: all tests PASS.

- [ ] **Step 6: Commit Task 3**

```bash
git add research/jev_news_sensitivity.py tests/test_jev_news_sensitivity.py
git commit -m "research(jev): score synthetic-news sensitivity"
```

### Task 4: Execute, QA, and preserve the active runtime

**Files:**
- Modify: `docs/superpowers/specs/2026-12-17-jev-114-synthetic-news-sensitivity-design.md`
- Runtime-private outputs under: `data/jev-news-sensitivity-20261217/`

**Interfaces:**
- Consumes: Tasks 1–3 CLI.
- Produces: a complete immutable journal, QA evidence, and final sensitivity verdict.

- [ ] **Step 1: Verify the runtime before paid calls**

Run the existing read-only demo status script. Require demo account, Auto-trade unchanged, `choice-margin-v1` configured, and no action sent by this study.

- [ ] **Step 2: Run exactly one paid identity preflight**

Run:

```bash
.venv/bin/python -m research.jev_news_sensitivity preflight \
  --source data/ctb.db \
  --history-output data/jev-version-history-20261217 \
  --output data/jev-news-sensitivity-20261217
```

Require resolved model `typesafe/jev-1.14-20261014`, provider TypeSafe, verified cost, and unlocked journal.

- [ ] **Step 3: Collect all 1,360 paired cases**

Run:

```bash
.venv/bin/python -m research.jev_news_sensitivity collect \
  --source data/ctb.db \
  --history-output data/jev-version-history-20261217 \
  --output data/jev-news-sensitivity-20261217
```

Require 1,361 total successful calls including preflight, zero uncertain rows, zero duplicates, and cost no greater than `0.15 USD`.

- [ ] **Step 4: Generate and independently QA the report**

Run the `report` command, independently replay probability deltas and transition counts from SQLite, and run the analysis QA checklist/runner on a flattened paired CSV. Record caveats and sign-off privately.

- [ ] **Step 5: Verify the active runtime remains unchanged**

Run the same read-only demo status script. Confirm demo, Auto-trade, pilot version, and absence of study-generated orders.

- [ ] **Step 6: Run full verification**

Run:

```bash
.venv/bin/python -m pytest -q tests --tb=short
git diff --check
```

Expected: full suite PASS and no whitespace errors.

- [ ] **Step 7: Record the result in the approved spec and commit**

Append identities, coverage, cost, global/per-pair effects, flip matrices, confidence intervals, interpretation, runtime verification, and limitations.

```bash
git add docs/superpowers/specs/2026-12-17-jev-114-synthetic-news-sensitivity-design.md
git commit -m "docs(jev): record synthetic-news sensitivity result"
```
