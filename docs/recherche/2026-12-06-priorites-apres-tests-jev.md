# Priorité de recherche après les essais Jev et FlyTrader

**Décision : ne pas consacrer d'autres appels à ces variantes de Jev.** La piste la mieux étayée pour le trading est le **réflexe de sortie sans IA sur USD/CAD**, à confirmer comme protection, pas comme stratégie rentable. USD/CAD est ici la paire dont on ferme une position simulée, pas un signal pour prévoir EUR/USD. Aucun ordre, changement live ni appel modèle pour cette synthèse.

## Ce que les essais permettent d'écarter pour l'instant

| Famille | Résultat déterminant | Conséquence |
|---|---|---|
| Direction EUR/USD et autres marchés | Le gain de l'ajout USD/CAD sur Jev seul passe de +0,00605 Brier sur 42 fenêtres à +0,00068 sur 120, IC 95 % [−0,00434 ; +0,00544]. Le témoin horaire reste devant. L'or et le Brent n'ont pas passé la sélection du pilote directionnel. | Ne pas retester ces ajouts ni multiplier les horizons sans nouvelle hypothèse. |
| Amplitude et formulation | Sur 56 fenêtres EUR/USD à une heure, « niveaux + volatilité » améliore Jev de 0,24615 à 0,22529, mais les fréquences obtiennent 0,19669. Sur 60 fenêtres USD/CAD, Jev égale le contexte seul en AUC intra-semaine (0,68519), avec un moins bon Brier (0,23532 contre 0,20787). Les essais de formulation, recalibrage et mélange ne valident pas de filtre. | Améliorer Jev lui-même ne suffit pas ; ne pas plus pondérer l'amplitude. |
| TP/SL, poids, miroir | L'historique seul bat les mélanges à 50 % sur les 57 fenêtres (0,55311 contre 0,56416 sans miroir et 0,56405 avec miroir). Le poids 10 % n'est pas validé. La décomposition des réponses archivées et les corrections de cohérence ne démontrent pas d'apport. Le test de couverture stricte s'est arrêté à 29 fenêtres sur 30. | Pas de grille supplémentaire ou de changement de poids. Une question décomposée posée directement reste différente, mais ne mérite pas d'autre budget avant preuve d'un signal utile. |
| Cassures de Londres | 42/72 classements justes contre 37/72 pour les témoins au seuil de 50 %, mais gains Brier +0,00138 et +0,00395 sous +0,005, avec IC incluant zéro. Les deux préflights antérieurs étaient des échecs de couverture, pas des échecs du modèle. | Signal exploratoire faible ; garder la réservation prospective sans en faire un chantier actif. |
| FlyWire, FlyTrader et autres modèles de recherche | Pas d'apport incrémental convaincant du câblage ou de la récompense. Le circuit à trois entrées ne valide aucune paire face aux témoins ; un seuil réplique le circuit de danger seul testé initialement. Le modèle local directionnel ne bat pas la fréquence dans son test principal ; le test Laya sur M1 est trop petit pour un remplacement. | Ne pas ajouter de complexité au moteur. Cela n'évalue pas tous les réglages possibles ni le bot Solana complet. |
| Entrées Explore et exécution | 46 entrées démo sur une semaine : −168,53 €, 44 avec une EV estimée négative même dans le meilleur sens ; le poids de Jev sur le TP/SL était nul sur 38/46. En replay, l'EV positive réduit le nombre d'entrées et le recul connu, sans gain de P&L reproductible ; sorties inconnues et M1 approximative. | Ne pas attribuer les pertes à Jev seul ou promouvoir un filtre sur ce résultat. Comparer sur des cotations réellement exécutables. |

## Contrôle immédiat sans jetons : les prévisions les plus affirmées

Contrôle descriptif, sans réajustement : dans chacun de quatre lots archivés, prendre le quart des cas où la probabilité Jev est la plus éloignée de 50 % (départage chronologique des égalités), calculer le Brier du témoin **sur les mêmes cas**, et vérifier aussi sa propre sélection au même nombre de cas. Ne pas réunir des tâches ou des horizons différents.

| Lot | Cas retenus / disponibles | Brier Jev | Même cas, témoin | Sélection témoin de même taille |
|---|---:|---:|---:|---:|
| Tenue à Londres, fréquence | 18/72 | 0,2841 | 0,2469 | 0,2604 |
| Direction EUR/USD à 1 h, Jev seul vs séance | 30/120 | 0,2596 | 0,2486 | 0,2414 |
| Amplitude EUR/USD à 1 h, dossier enrichi vs historique | 14/56 | 0,1853 | 0,1751 | 0,1768 |
| Amplitude USD/CAD, dossier enrichi vs contexte | 15/60 | 0,2488 | 0,2343 | 0,1004 |

Sur ce quart, les écarts ponctuels sont tous défavorables à Jev et les intervalles descriptifs appariés par semaine incluent zéro. Le sous-ensemble choisi par le témoin peut présenter une autre difficulté ; sa colonne est descriptive, pas appariée. Pas de preuve qu'un autre niveau de confiance soit inutile, mais rien ici ne justifie de chercher un seuil gagnant en parcourant ces mêmes lots.

## Ce qui mérite encore un essai : réduire les pertes sur USD/CAD

Réappliquer **le même seuil direct de danger**, pas le circuit ni la règle à trois entrées, à des bougies M15 closes et des ticks Bid/Ask existants. Même entrée, même stop/objectif/échéance, côtés de sortie exécutables, coûts identiques, et stress +1 point de base sur les sorties réflexes. `R` est le risque initial. Les cotations incomplètes restent inconnues. Les blocs de dates sont disjoints, mais tous sont des archives déjà inspectées pour d'autres travaux ; le choix d'USD/CAD en résulte et ne constitue pas une validation indépendante.

| Lot USD/CAD | Entrées appariées | Gain R par entrée, IC descriptif 95 % | Gain à +1 bp | Net avant → après |
|---|---:|---:|---:|---:|
| 20 avril–12 juillet 2026 | 51 | +0,0814 [−0,0128 ; +0,1721] | +0,0380 | −27,85 → −23,70 R |
| 13 juillet–4 octobre 2026 | 54 | +0,0983 [+0,031 ; +0,196] | +0,0599 | −22,07 → −16,76 R |
| 5 octobre–6 décembre 2026 | 39 | +0,0677 [−0,0523 ; +0,1851] | +0,0312 | −13,65 → −11,01 R |

Deux recalculs des lots avril–juillet et octobre–décembre concordent, par simulation séquentielle et par reconstruction indexée des sorties. Le dernier lot manque le minimum de 40 du protocole multipaires ; seul le lot de juillet–octobre a un intervalle positif. L'effet ne se généralise pas : à l'automne, EUR/USD et GBP/USD sont en retrait, et USD/JPY reste positif mais son intervalle inclut zéro. **Les trois soldes USD/CAD restent négatifs.**

**Prochain test proposé :** un seul replay indépendant sur USD/CAD, avec les mêmes paramètres de sortie sur des entrées dont la justification ne dépend pas de ce réflexe ; retenir la première cohorte définie avant lecture des résultats et vérifier la couverture Bid/Ask avant de la noter. Pas de recherche de seuils. Exiger au minimum 40 sorties appariées sur 8 semaines, un gain dont la borne basse est >0 et qui reste positif sous stress de coûts. En cas d'échec, fermer la piste. En cas de succès avec un net encore négatif, décrire une réduction de pertes seulement ; aucune activation automatique.

### Sources principales

- Prévisions : [direction et USD/CAD](2026-12-06-jev-usdcad-direction-confirmation.md), [inter-marchés](2026-12-06-jev-flytrader-intermarches-direction.md), [amplitude EUR/USD](../superpowers/plans/2026-12-05-jev-eurusd-amplitude-60min.md), [amplitude USD/CAD](../superpowers/plans/2026-12-05-jev-usdcad-classement-extension.md), [TP/SL et diagnostics](2026-12-05-jev-eurusd-prediction.md), [Londres](2026-12-06-jev-londres-replay-exploratoire.md).
- Modèles et exécution : [FlyWire](2026-12-06-forex-flywire-v2.md), [récompense](2026-12-06-forex-flytrader-recompense.md), [réflexes à trois signaux](2026-12-06-forex-flytrader-trois-signaux.md), [Laya](../superpowers/plans/2026-12-05-laya-eurusd-replication.md), [audit démo](2026-12-05-audit-hebdomadaire-jev.md) et [replay Explore](../superpowers/plans/2026-12-05-jev-explore-amplitude.md).
- Piste retenue : [protocole et premier lot du réflexe direct](../superpowers/plans/2026-12-06-forex-reflexe-simple-multipaires.md), recalculé à paramètres identiques sur les archives Bid/Ask des études « trois signaux » et « récompense ».
