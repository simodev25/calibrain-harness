# Forex maison v2 — le câblage FlyWire aide-t-il ?

**Question.** Estimer, après une clôture M15, la probabilité qu'EUR/USD (« Last » MT5) soit strictement plus haut 60 minutes plus tard. Il ne s'agit pas de simuler la mouche ni d'évaluer des transactions.

**Comparaison.** Le réservoir utilise 500 neurones et des arêtes signées dérivés de FlyWire. Le câblage reste fixe ; seule la couche de sortie est entraînée sur les prix. Le témoin mélangé conserve le nombre d'arêtes entrantes et sortantes de chaque neurone et ses poids signés sortants. Les entrées sont les mêmes par graine. Les deux réseaux emploient la même mise à l'échelle par somme absolue entrante ; les différences mesurées portent sur ce sous-graphe et cette normalisation, pas sur tout le connectome. Un réseau sans récurrence, deux versions de la v1, les arbres et deux références historiques complètent la comparaison.

**Provenance.** Données FlyWire Consortium, *FlyWire Whole-brain Connectome Connectivity Data* v783, [Zenodo](https://doi.org/10.5281/zenodo.10676866), CC BY 4.0 pour cette archive. Sous-graphe [top500](https://github.com/kwwaleszczynski-del/fly-connectome-forecast/tree/main/connectome) préparé par le projet `fly-connectome-forecast` sous la même licence. Pas de code distant exécuté. Voir [attribution et transformations](../../data/analyses/2026-12-06-forex-flywire-v2/source-README.md), [article Dorkenwald et al.](https://doi.org/10.1038/s41586-024-07558-y), [plan figé](../superpowers/plans/2026-12-06-forex-flywire-v2.md).

**Portée.** Test de direction hors échantillon de l'apprentissage, sur des dates différentes du test v1 déjà publié ; ces archives de prix avaient servi à d'autres tâches d'évaluation. Aucune conclusion directe sur des ordres exécutables, le P&L, ni sur d'autres instruments.

## Résultat

**Le câblage FlyWire n'a pas amélioré la prévision.** Entraînement sur 4 098 fenêtres ; modèles figés avant lecture du lot final. Test sur **1 030 fenêtres sans chevauchement en 11 semaines**, du 7 septembre au 22 novembre 2026 inclus. La hausse se produit sur 45,73 % des fenêtres.

| Prévision | Brier ↓ | Direction correcte |
|---|---:|---:|
| Fréquence récente par bloc horaire | **0,24830** | 54,27 % |
| v1 réentraînée sur le lot commun | 0,24861 | **54,37 %** |
| Fréquence historique globale | 0,24881 | 54,27 % |
| v1 archivée | 0,24897 | 50,39 % |
| Petits arbres | 0,24923 | 52,43 % |
| Réservoir mélangé | 0,24996 | 50,00 % |
| Sans récurrence | 0,24999 | 50,10 % |
| Réservoir FlyWire | 0,25013 | 50,68 % |

Gain de Brier de FlyWire face au câblage mélangé : **−0,00017**, intervalle apparié à 95 % **[−0,00051 ; +0,00013]**, cinq semaines sur onze et une graine sur cinq en faveur de FlyWire. Le modèle a aussi perdu contre les arbres au point estimé et contre la fréquence récente par bloc horaire, dont l'écart reste défavorable sur tout l'intervalle à 95 % (**−0,00183**, [−0,00317 ; −0,00037]). Chaque mélange remplace environ 94 % des 6 981 arêtes, en conservant les degrés entrants et sortants. L’absence de différence claire par rapport au témoin remanié ne prouve pas l’équivalence d’autres architectures.

**Décision : ne pas retenir FlyWire pour cette prévision.** L’étude n’a passé aucun des quatre seuils fixés. Ni Jev ni les réglages live ne sont modifiés ; aucune requête de modèle payante. Les 1 030 issues, moyennes par graine, scores et intervalles ont été revérifiés en lecture seule. La suite produit compte 773 tests réussis, et les deux tests spécifiques du réservoir passent dans l’environnement de recherche isolé.

[Scores détaillés](../../data/analyses/2026-12-06-forex-flywire-v2/scores.json) · [Prédictions datées](../../data/analyses/2026-12-06-forex-flywire-v2/predictions.csv).
