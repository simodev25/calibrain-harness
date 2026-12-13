# XASSET Shadow and Follow-Through Implementation Plan

> **Execution:** local inline; preserve existing branch and the user's edits. No deployment, staging or change to Auto-trade.

**Goal:** Use DeepSeek V4.1 Flash as the default XASSET proposer and close the observable shadow feedback loop.

**Architecture:** Keep validator artifacts in the existing private vault; only the shadow task reads the frozen predictors of prospectively validated, unexpired relationships tied to the same journal. Use the existing read-only MT5 bridge and SQLite evidence store. Expose measured status/results only.

**Tech stack:** Existing Python, SQLite, aiohttp and Next.js.

**Spec:** XASSET mission, follow-up, and `docs/cross_asset/report.md`.

## Global constraints

No FRED credential in messages, files, prompts or shell. FRED is not enabled without express rights for the intended archiving and model usage. No fabricated outcomes, forced activation, trading integration or costs presented as P&L. Default global XASSET mode stays disabled. DeepSeek default applies only to XASSET; paid proposals still require an explicit opt-in.

## Review focus / execution ledger

- [x] Default provider/model resolution tested with no key exposure, explicit opt-in preserved.
- [x] Shadow service: use timely features only, refuse stale quotes, overlapping forecasts and withheld target windows, never score before the horizon, never fill gaps, persist outcomes and paired baseline/drift.
- [x] Runtime and dashboard: actual shadow results, correct empty state, no model prompt enrichment.
- [x] Paired ablation evaluator: compare only a predeclared, same-contract, same-cohort schedule; publish readiness blockers where models do not provide equivalent forecasts.
- [x] Test an official no-key macro feed separately from research and model prompts.
- [x] Run a real M15 follow-up campaign through the default proposal model; retain negative results.
- [x] Persist exploratory correlation changes using disjoint windows with block intervals; show evidence without predictive labels.
- [x] Opt-in bounded autonomous scheduling with a persistent no-repeat check, coverage floor and embargo protection.
- [ ] Follow-on gates: real prospective candidate/evidence and A–F data with compatible output contracts; production packaging and calendar/market coverage beyond this increment.
