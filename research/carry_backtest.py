"""Portage (carry) — test hors ligne du seul mécanisme dont l'avantage dépasse le coût.

Le portage n'est pas une prédiction : c'est un paiement structurel. Le courtier
crédite (ou débite) chaque nuit un taux annuel par position. Sur AUDCHF le long
paie **+3,54 %/an** ; le spread, lui, se paie **une fois** (2,15 bp). Sur 30 jours
d'entrée en position : 19 bp d'avantage contre 2 bp de coût — rapport 10×, là où
l'intraday était à 0,07×.

Ce que ce script mesure, sur les 12 mois de M1 réellement disponibles :

- le rendement réalisé du panier de portage (mouvement FX **plus** intérêts),
- la volatilité, donc le Sharpe,
- la **décomposition** : quelle part vient du portage, quelle part du mouvement FX,
- le coût des rééquilibrages.

Règle GELÉE (aucun ajustement de paramètre) : long, à poids égal, de **toutes**
les paires dont le swap long est positif. Le barème de swap est ex-ante : le
choisir n'est pas de la calibration. Trois fréquences de rééquilibrage sont
comparées, elles ne changent pas la règle.

Le 3× de rollover tombe le mercredi (`swap_rollover3days = 3`).

Lecture seule. Aucun ordre.

Run:  .venv/bin/python -B -m research.carry_backtest
"""
from __future__ import annotations

import datetime as dt
import json
import math
import statistics as st
import sys
from pathlib import Path

sys.path.insert(0, str(Path("research/ea_analysis").resolve()))
from beaver.data import INDEX, RATE  # noqa: E402

BASES = (Path.home() / "Library/Application Support/net.metaquotes.wine.metatrader5"
         / "drive_c/MT5-sg/bases/OANDATMS-MT5/history")
OUT = Path("research/carry_backtest.json")
SWAP = Path("research/carry_screen.json")

#: paires retenues et leur spread live mesuré (research/cost_screen.json)
SPREAD_BP = {"AUDCHF.pro": 2.15, "USDCHF.pro": 1.96, "GBPCHF.pro": 2.33, "AUDJPY.pro": 1.25,
             "USDJPY.pro": 0.74, "CADCHF.pro": 3.82, "GBPJPY.pro": 1.49, "EURCHF.pro": 2.03,
             "AUDCAD.pro": 2.37, "AUDNZD.pro": 1.42, "NZDJPY.pro": 2.42, "CADJPY.pro": 2.32,
             "USDCAD.pro": 1.11, "EURJPY.pro": 0.86, "GBPCAD.pro": 1.94, "EURCAD.pro": 1.74,
             "EURAUD.pro": 1.32, "GBPAUD.pro": 1.85, "CHFJPY.pro": 2.41, "EURGBP.pro": 1.19}


def daily_closes(symbol: str) -> dict[str, float]:
    hist = BASES / symbol
    out: dict[str, float] = {}
    for f in sorted(hist.glob("*.hcc")):
        if not f.stem.isdigit():
            continue
        buf = f.read_bytes()
        if len(buf) < 15144:
            continue
        for i in range(228, 15144 - INDEX.size + 1, INDEX.size):
            day, _n, _, _, size, off = INDEX.unpack_from(buf, i)
            if not day:
                break
            if off < 15144 or off + size > len(buf) or size < 189:
                continue
            try:
                for t, _o, _h, _l, c, _v, _sp, _ in RATE.iter_unpack(memoryview(buf)[off + 189:off + size]):
                    if c > 0:
                        out[dt.datetime.fromtimestamp(t, dt.timezone.utc).strftime("%Y-%m-%d")] = c
            except Exception:  # noqa: BLE001
                pass
    return out


def swap_table() -> dict[str, float]:
    rows = json.loads(SWAP.read_text(encoding="utf-8"))
    return {r["symbol"]: r["swap_long"] for r in rows
            if isinstance(r.get("swap_long"), (int, float)) and r["swap_long"] > 0}


def simulate(series: dict[str, dict[str, float]], carry: dict[str, float],
             spread: dict[str, float], rebalance_days: int) -> dict:
    days = sorted(set.intersection(*(set(s) for s in series.values())))
    days = [d for d in days if d >= "2026-01-05"]
    if len(days) < 30:
        return {}
    total_fx, total_carry, costs = 0.0, 0.0, 0.0
    equity, curve = 1.0, []
    held: set[str] = set()
    for i in range(1, len(days)):
        d0, d1 = days[i - 1], days[i]
        if i == 1 or i % rebalance_days == 0:
            target = {s for s in carry if d1 in series[s] and d0 in series[s]}
            for s in held - target:                      # sortie : coût de sortie
                costs += spread.get(s, 2.0) / 2 / 10_000
            for s in target - held:                      # entrée : demi-spread
                costs += spread.get(s, 2.0) / 2 / 10_000
            held = target
        if not held:
            continue
        w = 1.0 / len(held)
        fx = carry_bp = 0.0
        for s in held:
            p0, p1 = series[s][d0], series[s][d1]
            fx += p1 / p0 - 1
            rate = carry[s] / 100 / 365
            if dt.date.fromisoformat(d1).weekday() == 2:     # mercredi = 3×
                rate *= 3
            carry_bp += rate
        fx *= w
        carry_bp *= w
        total_fx += fx
        total_carry += carry_bp
        equity *= (1 + fx + carry_bp)
        curve.append({"day": d1, "equity": equity, "fx": total_fx, "carry": total_carry})
    rets = [curve[i]["equity"] / curve[i - 1]["equity"] - 1 for i in range(1, len(curve))]
    ann = math.sqrt(252)
    mean = st.mean(rets) if rets else 0.0
    vol = st.pstdev(rets) if len(rets) > 1 else 0.0
    peak, dd = 0.0, 0.0
    for r in curve:
        peak = max(peak, r["equity"])
        dd = min(dd, r["equity"] / peak - 1)
    return {"rebalance_days": rebalance_days, "legs": len(carry), "days": len(curve),
            "total_return_pct": round(100 * (equity - 1 - costs), 2),
            "fx_pct": round(100 * total_fx, 2), "carry_pct": round(100 * total_carry, 2),
            "cost_pct": round(100 * costs, 2),
            "ann_vol_pct": round(100 * vol * ann, 2),
            "sharpe": round(mean / vol * ann, 2) if vol else None,
            "max_dd_pct": round(100 * dd, 2),
            "curve": [{"day": c["day"], "equity": round(c["equity"], 6),
                       "fx": round(c["fx"], 6), "carry": round(c["carry"], 6)} for c in curve]}


#: panier « propre » : les 3 devises les plus rémunératrices contre les 2 moins
#: rémunératrices, à notional égal par devise. Taux implicites déduits du barème
#: (marge courtier ≈ 1,15 %/an) : AUD 4,66 > USD 4,01 > GBP 3,86 > CAD 2,68 >
#: EUR 2,39 > JPY 1,21 > CHF 0.
CLEAN_BASKET = ("AUDCHF.pro", "AUDJPY.pro", "USDCHF.pro", "USDJPY.pro",
                "GBPCHF.pro", "GBPJPY.pro")


def main() -> None:
    carry = swap_table()
    print(f"paires à portage long positif : {len(carry)}")
    for s, v in sorted(carry.items(), key=lambda kv: -kv[1]):
        print(f"   {s:<12} {v:>+6.2f} %/an   spread {SPREAD_BP.get(s, float('nan')):.2f} bp")
    print("\nchargement des séries M1…")
    series = {s: daily_closes(s) for s in carry}
    missing = [s for s, d in series.items() if len(d) < 30]
    for s in missing:
        carry.pop(s, None)
    if missing:
        print(f"   écartées (aucun historique M1) : {', '.join(sorted(missing))}")
    series = {s: d for s, d in series.items() if len(d) >= 30}
    print(f"   {len(series)} paires retenues, "
          f"{len(set.intersection(*(set(d) for d in series.values())))} jours communs")

    report = {"carry": carry, "runs": []}
    for name, basket in (("toutes les paires à portage positif", carry),
                         ("panier propre 3 contre 2", {s: carry[s] for s in CLEAN_BASKET if s in carry})):
        print(f"\n=== {name} ({len(basket)} jambes) ===")
        print(f"{'rééquilibrage':>14}{'total %':>9}{'FX %':>9}{'portage %':>10}"
              f"{'coût %':>8}{'vol %':>8}{'Sharpe':>8}{'DD %':>8}")
        for rb, label in ((1, "quotidien"), (21, "mensuel"), (63, "trimestriel")):
            r = simulate(series, basket, SPREAD_BP, rb)
            if not r:
                continue
            r["basket"] = name
            report["runs"].append(r)
            print(f"{label:>14}{r['total_return_pct']:>9.2f}{r['fx_pct']:>9.2f}"
                  f"{r['carry_pct']:>10.2f}{r['cost_pct']:>8.2f}"
                  f"{r['ann_vol_pct']:>8.2f}{str(r['sharpe']):>8}{r['max_dd_pct']:>8.2f}")
    OUT.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(f"\nwrote {OUT}")


if __name__ == "__main__":
    main()
