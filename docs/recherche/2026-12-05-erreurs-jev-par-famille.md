# Où Jev 1.14 fait le plus d'erreurs — audit M15 par famille

Semaine précédemment auditée, **28 novembre au 4 décembre 2026 inclus (UTC)**, compte OANDA TMS démo vérifié, relevé du 5 décembre à 15:30 UTC. Familles contrôlées dans le catalogue du courtier : Forex, indices, métaux, énergie et crypto. Aucun ordre, nouvel appel Jev ou changement de modèle/configuration. Le résultat des trades est hors mesure.

## Méthode et couverture

4 770 décisions originales M15 de Jev 1.14 (`typesafe/jev-1.14-20261014`), même questionnaire `perp-v2.0`, sans erreur API ni issue de format enregistrée. Hors quatre analyses manuelles, conserver la première décision par symbole puis reprendre seulement après l'échéance de son horizon M1. La sélection ne tient pas compte de l'issue : si une fenêtre ne peut pas être étiquetée, on ne la remplace pas. 436 fenêtres retenues, 251 mesurables, 113 explicitement non étiquetables et 72 sans étiquette malgré maturité. Les fenêtres sont disjointes **au sein de chaque symbole** ; elles peuvent être corrélées entre symboles et partagent une seule semaine de marché.

Comparer les fréquences historiques connues au moment de la décision, la réponse primaire Jev et le Jev avec miroir (probabilités symétrisées, **avant** application de tout poids historique). Les trois bras sont toujours évalués sur les mêmes issues. Brier TP/SL : somme des erreurs quadratiques sur TP, SL et ni l'un ni l'autre, moyenne long/short. Direction = résultat strictement positif à échéance ; amplitude = excursion absolue d'au moins une distance de stop. Une issue ambiguë n'est pas utilisée pour TP/SL ; pour l'amplitude, une égalité rendue incertaine par l'arrondi du journal serait exclue.

## Résultats

Tous les chiffres ci-dessous comparent le **Brier historique → Brier de Jev avec miroir** ; inférieur = meilleur. Le comparateur historique est un témoin de difficulté, pas un autre modèle de trading.

| Famille | Fenêtres notées / retenues | TP/SL | Excès d'erreur TP/SL de Jev | Amplitude | Direction |
|---|---:|---:|---:|---:|---:|
| Indices | 119 / 201 | 0,5022 → 0,6050 | +0,1027 | 0,2565 → 0,2648 | 0,2673 → 0,2635 |
| Métaux | 26 / 36 | 0,5964 → 0,6837 | +0,0872 | 0,2998 → 0,2861 | 0,2515 → 0,2468 |
| Énergie | 31 / 51 | 0,5812 → 0,6186 | +0,0374 | 0,2303 → 0,2187 | 0,2720 → 0,2747 |
| Forex | 65 / 111 | 0,5518 → 0,5847 | +0,0328 | 0,2599 → 0,2404 | 0,2410 → 0,2405 |
| Crypto | 10 / 37 | 0,3367 → 0,3612 | +0,0245 | 0,2285 → 0,2475 | 0,2612 → 0,2651 |

- **Plus gros écart TP/SL par rapport au témoin : indices**, devant les métaux. Les métaux ont le score Jev TP/SL absolu le plus élevé, sur l'or et l'argent seulement. Même avec le même poids pour chaque indice, la pénalité de Jev reste +0,1031 ; sans FR40, DE30 et GB100, elle reste +0,0495 sur 82 fenêtres. Le miroir réduit un peu l'erreur par rapport au Jev primaire, mais ne rattrape pas le témoin.
- **Erreur caractéristique sur les indices :** Jev donne 52,0 % à « ni TP ni SL », observé dans 68,9 % des scénarios ; il donne 37,0 % à « SL d'abord », observé dans 23,9 %. Ce sont les issues de prix théoriques à horizon fixé, pas des exécutions. Plus gros excès d'erreur parmi les symboles ayant au moins six fenêtres : FR40 +0,3518 (10), DE30 +0,1769 (14), GB100 +0,1669 (13). EURUSD +0,1067 (11) et WTI +0,1017 (13) sont également en retrait sur TP/SL. Le Forex agrégé change de signe en donnant le même poids à chaque symbole ; ne pas assimiler EURUSD à toutes les paires.
- **Autres questions :** amplitude en retrait sur indices (+0,0083), mieux sur Forex (−0,0195) et énergie (−0,0115) que le témoin. Le sens à échéance ne montre que de petits écarts de Brier entre familles. Le gain d'amplitude ne signifie pas qu'un meilleur sens ou TP/SL a été prévu.
- **Crypto non classable avec confiance.** Seulement 10/37 fenêtres avec issue et trois symboles représentés ; en écartant le week-end, il n'en reste que deux notées. Son Brier TP/SL absolu le plus bas reflète aussi une tâche et une distribution d'issues différentes, pas une preuve que Jev est meilleur sur crypto.

**Décision de recherche :** si un futur audit doit être priorisé, regarder les erreurs TP/SL sur indices et métaux, puis les ventiler par horizon et classe `ni TP ni SL`. Garder Jev 1.14 comme seul modèle ; ne pas modifier des poids ni lancer de nouveaux backtests multi-actifs sur cette seule semaine. Pour EURUSD M15, la question d'amplitude reste distincte des mauvaises probabilités TP/SL.

[Scores et contrôles de sensibilité](../../data/analyses/2026-12-05-jev-erreurs-par-famille/scores.json) · [436 fenêtres et scores appariés](../../data/analyses/2026-12-05-jev-erreurs-par-famille/fenetres-retenues.csv). Recalcul indépendant en arithmétique décimale sur les 251 issues TP/SL : accord avec le CSV et les moyennes par famille.
