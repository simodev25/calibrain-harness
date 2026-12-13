# EURUSD Jev calibration experiment

Measure whether a fixed EURUSD.pro M15 weight on Jev 1.14 improves bracket forecasts over recent historical frequencies and the previously recorded dynamic policy. Do not change the prompt, stop, target, horizon, execution policy, live configuration or Auto-trade. Read existing journals only; no new model calls.

Keep actual demo decisions with a valid mirror and the completed no-mirror reference backtest separate. Exclude manual analyses, invalid or missing labels, and windows where either side has ambiguous first touch. Do not pool the partially overlapping stopped backtest.

Choose independently for each stream among weights 0%, 25%, 50%, 75% and 100% using only decisions whose outcomes ended strictly before 2026-12-02 00:00 UTC. On a tie use the smaller weight. Score the frozen result on later decisions, without refitting. Use only non-overlapping label windows, retain both sides together, and report Brier versus historical frequencies, raw Jev, and the per-decision weights actually logged. Existing recorded periods are retrospective, not a pristine prospective test.

Treat any result with fewer than 30 independent fit windows or fewer than 30 post-cutoff windows as exploratory. Do not promote a setting or infer P&L from forecast scores.
