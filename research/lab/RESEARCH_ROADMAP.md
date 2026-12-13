# Research roadmap and stop rules

1. **G01: isolated falsification.** Frozen config, 2024 development and 2025 chronological discovery validation. Limit six selection variants and two controls; do not modify an archived run or branch into new threshold searches. Root causes in [failure analysis](FAILURE_ANALYSIS.md).
2. **G02: unseen-year replication.** 2023 H1 fit / 2023 H2 evaluation with a new pair (GBPUSD). Rejected both candidates; the path-efficiency trend cleared stressed OOS but is too thin to trust. See [failure analysis](FAILURE_ANALYSIS.md).
3. **G03: confirmation on a lab-unseen year.** Frozen G02 rules on 2026-01-01..2026-11-30. **Refuted.** The efficiency/lead family is closed across 2022–2026.
4. **G04: a cross-sectional panel.** Six-major ranking mechanism, discovery 2023 / evaluation 2024. **Refuted**: worse than matched random selection and cash. See [failure analysis](FAILURE_ANALYSIS.md).
5. **G06: the simplest baseline.** One daily time-series-momentum rule on 22 years (2005–2026) of six majors. **Rejected**: profitable 2005–2015, negative 2016–2026, no edge over cash/buy-and-hold, and dominated by a single instrument. See [failure analysis](FAILURE_ANALYSIS.md).
6. **G07: the simple opposites.** Daily reversal and day-of-week on the same 22-year panel. **Rejected.** Together with G06 this closes the simple daily directional line: trend and reversion both fail out of sample. See [failure analysis](FAILURE_ANALYSIS.md).
7. **Stop the current line; the next mechanism needs new information.** Six scored generations and six mechanism families are all rejected on the accessible data. Do not run another threshold or ranking on these windows, and do not test the registered DEFER refinements of already-negative mechanisms. The remaining high-value hypotheses (selective payoff, adverse-fill, competing exits) all require information the lab cannot yet observe: **complete causal intent streams and received-time quote streams**. Acquiring and validating those is the precondition for the next generation, not another search on exposed prices.
6. **G05: the execution tape (built, validated, not yet a study).** The received-time quote collector exists and is protocol-frozen ([EXECUTION_TAPE.md](EXECUTION_TAPE.md)); a pilot proved it correctly refuses a closed-market tape. It becomes evidence only across open market days. The unresolved half — complete **intent** streams — is deliberately not pursued by instrumenting the live engine.
6. **Separate validation.** Add prospective receive timestamps; document broker session/roll rules and fees; independently reconcile native Strategy Tester bid/ask and costs on a fixed microfixture if the tester can be used. Add dated cost/capacity checks and power analysis under temporal dependence. Expand beyond the tested pairs only after new symbol eligibility and survivorship controls are specified.
7. **Holdout.** Reserve 2026-12-07 through 2027-12-06 UTC (inclusive). Ship a separate controlled, one-use evaluator only after strict admission and before any holdout data are read. An unsuccessful holdout stays archived and cannot be reused for a new threshold. This does not supersede other project reservations.
8. **Paper and demo.** Only after independent validation and explicit account/risk limits for that candidate. No live, paper or demo promotion was configured. A later supervisor may schedule repeated read-only cycles with hard wall-clock, compute, data request and money budgets; do not install a persistent daemon or allow generated artifacts to execute as code by default.

### Remaining platform work

| Current capability | Not yet implemented |
|---|---|
| Bounded, repeatable registered G01 screen and a failure-ranked queue | Scheduled discovery, external source refresh, arbitrary new-generation orchestration and per-generation budgeting |
| Two pure strategy adapters and fixed same-day FX simulator with two cost scenarios | A generic ML factory, multi-instrument order/position simulator, historical tariffs, intraday mark-to-market, rollover swaps for multiday positions and native tester parity |
| Statistical screen, preserved trial history and a source-level read-only dashboard | One-use independent holdout evaluator, long-running job status integration and deployment of the dashboard |

Stop the current tranche after the G01 ledger has been verified: no candidate cleared the locked screen and the 2025 outcomes are now exposed. The ranked queue is research memory, not evidence that a new generation has been implemented or run.
