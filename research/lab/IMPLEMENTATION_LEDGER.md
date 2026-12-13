# Lab implementation ledger

Plan: `docs/superpowers/plans/2026-12-06-autonomous-research-lab.md`, base `c59019c` with extensive unrelated local edits.

| Task/interface | Preflight and ruling |
|---|---|
| Capture → metrics | Capture provides date, closed net USD or null and side; statistics does not import the broker. |
| Runner → dashboard | Dashboard reads a completed atomic snapshot only, not the writer or active trading process. |
| Capture/execution | Native demo guard, causal selectors and fixed daytime schedule; verify before any score. |
| Metrics/persistence | Independent validation; failures must remain observable. Dated active weeks are clustering units, not a claim of independence. |
| Dashboard | Source-level integration only, with no deployment or active settings change. |
| Research notes | Findings are downstream, not inputs to the frozen current-generation gate. |

Ruling: Stay in existing feature checkout, no commits; user preference and unrelated ongoing work. Separate task ownership and source paths provide isolation. Repo-wide pytest discovery collides with pre-existing release/rollback and analysis copies, so verify `tests/` and named lab tests explicitly, without deleting artifacts.

Ruling: Independent pre-score audit found future-dependent quote admission. Archive `81764697a2a8ff9599687de1e4cde7eb0d1340680aedc73908ae9e62a79f5059` (2,116 calls) is quarantined before outcomes; one corrective capture is allowed, with a 3,200-call cap per dataset. This corrects evidence provenance, not parameters after seeing results. The initial SDK probe failed on a chart-mode assumption, then verified integer mode 1 (Last) before any historical score. The capture now uses the verified bridge account/clock, but direct native endpoint history reads: no forward-padding condition, no permission changes, no edits to the production bridge.

Independent roles: historical audit, literature research, pre-score challenger, quantitative scoring implementation and dashboard. Each was scoped to different files or read-only review; final gate remains fail-closed. The pre-existing project-only Python baseline (`pytest tests`) was 773 passing.

Task 1: corrected demo archive `b9710f…b32d`; 517 sessions with normalized paths/quotes and explicit missingness. Timing and holdout read guards re-reviewed before scoring. Task 2: G01 published at `4331e6…060b`, reproduced with `--verify`, and independently reconciled across 1,704 OOS trade outcomes. No promotion. Task 3: source-only route mounted in existing aiohttp app; integration verified against the actual report without running the live app. Task 4: immutable results indexed and failure causes recorded. Existing feature branch and production state left as-is.

## G02 (continued research)

Ruling: G02 opens genuinely unseen data (2023) and a second pair (GBPUSD), reusing the validated G01 primitives via absolute imports without modifying G01's frozen files, so G01 stays reproducible. First G02 capture attempt failed on Wine (module/`fcntl`); decoupled G02 from the Unix-only runner helpers. MT5 M15 history proved unavailable before late 2022, so the pre-registered 2022 development year was abandoned; thresholds refit on 2023 H1 and gated on 2023 H2 (2 folds). No parameters were chosen after seeing outcomes. One superseded record (`score_seconds` determinism fix) was quarantined before any outcome was observed. G02 published at `d53097…4dfb`, reproduced with `--verify`, 828 evaluation trades reconciled independently. Result: both candidates rejected (G02-H04 thin-but-stress-positive flagged for G03; G02-H08 negative). No promotion; holdout unopened. Full suite 837 passed.

## G03 (confirmation)

Ruling: G03 is a confirmation, not a new discovery generation. It freezes the G02 efficiency and lead rules verbatim (thresholds read from the G02 report and asserted equal in tests) and tests them on 2026-01-01..2026-11-30, a window untouched by G01/G02 and ending before the reserved 2026-12-07 holdout. Test-first; the frozen-value test initially failed on floating-point formatting and was fixed to compare against the G02 record. G03 published at `3fe532…5711`, reproduced with `--verify`, 1,282 trades reconciled with Decimal. Result: **both candidates rejected** — the G02 efficiency sign did not survive stress (−$62.62) and family PBO is 74.3%; the cross-pair lead stayed rejected. The efficiency/lead family is now closed across 2022–2026. No promotion; holdout unopened.

## G04 (cross-sectional panel)

Ruling: G04 opens a different mechanism family (a six-major panel, relative rather than single-asset). Cross-validation on the shared 2023–2024 calendar is legitimate discovery for a new hypothesis and is disclosed as such; only the reserved holdout could confirm. Test-first. Two defects were caught by the runner's own reproduction check **before any outcome was read**: (1) a salted-`hash()` seed made the random control non-deterministic; (2) a quote-currency bug summed raw JPY/CAD P&L as if USD, producing a dimensionally invalid −$106k. Both defective records were quarantined (`runs/G04.superseded-*.json`); the corrected run converts each leg to USD at the basket mid. G04 published at `ffa098…bbe1`, reproduced with `--verify`, 2,064 portfolio-days reconciled. Result: **rejected** — cross-sectional momentum lost and was worse than a matched random selection; more legs, more loss.

Repo-wide rule confirmed again: fix correctness bugs, then re-run; never read a bug-invalid artifact as evidence. All four generations reproduce; full suite 847 passed before G04's final test additions.
