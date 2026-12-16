"""Test pré-enregistré de la réversion quotidienne — US500.pro et US100.pro.

Loi du horizon (docs/superpowers/specs/2026-12-16-cost-first-strategy-design.md) :
sur les indices, le coût d'aller-retour vaut ~2 % d'un mouvement quotidien. Le
seuil de rentabilité est donc un taux de réussite directionnel proche de 51 % —
un point au-dessus du hasard. Ce script demande une seule chose : existe-t-il un
signal quotidien qui dépasse ce seuil, hors échantillon ?

Seuils GELÉS avant toute lecture :

- Signal : contrarien et momentum, retour sur k ∈ {1,2,3,5,10} jours. 10 cellules.
- Coût : 2 × spread médian **mesuré** (ticks réels quand ils existent, sinon la
  cotation live), jamais celui de l'archive.
- Découpage : 60 % entraînement / 15 % validation / **25 % holdout jamais ouvert**.
  Le sens (contrarien ou momentum) et k sont choisis SUR L'ENTRAÎNEMENT SEUL.
- Succès : IC95 par blocs > 0 net de coût, sur la validation.
- Tout échec est un résultat et sera conservé.

Lecture seule. Aucun ordre.

Run:  .venv/bin/python -B -m research.us500_daily --symbol US100.pro
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import pickle
import random
import statistics as st
import sys
from pathlib import Path

sys.path.insert(0, str(Path("research/ea_analysis").resolve()))
from beaver.data import INDEX, RATE  # noqa: E402

BASES = (Path.home() / "Library/Application Support/net.metaquotes.wine.metatrader5"
         / "drive_c/MT5-sg/bases/OANDATMS-MT5/history")
TICK_CACHE = Path("data/tick-cache")
RESEARCH = Path("research")

LOOKBACKS = (1, 2, 3, 5, 10)
TRAIN_FRAC, VALID_FRAC = 0.60, 0.15
LIVE_SPREAD_BP = {"US500.pro": 1.01, "US100.pro": 0.54}     # mesuré sur la cotation live
SEED = 20261216


def m1_closes(hist: Path) -> dict[int, float]:
    out: dict[int, float] = {}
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
                    out[t] = c
            except Exception:  # noqa: BLE001
                pass
    return out


def tick_spread_bp(ticks: Path) -> dict:
    """Spread réellement coté, depuis le cache de ticks (bid/ask observés)."""
    vals, by_hour = [], {}
    if not ticks.exists():
        return {"n": 0, "median_bp": None, "mean_bp": None, "by_hour": {}}
    for f in sorted(ticks.glob("*.pkl")):
        try:
            rows = pickle.loads(f.read_bytes())
        except Exception:  # noqa: BLE001
            continue
        for ts, bid, ask in rows:
            if not bid or ask <= bid:
                continue
            bp = (ask - bid) / bid * 10_000
            vals.append(bp)
            by_hour.setdefault(dt.datetime.fromtimestamp(ts / 1000, dt.timezone.utc).hour, []).append(bp)
    return {"n": len(vals), "median_bp": st.median(vals) if vals else None,
            "mean_bp": st.mean(vals) if vals else None,
            "by_hour": {h: round(st.median(v), 3) for h, v in sorted(by_hour.items())}}


def daily(closes: dict[int, float]) -> list[dict]:
    """Barres quotidiennes UTC : ouverture et clôture du jour, et le gap."""
    days: dict[str, dict] = {}
    for t in sorted(closes):
        d = dt.datetime.fromtimestamp(t, dt.timezone.utc).strftime("%Y-%m-%d")
        rec = days.setdefault(d, {"day": d, "open": closes[t], "close": closes[t], "bars": 0})
        rec["close"] = closes[t]
        rec["bars"] += 1
    rows = [r for r in sorted(days.values(), key=lambda r: r["day"]) if r["bars"] >= 600]
    out = []
    for i in range(1, len(rows)):
        prev, cur = rows[i - 1], rows[i]
        if prev["close"] <= 0 or cur["open"] <= 0:
            continue
        out.append({"day": cur["day"], "open": cur["open"], "close": cur["close"],
                    "ret": cur["close"] / prev["close"] - 1,          # clôture à clôture
                    "overnight": cur["open"] / prev["close"] - 1,     # gap de nuit
                    "intraday": cur["close"] / cur["open"] - 1})
    return out


def block_ci(vals: list[float], blocks: list[str], n_draw: int = 20_000) -> list[float]:
    grouped: dict[str, list[float]] = {}
    for v, b in zip(vals, blocks):
        grouped.setdefault(b, []).append(v)
    keys = list(grouped)
    rng = random.Random(SEED)
    means = []
    for _ in range(n_draw):
        picked = rng.choices(keys, k=len(keys))
        s = [x for k in picked for x in grouped[k]]
        if s:
            means.append(st.mean(s))
    means.sort()
    return [round(means[int(0.025 * len(means))], 4), round(means[int(0.975 * len(means))], 4)]


def evaluate(rows: list[dict], k: int, contrarian: bool, cost_bp: float) -> dict:
    vals, hits, blocks = [], 0, []
    for i in range(k, len(rows)):
        past = rows[i - k]["close"]
        prev = rows[i - 1]["close"]
        if past <= 0:
            continue
        move = prev / past - 1
        if move == 0:
            continue
        sign = -1 if (move > 0) == contrarian else 1
        net = sign * rows[i]["ret"] * 10_000 - cost_bp
        vals.append(net)
        hits += 1 if net > 0 else 0
        blocks.append(rows[i]["day"][:7])
    if not vals:
        return {}
    return {"k": k, "kind": "contrarien" if contrarian else "momentum", "n": len(vals),
            "mean_bp": round(st.mean(vals), 3), "hit_pct": round(100 * hits / len(vals), 1),
            "ci95": block_ci(vals, blocks)}


def main() -> None:
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--symbol", default="US500.pro")
    args = cli.parse_args()
    hist = BASES / args.symbol
    ticks = TICK_CACHE / args.symbol
    out_path = RESEARCH / f"{args.symbol.replace('.', '_')}_daily.json"
    live = LIVE_SPREAD_BP.get(args.symbol, 1.0)

    spread = tick_spread_bp(ticks)
    cost = 2 * (spread["median_bp"] or live)
    closes = m1_closes(hist)
    rows = daily(closes)
    n = len(rows)
    print(f"{args.symbol} : {n} jours quotidiens, {rows[0]['day']} -> {rows[-1]['day']}")
    if spread["n"]:
        print(f"spread ticks : médiane {spread['median_bp']:.3f} bp sur {spread['n']:,} ticks "
              f"(live {live} bp) -> coût aller-retour {cost:.2f} bp")
    else:
        print(f"pas de cache de ticks -> coût = 2 × cotation live = {cost:.2f} bp")
    i_tr = int(n * TRAIN_FRAC)
    i_va = int(n * (TRAIN_FRAC + VALID_FRAC))
    train, valid, hold = rows[:i_tr], rows[i_tr:i_va], rows[i_va:]
    print(f"découpage : entraînement {len(train)} j | validation {len(valid)} j | "
          f"holdout {len(hold)} j ({hold[0]['day']} -> {hold[-1]['day']}) FERMÉ")

    print("\n--- entraînement (choix du sens et de k) ---")
    train_res = []
    for k in LOOKBACKS:
        for contra in (True, False):
            r = evaluate(train, k, contra, cost)
            if r:
                train_res.append(r)
                print(f"  {r['kind']:<10} k={r['k']:<3} n={r['n']:<4} "
                      f"{r['mean_bp']:>+8.2f} bp  réussite {r['hit_pct']:>5.1f} %  IC95 {r['ci95']}")
    best = max(train_res, key=lambda r: r["mean_bp"])
    print(f"\nchoix sur l'entraînement seul : {best['kind']}, k={best['k']}")

    print("\n--- validation (le seul segment qui compte) ---")
    val = evaluate(valid, best["k"], best["kind"] == "contrarien", cost)
    print(f"  {json.dumps(val)}")

    print("\n--- décomposition nuit / séance (hypothèse secondaire gelée) ---")
    for label, key in (("gap de nuit", "overnight"), ("séance", "intraday")):
        v = [r[key] * 10_000 for r in train]
        vv = [r[key] * 10_000 for r in valid]
        print(f"  {label:<14} entraînement {st.mean(v):>+7.2f} bp | validation {st.mean(vv):>+7.2f} bp "
              f"(coût {cost:.2f})")

    out_path.write_text(json.dumps({"symbol": args.symbol, "days": n, "spread": spread, "cost_bp": cost,
                               "train_choice": best, "validation": val,
                               "train_results": train_res,
                               "holdout_days": [hold[0]["day"], hold[-1]["day"]]}, indent=2), encoding="utf-8")
    print(f"\nwrote {out_path}")


if __name__ == "__main__":
    main()
