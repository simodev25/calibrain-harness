# Frozen Laya EURUSD replication

No update to model weights, temperature, strategy, or live settings. Evaluate equally paired bracket forecasts, not execution.

Predeclared cohorts:
- July 20–August 30 UTC, historic M5 sensitivity only. MT5 supplied no M1 for these weeks; require complete M5 paths and drop ambiguous fills. Never pool with M1.
- August 31–September 6 UTC, new M1 cohort before the training era. Report separate from forward evaluation.
- November 27–December 3 UTC, forward diagnostic using the original recorded Jev inputs and output. This was explored previously and is not pristine; keep it separate.

Report non-overlapping instants, coverage, model scores and whether the candidate wins versus historical per week. Re-use the original model and its previously fitted diagnostic calibration, where helpful, without fitting anything new.

- [x] Import read-only demo history and audit candle availability.
- [x] Test the M5 label path and recorded replay reconstruction. Both tests failed before implementation; all 11 targeted study and Backtest regressions pass, and the full Python suite passed (756 tests).
- [x] Score all cohorts, verify checksums, and report conclusions separately by cohort. See `data/analyses/2026-12-05-laya-eurusd/replication-v1/scores.json`.

| Cohort | Non-overlapping windows | Original Laya | Trained Laya | Historical frequencies | Recorded Jev |
|---|---:|---:|---:|---:|---:|
| Older M5 sensitivity | 35 | 0.9393 | 0.6734 | 0.4930 | — |
| Older strict M1 | 4 | 0.8258 | 0.6700 | 0.7088 | — |
| Forward M1, previously explored | 6 | 0.6874 | 0.6649 | 0.6187 | 0.5695 |

Lower multiclass Brier is better. The trained checkpoint beats original Laya in all three aggregates but wins against the historical reference in none of the six older M5 weeks. It beats that reference only in the four-window older M1 cohort. Recorded Jev wins the paired forward cohort, which is not an untouched benchmark. Keep the candidate offline; this evaluates bracket forecasts only, not trades or P&L.

The new history digest is `b58d29ccab9b91e4a3a61d0441cd1b2305da1db39aea4e82ca24791cd7a77f89`.
Use `scripts/laya_eurusd_recheck.py prepare` with the project environment to build the cohorts, then `score` with the pinned Laya environment. The scorer loads the frozen trial, requires the original candidate weights and calibration hashes, keeps earlier M5 and M1 cohorts separate, and never invokes Jev or an order API.
