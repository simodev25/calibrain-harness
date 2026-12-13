# XASSET Qualification Implementation Plan

> **Execution:** local inline; preserve the audit baseline and never count missing evidence as verified. No orders, no deployment, no change to system users or secret storage.

**Goal:** Close the reproducible gaps remaining in the audit and make external qualification gates machine-checkable.

**Architecture:** Keep the existing SQLite/asyncio runtime; explicit UTC session contracts for prospective validation/shadow, immutable research provenance and durable same-market research memory. Diagnostics for immediate lead/lag stay separate from the executable hypothesis definition.

**Tech Stack:** Python/SQLite/NumPy only for offline audit probes, Next.js terminal; no new runtime service.

**Spec:** `docs/cross_asset/audit/REMEDIATION_PLAN.md`, `FINDINGS_REGISTER.json` and the audit mission.

## Global Constraints

No inflation of the audit score, no backdating evidence, no reopening test results for selection. Unavailable licensing, a missing standalone Kairos provider, independent OS roles, and the maturation of a real prospect cannot be simulated as operational achievements.

## Review focus / execution checklist

- [x] XA-03/08/10: reject missing/stale scheduled input and uncovered horizons; count against an explicit calendar frozen before the holdout; stress statistical inference on new null/positive cases.
- [x] XA-12/15: first-bar directional lead/lag diagnostics and explicit economic controls; no first-bar results used to pretend an executable price or bypass scientific gates.
- [x] XA-13/14: earlier-period research memory, visibility of operating evidence, and a hermetic browser smoke in CI; signed independent read path.
- [x] XA-11: evidence contract and blocker status for a real matched cohort; do not silently substitute models or stale predictions.
- [x] Re-run targeted tests, full suites, browser, and comparator probes; retain before/after evidence and report all gates still open.
- [ ] External qualification: broker-approved calendar and data rights, distinct operator accounts, strong actual out-of-sample results or honest negative result, genuine A–F cohort and reproducible whole-program execution under load. See `docs/cross_asset/audit/QUALIFICATION_FOLLOWUP.md`.
