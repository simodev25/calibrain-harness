"""Gold — la géométrie figée du moteur est-elle le problème ?

Constat de code : `engine.OFFSETS` sont des distances **absolues**, en cents
(arrêt 300 à 950 selon le moteur et le sens) — pas proportionnelles au prix ni à
la volatilité. L'or est passé de ~1 296 $ (2018) à ~4 264 $ (2026) : à volatilité
inchangée, la géométrie s'est donc resserrée d'un facteur 3,3 par rapport au prix.

Mesures du diagnostic (`research/gold_vol_regime.py`) :

- le rapport `distance d'arrêt / amplitude M15` passe de **9,66 (2018) à 1,26 (2026)** ;
- **96 % du profit du rejeu sur 9 ans vient de 2026 seule** ; 2018-2025 totalise
  +24,61 USD sur 7 553 trades, soit rien ;
- le régime de volatilité à l'entrée **ne prédit pas** l'issue d'un trade hors 2026.

Hypothèse testée ici : ce n'est pas le régime qu'il faut filtrer, c'est la
**géométrie qu'il faut rendre proportionnelle**. Le moteur offre l'outil
(`replay(offsets=...)`).

Protocole gelé : on met les trois distances à l'échelle du **niveau de prix**
(rapport entre le prix médian de l'année et celui de 2026, l'année qui a produit
le résultat connu). Rien d'autre ne change. Comme le risque par trade grandit
d'un facteur k, on rapporte aussi le solde **divisé par k**, qui est la
comparaison à risque égal.

Réserve : le niveau de prix est connu d'avance dans un rejeu ; c'est un crible de
mécanisme, pas un backtest déployable.

Lecture seule, aucun ordre.

Run:  .venv/bin/python -B -m research.gold_geometry_scale
"""
from __future__ import annotations

import datetime as dt
import json
import statistics as st
from pathlib import Path

from ctb.backtest import scraper_gold as sg  # noqa: E402

eng = sg.engine_module()
OUT = Path("research/gold_geometry_scale.json")
YEARS = range(2018, 2027)
ANCHOR = 2026
START_BALANCE = 1_000_000


def year_rows(year: int):
    start = int(dt.datetime(year, 1, 1, tzinfo=dt.timezone.utc).timestamp())
    end = int(dt.datetime(year + 1, 1, 1, tzinfo=dt.timezone.utc).timestamp())
    rows = eng.load_rows(sg.HISTORY, start, end, warmup_start=start - 45 * 86400)
    return rows, start, end


def median_price(rows) -> float:
    px = sorted(r[4] for r in rows.values() if r[4] > 0)
    return px[len(px) // 2] if px else 0.0


def run(rows, start, end, offsets=None) -> tuple[int, int]:
    trace, balance = eng.replay(rows, start=start, end=end, details=True, offsets=offsets)
    entries = sum(1 for e in trace if e[1] == "deal_in")
    return balance, entries


def main() -> None:
    loaded = {y: year_rows(y) for y in YEARS}
    anchor_price = median_price(loaded[ANCHOR][0])
    print(f"prix médian d'ancrage ({ANCHOR}) : {anchor_price:.0f} cents "
          f"= {anchor_price / 100:.2f} USD\n")
    print(f"{'année':>6}{'prix méd':>10}{'k':>7}{'base $':>12}{'base/trade $':>14}"
          f"{'k× $':>12}{'k×/k $':>11}{'entrées':>9}")
    report = []
    for year in YEARS:
        rows, start, end = loaded[year]
        price = median_price(rows)
        k = anchor_price / price if price else 1.0
        base_balance, _ = run(rows, start, end)
        # Seule la géométrie change : on ne met PAS les prix à l'échelle, sinon les
        # seuils de spread absolus du moteur (79/80) changeraient aussi de sens.
        off = {key: tuple(v * k for v in val) for key, val in eng.OFFSETS.items()} if k != 1.0 else None
        var_balance, entries = run(rows, start, end, offsets=off)
        base_pnl = (base_balance - START_BALANCE) / 100 / 100
        var_pnl = (var_balance - START_BALANCE) / 100 / 100
        rec = {"year": year, "median_price_cents": round(price, 1), "k": round(k, 3),
               "baseline_pnl_usd": round(base_pnl, 2),
               "scaled_pnl_usd": round(var_pnl, 2),
               "scaled_pnl_over_k_usd": round(var_pnl / k, 2), "entries": entries}
        report.append(rec)
        print(f"{year:>6}{price:>10.0f}{k:>7.2f}{base_pnl:>12,.2f}"
              f"{base_pnl / max(entries, 1):>14.2f}{var_pnl:>12,.2f}"
              f"{var_pnl / k:>11,.2f}{entries:>9}")
    base_total = sum(r["baseline_pnl_usd"] for r in report if r["year"] != ANCHOR)
    var_total = sum(r["scaled_pnl_over_k_usd"] for r in report if r["year"] != ANCHOR)
    print(f"\n2018-2025 (hors ancrage) : base {base_total:>+10,.2f} $ | "
          f"géométrie proportionnelle {var_total:>+10,.2f} $ (à risque égal)")
    OUT.write_text(json.dumps({"anchor": ANCHOR, "anchor_price_cents": anchor_price,
                               "years": report, "baseline_2018_2025_usd": round(base_total, 2),
                               "scaled_2018_2025_usd": round(var_total, 2)}, indent=2), encoding="utf-8")
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()
