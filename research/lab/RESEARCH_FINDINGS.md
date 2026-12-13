# G01–G04 · G06 · G07 research findings and source review

Current decision and the evidence trail: [failure analysis](FAILURE_ANALYSIS.md), [experiment registry](EXPERIMENT_REGISTRY.json), [validated strategies](VALIDATED_STRATEGIES.md). The [frozen protocol](LAB_ARCHITECTURE.md) defines what would be enough to continue; the bar is not lowered after seeing results.

## G07 — the simple opposites (reversal, day-of-week)

Same G06 daily archive, no new capture. 5-day reversal lost in development (−14.1%) and evaluation (−12.24%); the 1-day and 20-day variants lost too; day-of-week (long the dev-best weekday, Thursday) lost −22.28%. No edge vs cash/buy-and-hold (Holm p=1.0). Together with G06 this closes the simple daily directional line: **trend and reversion both fail out of sample on 22 years of FX majors.** Independent decimal reconciliation matched over 3,320 days.

## G06 — the simplest rule, on 22 years of daily data

Requested as a deliberately *simple* pivot: one daily rule, one timeframe, no intraday execution model. Long when the daily close is above its level 252 trading days ago, else flat; equal weight over six majors, return space, 1 bp per flip. MT5 holds ~6,800 D1 bars per major back to 2005.

| Arm | 2016–2026 net | Sharpe | 2005–2015 | Notes |
|---|---:|---:|---:|---|
| TSMOM 12m long/flat | −8.78% | −0.25 | +14.4% | rejected |
| Buy & hold | −0.9% | 0.00 | +1.5% | control |
| Cash | 0.0% | — | 0.0% | control |

**Clean negative:** profitable 2005–2015, negative 2016–2026; no edge over cash or buy-and-hold (Holm p=1.0); and the pooled result is really just USDJPY (+48.7%) versus five losing majors. Independent decimal reconciliation matched to 1e-9 over 3,320 days. The simplest mechanism agrees with the elaborate ones — accessible FX trend/relative rules do not clear costs out-of-sample.

## G04 — a cross-sectional panel on six majors

A different mechanism family: rank the 09:00–13:00 returns of six majors and go long the top-k / short the bottom-k, equally weighted, exiting 15:00 UTC. Discovery 2023, evaluation 2024; JPY/CAD legs converted to USD.

| Arm | Role | Legs | Base P&L | Stress P&L |
|---|---|---:|---:|---:|
| XS k=2 | Candidate | 1032 | −$2,481.96 | −$5,537.03 |
| Random 2/2 | Control | 1032 | −$1,359.07 | −$4,365.37 |
| Long all six | Control | 1548 | −$3,556.78 | −$8,089.58 |

**Ranking subtracted value:** XS k=2 lost *more* than a matched random cross-section and cash, and money got worse as breadth grew. The whole basket bled in 2024, so this is largely a cost/exposure result at 0.10 lots. PBO 28.6%, no DSR pass. Independent arithmetic reconciled **2,064** portfolio-days. Two defective first runs (a currency-conversion bug and a non-deterministic seed) were quarantined before any outcome was read.

## G03 — confirmation on a lab-unseen year (2026)

G03 froze the G02 rules verbatim and tested them on **2026-01-01..2026-11-30**, a window untouched by G01/G02 and ending before the reserved 2026-12-07 holdout. Full coverage (236/236 paths and executions).

| Frozen rule | Role | Closed | Base | Stress | Family PBO |
|---|---|---:|---:|---:|---:|
| Path efficiency (ER ≥ 0.50) | Candidate | 24 | +$21.65 | **−$62.62** | 74.3% |
| Cross-pair lead (GBPUSD→EURUSD) | Candidate | 91 | +$82.68 | −$253.56 | 74.3% |
| Endpoint momentum | Control | 236 | −$22.59 | −$878.79 | — |

**The G02 efficiency sign did not confirm** (+$43.32 stress on 2023 H2 → −$62.62 on 2026); sensitivity variants straddle zero and PBO is high. The cross-pair lead stayed rejected. The 2026 opportunity ceiling is positive (+$2,332 base / +$1,665 stress), so the slots have room — the failure is in side selection, not capacity. The efficiency/lead family is now **closed across 2022–2026**. Independent arithmetic reconciled **1,282** G03 trades; the reserved holdout is unopened.

## G02 — unseen year (2023) and a second pair (GBPUSD)

G02 opened genuinely new data: a full 2023 panel plus GBPUSD, never used by G01. MT5 retained M15 history only from late 2022 on this terminal, so the intended 2022 development year was dropped and thresholds were refit causally on **2023 H1**, gated on **2023 H2** (2 folds, 128 sessions, complete execution coverage).

| Arm | Role | Closed (2023 H2) | Base P&L | Stress P&L | Development (2023 H1) | Decision |
|---|---|---:|---:|---:|---:|---|
| Path-efficiency trend (ER ≥ 0.50) | Candidate | 20 | +$111.30 | **+$43.32** | −$189.26 | Rejected (thin, no significance) |
| Cross-pair lead (GBPUSD→EURUSD) | Candidate | 72 | −$176.50 | −$418.39 | +$118.69 | Rejected |
| Endpoint momentum | Control | 127 | −$57.93 | −$509.05 | −$236.46 | Reference |
| Cash | Control | 0 | $0.00 | $0.00 | $0.00 | Reference |

The opportunity **ceiling** (ex-post best of long/short/cash at the same slots, non-tradable) is **+$2,218 base / +$1,831 stress** over 128 days, so the execution setting has room after costs. The efficiency-trend rule is the **first arm in the lab to stay positive under stressed out-of-sample costs**, but it fails the pre-registered bars (20 trades ≪ 100; negative in-sample; unstable regimes; no Holm-significant edge over cash or matched exposure; DSR 0.29). It is queued for a **fresh prospective test**, not promoted, and its 2023 outcomes are now exposed. The cross-pair lead did not carry its development sign out of sample, consistent with nonsynchronous-observation artifacts. Independent arithmetic reconciled **828** G02 trades.

## Actual results, not forecasts

The approved OANDA TMS demo snapshot contains 517 sessions. The 2025 chronological evaluation covers 258 scheduled dates: 257 accepted path/H1 features, 249 synchronized three-leg snapshots and 258 admissible entry/exit boundaries under both cost scenarios. Observed median base entry/exit spread was 0.171/0.170 bp; these historical snapshots are not executed orders. The archive uses native SDK bid/ask and Last-mode bars with Warsaw timestamps normalized to UTC.

| Arm | Role | Closed trades (2025) | Base P&L | Stress P&L | Base net return | PF | Max closed-equity drawdown |
|---|---|---:|---:|---:|---:|---:|---:|
| Residence (11/16) | Rejected | 172 | −$356.38 | −$944.36 | −0.356% | 0.789 | 0.412% |
| Disjoint triangle (+0.10 bp) | Rejected | 26 | +$67.62 | −$24.28 | +0.068% | 1.381 | 0.063% |
| Endpoint sign | Control | 256 | −$535.26 | −$1,404.62 | −0.535% | 0.786 | 0.548% |
| Cash | Control | 0 | $0.00 | $0.00 | 0% | Undefined | 0% |

The triangle's positive base result is not a demonstrated edge. Performance fails stress and matched evidence, and sample size is insufficient. No candidate used final holdout data or advanced to paper/demo. Detailed results, turnover, expectancy, Sharpe, Sortino, Calmar, DSR, PBO, aligned bootstrap outcomes and daily curves are in the machine-readable ledger. The next-generation queue proposes **new** evidence, not another search on these exposed dates.

## Literature and prior art consulted

| Source | Credibility and result | Application and limit |
|---|---|---|
| [Fenn et al., *The Mirage of Triangular Arbitrage*](https://arxiv.org/abs/0812.0913) (2009, journal article; public preprint) | Executable spot FX prices often show only small, brief inconsistencies; sustained capture required winning an unrealistic fraction of prices in their simulation. | Justifies a prior against the easy triangle story; those data are not today's OANDA quotes. For G01 a triangle is a direct-leg directional feature, not a three-leg order. |
| [Wu, Gau & Chen](https://doi.org/10.1016/j.jimonfin.2023.102912) (2023, journal) | EBS research reports price discovery via USD-implied EUR/JPY; the reported predictive result concerns volatility. | Motivates separating which leg moves, but does not establish profitable delayed direct trades in EURUSD. |
| [Lo & MacKinlay, *An Econometric Analysis of Nonsynchronous Trading*](https://www.nber.org/papers/w2960) (1989 working paper; 1990 journal version) and [Huth & Abergel](https://arxiv.org/abs/1111.7103) (2014 published) | Asynchronous observation can produce serial/cross-serial artifacts; a strong next-mid prediction in a different market did not cover market-order spread in the cited study. | Require quote freshness, alignment and after-cost scores. A later lead/lag project needs an age-preserving stale-feed placebo. |
| [Lillo & Farmer on order-sign persistence](https://arxiv.org/abs/cond-mat/0311053) (2004) and [Paninski on entropy estimation](https://sites.stat.columbia.edu/liam/research/pubs/info_est-nc.pdf) (2003) | Known market microstructure persistence can coexist with damped return predictability; short sequences can bias entropy estimates. | Use a simple path-occupation test before high-dimensional entropy features. EURUSD chart signs are not signed order flow. |
| [Chow's error–reject tradeoff](https://ieeexplore.ieee.org/document/1054406) (1970); [Ovadia et al. on calibration under shift](https://arxiv.org/abs/1906.02530) (2019, NeurIPS) | Abstention changes both risk and coverage; uncertainty degrades under distribution shifts. | Evaluate tactical abstention by paired after-cost payoff at matched risk, not Brier or redacted losers alone. Neither result tests trading. |
| [Page's CUSUM](https://doi.org/10.1093/biomet/41.1-2.100) (1954, Biometrika), [Han & Tsung](https://www3.stat.sinica.edu.tw/sstest/oldpdf/A19n25.pdf) (2009), [Austin et al.](https://pmc.ncbi.nlm.nih.gov/articles/PMC4741409/) (2016) | Industrial detection depends on autocorrelation; competing events cannot be treated as ordinary right censoring without inflating cumulative incidence. | Set equal false alarms on matured execution residuals; use competing risks only on complete, correctly ordered exit paths. Neither demonstrates market edge. |
| [Bailey & López de Prado's DSR](https://davidhbailey.com/dhbpapers/deflated-sharpe.pdf) (2014); [Bailey et al.'s CSCV/PBO](https://doi.org/10.21314/JCF.2016.322) (2017) | Selection among many variants inflates the observed Sharpe; rank reversals across combinatorial splits are informative. | Use as secondary diagnostics, with frozen trial count and aligned blocks. They cannot resolve nonstationarity or replace a prospective holdout. |
| [MetaQuotes tick API](https://www.mql5.com/en/docs/python_metatrader5/mt5copyticksrange_py) and [chart modes](https://www.mql5.com/en/book/automation/symbols/symbols_chart_mode); [backtesting.py](https://github.com/kernc/backtesting.py) | Primary vendor documentation distinguishes bid/ask updates and chart construction; open-source benchmark framework uses OHLC(V) input. | Use existing clock-normalized tick bridge and an independently tested purpose-built time-exit simulator instead of imputing executable ask from OHLC. OHLC frameworks remain useful for feature and baseline comparisons. |

The World Intel ECB/Frankfurter check returned four dated reference rates (1–4 December 2026), not a decision-time archive or current executable price; **none were used** in scores. Prior sources were checked on 2026-12-06 by the research and validation branches. No paid feed or model was invoked.

## Selection rationale

Two hypotheses fit the available data and answer distinct questions: G01-H07 (path residence, **83/100**) versus displacement-only and matched exposure; G01-H03 (triangle identity, **85/100**) versus cash and matched exposure. Weighted scores use the registry's six prespecified weights and are judgment, not probabilities. The capacity bound (G01-H12, **91/100**) ranks higher yet is deliberately an oracle diagnostic, not a strategy selected for this run. Selective-payoff ideas require complete causal intent streams; the existing veto or forecasts do not supply them. The seeded matched control is an attribution diagnostic, not a claim of deployable timing. Remaining reasons appear in the [hypothesis registry](HYPOTHESIS_REGISTRY.json).
