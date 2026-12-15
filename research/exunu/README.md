# EXUNU fidelity harness

`ctb/smc/` replicates EXUNU's SMC analysis. These scripts measure how close it is.

## Usage

```
.venv/bin/python research/exunu/capture.py [--trigger] [--pairs XAU/USD,EUR/USD]
.venv/bin/python research/exunu/compare.py [captures/*.json]
```

- `capture.py` reads `localStorage['exunu:last-analysis:*']` from the logged-in Safari tab
  (`https://www.exunu.com/signals…`) with AppleScript `do JavaScript` (Safari › Develop ›
  "Allow JavaScript from Apple Events"). For every new `result.id` it computes **our**
  analysis offline: read-only `GET http://127.0.0.1:8800/api/market/{symbol}?tf=15|60|240`
  (300 bars each), bars with `time + tf·60 ≤ now` are closed, then
  `ctb.smc.engine.analyze`. It never POSTs to the backend (the running bot is left alone)
  and never places orders. Output: `captures/<UTC ts>-<pair>.json` =
  `{exunu, exunu_at, ours, captured_at}` (`error` if our side failed).
- `--trigger` selects the pair in the EXUNU menu and clicks its analysis button, up to 3
  clicks, waiting for a new `result.id`, ≥ 60 s between pairs.
- `replay.py` re-runs our engine at each capture's EXUNU `createdAt` (read-only GETs) and prints the "after" column below.
- `compare.py` prints, per capture: liquidity matched (same side, same timeframe label,
  |Δprice| ≤ 0.04 %; recall over EXUNU's targets), dealing-range Δ % (max of high/low),
  OTE IoU, stage / HTF bias (`ranging` ≡ `sideways`) / direction equality, and the share
  of captures with `stage_equal and liquidity ≥ 60 %`.

Pair map: `XAU/USD→GOLD.pro`, `EUR/USD→EURUSD.pro`; `15m→15`, `1H→60`, `4H→240`.

## Triggering notes (best-effort)

- The button text depends on the card state: `Nouvelle analyse` on a live card (this
  first **clears** the card), then `Analyser <pair> maintenant` on the empty state
  (this runs the analysis, ~10 s), `Lancer une nouvelle analyse` on an expired card.
  Hence the multi-click loop.
- EXUNU appears to reuse its result within the same 15 m bar: a second trigger inside
  the bar yields no new id, and `createdAt` can predate the click by several minutes.
  Our side is therefore computed at capture time but should be replayed at
  `exunu.createdAt` when tuning (done for the table below).
- The pair menu is a Radix menu: it needs pointer events, `click()` alone does nothing.
- `capture.py` no longer sends any synthetic key (an Escape keydown it used to send may have opened the account menu). After ~45 minutes of 15-minute triggers the EXUNU page got stuck on its loading
  skeleton (`aria-busy=true`, even after reload). Capture was stopped there; reopen the
  tab manually before the next session.

## Calibration — 2026-12-15 (4 captures, 2 per pair; "before" = stored `ours`, "after" = replay at EXUNU `createdAt`, 15m, Sydney session, quiet market)

Only constants were allowed; `tests/test_smc_*.py` must stay green.

| capture (EXUNU createdAt)  | liq before | liq after | range Δ % | stage EXUNU / ours           | HTF EXUNU / ours  |
|----------------------------|-----------:|----------:|----------:|------------------------------|-------------------|
| EUR/USD 22:17Z             | 4/9        | 4/9       | 0.38      | awaiting_retrace / awaiting_sweep | ranging / bearish |
| XAU/USD 22:01Z             | 4/10       | 5/10      | 2.84      | awaiting_shift / awaiting_retrace | ranging / bearish |
| EUR/USD 22:39Z             | 4/9        | 4/9       | 0.38      | awaiting_retrace / awaiting_sweep | ranging / bearish |
| XAU/USD 22:23Z             | 4/10       | 5/10      | 2.84      | awaiting_shift / awaiting_retrace | ranging / bearish |
| **total**                  | **16/38**  | **18/38** |           | 0/4 equal                    | 0/4 equal         |

Criterion (stage equal and liquidity ≥ 60 %): **0/4 before, 0/4 after.**

Change kept: `SWING_K["240"]` 2 → 3 (commit `tune(smc): 4H swing strength 3…`).

Explored and rejected:
- `SWING_K["15"]` 5–6 (with 4H = 3): 2/4 captures meet the criterion, liquidity
  24/38, the EUR dealing range matches EXUNU **exactly** (Δ 0.00 %). It breaks
  `test_swept_level_excluded`, `test_caps_and_external` and
  `test_stage_details_per_step`, which pin k = 3 on 15 m, so it is not applied.
  Strongest lead for a follow-up (needs test fixtures updated deliberately).
- Raising liquidity caps (chart 3 → 4–5, HTF 2 → 3–4) raises the match count only
  because the metric is recall: it adds levels EXUNU does not draw. Not applied.
- `BIAS_WINDOW` 20–150: no effect on these captures.

## Structural gaps (not tunable with constants)

1. **HTF bias**: EXUNU reported `ranging` on all four while still giving a direction
   (SELL/BUY) and a stage beyond `awaiting_sweep`. Our engine maps a non-trending HTF
   to `no_direction`; EXUNU derives direction another way when ranging.
2. **Liquidity timeframes**: for a 15m chart EXUNU shows 15m + 4H + 1D, never 1H, and
   its 4H/1D levels lie *outside* the dealing range (`external`). Ours lists the two
   nearest per side on every higher TF, so most of our HTF levels are inside the range.
3. **Dealing range (XAU)**: EXUNU used the multi-day leg 3641.37–3832.07 (which matches
   our 4H swings at 15m precision); ours took the last 15m swing pair.
4. **Feed offset**: OANDA (ours) vs EXUNU prices differ by ~0.1–0.2 $ on gold and
   ≤ 1 pip on EUR; inside the 0.04 % tolerance.

The sample is small (4 captures, one quiet session); treat the numbers as indicative.
