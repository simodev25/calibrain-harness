# G07 failure analysis — the simple opposites of trend are also refuted

**All three counter-mechanisms rejected.** G07 reuses the G06 daily archive (2005–2026, six majors, no new capture) to test the *opposites* of trend: short-horizon mean reversion and day-of-week seasonality.

| Arm | Role | 2016–2026 net | Sharpe | 2005–2015 |
|---|---|---:|---:|---:|
| 5-day reversal (long/short) | Candidate | **−12.24%** | −0.17 | −14.1% |
| 1-day reversal | Sensitivity | −16.27% | −0.25 | −24.4% |
| 20-day reversal | Sensitivity | −7.38% | −0.09 | +12.7% |
| Day-of-week (long Thursday) | Sensitivity | −22.28% | −0.98 | −11.4% |
| Buy & hold | Control | −0.86% | 0.00 | +1.5% |
| Cash | Control | 0.0% | — | 0.0% |

## What this settles

- **Reversal never worked here.** The 5-day rule lost in *both* development and evaluation; the 1-day rule lost most. Unlike G06's trend (which worked pre-2016 and then decayed), reversion shows no profitable window at all on these majors.
- **Day-of-week is a mirage.** Fitting the best development weekday (Thursday) and trading only that day lost −22.28% out of sample — the classic in-sample calendar overfit.
- **No edge** versus cash or buy-and-hold (Holm p=1.0). Independent decimal reconciliation matched the 5-day portfolio over 3,320 evaluation days.

## Where this leaves the simple-daily line

Two clean, opposite hypotheses — trend (G06) and reversion (G07), plus a calendar rule — all fail on 22 years of FX majors out of sample. That is a strong, consistent statement: at the daily close, on these instruments, there is no simple exploitable directional structure after 1 bp. The remaining simple ideas (volatility-conditional variants, turn-of-month) are refinements of mechanisms that are already negative in both periods and would only add multiplicity; they are registered as DEFER, not silently tested. No parameter was retuned on 2016–2026; the reserved holdout stays unopened.

# G06 failure analysis — a simple 22-year daily rule, and a clean negative

**Simple daily time-series momentum on six FX majors is rejected.** This is the *simplest* mechanism in the programme: one rule, one timeframe, 22 years of data — long when the daily close is above its level 252 trading days ago, otherwise flat, equal-weighted across EURUSD, GBPUSD, USDJPY, AUDUSD, USDCAD, NZDUSD. Return space, 1 bp per position change.

| Arm | Role | 2016–2026 net | Sharpe | 2005–2015 (dev) |
|---|---|---:|---:|---:|
| TSMOM 12-month long/flat | Candidate | **−8.78%** | −0.25 | +14.4% |
| TSMOM 6-month long/flat | Sensitivity | −12.6% | −0.34 | +24.6% |
| TSMOM 12-month long/short | Sensitivity | −17.5% | −0.27 | +21.6% |
| Buy & hold | Control | −0.9% | 0.00 | +1.5% |
| Cash | Control | 0.0% | — | 0.0% |

## What this settles (simply)

- **The rule worked, then stopped.** +14.4% in 2005–2015, −8.78% in 2016–2026. That is the well-documented decay of FX trend-following, reproduced here on the simplest possible rule.
- **No edge over the obvious references.** Versus buy-and-hold and cash, the paired block estimate is a small negative with a 95% interval straddling zero and Holm-adjusted p=1.0. It also lost to the sitting-in-cash control.
- **It is one instrument in disguise.** Of the six majors, only USDJPY made money (+48.7%, a strongly trending pair over this window); the other five lost (AUDUSD −9.0%, GBPUSD −10.2%, NZDUSD −4.9%, EURUSD ≈0%, USDCAD +3.1%). The equal-weight portfolio is dragged negative by breadth, exactly the concentration trap the lab guards against.

## Why this matters for the programme

This is the **simplest, most transparent baseline** available and it confirms the pattern from the more elaborate generations: on accessible FX data, trend/relative mechanisms do not clear costs out-of-sample. Independent decimal reconciliation matched the portfolio to 1e-9 over 3,320 evaluation days; the run reproduces byte-for-byte. One record produced before a cosmetic control-label fix was quarantined (`runs/G06.superseded-control-label.json`); no outcome changed the rule. The reserved prospective holdout stays unopened, and no parameter is retuned on 2016–2026.

# G04 failure analysis — a cross-sectional panel is also refuted

**Cross-sectional FX momentum rejected.** G04 is a different *mechanism family* (a panel that ranks a basket and goes long the strongest / short the weakest), not another single-asset rule. Discovery 2023, evaluation 2024, basket of six majors, per-leg quotes with JPY/CAD converted to USD.

| Arm | Role | Legs | Base P&L | Stress P&L | Notes |
|---|---|---:|---:|---:|---|
| XS k=2 | Candidate | 1032 | −$2,481.96 | −$5,537.03 | PF 0.58, daily Sharpe −2.85 |
| XS k=1 | Sensitivity | 516 | −$1,384.95 | −$2,952.80 | |
| XS k=3 | Sensitivity | 1548 | −$3,370.04 | −$7,956.38 | |
| Long all six | Control | 1548 | −$3,556.78 | −$8,089.58 | common-exposure reference |
| Random 2/2 | Control | 1032 | −$1,359.07 | −$4,365.37 | matched random selection |
| Cash | Control | 0 | $0.00 | $0.00 | reference |

## What this settles

- **Ranking added no information — it subtracted value.** XS k=2 is *worse* than a matched random cross-section (−$4.35/day, Holm p=1.00) and worse than cash. The negative × breadth pattern (k=1 −$1,385, k=2 −$2,482, k=3 −$3,370) is what you expect when each extra leg mostly pays spread.
- The whole 13:00→15:00 basket bled in 2024, including the random and all-long controls, so this is partly a **cost/exposure** result: at 0.10 lots the round-trip spread on ~4 legs/day dominates a small intraday drift. The 2024 opportunity ceiling (gross |per-pair move| of $18,019 across 258 days) shows room exists, but neither trend nor cross-section captured it.
- Family **PBO 28.6%** and no DSR pass; the multiplicity correction leaves nothing significant.

## Methodological finding (a real bug, fixed before scoring counts)

- The first basket P&L summed *raw* leg P&L, but **USDJPY and USDCAD pay in JPY/CAD** — the result (−$106k) was dimensionally invalid. A second run was non-deterministic because the random control seeded from Python's salted `hash()`. Both defective records were quarantined (`runs/G04.superseded-*.json`) **before** any outcome was read; the corrected run converts each leg to USD at the basket mid and seeds the control deterministically. This is an implementation correction, not a hypothesis change.
- Independent arithmetic reconciled **2,064** G04 portfolio-days.

## Programme consequence

Four generations are now closed: single-asset trend (G01), occupation + triangle (G01), efficiency + cross-pair lead (G02/G03), and a six-major cross-sectional panel (G04). All rejected; none advanced. The next step is **not** another ranking on the same 2022–2026 windows. The reserved prospective holdout (2026-12-07+) stays unopened, and the productive direction is a mechanism whose information the lab cannot yet see — complete causal intent streams or received-time quote streams — rather than further threshold work.

# G03 failure analysis — confirmation refutes the G02 efficiency signal

**Both frozen rules rejected on a lab-unseen year.** G03 took the path-efficiency and cross-pair-lead rules *verbatim* from the G02 report (no refit) and evaluated them on **2026-01-01..2026-11-30** — a window the lab never touched, ending before the reserved 2026-12-07 holdout. Full coverage: 236/236 usable paths and 236 admissible executions.

| Frozen rule | Role | Closed | Base P&L | Stress P&L | Folds (Q1–Q4, $) | Decision |
|---|---|---:|---:|---:|---|---|
| Path efficiency (ER ≥ 0.50) | Candidate | 24 | +$21.65 | −$62.62 | −25.0 / +15.1 / −43.9 / +75.5 | Rejected |
| Cross-pair lead (GBPUSD→EURUSD) | Candidate | 91 | +$82.68 | −$253.56 | +60.7 / −11.9 / −32.8 / +66.8 | Rejected |
| Endpoint momentum | Control | 236 | −$22.59 | −$878.79 | — | Reference |
| Cash | Control | 0 | $0.00 | $0.00 | — | Reference |

## What this settles

- **The G02-H04 stressed-positive sign did not confirm.** On 2023 H2 it was +$43.32 under stress; on 2026 it is **−$62.62**. Base is barely positive (+$21.65 on 24 trades) and the sensitivity variants straddle zero (0.4 → −$84.69, 0.6 → +$45.25). The family **PBO is 74.3%** (well above the 30% ceiling) and no DSR passes. Read together, G02-H04's small positive was most likely noise, not a durable edge.
- **The cross-pair lead stayed rejected.** Development sign (G02: +$118.69) again failed to carry; 2026 base +$82.68 collapses to −$253.56 under stress with unstable folds. Consistent with nonsynchronous-observation artifacts.
- **The execution setting is not the binding constraint.** The 2026 opportunity **ceiling** (ex-post best of long/short/cash, non-tradable) is **+$2,332 base / +$1,665 stress** over 236 days. Room exists after costs; the failure is in *choosing the side*, not in the slots.

## Consequence for the programme

- The five-arm efficiency/lead family is now **closed across G01, G02 and G03**. Do not run another threshold on 2022, 2023, 2024, 2025 or 2026 — all are exposed. A future claim needs genuinely new dates (or a different mechanism) with the bar frozen beforehand.
- Independent arithmetic reconciled **1,282** G03 trades; both runs reproduce byte-for-byte. The reserved prospective holdout remains **unopened**.
- Nine hypotheses of the G03 registry were **not** tested (deferred with data prerequisites); they are research memory, not results.

# G02 failure analysis — unseen year and a second pair

**Reject both G02 candidates; the efficiency-trend mechanism is the strongest result so far and is queued for a fresh prospective test, not promoted.** G02 used 2022–2023 data never used by G01 and added GBPUSD. MT5 retained M15 history only from late 2022 on this terminal, so the pre-registered 2022 development year was unusable; thresholds were refit causally on **2023 H1** and the screen was gated on **2023 H2** (2 folds, 128 sessions). This data limitation is a finding, not a defect to hide.

## Data-quality finding

- Requested 2022–2023, obtained **515 sessions**; 2023 was complete (257 usable paths), but **2022 M15 was absent** (24 sessions, from 2022-11-28), so the original 2022 development plan was abandoned. H1 history existed for 2022 but was not used to avoid mixing timeframes.
- The G02 opportunity **ceiling** (ex-post best of long/short/cash at the fixed slots, non-tradable) is **+$2,218 base / +$1,831 stress** over 128 days. The setup therefore has room after costs; the capacity veto does **not** retire these slots.

## Efficiency/trend (G02-H04): rejected, but survives stress OOS

- ER = |net| / Σ|Δ| over the 09:00–13:00 path; trade the net direction only when ER ≥ 0.50.
- 2023 H2: **+$111.30** base and **+$43.32** under stress, PF 1.85, both folds positive. This is the first arm across G01 and G02 to remain positive under the stressed scenario.
- It still fails the pre-registered gate: **only 20 trades / 13 active weeks**, **negative in-sample** (2023 H1 development −$189.26), unstable regimes (8 low-vol trades −$25.53), DSR 0.29, and **no Holm-significant edge** over cash (mean +$0.87, CI [−$1.07, +$3.04], p=0.88) or matched exposure (−$0.02, CI [−$2.22, +$2.32], p=1.00). The 0.4 and 0.6 thresholds are also positive versus stress, so the *sensitivity* check passes, but sample size and significance do not.
- Interpretation: a plausible mechanism (trend persistence selected by path efficiency) with a small positive out-of-sample sign that is far too thin to trust. **Do not tune the threshold on 2023.** The honest next test is a pre-registered, prospective evaluation on new dates.

## Cross-pair lead (G02-H08): rejected outright

- EURUSD side = sign of GBPUSD's 09:00–13:00 move (strength-filtered by 2023-H1 quantiles). 2023 H2: **−$176.50** base, **−$418.39** stress, both folds negative, PF 0.77. Development was positive (+$118.69), so the sign did not carry — consistent with nonsynchronous-observation artifacts and with the literature that lead-lag signals often do not cover costs.

## Diagnostics and honesty

- Six-variant family PBO **15.7%** (below the 30% ceiling) and no DSR passes; a low PBO here reflects a correlated family and does not certify any arm.
- Independent arithmetic reconciled **828** G02 evaluation trades from the raw quotes. Deterministic reproduction verified.
- One G02 record produced before a `score_seconds` determinism fix was quarantined (`runs/G02.superseded-pre-determinism.json`) before any outcome was observed.

# G01 failure analysis


**Reject both candidates and keep the holdout unopened.** The residence rule lost before modeled costs. The triangle produced a small positive estimate in one regime/year, but not the sample size, robustness, or statistically supported incremental value needed to pursue execution. This test does not disprove generic occupation effects or high-frequency cross-market price discovery.

## Residence: fewer trades did not improve selection

- G01-H07 traded on 172/257 observed 2025 opportunities. Development **−$337.09**; 2025 mid-to-mid **−$30.05**, actual bid/ask before other costs **−$64.80**, modeled base **−$356.38** and stress **−$944.36**. Costs worsened an already-negative aggregate movement.
- Endpoint control: **−$535.26** on 256 trades. The filter saved exposure, not demonstrated selection skill: versus a seeded same-count/same-side reference by quarter, the difference is **−$0.627 per paired session**, four-week-block 95% interval **[−$1.924, +$0.555]**, Holm-adjusted `p=1.00`. Versus cash: **−$1.387**, interval **[−$3.468, +$1.286]**. The test does not imply a profitable inverse.
- Both causal volatility regimes lost (105 high-vol trades, **−$163.77**; 67 low-vol, **−$192.61**), and only Q3 was positive. The 10 and 12 occupation-count variants both lost; changing that threshold is not the next hypothesis. A missing M15/H1 path on 2025-03-25 is unknown, not a flat decision.

## Triangle: signal exists, executable advantage not established

- G01-H03's 249 synchronized 2025 opportunities included **26 closed trades, 223 abstentions**; nine scheduled opportunities failed timestamp/quote admissibility. Trades spanned **15 active weeks**, below 26 required (and 26/100 trades required). Development **−$64.38**. The 2025 estimate fell from **+$112.20** at unwidened touch before other costs to **+$67.62** under modeled base costs; joint cost/latency stress flips it to **−$24.28**. The lower buffer variant lost at base; neither adjacent variant passes stress.
- The above base gain is concentrated: Q4 contributed **+$53.64**; the high-volatility regime lost **$6.98** across 19 trades, while the 7 low-volatility trades made **$74.60**. These regimes are descriptive partitions, not independent test samples.
- On the same 248 observed paired days, the contrast versus cash is **+$0.273 per session**, 95% block interval **[−$0.295, +$0.688]**, Holm-adjusted `p=0.314`; versus matched exposure it is **+$0.036**, interval **[−$1.844, +$1.022]**, Holm-adjusted `p=1.00`. Timing and direction are not separately identified by the matched reference. There is neither order-fill nor lead-lag causality evidence.

## Shared selection and operational findings

- Daily annualized Sharpe **−1.15 / 0.68** (residence / triangle), weekly DSR **0.011 / 0.401**, six-variant family CSCV PBO **34.3%** (44 complete common weeks, 70 dependent splits), above the 30% ceiling. DSR's IID approximation and shared research family may understate historical dependence; neither result supersedes direct economic rejection.
- The pre-score quote timing issue was an **implementation** failure, not a failed strategy. Excluding the initial capture and using the one registered corrective archive prevented experiment selection from becoming dependent on future data availability. The corrected archive still lacks true arrival clocks, depth and historical fees; ordinary bid/ask history cannot establish achieved returns.
- An independent arithmetic pass recomputed 1,704 closed 2025 trade outcomes across the two cost scenarios from raw stored boundaries using Decimal calculations; it matched each stored fill time and net result. The runner also reproduced its complete report byte-for-byte. This verifies implementation arithmetic, not independent out-of-sample efficacy.
- The final reviewer flagged a limitation of the development and sensitivity *admission* checks: they veto unresolved known intents, but an absent signal can leave the intent itself unknown. This cannot rescue either rejected arm. Preserve G01 exactly; before any future positive admission, require explicit feature completeness for development and neighboring sensitivity arms, with a test that a missing intent cannot turn failure into a pass.
