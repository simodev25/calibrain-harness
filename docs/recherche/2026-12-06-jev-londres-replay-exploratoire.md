# EUR/USD — premier replay Jev des cassures de Londres

**Jev obtient le meilleur score de Brier sur ce lot, mais son avance est trop faible et trop incertaine pour conclure.** Il ne franchit le seuil défini contre aucun des deux témoins. Aucun changement de trading n'est justifié.

## Résultat sur les mêmes 72 cassures

Évaluation exploratoire du **5 janvier au 5 juillet 2026**, 26 semaines londoniennes, 130 jours ouvrés. 72 cassures vérifiées, 58 jours sans cassure, 0 cas inconnu dans ce lot. **37/72** cassures tiennent, c'est-à-dire que le Last clôture toujours du côté de la borne cassée à +60 min ; une réintégration entre-temps n'est pas un échec à elle seule. Les deux témoins ont été reconstruits exclusivement du **4 août au 28 décembre 2025** : 64 cassures sur 21 semaines, 36 tenues, 40 jours sans cassure et un range de nuit inconnu sur 105 jours.

| Prévision | Brier ↓ | Exactitude au seuil ≥50 % | Probabilité moyenne |
|---|---:|---:|---:|
| Jev 1.14 | **0,25061** | 42/72 (58,3 %) | 44,9 % |
| Fréquence historique | 0,25199 | 37/72 (51,4 %) | 56,1 % |
| Règle selon la distance franchie | 0,25456 | 37/72 (51,4 %) | 56,3 % |

| Comparaison (gain = Brier témoin moins Jev) | Gain | Intervalle descriptif 95 % | Semaines gagnées |
|---|---:|---:|---:|
| Jev vs fréquence | +0,00138 | [−0,03083 ; +0,03268] | 13/26 |
| Jev vs distance | +0,00395 | [−0,03127 ; +0,03725] | 15/26 |

Il fallait gagner **≥0,005** en Brier et garder une borne basse positive contre **chacun** des deux témoins. La couverture passe, mais ni la taille ni l'incertitude des gains ne passent. Les deux témoins prédisent « tient » à chaque fois au seuil de 50 %, même si leurs probabilités diffèrent. Jev classe davantage de cas correctement à ce seuil, mais prévoit **44,9 %** de tenues en moyenne alors que **51,4 %** ont tenu. L'exactitude seule ne change pas le verdict de Brier.

## Vérification et limites

- Test **exploratoire** : les issues 2026 avaient déjà été reconstruites dans le cadre des préflights de Londres ; aucun de ces cas n'a servi à ajuster les témoins 2025. Le modèle n'a reçu que les bougies closes jusqu'au signal, une largeur nocturne approximative et le taux de référence. La revue a identifié avant envoi que la première représentation relative était réversible ; la seconde arrondit les écarts en dixièmes du range et sa largeur en pips entiers. Elle est invariante à une translation du prix, sans prétendre interdire tout rapprochement de formes avec des données externes.
- 72 appels du modèle épinglé **typesafe/jev-1.14-20261014**, 72 valides, sans retry ni renvoi. Coût confirmé **1 771 µUSD** (0,001771 USD), 0 incertain. Les 72 cas, les 72 requêtes, les deux allocations du journal et les intervalles ont été reconstruits hors ligne. **784 tests** réussis, dont des cas d'erreur entre partitions et de journal interrompu. Aucun coût, réglage ni Auto-trade modifiés en dehors de ces appels autorisés ; même compte OANDA TMS démo et Jev 1.14 actif, aucun ordre.
- Aucune preuve de rentabilité ou d'exécution. La réservation jusqu'en juin 2027 reste intacte et aucune collecte automatique n'est installée.

[Protocole](../superpowers/specs/2026-12-06-jev-londres-replay-exploratoire-design.md) · [Dossiers figés](../../data/analyses/2026-12-06-jev-londres-replay-exploratoire/panel.json) · [Scores](../../data/analyses/2026-12-06-jev-londres-replay-exploratoire/scores.json) · [Audit hors ligne](../../data/analyses/2026-12-06-jev-londres-replay-exploratoire/audit_london.py).
