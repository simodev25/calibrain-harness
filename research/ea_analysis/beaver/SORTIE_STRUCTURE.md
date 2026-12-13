# V6 : la sortie est un trailing à distance constante sur l'extrême M1

Suite de [V5](SORTIE_ISOLEE.md). Objectif : expliquer pourquoi l'hypothèse « extrême − distance » ne collait qu'à 43 % des stops à 10 centimes. Diagnostic reproductible : [exits_structure.py](exits_structure.py), sorties dans [results_exits_structure.json](results_exits_structure.json).

## 1. Quelle référence de prix le stop suit-il ?

Pour chaque édition native de la branche 3/10, on compare le nouveau stop à trois références possibles :

| Référence testée | Mode de la distance | Dispersion (déciles, centimes) |
|---|---|---|
| **Extrême M1** (high/low) | **80** | 54 · 68 · 79 · **80** · 81 · 87 · 97 · 116 · 160 |
| Clôture M1 à l'instant de l'édition | 44 | −96 · −34 · −2 · 18 · 37 · 51 · 66 · 80 · 105 |
| Max des clôtures depuis l'entrée | 44 | −81 · −23 · 7 · 24 · 41 · 54 · 68 · 82 · 119 |

Seul l'**extrême M1** donne un mode net (80 centimes) et une dispersion resserrée. Le stop suit donc la **pointe favorable** de la bougie M1, pas la clôture. Étendue des distances : 40 · 72 · **81** · 106 · 749 (quartiles, centimes).

## 2. La distance dépend-elle de la volatilité ?

Distances médianes par tranche d'ATR (amplitude M1 moyenne sur 15 barres) :

| ATR (centimes M1) | 0 | 50 | 100 | 150 | 200 | 250 |
|---|---:|---:|---:|---:|---:|---:|
| n | 124 | 486 | 310 | 136 | 66 | 30 |
| **Médiane de distance** | **80** | **80** | **81** | **84** | **84** | 108 |

La distance reste **constante autour de 0,80 $** de l'ATR nul jusqu'à 2 $ de volatilité M1. La piste « distance proportionnelle à la volatilité » est **réfutée** (seule la tranche extrême, 30 échantillons, dérive un peu).

## 3. Pourquoi V5 ne tombait pas juste

Le testeur a tourné en **`1 minutes OHLC ticks generating`** : MT5 fabrique les ticks à partir des quatre prix M1, et **aucun tick historique 2018–2025 n'est conservé** (seuls 2026‑11/12 existent). L'EA n'a donc jamais « vu » plus fin que la bougie M1 — notre référence est la bonne.

Le résidu de V5 (16 % au centime, 43 % à 10 centimes) vient donc **du chemin intra-minute** (l'ordre O/H/L/C des ticks générés) et **du décalage** entre la pointe atteinte et l'instant où le stop est modifié — pas d'une mauvaise référence ni d'un terme de volatilité manquant.

## Conclusion et suite

**La règle de sortie est comprise qualitativement** : un stop suiveur à **distance constante ≈ 0,80 $ sous l'extrême M1 favorable**, qui ne fait que se resserrer, take-profit inchangé. Il n'est **ni ancré sur un niveau**, ni **scalé par la volatilité**.

Ce qui reste pour la reproduire **au tick près** : simuler la génération de ticks `O→H→L→C` de MT5 (deux ordres possibles) et vérifier lequel recolle aux instants d'édition natifs. Sinon, le plafond de fidélité de la sortie est fixé par la résolution M1. L'entrée (calendrier + marge/volume) reste un chantier distinct.

## Reproductible

```sh
python3 -B -m research.ea_analysis.beaver.exits_structure --verify
```
