# V7 : le calendrier d'armement — un lot d'ordres par sens

Objectif : expliquer pourquoi notre modèle place **~7× trop** d'ordres. Branche stop `3,00 / 10,00`, Mode 38. Hors ligne, reproductible : [calendar.py](calendar.py), [results_calendar.json](results_calendar.json).

## La structure que l'original impose

Sur les **1 680 placements** de 2018–21 ([native_book.json](native_book.json)) :

| Ordres du même sens déjà en attente au moment de placer | Placements |
|---|---:|
| **0** | **1 247 (74 %)** |
| 1 | 433 |
| 2 ou plus | 0 |

Jamais plus d'**un** ordre antérieur du même sens ne chevauche une nouvelle pose. Autrement dit, l'original garde **un seul lot d'ordres par sens à la fois** : il pose une grappe (2 niveaux : 1 et 2 $ à l'intérieur de l'extrême des 96 M15), puis **attend** qu'elle se libère.

## Le test

On rejoue les M1 et on n'autorise une grappe que lorsque le **sens est libre**, à une ouverture M5 où la distance extrême–cotation dépasse **20 $**. Un ordre se libère soit quand le prix le touche, soit après une **durée de vie**.

| 2022–25 | Propositions | Rappel | Précision |
|---|---:|---:|---:|
| V3 (sans mémoire) | 23 038 | 52,0 % | **5,0 %** |
| V7, durée de vie 48 h | 2 010 | 36,1 % | 40,0 % |
| V7, durée de vie 120 h | 1 280 | 28,5 % | 49,5 % |
| **V7, durée de vie 205 h** | 992 | 23,2 % | **52,0 %** |

La règle fait passer la **précision de 5 % à 52 %** : quand le sens est libre et la distance suffisante, l'original place presque toujours. C'est un vrai mécanisme retrouvé.

## Ce qui bloque encore

La courbe précision/rappel, balayée par la durée de vie, **ne franchit jamais le coin 50 % / 50 %** : à durée 48 h on a 40 %/36 %, à 205 h on a 52 %/23 %. Même avec la bonne occupation, **seuls ~40 % des placements natifs sont reproduits à l'identique** (minute, sens, prix).

Deux inconnues restent :

1. **Quand le sens se libère réellement.** L'original annule beaucoup (645 annulations « sans motif » sur 2018–21, `InpStaleSweep=true`) ; notre « touche M1 ou durée fixe » n'imite pas ce balayage.
2. **Le niveau exact.** Notre extrême 96-M15 n'est qu'à ~60 % juste ([NIVEAUX.md](NIVEAUX.md)) ; une part des placements natifs utilise un pivot H1/H4.

## Portée

Le calendrier **explique une grande part des faux signaux** (précision ×10) mais **ne suffit pas** à répliquer les placements au ticket près. C'est un jalon, pas la solution complète. La conclusion générale reste celle de [CONCLUSION.md](CONCLUSION.md) : le verrou est l'entrée.

## Reproductible

```sh
python3 -B -m research.ea_analysis.beaver.calendar --verify
```
