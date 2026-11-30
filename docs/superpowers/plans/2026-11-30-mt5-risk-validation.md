# MT5 risk and validation implementation plan

**Goal:** Implement the four approved [corrections](../specs/2026-11-30-mt5-risk-validation-design.md) on a local branch.

**Architecture:** Keep position verification separate from deal accounting. Value risk at the native MT5 boundary; admit entries in the executor. Share the bracket fit across live calibration and chronological evaluation.

**Tech stack:** Python, SQLite, MT5 MCP, pytest and the existing dashboard.

## Verification checklist

- [x] Reproduce the blocked close with one live ticket and unavailable history for another. Exercise account changes, lost positions, manual exposure and duplicate-close protection.
- [x] Reproduce an underestimate after widening a stop. Cover long/short, unrealized profit at risk, unknown conversion, and a valid entry below the limit.
- [x] Reproduce overlapping instruments across a fold boundary; cover delayed labels, empty training sets and honest reporting.
- [x] Reproduce premature long/short fitting; check 29/30 complete windows and missing data.
- [x] Run the offline regression suites and recompute the 15-minute walk-forward from a read-only database snapshot: 617 Python, 76 web and one desktop test passed; TypeScript and the isolated production UI build passed.

## Snapshot check

Read-only recomputation and report rendering on the local MT5 history (Jev 1.14, 15-minute profile): 1,906 primary decisions, 459 usable labels and 62 independent windows. The four folds had 0, 15, 15 and 47 usable training windows. The first fold was skipped, the following two used the prior, and only the fourth fitted weights. Across the three scored folds, blended bracket skill versus base rates was −0.0182. These are snapshot results, not a live-account or broker certification.
