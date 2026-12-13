# Paired EURUSD Jev mirror diagnostic

- Keep all 57 windows, prices, targets, stops and question schemas from the fixed-weight experiment. Read its original answers without new requests.
- Use the production `mirror_state` and `symmetrize` functions; submit only the mirrored state and the unchanged seven questions once per window. Use a fresh isolated journal and the same maximum tariff, 627,627 µUSD for 57 attempts.
- Compare Brier at 0% Jev, 50% original-only and 50% symmetrized. Score only mutually available windows; use week-level intervals for the added gain versus historical frequencies and versus the original-only mix. This is diagnostic on already inspected windows, not the untouched confirmation or a P&L test.
- No settings, orders, historic journal writes, or deployment.

- [x] Test mirror transformation and swapped-side averaging. Both new expected-behavior tests failed before implementation; all five targeted tests and all 761 Python tests then passed. Prepared 57 reflected inputs pinned to the original sampling digest.
- [x] Run only the mirror requests with the existing isolated runner. All 57 succeeded; additional confirmed cost 9,451 µUSD, no uncertain charges. Demo, model and Auto-trade unchanged.
- [x] Recompute paired scores read-only and verify exact reproduction. Across 57 paired windows, Brier was 0.553109 for historical probabilities alone, 0.564160 for 50% original-only Jev and 0.564050 for 50% mirrored Jev. Estimated mirror gain over original-only 0.000110; weekly-block 90% interval [-0.00543, +0.00720]. No clear mirror gain and no case to promote the 50% blend.

Artifacts: `data/analyses/2026-12-05-jev-eurusd-calibration/mirror-v1/`.
