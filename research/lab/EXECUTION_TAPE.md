# G05 — execution tape (received-time quotes) — protocol and pilot

**Purpose.** The G01–G04 hypotheses that remain open (adverse-fill prediction, selective execution, "trade/skip as the target") all need a fact the lab could not previously observe: **when this process received each quote**, not only the broker's own timestamp. MT5 historical ticks carry a broker clock; a study that separates *information* from *arrival latency* needs the receive clock. This file records the instrument and the pre-registered way it will be used. It is infrastructure, not a strategy result.

## What was built and verified

- `research/lab/tape.py` — a bounded, read-only collector. It polls the verified demo bridge's `quote()` and appends rows `{symbol, recv_ms (monotonic), recv_utc_ms, broker_ms, bid, ask, age_s, stale}`. It stops on a hard duration **and** row cap, re-checks demo/account identity before and after (aborting on any change), rejects crossed/invalid quotes, and never sends an order. Pure, deterministic functions are covered by `tests/test_research_lab_tape.py`.
- **Pilot run (2026-12-06, ~16:12 UTC, Sunday).** 98 rows in 20 s (`poll_s=0.2`, median inter-arrival 205 ms), all flagged `stale`, one distinct broker timestamp, median quoted spread **1.57 bp**. The collector therefore **correctly detected a closed market** instead of reporting frozen weekend quotes as live data — the exact failure mode it exists to prevent. For comparison, the G01 weekday execution tape showed a ~0.17 bp median spread.

## Pre-registered use (not yet executed)

A future generation may only consume the tape under these rules, fixed before any outcome is read:

1. **Scope.** A named symbol set, a collection window of whole market days, and a frozen decision rule. Report coverage (rows, distinct broker timestamps, share of non-stale rows) per session; a session with `market_open_hint = false` or < 1 distinct broker timestamp is unavailable, not zero.
2. **Alignment.** Feature time is `recv_utc_ms`; outcome time is measured from the first non-stale quote at or after the intended act. Cross-symbol features use receive time with a capped skew; ambiguous or stale legs stay unknown.
3. **Mechanism.** Test one of: (a) an **adverse-fill veto** — compare a churn/quote-transition veto against a spread-only gate and a matched random veto at **equal coverage**; (b) **selective execution** — a causal after-cost payoff gate against spread-only, same-side thinning and cash. Both must beat their controls on a paired, block-resampled metric, not merely improve P&L per filled trade.
4. **Gates.** Same admission bar as G01–G04 (coverage, sample, folds, regimes, stress, DSR, PBO, Holm-adjusted evidence vs each control). No parameter is chosen on the window that produced the tape; the reserved prospective holdout (2026-12-07+) remains the only confirmatory tool.
5. **Honesty.** The tape is a convenience sample of when the collector ran, not a full market record. It cannot reconstruct hidden liquidity, other participants' orders, or quotes between polls. A positive result on the tape's own dates is discovery, not confirmation.

## Status

**Instrument built and validated; no study run.** The tape accrues evidence only while it runs on open market days. It does not by itself advance any strategy, and it is not a daemon: each collection is an explicit, bounded invocation. The residual gap it does *not* close is complete **intent** streams (e.g., every signal a production policy considered), which would require instrumenting the live engine — out of scope, and deliberately avoided to keep research code away from the trading path.
