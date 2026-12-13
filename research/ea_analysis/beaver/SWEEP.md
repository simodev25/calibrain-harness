# V8 : l'annulation est un recalage sur l'ancre + un balayage programmé

Objet : comprendre quand le robot **libère** un ordre en attente (`InpStaleSweep`), le verrou laissé ouvert par [V7](CALENDRIER.md). Branche stop `3,00 / 10,00`, Mode 38. Hors ligne : [sweep.py](sweep.py), [results_sweep.json](results_sweep.json).

## 1. Un balayage à heure fixe

Sur les annulations « sans motif », deux horaires ressortent, à la **seconde 00** :

| Heure (courtier) | 2018–21 | 2022–25 |
|---|---:|---:|
| **Vendredi 14:40:00** | 79 | 162 |
| **Lundi 01:02:00** | 66 | 31 |

`14:40` apparaît sur des dizaines de dates distinctes, toujours pile à la seconde. C'est un **balayage hebdomadaire programmé**, pas un effet du prix.

## 2. Le reste est un recalage sur l'ancre

Quand une annulation coïncide avec une **nouvelle pose à la même seconde** :

| | 2018–21 | 2022–25 |
|---|---:|---:|
| Annulations avec re-pose à la même seconde | 484 | 852 |
| … dirigées **vers l'intérieur** | **480 (99 %)** | **852 (100 %)** |
| … atterrissant **pile sur l'ancre courante** (extrême 96-M15 ∓ 1/2 $) | **374 / 475 (79 %)** | **670 / 834 (80 %)** |

Autrement dit : quand l'**extrême des 96 M15 dérive** (les vieilles pointes sortent de la fenêtre de 24 h, l'ancre rentre vers le prix), le robot **annule l'ordre devenu obsolète et le repose au nouveau niveau**, à l'intérieur. C'est le `De-Overlap` / recalage décrit par l'interface ([INTERFACES.md](INTERFACES.md)), visible ici en données.

## 3. Pourquoi ça ne suffit pas à répliquer

Modéliser ce recalage seul (annuler/reposer dès que l'ancre bouge) **sur-place** : précision 8–27 %, rappel 35–41 % sur 2022–25. Le modèle d'occupation + durée de vie de [V7](CALENDRIER.md) reste meilleur (52 % / 23 %). La **libération** est donc un **mélange** de trois causes :

1. **exécution** (le prix touche l'ordre) ;
2. **balayage programmé** (vendredi 14:40, lundi 01:02) ;
3. **recalage** quand l'ancre dérive.

Aucune des trois, seule, ne franchit le seuil 50 %/50 %. Les séparer proprement — et notamment savoir **à partir de quelle dérive** l'ancre déclenche le recalage — est le prochain pas.

## 4. Pas de seuil de dérive simple

On a cherché la condition exacte du recalage — « l'ancre a bougé de ≥ X » — et elle **n'existe pas** sous forme de seuil net :

| Recalages (même seconde) | Déciles |
|---|---|
| Amplitude du déplacement (centimes) | 400 · 720 · 998 · **1332** · 1716 · 2218 · 2948 · 3991 · 5918 |
| Âge de l'ordre annulé (heures) | 21 · 28 · 42 · **71** · 90 · 107 · 122 · 146 |

L'amplitude médiane est de **~13 $** et l'âge médian de **71 h**, mais les deux sont **étalés** : ni un seuil de dérive, ni une durée de vie fixes. Le recalage suit donc l'évolution de l'ancre elle-même (les pointes de 24 h qui sortent de la fenêtre), pas un compteur. C'est pourquoi un modèle « annuler si dérive ≥ X » sur-place ou sous-place selon X.

## Portée

Ce n'est pas un nouveau score d'entrée : c'est la **structure d'annulation** du carnet. Elle confirme que le robot gère activement ses ordres (balayage + recalage), ce qui explique pourquoi un modèle « on pose et on oublie » place trop.

## Reproductible

```sh
python3 -B -m research.ea_analysis.beaver.sweep --verify
```
