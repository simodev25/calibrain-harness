# Point-in-time net assets: ProShares S&P 500 geared ETFs

**Coverage: every 2020–2025 fiscal quarter for all five funds (120/120), plus two earlier snapshots per fund to initialize the sample.** [`fund_assets.csv`](fund_assets.csv) contains 130 observations: five funds × 26 quarter-ends, August 2019 through November 2025. With the eligibility rule below, a dated observation exists for every fund on every 2020–2025 trading date. The November 2025 snapshot is **not usable in 2025**. Retrieved and frozen December 6, 2026; the historical publication evidence is the SEC filing and its contemporary daily dissemination record, not this retrieval date.

| Snapshot | Source and count | Implication for the 15:45 New York test |
|---|---|---|
| Aug 31, 2019 | 5 entries in one original NPORT-EX schedule | Indexed Oct 28, eligible Oct 31, 2019. This is the January 2, 2020 seed, already 124 calendar days old. |
| Nov 30, 2019 | 5 original NPORT-P filings | Indexed Jan 28, eligible Jan 30, 2020. Do not use these for early January. |
| Feb 2020–Aug 2025 | 115 original NPORT-P filings | Four updates per fiscal year: February, May, August, November. Last snapshot eligible in 2025: Aug 31, indexed Oct 29 and eligible Oct 31, 2025. |
| Nov 30, 2025 | 5 original NPORT-P filings | Indexed Jan 28, 2026; eligible Jan 30, 2026. |

### How to join without lookahead

For each ticker and New York session date `D`, take the **latest `asof` among rows with `public_date <= D`**. The date gate is inclusive because `public_date` is the first *permitted* calendar day, already delayed past the entire publication day. Do not interpolate across vintages or backfill from a later filing. If a cutoff falls on a non-session, it first matters on the next session.

- `asof` = fund reporting date (`genInfo/repPdDate`), not its fiscal year-end (`repPdEnd`), filing date, or effective date of use. `assets_usd` = **total fund net assets in dollars**, from [`fundInfo/netAssets`, Form N-PORT B.1.c](https://www.sec.gov/investment/new-form-n-port). For the five seed entries it is the whole-dollar “Net Assets - 100.0%” line of the named schedule. No thousands/millions multiplier, NAV per share, gross assets, derivative notional or price-based reconstruction.
- `accepted_ny` = EDGAR acceptance timestamp with New York offset. `filing_date` is the formal filed date. `dissemination_date` = date the accession appears in the SEC **Daily Index of EDGAR Dissemination Feed**; its dated header and the row for the specific CIK/form/accession are checked separately. This verifies a public **day**, not an intraday dissemination minute or the first time the issuer might have disclosed the value elsewhere.
- The [2019 rule in force in the study](https://www.sec.gov/rules-regulations/2019/02/amendments-timing-requirements-filing-reports-form-n-port) made the public portion of the third fiscal month's report public **upon filing**, with filings **due within 60 days of quarter-end**. The first two months were not public. Sixty days was a deadline, not a universal embargo on early quarter-end filings. The [2025 extension](https://www.sec.gov/rules-regulations/2025/04/s7-26-22) delayed the subsequent monthly-reporting amendments beyond the sample. The selected SEC index dates fall 51–59 calendar days after quarter-end.
- We deliberately use a stricter research cutoff: **`public_date = max(dissemination_date, fiscal quarter-end + 60 calendar days) + 1 calendar day`**, also for the seed. Thus early submissions, after-close acceptances, time-zone conversions and uncertainty about intraday distribution cannot introduce same-day information. Example: the Feb 29, 2020 figures indexed Apr 28 cannot enter until Apr 30; at 15:45 on Apr 29 the prior vintage still applies. Archive ZIP labels, web last-modified headers and dates on retrospective issuer NAV exports are not used as historical release dates.

### Identity and interpretation

All observations belong to ProShares Trust, CIK **1174610**, fiscal year ending May 31. The original NPORT-P headers identify the ticker and SEC series/class. The consolidated 2019 exhibit identifies each fund by its individual schedule title. [`objectives.csv`](objectives.csv) records a dated 497K summary prospectus for **each of the five funds every year from 2019 through 2025** (35 filings; issuer objective excerpt, accession URL and document hash). The daily benchmark is the S&P 500 Index; multiples below are before fees and expenses. Series names, class IDs and targets are consistent in these sources.

| Ticker | Filing series name (ProShares) | SEC series / class | Daily target |
|---|---|---|---:|
| UPRO | UltraPro S&P500 | S000024919 / C000074109 | +3 |
| SSO | Ultra S&P500 | S000006821 / C000018459 | +2 |
| SH | Short S&P500 | S000006828 / C000018466 | −1 |
| SDS | UltraShort S&P500 | S000006832 / C000018470 | −2 |
| SPXU | UltraPro Short S&P500 | S000024911 / C000074101 | −3 |

Share splits affect share counts and per-share NAV; **do not split-adjust reported fund-level dollars**. For example, the issuer reported [UPRO's 2:1 forward split in January 2022](https://www.proshares.com/press-releases/proshares-announces-etf-share-splits-122021), [SH's 1:4 reverse split in November 2024](https://www.proshares.com/press-releases/proshares-announces-etf-share-splits3), and [SSO 2:1, SDS 1:5 and SPXU 1:4 in November 2025](https://www.proshares.com/press-releases/proshares-announces-etf-share-splits5). Reverse splits can change CUSIPs. The dataset follows SEC series/class continuity rather than stitching CUSIPs or per-share histories. Any cash redemptions or other real balance changes are already reflected in the next reported aggregate.

**Limitation for the proposed test:** the latest permitted AUM is **61–152 calendar days old** across the 2020–2025 calendar. Five values carried forward on successive sessions are still one quarterly vintage. Large intra-quarter creations, redemptions and valuation changes are unobserved. The fixed basket measures an input to a *modeled exposure/rebalancing requirement*; it is neither observed closing orders nor realized market impact, and it omits other issuers and hedgers. No daily AUM series or performance result is asserted.

### Provenance and reproduction

1. [`discover.py`](discover.py) reads the central directory and only the contiguous `SUBMISSION`, `REGISTRANT` and `FUND_REPORTED_INFO` members of the [SEC quarterly N-PORT ZIPs](https://www.sec.gov/data-research/sec-markets-data/form-n-port-data-sets), 2019Q4–2026Q1, using normal HTTP byte ranges. It checks ZIP CRCs and records uncompressed member SHA-256s in [`dataset_hashes.csv`](dataset_hashes.csv). [`accessions.csv`](accessions.csv) is the subset matching this CIK and the five series. These retrospective datasets identify candidate filings and cross-check the amounts; they do not supply historical publication timestamps. No matched `/A` filings in the scanned ZIPs. Each structured observation is from an original `NPORT-P` accession; later amendments are not substituted.
2. [`build.py`](build.py) reads the original EDGAR submission through B.1.c; for May 2024 onward it uses the equivalent standalone `primary_doc.xml` and the accession's separate EDGAR SGML header. [`edgar_prefixes.jsonl.gz`](edgar_prefixes.jsonl.gz) freezes the exact prefixes, SHA-256s, and, where separate, the exact header fragment and hash. Each record also pins the whole daily index SHA-256 and its matching row and date line. Replaying checks original net assets versus SEC dataset net assets and versus original gross assets less liabilities to one cent, plus identity, form, reporting period, index membership, and complete unique coverage.
3. For the opening seed, 2019Q4 ZIP discovery returns no matching structured assets. The [October 28, 2019 NPORT-EX exhibit](https://www.sec.gov/Archives/edgar/data/1174610/000175272419152350/PS_Geared_NPORTEX_83119_48.htm) contains separate schedules for all five. [`seed.py`](seed.py) extracts the unique named schedule and its net-assets row, bounded by the next schedule. [`seed_evidence.json`](seed_evidence.json) retains full-exhibit and daily-index SHA-256s, byte offsets and verbatim HTML snippets, EDGAR submissions metadata and the index row. The five initial rows intentionally share one accession.
4. [`objectives.py`](objectives.py) checks the annual summary prospectuses discovered via the [Trust submissions history](https://data.sec.gov/submissions/CIK0001174610.json). No trading service or market-price feed is needed. Hashes freeze **this retrieval**; the dated EDGAR index and original filing provide the historical evidence. The hashes are not externally timestamped copies made in 2020–2025.

From this directory (Python 3.11+, system timezone database and `curl`):

```sh
# Offline: verify frozen files and replay the normalized rows from the evidence.
shasum -a 256 -c SHA256SUMS
python3 -B build.py

# Optional network verification. Supply your real organization/project and monitored email.
export SEC_USER_AGENT='Your project your-real-contact@your-organization.org'
python3 -B discover.py
python3 -B build.py --download
python3 -B objectives.py
```

The network steps are sequential per process, request-limited, and stop on HTTP errors; no proxies, identity rotation or third-party mirrors. Optionally use `--cache /path/to/private/cache` on `build.py --download` and `objectives.py` for resumption; omit it for a fresh network verification. Existing frozen evidence is compared, not silently replaced. `build.py --init` can regenerate a missing CSV offline from frozen evidence.
