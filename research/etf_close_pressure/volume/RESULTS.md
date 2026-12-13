# SPY closing-window inputs

**All 1,496 full NYSE sessions in 2020–2025 have a completed 15:44 price bar and all 15 closing-window minute volumes.** December 2019 contributes 20 additional full sessions for the starting lookback. Six full sessions have gaps before 15:45 and no RV; their price return and closing-window volume are observed. `spy.csv` also retains the 13 early closes in the export range with blank 15:45 fields.

| NY year | Exchange sessions | Full sessions with return and closing volume | Full sessions with RV |
|---|---:|---:|---:|
| 2019 (Dec only) | 21 | 20 | 20 |
| 2020 | 253 | 251 | 247 |
| 2021 | 252 | 251 | 250 |
| 2022 | 251 | 250 | 250 |
| 2023 | 250 | 248 | 247 |
| 2024 | 252 | 249 | 249 |
| 2025 | 250 | 247 | 247 |

## Fields and when they are known

- `date`, `prev_date`: New York trading dates. XNYS regular-hours grid, 09:30 inclusive to scheduled close exclusive. `prev_close` is the unadjusted **last regular minute close** on the immediately preceding exchange session: 15:59 normally, 12:59 on a half-day. It can differ from the official auction close. For example, the 2019-12-02 row uses 314.27 from 2019-11-29 at 12:59 ET. A missing terminal bar would not be backfilled from another session.
- `price_1545`: unadjusted close of `[15:44, 15:45)` ET. `ret_1545 = price_1545 / prev_close − 1` is a simple **price** return in fractional units, with no dividend reinvestment or ex-date cash add-back. A quarterly distribution can therefore lower the measured return. The split-only and raw SPY closes in the audit source agree on all 1,530 dates checked (including the seed half-day).
- `rv`: unannualized square root of the sum of squared natural-log returns. Start at the 09:30 open, then take the closes of 09:34, 09:39, …, 15:44: 75 nonoverlapping five-minute returns. Require all 375 prior minute bars; zero interpolation. `pre1545_gap` marks missing RV on 2020-03-09/12/16/18 (market-wide circuit-breaker dates), 2021-05-05 and 2023-06-05. Exact missing minutes are in `validation.json`.
- `close_dollar_volume`: **minute-close-times-SIP-shares proxy**, USD, `Σ(unadjusted minute close × SIP minute share volume)` for start labels 15:45 through 15:59 inclusive. It excludes trades stamped at/after 16:00, including the ordinary 16:00 closing auction. Shares are actual trade volume; dollars approximate transaction notional with one price per minute. `close_shares` is the unweighted share sum. Require 15/15 complete paired minutes; missing is never a zero-dollar estimate.
- `close_minutes`, `rth_minutes`, `scheduled_minutes`, `quality`: counts of matched closing-window bars, matched regular bars, expected regular bars (390/210), and session flags. An early close has no 15:45 window (`close_minutes=0`, blank amount). Session-wide quality and realized window values are end-of-day audit information. For a decision at 15:45, form the normalizer **only from the preceding 20 scheduled full sessions**: select `scheduled_minutes == 390`, then `close_dollar_volume.shift(1).rolling(20, min_periods=20).median()` in date order. Do this before dropping dates with missing RV or other research inputs. The same-day realized window in the export is **unshifted**.

## Provenance and verification

`sources.json` freezes the Hugging Face repo IDs, immutable revisions, file paths, sizes and SHA-256s. Sources accessed 2026-12-06. Both upstream cards use a custom/“other” license; this directory contains the derived session file rather than the upstream minute archives.

1. **Share volume: Alpaca SIP**, via the [pinned research dataset and methodology](https://huggingface.co/datasets/Liangzhi-Li/quant-papers-vs-baselines-data/blob/79458172fb5190d72ab539e658e428c6810772f7/r3_data/us_min/README.md). The [publisher's downloader](https://huggingface.co/datasets/Liangzhi-Li/quant-papers-vs-baselines-data/blob/79458172fb5190d72ab539e658e428c6810772f7/r3_data/us_min/build/dl_bars.py) requests SPY 1Min, `feed=sip`, `adjustment=all`. Consolidated US exchange and reported off-exchange/TRF trades, subject to [Alpaca's sale-condition rules](https://docs.alpaca.markets/docs/market-data-faq); neither a single execution venue nor broker tick counts. The publisher stores split-adjusted shares and dividend-/split-adjusted prices. SPY has no split adjustment in this window; the research file uses its share counts and **does not multiply by its dividend-adjusted prices**.
2. **Raw minute prices:** [Syncster public SPY stock/ETF file](https://huggingface.co/datasets/syncster-data/historical-market-data/blob/eff0dac55d843b3b83caec819efa213021a3e3e5/data/stocks/1m/S/SPY.parquet). The collection documents UTC OHLCV, but does not identify the venue feed or adjustment policy of this file. We verified its as-traded SPY price basis rather than assigning it a vendor identity: reverse the Alpaca **daily** total-price factor (`adj_close / raw_close`) for audit only and compare Alpaca minute closes to the raw candidate at identical timestamps. Across **594,115 paired minutes** (including seed), the 99th-percentile absolute difference is **0.2654 bp**, maximum **2.0857 bp**. Factors and daily closes are never used to calculate signal prices or dollar volume. The two minute files have identical integer volume in 590,624 / 594,115 comparisons (99.41%); 3,491 differ. All reported volume comes from the documented SIP file. Agreement does not establish independence of the two publishers' upstream feeds.
3. **Clock and completeness:** Alpaca documents its UTC labels as interval starts. We verified the same-minute match to Syncster; the dataset's `rth` tags also fall inside the independent `exchange_calendars` XNYS grid. Before/after spring DST, 2020-03-06/09 open at 14:30/13:30 UTC; before/after fall DST, 2020-10-30/11-02 open at 13:30/14:30 UTC. The final full-session labels are correspondingly 20:59/19:59 UTC; both local windows end at 16:00 ET. Of 594,180 scheduled regular minutes including the seed, exactly 65 were absent from both files. Independently selecting source bars by clock label verified all nonempty session prices, returns, RV, shares and dollar values in the export. Historical minute bars can incorporate late reports/corrections; these files do not prove the first dissemination time of an individual bar or its as-first-published value.

## Reproduce

From the repository root with `uv` installed (public downloads, no keys):

```sh
uv run --no-project --python 3.11 --script research/etf_close_pressure/volume/build_spy.py --verify
```

Omit `--verify` to regenerate `spy.csv` and `validation.json`. Raw Parquets are cached outside the repository. The script checks all three source hashes, price basis, timestamp alignment, and DST markers. The expected `spy.csv` SHA-256 is `8231cb1f42d7467d53ac8c33881ffa806e0f1772e9ab5f8bce20b270e70b419c`.
