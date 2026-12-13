# Persistent research knowledge

Start with [intake audit](GLOBAL_RESEARCH_AUDIT.md), then follow the [frozen protocol](LAB_ARCHITECTURE.md), [hypothesis registry](HYPOTHESIS_REGISTRY.json), [strategy registry](STRATEGY_REGISTRY.json) and [experiment registry](EXPERIMENT_REGISTRY.json). Earlier knowledge stays in the [historical archive](../../STRATEGY_KNOWLEDGE_BASE.md) with links to original configs and negative runs. Do not silently collapse evidence from different units or samples into the current ranking.

| Assumption | Evidence / confidence before scoring | Consequence if false | Discriminator |
|---|---|---|---|
| Broker clock maps historical data to true UTC | Server-pinned Warsaw convention previously verified across DST; high in sampled daytime windows | Other legs, bars and quotes misalign | Pin server; retain audited clock implementation fingerprint; reconcile M15 to H1 and inspect UTC endpoints |
| Final archived close available in one second | Chronology is known, receipt clock absent; medium-low | Optimistic signal availability | A prospective receive-time archive or deliberately longer delay on a newly frozen test; never assume a simulated receipt is measured |
| Close-to-close path adds value beyond endpoint | Plausible occupation-time transfer, no existing evidence; low | Extra complexity or thin trade count | Compare same-sided, quarter/exposure-matched placebo and fixed adjacent thresholds |
| The direct leg adjusts after disjoint quote bands | Institutional studies disagree with easy execution; low for retail | Apparent dislocations are stale or synthetic legs reverse | Require timestamp age/skew and executable bands, then check delayed single-leg return; use a true feed audit before claiming causality |
| Broker quote history is representative enough for a screen | Real bid/ask, bounded query and uncovered states; medium for returned boundaries, not for hidden depth or receipt | Unknown or unfillable trades distort results | Report data coverage, deny qualification for any active unresolved outcome, model adverse execution stress |
| Costs and turnover can be separated from predictive value | Historical explicit demo commission often zero; no tariff assurance; medium-low | Paper gains never materialize | Use actual spread once plus fees/slip scenarios, compare matched counts/side and cash; confirm ledger-based costs before funding any test |
| 2025 is independent final evidence | False: historical design is research OOS only, not untouched market history | Selection or project prior knowledge invalidates confirmation | Strict unavailable prospective holdout and separately frozen authorization; no candidate qualifies on 2025 alone |
| Time clustering is compatible with simple standard errors | Prior logs show clustered exposure and signals; low for IID | False significance | Per-session metrics, calendar-block and multiple-testing diagnostics; no one-row-per-tick inference |

## Scientific rules retained

- Preserve absent, flat, expired, unobserved and closed separately; only flat is a known zero by policy. Benchmark dollars here are not broker account euros or replay risk units.
- Quotes are not fills, broker bar Last is not Bid, and bid/ask snapshots have no order-book queue. One-time-of-day sampling does not establish whether brief events exist elsewhere.
- Model score, chronological head-to-head net selection, and verified deployment are separate rungs. A sparse triangle policy is not a good zero-loss investment.
- Treat an unclosed trade as unknown and a veto on qualification, not a new slot opening. A known-only curve is exploratory if any relevant outcome is missing.
- If an experiment fails because the required data do not exist, record the data prerequisite; do not redefine the bar or move the execution time to rescue it.
