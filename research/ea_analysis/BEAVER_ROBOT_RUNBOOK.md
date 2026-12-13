# Robot Gold Beaver 962/963 — compilation, run testeur, comparaison

L'expert MQL5 est écrit **et validé** : dans le testeur MT5 il reproduit les
rejeux gelés 962/963 à l'identique (voir `beaver/ROBOT_962_963_RESULTATS.md`).

## Fichiers

- `MQL5/Experts/OpenCode/Beaver962963/Beaver962963.mq5` — l'expert (deux branches).
- `MQL5/Experts/OpenCode/Beaver962963/Journal.mqh` — journal `Beaver962963_Decisions.csv`.
- `research/ea_analysis/beaver/compile_beaver962963.sh` — compilation headless (Wine).
- `research/ea_analysis/beaver/run_beaver962963.sh` — run testeur headless (Wine).
- `research/ea_analysis/tester_beaver962963.ini` — réglages testeur.
- `research/ea_analysis/beaver/compare_ea.py` — comparateur journal ↔ rejeux gelés.

## 1. Compiler (headless)

```sh
bash research/ea_analysis/beaver/compile_beaver962963.sh
```

MetaEditor sous Wine, chemin **relatif** (un chemin contenant un espace empêche
la compilation). Attendu : `Result: 0 errors, 0 warnings` et
`Beaver962963.ex5` à côté du `.mq5`.

## 2. Lancer le testeur (headless)

```sh
bash research/ea_analysis/beaver/run_beaver962963.sh
```

MT5 est **mono-instance** : le script ferme d'abord un éventuel `terminal64.exe`
(le testeur ne trade pas ; le compte démo doit être à plat), lance
`terminal64.exe /config:...`, puis rend la main. Réglages : GOLD.pro M15,
**1 minute OHLC**, dépôt 10 000, levier 1:100, **lot fixe 0,01**,
2026.08.01 → 2026.12.01. Le journal de décisions est écrit dans
`Tester/Agent-127.0.0.1-3000/MQL5/Files/Beaver962963_Decisions.csv`.

> **Filtre calendaire :** MT5 sauvegarde/recharge les entrées du testeur dans
> `MQL5/Profiles/Tester/Beaver962963.set`. Pour changer de bras, éditer la valeur
> `InpCalendar` de ce fichier (le défaut compilé ne suffit pas).

## 3. Comparer

```sh
J="<MT5>/Tester/Agent-127.0.0.1-3000/MQL5/Files/Beaver962963_Decisions.csv"
for b in 962 963; do for p in oct nov; do
  .venv/bin/python -B -m research.ea_analysis.beaver.compare_ea \
    --journal "$J" --branch $b --period $p --arm exploratory_NFP_FOMC
done; done
```

Cible : `ok: True` partout — 962 oct 6, 962 nov 17, 963 oct 1, 963 nov 7.
Remplacer `--arm exploratory_NFP_FOMC` par `without_calendar` pour l'autre bras
(962 oct 7, 962 nov 18).

## Journal de décisions (format)

En-tête `time;magic;event;side;price;sl;tp`, `event` ∈
{`entry`, `edit`, `exit_sl`, `exit_tp`, `exit_market`}, prix en dollars
(ex. `4022.04`), heures serveur `YYYY.MM.DD HH:MM:SS`.
