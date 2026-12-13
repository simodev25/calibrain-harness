# V9 : la sortie n'est pas identifiable depuis les M1

Test des **entrées natives** sur 2018–25, en faisant varier **uniquement** le chemin intra-minute des M1 (entrées, stop initial et TP natifs, suivi constant 0,80 $). Hors ligne : [exits_tick.py](exits_tick.py), [results_exits_tick.json](results_exits_tick.json).

| Modèle de la minute | PF simulé 2018–21 | PF simulé 2022–25 | PF natif |
|---|---:|---:|---:|
| Barre : stop(testé sur `low`) puis suivi(`high`) | 2,152 | 1,817 | 1,713 / 1,818 |
| Ticks `O → H → L → C` | 2,293 | 2,145 | " |
| Ticks **`O → L → H → C`** | 2,467 | 2,502 | " |

**Sur 8 ans, les trois variantes donnent un PF supérieur au natif (1,8)** et s'étalent de **1,8 à 2,5**. Aucune ne recolle au natif de façon stable.

## Ce que ça dit

- Sur **une semaine** ([WEEK.md](WEEK.md)), le même choix fait basculer le résultat de **−627 $** (O→H→L→C) à **+998 $** (O→L→H→C) : le chemin intra-minute **décide du signe**.
- Sur **huit ans**, l'effet s'atténue mais reste grand (±0,4 de PF), et **tous les modèles surestiment** le natif.

Conclusion : **la règle de sortie n'est pas identifiable à partir des seules M1.** Des modèles plausibles du même mécanisme (suivi à 0,80 $) donnent un PF de 1,8 à 2,5 selon la façon dont on lit la minute. Reproduire le P&L au ticket près exige les **ticks réels** — indisponibles pour 2018–2025 (seuls 2026‑11/12 existent), et le testeur a tourné en `1 minutes OHLC ticks generating`.

Autrement dit : on a la **forme** de la sortie (suivi constant, jamais desserré), pas sa **mesure** exacte. Cela ne remet pas en cause le diagnostic de [CONCLUSION.md](CONCLUSION.md) — le verrou reste l'entrée — mais borne ce qu'on peut prouver sur la sortie.

## Reproductible

```sh
python3 -B -m research.ea_analysis.beaver.exits_tick --verify   # chemins intra-minute
python3 -B -m research.ea_analysis.beaver.exits_pnl --verify    # témoin « barre simple »
```
