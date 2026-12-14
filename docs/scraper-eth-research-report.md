# Chantier de recherche — rendre le modèle ETH rentable

**But.** Déterminer ce qu'il faut modifier pour que `scraper-eth` soit rentable sur
cotations exécutables, et non sur la reconstruction M1 qui embellit les sorties.

## Données

- **Cache de ticks réels** : 74 jours ouvrés (2026-09-01 → 2026-12-11), importés du
  courtier par fenêtres de 10 min vérifiées (`data/tick-cache/ETHUSD`, hors dépôt).
- M1 du testeur (`.hcc`) converti en UTC pour la chauffe de 45 j et les pivots.
- Harnais : `research/ea_analysis/scraper_gold/eth_tick_research.py` (offline, aucun ordre).

## Référence (74 jours, 355 trades)

| | |
|---|---:|
| Net | **−13,18 R** |
| Win | **49,6 %** |
| IC 95 % du net | **[−38,3 ; +12,1]** (contient 0) |
| Espérance / trade | **−0,037 R** |

Le modèle est un **pile-ou-face sans edge**, qui perd lentement ses coûts.
(La fenêtre courte de 12 j paraissait « significativement négative » : c'était un
effet de petit échantillon.)

## Études (critère : positif sur TRAIN **et** TEST)

| Piste | Train | Test | Retenu ? |
|---|---:|---:|---|
| Référence ABCD | −13,30 (175) | +0,12 (180) | — |
| Moteurs ACD / AC / C / A / D / CD | tous **négatifs** | positifs | **non** (train négatif) |
| Filtre tendance H1 (12 h) | −12,3 (174) | +1,1 (178) | non (sans effet : entrées déjà dans le sens) |
| Gates spread serrés (20/15/10) | −7,9 (58) | +1,5 à +2,7 | non (train négatif) |
| Bracket TP +0,5 R / SL −1 R | −0,03 R/trade avant coûts | — | non |
| Edge directionnel des entrées | IC 95 % = [−0,02 % ; +0,38 %] | — | **aucun edge** |

## Verdict

> **Aucun réglage ne rend le signal rentable.** Le problème n'est pas la géométrie
> (stops, targets, trailing, moteurs, filtres) mais **le signal d'entrée** : la
> cassure de pivot calibrée or n'a **aucun pouvoir prédictif** sur l'ETH.
> Corriger cela demande **un signal propre à l'ETH**, pas un paramètre.

## Conséquence

`scraper-eth` reste **en observation** (non validé) ; le direct le refuse.

## Suite possible

1. **Élargir encore le cache tick** (les ticks ETH remontent à ~2025-01) pour un
   échantillon de plusieurs centaines de jours.
2. **Construire un signal ETH** (features propres : volatilité, sessions, micro-structure)
   et le valider **train/test** sur ticks.
3. Ne rien déployer tant qu'un signal n'est pas positif sur train **et** test.

---

## Phase 2 — recherche de signal (215 jours, 2026-02-16 → 12-11)

### Référence élargie
1 077 trades, net **+5,06 R**, win 52,5 %, IC95 [−43,9 ; +53,2] ;
TRAIN **+16,96 R**, TEST **−11,90 R** → **pas d'edge stable**.

### Y a-t-il un signal exploitable ? (`eth_signal_probe.py`)

| Mesure | Valeur | Lecture |
|---|---:|---|
| Autocorrélation des rendements 1/5/15/60 min | −0,0008 / −0,0033 / +0,0028 / +0,0049 | **aucune** prédictibilité directionnelle |
| IC du déséquilibre de ticks → rendement 5 min | −0,0043 | **aucun** edge d'order-flow |
| Autocorrélation de \|rendement\| 1/5/15/60 min | **+0,287 / +0,213 / +0,177 / +0,141** | **fort clustering de volatilité** |

Conclusion : pas de signal **directionnel** simple ; la seule structure exploitable
est la **volatilité**.

### Filtre de régime de volatilité (hypothèse principielle)

On ne prend un trade que si la volatilité réalisée des 60 dernières minutes est
**≥ la médiane du train** (seuil ex-ante, aucun look-ahead).

| | n | net | win | IC95 |
|---|---:|---:|---:|---|
| TRAIN filtré | 295 | **+38,72 R** | 58 % | (8,8 ; 68,8) |
| TEST filtré | 174 | **+20,72 R** | 56 % | (−0,7 ; 43,5) |
| TEST non filtré | 488 | −11,90 R | 50 % | — |

Stable pour les seuils q0,50 → q0,75 (train et test positifs à chaque fois).

**Verdict : piste sérieuse, non encore concluante** — l'IC du test **effleure 0**
(−0,7). Il faut confirmer sur un échantillon plus large (ticks 2025) avant
d'implémenter quoi que ce soit.

### Suite
1. Étendre le cache tick à 2025 (les ticks remontent à ~2025-01) pour un échantillon
   de plusieurs centaines de jours.
2. Revalider le filtre de volatilité ; s'il tient, l'implémenter dans le modèle.

## Phase 3 — le filtre de volatilité, implémenté, est **rejeté**

L'étude de phase 2 filtrait les trades **d'après la volatilité au moment du *fill***.
Un moteur réel ne peut filtrer qu'**au créneau de décision** (ex-ante). Testé dans le
moteur sur les 440 jours :

| | sans filtre | avec filtre (moteur) |
|---|---:|---:|
| TRAIN 2025 | +117,8 R | **+30,0 R** |
| TEST 2026 | −2,5 R | **−10,6 R** |
| IC95 global | [49 ; 182] | **[−25,6 ; +65,6]** |

Le filtre **dégrade les deux moitiés** : la piste de phase 2 était un **artefact de
sélection** (conditionner sur un instant postérieur à la décision). **Rejeté** ; le
modèle reste en observation. La capacité `vol_min` reste dans le moteur, aucun clone
ne l'active.

**Conclusion générale : aucun réglage testé ne rend le signal ETH rentable.**
