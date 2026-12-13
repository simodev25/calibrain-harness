# Jev EURUSD Calibration Implementation Plan

**Spec:** [EURUSD Jev calibration](../specs/2026-12-05-jev-eurusd-calibration-design.md)

- [x] Inventory read-only recorded data without looking at scoring outcomes; fix the fit/test date and weight grid.
- [x] Test chronological purge, non-overlap, and unchanged weights on the holdout; add `scripts/jev_eurusd_calibration_study.py` using the existing probability blend. Both tests passed after implementation; 758 full-suite tests passed.
- [x] Run both cohorts and verify exact reproduction using the unchanged journals. Report: `data/analyses/2026-12-05-jev-eurusd-calibration/scores.json`.

| Cohort | Fit / holdout windows | Fit choice | Historical Brier | Recorded policy Brier | EURUSD fit Brier |
|---|---:|---:|---:|---:|---:|
| Demo, mirrored | 6 / 8 | 50% | 0.5191 | 0.5191 | 0.5397 |
| Reference backtest, no mirror | 4 / 3 | 50% | 0.8703 | 0.8445 | 0.8445 |

Neither cohort meets the 30-window minimum for each split. The experimental weight worsens the demo holdout and equals the replay's recorded weight. No setting is promoted. No execution test, new API call, deployment or settings change.
