"""Gold — diagnostic du régime de volatilité.

Le moteur Scraper Gold dérive toutes ses distances d'une volatilité de référence
figée (`GOLD_REF_RANGE_CENTS = 839` : l'amplitude médiane M15 de l'or). Si cette
hypothèse est la bonne explication de sa rentabilité, alors le moteur doit se
comporter différemment selon le régime de volatilité réel : stops trop serrés
quand la volatilité explose, cibles hors d'atteinte quand elle s'effondre.

Ce script pose **une seule question**, sans rien optimiser : *la performance par
trade dépend-elle du régime de volatilité à l'entrée ?*

Méthode : rejeu du moteur sur 9 ans (2018-2026), un an à la fois ; à chaque
entrée on associe le régime de volatilité observé **avant** l'entrée (amplitude
M15 sur les 96 dernières barres = 24 h), puis on découpe les trades en déciles.

Aucune porte n'est appliquée ici, aucun seuil n'est choisi : c'est un diagnostic.
Lecture seule, aucun ordre.

Run:  .venv/bin/python -B -m research.gold_vol_regime
"""
from __future__ import annotations

import datetime as dt
import json
import statistics as st
import sys
from pathlib import Path

sys.path.insert(0, str(Path(".").resolve()))
from ctb.backtest import scraper_gold as sg  # noqa: E402

eng = sg.engine_module()
if eng is None:                                    # pragma: no cover
    raise SystemExit("moteur indisponible")

OUT = Path("research/gold_vol_regime.json")
REF_CENTS = 839            # GOLD_REF_RANGE_CENTS : la volatilité de référence du moteur
LOOKBACK = 96              # barres M15 = 24 h
Y0, Y1 = 2018, 2026


def m15_ranges() -> dict[int, float]:
    """Amplitude (max-min) de chaque barre M15 de l'or, en cents, indexée par slot."""
    rows = eng.load_rows(sg.HISTORY, end=int(dt.datetime(Y1, 12, 31, tzinfo=dt.timezone.utc).timestamp()),
                         warmup_start=int(dt.datetime(Y0, 1, 1, tzinfo=dt.timezone.utc).timestamp()))
    slots: dict[int, list[float]] = {}
    for t, (_, o, h, l, c, _sp, v) in rows.items():
        if not v:
            continue
        s = slots.setdefault(t - t % 900, [o, h, l, c])
        s[1], s[2], s[3] = max(s[1], h), min(s[2], l), c
    return {k: v[1] - v[2] for k, v in slots.items() if v[3] > 0}


def trailing(ranges: dict[int, float], slot: int) -> float | None:
    """Amplitude M15 médiane des LOOKBACK barres précédant le slot."""
    win = [ranges[s] for s in range(slot - LOOKBACK * 900, slot, 900) if s in ranges]
    return st.median(win) if len(win) >= LOOKBACK // 2 else None


def trades() -> list[dict]:
    out = []
    for year in range(Y0, Y1 + 1):
        start = int(dt.datetime(year, 1, 1, tzinfo=dt.timezone.utc).timestamp() * 1000)
        end = int(dt.datetime(year + 1, 1, 1, tzinfo=dt.timezone.utc).timestamp() * 1000)
        try:
            trace, _balance, cash, _factor = sg.run_period(start, end)
        except Exception as exc:  # noqa: BLE001
            print(f"  {year} : erreur {str(exc)[:70]}")
            continue
        levels: dict[int, tuple] = {}
        for e in trace:
            if e[1] == "place_stop":
                levels[e[2]] = (e[6], e[7], e[8])
                continue
            if e[1] != "deal_in":
                continue
            stamp, _k, ref, price, size = e[:5]
            side, sl, tp = levels.get(ref, (None, None, None))
            out.append({"ts": stamp, "year": year, "engine": None, "side": side,
                        "entry_cents": price, "sl_cents": sl, "tp_cents": tp,
                        "result_cents": cash.get(ref, 0)})
        print(f"  {year} : {sum(1 for e in trace if e[1] == 'deal_in')} entrées, "
              f"{len(cash)} sorties", flush=True)
    return out


def main() -> None:
    print("chargement des amplitudes M15…")
    ranges = m15_ranges()
    print(f"  {len(ranges):,} barres M15, médiane {st.median(ranges.values()):.0f} cents "
          f"(référence moteur {REF_CENTS})")
    print("rejeu du moteur, année par année…")
    rows = trades()
    for r in rows:
        reg = trailing(ranges, r["ts"] - r["ts"] % 900)
        r["regime_cents"] = round(reg, 1) if reg else None
        r["regime_ratio"] = round(reg / REF_CENTS, 3) if reg else None
    rows = [r for r in rows if r["regime_ratio"]]
    rows.sort(key=lambda r: r["regime_ratio"])
    n = len(rows)
    print(f"\n{n} trades exploitables, {rows[0]['ts']} -> {rows[-1]['ts']}")
    print(f"\n{'décile':>7}{'ratio':>8}{'n':>6}{'cents/trade':>13}{'total cents':>13}"
          f"{'gagnants':>10}{'R moyen':>10}")
    deciles = []
    for d in range(10):
        chunk = rows[d * n // 10:(d + 1) * n // 10]
        if not chunk:
            continue
        cents = [c["result_cents"] for c in chunk]
        # R = résultat / risque initial (distance entrée-stop)
        rs = [c["result_cents"] / abs(c["entry_cents"] - c["sl_cents"])
              for c in chunk if abs(c["entry_cents"] - c["sl_cents"]) > 0]
        entry = {"decile": d + 1, "ratio_lo": round(chunk[0]["regime_ratio"], 2),
                 "ratio_hi": round(chunk[-1]["regime_ratio"], 2), "n": len(chunk),
                 "cents_per_trade": round(st.mean(cents), 1), "total_cents": sum(cents),
                 "win_pct": round(100 * sum(1 for c in cents if c > 0) / len(cents), 1),
                 "mean_r": round(st.mean(rs), 3) if rs else None}
        deciles.append(entry)
        print(f"{entry['decile']:>7}{entry['ratio_lo']:>8.2f}{entry['n']:>6}"
              f"{entry['cents_per_trade']:>13.1f}{entry['total_cents']:>13}"
              f"{entry['win_pct']:>9.1f}%{str(entry['mean_r']):>10}")
    total = sum(r["result_cents"] for r in rows)
    print(f"\n{'TOTAL':>7}{'':>8}{n:>6}{st.mean([r['result_cents'] for r in rows]):>13.1f}{total:>13}")
    print(f"amplitude de régime observée : {rows[0]['regime_ratio']:.2f} → {rows[-1]['regime_ratio']:.2f} "
          f"(référence moteur = 1.00)")
    OUT.write_text(json.dumps({"reference_cents": REF_CENTS, "lookback_m15": LOOKBACK,
                               "trades": n, "total_cents": total, "deciles": deciles,
                               "rows": rows}, indent=2), encoding="utf-8")
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()
