# Jev Log Repeat Implementation Plan

> **For agentic workers:** Use superpowers:executing-plans. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Keep the Log readable when quotes alternate between stale and fresh.

**Architecture:** Limit only `stale_quote`/`next_bar` emissions inside `Engine._analysis_blocked`; continue updating the actual readiness state and keep its return value unchanged.

**Tech Stack:** Python, pytest, SQLite and the existing event WebSocket.

**Spec:** `docs/superpowers/specs/2026-11-26-jev-log-repeat-design.md`

## Global Constraints

- 120-second monotonic reporting window, scoped to symbol/reason and the active account/model/timeframe.
- No changes to the 30-second freshness rule, trading configuration, frontend or stored history.
- Keep the commit local; no live restart.

## Review Focus

- Count repeated transitions, not duplicate checks; reopen exactly at 120 seconds.
- Suppressed stale events must still stop actual decisions before the model budget.
- A different symbol, account, model or timeframe must not inherit a window.
- Future quotes, disconnects and recovery must bypass the limiter.
- Existing decision events still reach HTTP and WebSocket consumers.

### Task 1: Rate-limit repeated status transitions

**Files:** `ctb/engine.py`, `tests/test_model_activity.py`.
**Interfaces:** `Engine._analysis_blocked(symbol, code, detail, *, waiting=False) -> bool` remains unchanged. Grouped emissions retain their existing kind and add the repeat count to their message.

- [x] Reproduce a simulated flapping ticker with pytest. Assert two events for the first two reasons, no further lines until 120 seconds per reason, a count on the next line, and zero model budget. Verify isolation and immediate distinct blockers in the same test module.
- [x] Run `.venv/bin/python -m pytest -q tests/test_model_activity.py --tb=short`. Result: the new regression saw eight events instead of two before the fix; 10 other tests passed.
- [x] Implement a reporting window using `monotonic`, independent of the current `_analysis_blocks` signatures. Update the signature even when the emission is skipped.
- [x] Run `.venv/bin/python -m pytest -q tests --tb=short`. Result: 230 passed, including the existing decision-path E2E. UI/desktop: 12 + 1 passed.
- [x] Commit the local change after checking `git diff --check`.

## Review follow-up

- [x] Reset regrouping on an observed context change even when the readiness check emits no blocker. All three round trips (account, model, timeframe) failed before the fix; the full suite now passes with 233 tests.
- Deferred, non-blocking: persistence failure can consume a journal slot; the timer test does not simulate a wall-clock jump independently.
