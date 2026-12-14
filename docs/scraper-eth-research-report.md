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
