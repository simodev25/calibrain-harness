# First EURUSD specialization experiment

Fine-tune a separate copy of the pinned Laya classic checkpoint on EURUSD.pro M15 bracket outcomes. The first experiment is forecast-only: keep the encoder frozen and use the same compact two-question projection for baseline and candidate. A full seven-question or executable P&L evaluation is a later stage, not a result of this experiment.

Use the existing read-only demo history importer, frozen replay profile, closed-candle context and replay label convention. Export no Jev output, use no calendar archive, exclude missing M1 windows and do not invent ordering for a candle that touches both barriers. Keep the two sides from one decision together.

Predeclare UTC cuts before measuring predictions: training Sept 7–Oct 30, calibration Nov 2–13, final test Nov 16–26, 2026. A label must mature before its partition ends. Keep independent windows in the final test by selecting only non-overlapping label horizons. Report the effect of this conservative selection and limited coverage, not a conclusion about profitability.

Fit the choice head on the training set only, then fit a temperature on the later calibration set. Score Laya classic, the calibrated fine-tune and historical frequencies with multiclass Brier on the same final examples. Use recorded Jev only on matching timestamps as an additional diagnostic if available; the previously examined November 27 run is not an untouched test.

Do not modify the live model, cached forecasts or earlier runs. When a GPU backtest is running, prepare data but do not compete for its GPU.
