# EURUSD Jev big-move forecast diagnostic

- Hold the original 57 EURUSD.pro M15 windows, stop distance and horizon unchanged. Use the existing M1 market label: did price travel at least one stop distance up **or** down?
- Primary comparison: decision-time historical probability alone versus a fixed 50% blend with mirrored Jev, exactly as the production symmetry rule treats a non-directional question. This is exploratory reuse of the previous history, not an untouched test.
- Score binary Brier on paired available forecasts, with a paired week-block resampling interval and coverage. Do not select thresholds after observing scores. No orders, P&L test, live settings changes, or new API calls.

- [x] Test symmetrical positive labels and the fixed blend. Eight targeted checks and 764 full-suite tests passed.
- [x] Recompute from the two recorded journals and verify exact reproduction. All 57 windows matched; 31 moved by at least one stop distance. Binary Brier: 0.241951 for history alone, 0.239681 at 50% mirrored Jev, gain +0.002270, wins in five of ten weeks. Weekly-block 90% interval for gain: [-0.007727, +0.012972].

No stable gain demonstrated; do not activate the filter or infer avoided losses. The test did not simulate trades. No additional API calls. Report: `data/analyses/2026-12-05-jev-eurusd-calibration/big-move-v1/scores.json`.
