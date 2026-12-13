# Calibrain research lab (simulation only)

[Findings](RESEARCH_FINDINGS.md) · [Audit](GLOBAL_RESEARCH_AUDIT.md) · [Architecture and frozen gates](LAB_ARCHITECTURE.md) · [Memory](RESEARCH_KNOWLEDGE_BASE.md) · [Roadmap](RESEARCH_ROADMAP.md)

Run from the Calibrain repository root. Use the archived dataset if available. A fresh capture is a *different* fingerprint; it does not overwrite or independently confirm G01.

```sh
dataset=data/research-lab/datasets/b9710f6b706c0b68c4681c94f503fbc5ffd87ac4f2d217091665d5e697f3b32d.json
python3 -B -m research.lab.runner "$dataset"
python3 -B -m research.lab.runner "$dataset" --verify
```

The capture uses the installed SDK and `Mt5Bridge` with explicit read-only demo identification. To recreate a *capture* (no order submissions or backend startup):

```sh
WINEDEBUG=-all WINEPREFIX="$HOME/Library/Application Support/net.metaquotes.wine.metatrader5" \
  '/Applications/MetaTrader 5.app/Contents/SharedSupport/wine/bin/wine' \
  ../.runtime/python-windows/python.exe -B -u research/lab/capture.py data/research-lab/datasets
```

`runs/G01.json` is the authoritative observed ledger (per-day and per-scenario P&L, fill clocks and statuses); `latest.json` is its summarized dashboard projection. They are in `data/research-lab/`, ignored by Git like the historical broker archives; back up the dataset and the run bundle together. The versionable registries here index the result without duplicating broker rows. If publication was interrupted after writing the authoritative bundle, run the same command again to restore the dashboard projection; a changed input or protocol is refused. For a separate settings database path, the dashboard looks for a read-only copy of the completed `latest.json` under its parent directory's `research-lab` subdirectory; it does not rerun a study. The source route is `/research-lab` (terminal link **Research Lab**); this work does not deploy or restart Calibrain.

The Python evaluation runner targets macOS/Linux (uses `flock`). No extra Python packages for scoring. The source-level dashboard uses the existing aiohttp terminal.

To inspect the G01 dashboard immediately without starting or redeploying Calibrain, open the [standalone HTML snapshot](../../data/research-lab/G01-dashboard.html). It is a frozen view; the terminal route reads the current published report instead.

## Generations

| Generation | Data | Candidates | Outcome | Repro |
|---|---|---|---|---|
| G01 | EURUSD 2024–25, 517 sessions | residence, FX triangle | Both rejected | `runner.py <snapshot>` / `--verify` |
| G02 | 2023 (+GBPUSD), 2023 H1 fit / H2 eval | path-efficiency trend, cross-pair lead | Both rejected; trend flagged for G03 | `g02.py <snapshot>` / `--verify` |
| G03 | 2026 held-out (lab-unseen), rules frozen from G02 | efficiency trend, cross-pair lead | Both rejected (refutation) | `g03.py <snapshot>` / `--verify` |
| G04 | 2023 discovery / 2024 eval, 6-major basket | cross-sectional momentum | Rejected (worse than random) | `g04.py <snapshot>` / `--verify` |
| G05 | received-time quote tape (infrastructure) | adverse-fill / selective execution (planned) | Instrument validated; no study run | `tape.py --symbol EURUSD.pro --seconds 20` |
| G06 | D1 bars 2005–2026 (~22y), 6 majors | simple 12-month time-series momentum | Rejected | `daily.py <snapshot>` / `--verify` |
| G07 | same D1 panel (reused), 6 majors | daily reversal + day-of-week | Rejected | `g07.py <snapshot>` / `--verify` |

`latest.json` always reflects the newest generation; frozen per-generation views such as `G01-dashboard.html`, `G02-dashboard.html` and `G03-dashboard.html` preserve earlier results.
