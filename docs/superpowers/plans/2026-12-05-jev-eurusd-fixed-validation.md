# Frozen EURUSD Jev weight validation

Compare 0% Jev with 50% Jev (the other 50% is the existing recent frequencies) without fitting or choosing any new weights. Use the same Jev 1.14 answers for both alternatives.

- Use the frozen OANDA demo EURUSD.pro M15 history for the 10 full UTC weeks from September 14 through November 22, before the Jev calibration samples. This is a separate historical period, not prospective validation.
- Use the standard market-only replay context and seven-question schema, without mirror or calendar archive. Keep the saved reference replay profile. Do not mix in live, mirrored calls.
- Before scoring, take up to six complete, non-overlapping label horizons per week, at most two per UTC day. Use only M1 timestamp coverage and data availability to select; never select by the realised target/stop result. Record the frozen inputs before requesting forecasts.
- Allow one Jev attempt per prepared window, up to 60 total. Pessimistic price bound: 60 × 0.011011 USD = 0.660660 USD. Keep audit and spend in a separate local journal; never send an order or modify the live account/config.
- Compare paired multiclass Brier, averaged over both sides per window. Report windows, wins by week and a descriptive 90% interval using week-level block resampling if at least five weeks are evaluable. Require at least 30 non-overlapping windows and interval entirely in favour of one weight before calling it a useful signal. No P&L or live-model conclusions.

- [x] Prepare and verify frozen usable inputs: 57 windows over 10 UTC weeks, all complete, independent and capped at two per day. Plan SHA-256 `61e00e18b58901918b849b9c94eb0285bf0b444407a2add9124ade9f2dfae02d`. The resulting conservative cap is 627,627 µUSD. The targeted checks and the full Python suite (759 tests) passed.
- [x] Run the bounded isolated forecast experiment: 57/57 calls succeeded, 9,472 µUSD confirmed, none uncertain, live demo/model/Auto-trade unchanged.
- [x] Reproduce the result from the isolated journal without any new calls. All 57 windows were paired. Brier: 0.553109 for historical probabilities alone vs 0.564160 at 50% Jev. Jev won five of ten weeks; the 90% week-block interval for gain was [-0.03794, +0.01305]. No stable advantage established. No P&L or deployment.

Artifacts: `data/analyses/2026-12-05-jev-eurusd-calibration/fixed-v1/` (`frozen.json`, `isolated.sqlite3`, `scores.json`).
