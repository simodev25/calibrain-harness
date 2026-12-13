# FlyTrader — résultats de l'apprentissage par récompense

**Aucune des quatre paires ne valide l'apprentissage par récompense.** La valence apprise ne démontre aucun gain face au témoin sans récompense ni face au mélange du câblage prescrit par FlyTrader. Ce test mesure un classement, pas une stratégie ou sa rentabilité.

## Classement hors préchauffage

Du 5 octobre au 6 décembre 2026 UTC (dernière séance le 4 décembre), après 12 semaines de préchauffage du 13 juillet au 4 octobre. **165/180 entrées d'évaluation appariées**, 70 gagnantes nettes. Quinze chemins ont été écartés pour couverture insuffisante. Le préchauffage compte 220 issues exploitables sur 240 candidats. Chaque paire couvre les neuf semaines d'évaluation ; pas de résultat ni de contexte inventé.

L'AUC mesure la fréquence à laquelle un gagnant net reçoit un score supérieur à un non-gagnant tiré dans la même paire, avec demi-crédit pour les ex æquo. **0,500 = pas de capacité de classement** pour le témoin constant. Les trois variantes FlyTrader sont des moyennes de cinq graines appariées.

| Paire | Entrées (gagnantes) | Avec récompense | Sans récompense | Câblage mélangé | Régression ridge |
|---|---:|---:|---:|---:|---:|
| EUR/USD | 40 (23) | 0,524 | 0,500 | 0,517 | 0,207 |
| GBP/USD | 44 (18) | 0,423 | 0,500 | 0,427 | 0,466 |
| USD/JPY | 42 (12) | 0,400 | 0,500 | 0,436 | 0,367 |
| USD/CAD | 39 (17) | 0,345 | 0,500 | 0,340 | 0,497 |

| Paire | Δ AUC vs sans récompense [IC 95 %] | Δ AUC vs câblage mélangé [IC 95 %] | Δ AUC vs ridge [IC 95 %] |
|---|---:|---:|---:|
| EUR/USD | +0,024 [−0,162 ; +0,172] | +0,008 [−0,061 ; +0,036] | +0,317 [+0,148 ; +0,417] |
| GBP/USD | −0,077 [−0,185 ; +0,008] | −0,004 [−0,064 ; +0,062] | −0,043 [−0,328 ; +0,195] |
| USD/JPY | −0,100 [−0,231 ; +0,037] | −0,036 [−0,159 ; +0,033] | +0,033 [−0,125 ; +0,188] |
| USD/CAD | −0,155 [−0,303 ; −0,043] | +0,005 [−0,017 ; +0,039] | −0,152 [−0,297 ; +0,010] |

Les intervalles sont descriptifs, par rééchantillonnage apparié de semaines, sans correction de multiplicité. Sur EUR/USD, le circuit bat la ridge, mais la ridge classe très mal ce lot et FlyTrader ne bat ni le neutre ni le câblage mélangé de façon claire. Sur USD/CAD, le circuit appris classe même moins bien que le score neutre sur ce lot. Les graines individuelles et la corrélation de rang avec le P&L figurent dans les artefacts ; elles ne servent pas à choisir un modèle ou à inverser un classement après coup.

## Ce qui a été testé

Toutes les variantes voient le même contexte Last M15 signé dans le sens du trade et, quand elle est observable, la même issue du replay Bid/Ask avec spread et glissement. On fixe les entrées, le stop, l'objectif et l'horizon. La récompense dérive du P&L net en R et n'entre dans l'état du modèle qu'après l'échéance + 2 s. Durant l'évaluation les mises à jour restent chronologiques : les issues passées peuvent aider la prochaine prédiction, jamais le trade qui les produit.

Ce replay réutilise le vrai code épinglé d'olfaction, de valence et de dopamine de FlyTrader, avec une adaptation explicite des entrées, de l'échelle de récompense et de l'horloge d'oubli au Forex. Le témoin à câblage mélangé permute les associations de renforcement et de valence, pas le graphe complet. Aucun seuil d'entrée, aucun réflexe de sortie, aucune optimisation des hyperparamètres ni inversion du score n'ont été essayés. Ce résultat ne tranche pas sur le bot Solana complet ni sur d'autres représentations ou échelles de récompense.

Le mélange upstream porte sur 96 sorties, dont 43 sont actives dans ce montage. Il change aussi le gain de récompense total sur ces sorties (9,94 d'origine contre 2,56–5,23 selon la permutation) et le nombre de sorties actives associées à l'approche (15 contre 21–28). Le contraste est celui de l'ablation upstream, **pas** une isolation de la topologie à capacité d'apprentissage égale. Cette limite ne change pas la comparaison au témoin sans récompense.

[Protocole](../superpowers/specs/2026-12-06-forex-flytrader-recompense-design.md) · [Entrées gelées](../../data/analyses/2026-12-06-forex-flytrader-recompense/panel.json) · [Issues](../../data/analyses/2026-12-06-forex-flytrader-recompense/labels.json) · [Scores détaillés](../../data/analyses/2026-12-06-forex-flytrader-recompense/scores.json) · [Prédictions](../../data/analyses/2026-12-06-forex-flytrader-recompense/predictions.json) · [Vérificateur](../../data/analyses/2026-12-06-forex-flytrader-recompense/verify.py).

Vérification séparée des 420 candidats, des 165 scores appariés, de l'ordre des récompenses, des AUC et des intervalles. Le bornage strict des ticks à l'instant de libération des récompenses, ajouté après revue, ne change ni les labels ni les prédictions ni les écarts mesurés. Suite Python et deux replays de recherche : 803 tests réussis. Même compte OANDA TMS démo, Jev 1.14 et Auto-trade activé avant et après lecture. Aucun ordre, appel de modèle, calendrier économique, déploiement ou changement de réglage.
