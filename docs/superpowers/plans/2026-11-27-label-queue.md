# Fair Label Queue Implementation Plan

> **For agentic workers:** Inline execution with TDD; independent review after integration.

**Goal:** Prevent old history gaps from starving evaluable forecasts.
**Architecture:** Bounded ID sweeps inside `Labeler.run_once`, per-symbol failure
isolation and deduplicated progress events. No database migration or new broker tool.
**Tech Stack:** Python, SQLite, pytest, aiohttp/MCP.
**Spec:** `docs/superpowers/specs/2026-11-27-label-queue-design.md`

## Global Constraints
- Keep batch size 400, exact contiguous M1 scoring and source identity.
- Unknown gaps remain pending until the existing three-day expiry.
- Preserve trading settings and native protection; no deliberate broker orders.

## Review Focus
- Older incomplete rows cannot hide newer complete ones.
- Continuous arrivals cannot prevent retrying an older gap.
- Fetch failure on one symbol does not block another symbol.
- Restart/source boundaries never relabel foreign data.
- Progress events are truthful, observable and deduplicated.

### Task 1: Fair selection and evidence
- [x] Add `tests/test_label_queue.py`: >400 blocked rows plus newer valid row;
  bounded sweep with new arrivals; transient fetch error; older gap recovery;
  source/horizon exclusion, expiry and deduplicated Log events.
- [x] Run tests before implementation: 3 failures (starvation, transport failure
  propagation, missing progress). Eight final regressions now pass.
- [x] Implement cursor/sweep bounds, per-symbol errors and batch summary in
  `ctb/evaluation/labeler.py`; do not change label_decision.
- [x] Run full Python and UI/desktop tests: 307 Python, 25 frontend, 1 desktop.
  Independent review found no Critical/Important issue; its two additional
  regression cases (later-maturing lower ID, restart mid-sweep) are covered.
- [x] Verify demo, snapshot settings/protections, deploy and observe automatic
  scoring resume. Record the actual recovered count, remaining gaps and limits.
- [x] Commit only scoped files; no push or merge.

## Evidence
- Isolated real-history replay: first batch 0/400; next batch 82/113 scored.
  Original SQLite database was read-only; history came from the read-only MCP.
- Final demo deployment: label count **122 → 206**, automatically scored **84**
  (41 primary, 41 mirror, 2 repeat); 431 incomplete mature rows remain pending.
- `label_progress` is visible in the UI Log. Evaluate and Validation load without
  JavaScript errors. No browser mutation requests; settings unchanged.
- Current 22 symbols and Auto-trade ON preserved. GBPJPY.pro, US30.pro and
  JP225.pro native SL/TP checked unchanged after restart.
- Artifacts: ignored `data/label-queue-20261127/` (replay, snapshots, recovery,
  browser JSON and Log screenshot). No frontend change or rebuild required.
