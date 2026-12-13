# Autonomous Research Lab Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Make an isolated, reproducible MT5 research cycle with a first falsification run and a read-only terminal dashboard.

**Architecture:** Reuse the existing demo MT5 bridge and keep orchestration, strategies and outputs in `research/lab`. Let an independent validator implement/check statistical inference and a separate dashboard consumer render only the published summary.

**Tech Stack:** Python 3.11+ standard library, existing MetaTrader5 SDK on Windows/Wine, pytest, existing aiohttp terminal and web-next navigation.

**Spec:** [`research/lab/LAB_ARCHITECTURE.md`](../../../research/lab/LAB_ARCHITECTURE.md).

## Global Constraints

Work in place without touching active strategy logic or deployment. No orders, paid API or final holdout access. Code cannot equate missing inputs with observed zero. Freeze G01 before inspecting outcomes. Do not commit/push unrelated work.

## Review Focus

- A post-decision print cannot become an input; a pre-entry print cannot fill.
- A partially observed path, crossed quote, empty history or missing exit cannot create a return.
- No-variance cash and no-activity candidates cannot satisfy evidence gates.
- A second invocation cannot overwrite a prior result or silently rescore the same experiment.
- Invalid or absent dashboard JSON cannot look like a completed backtest.

### 1. Capture, features, execution

Files: `research/lab/capture.py`, `market.py`, `strategies.py`, `tests/test_research_lab.py`. Input is a frozen weekday panel with arrays of `[start_ms, open, high, low, close]` and `[time_ms,bid,ask]`. Produce dated base/stress USD return rows and explicit unavailable counts for the runner.

- [x] Verify demo, bridge and existing evidence before design.
- [x] Write and run failing tests for path continuity, strict tick boundaries, triangle direction and bid/ask arithmetic.
- [x] Implement selectors and read-only capture, independently verify samples, record actual archive hash and coverage before scoring.

### 2. Validation and persistence

Files: `research/lab/statistics.py`, `runner.py`, `test_statistics.py`, `HYPOTHESIS_REGISTRY.json`, generated strategy/experiment registries. One canonical JSON run summary plus atomic `latest.json` pointer or copy. Run summary includes `generation`, `experiments` array and `resources`, and source hash/version. Each experiment exposes `id`, `family`, `status`, `reason_codes`, `metrics`, `stress`, `folds`, `regimes`, `curve`.

- [x] Test block inference with missing and all-flat samples, plus run idempotency and holdout refusal.
- [x] Implement pre-registered candidate screen, report history, reproducibility check and next-generation data-prerequisite queue.
- [x] Run G01 on genuine historical data. Review negative and blocked results as first-class entries.

### 3. Observation-only terminal

Files: `research/lab/dashboard.py` or `ctb/research_dashboard.py`, `ctb/server.py` route registration, `web-next/components/TopBar.tsx` link, isolated tests. Consume published `data/research-lab/latest.json` only; render stats, curves, unavailable states, cost/coverage and rejections in an existing Calibrain route.

- [x] Pin absent, malformed and partial summary behavior and content escaping in tests.
- [x] Add read-only route and display; verify tests and typecheck. Do not deploy.

### 4. Close the tranche

- [x] Add audit crosswalk, source/assumption record, findings, failure analysis, gate status and next investigation criteria.
- [x] Verify datasets/code/run fingerprints and scoped tests; independently review pre-score method and reconcile trade arithmetic. Record limitations and do not open the final holdout.
