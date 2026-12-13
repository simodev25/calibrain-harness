# Laya EURUSD Training Implementation Plan

**Spec:** [EURUSD specialization](../specs/2026-12-05-laya-eurusd-training-design.md)

- [x] Import and fingerprint the frozen demo history into a new analysis directory. 5,597 M15 candidates and 85,740 M1 candles, digest `d9a995051076cc970586270b0216d7d691b31cf7cf9431a441da4da6fb2af2fd`.
- [x] Add failing tests for hard chronological boundaries, complete M1 windows, ambiguous brackets and non-overlapping selection; then implement the offline exporter. Two targeted tests pass. The full suite separately reproduced a failure in the time-dependent existing `test_http_decision_to_protected_mt5_trade_close_and_label`; neither the fake-broker test nor live trade code was modified for this experiment.
- [x] Run the exporter and record coverage and sample sizes for all three partitions: 385 training, 18 calibration, and 13 non-overlapping final windows. The dataset report records missing M1 candles, overlap exclusions and label counts.
- [x] Train a separate frozen-encoder checkpoint using only training examples. One epoch ran on the available Mac GPU; temperature was fitted separately on calibration. The fitted temperature reached its maximum bound.
- [x] Score original, candidate and historical probabilities on 13 untouched non-overlapping windows (26 bracket questions). Multiclass Brier: original `0.9113`, original recalibrated only `0.7515`, trained at original temperature `0.6828`, trained and recalibrated `0.6722`, historical frequencies `0.6611`. Neither profitability nor a durable advantage was established. No matching recorded Jev calls were available for the test period.

Local artifacts: `data/analyses/2026-12-05-laya-eurusd/`. See `dataset-brackets-v1/dataset.json`, `trial-01/scores.json`, `trial-01/attribution.json`, and the separately saved `trial-01/candidate/`.
