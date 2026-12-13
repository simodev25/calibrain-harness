# EURUSD-only Jev weight grid

- Fix the TP/SL Jev weight grid at 0%, 10%, 25%, and 50%; leave questions, brackets, horizon, inputs, and execution rules unchanged. No new API calls or live changes.
- Fit one shared bracket weight on the original (non-mirrored) Jev answers from the fixed 57-window study, before 2026-11-02 UTC, using only fully matured outcomes.
- Evaluate only the chosen weight (and 0% as reference) from the completed Nov 2–20 EURUSD Explore replay. Purge any candidate whose forecast horizon overlaps a later window from the 57-window study, which has already been inspected. Retain only complete unambiguous labels and non-overlapping windows; never combine the mirrored responses with this stream.
- Report multiclass Brier, coverage and per-week results. This is retrospective, not untouched live validation. Require at least 30 non-overlapping fit and evaluation windows for further consideration, no promotion or P&L claim.

Results: 39 selection windows; 10% Jev selected, with Brier 0.509174 vs 0.510438 at 0%. Purging previously inspected horizons and overlapping outcomes left 11 evaluation windows. Brier 0.749722 at 10% vs 0.752564 at 0%; 10% won one of the three evaluation weeks. Treat the weight as a candidate, not a setting to deploy. No new model requests.

Report: `data/analyses/2026-12-05-jev-eurusd-weight-grid/scores.json`.
