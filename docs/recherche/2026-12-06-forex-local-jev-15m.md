# EUR/USD +15 minutes — pilote filtre local et direction Jev

**Jev ne justifie pas d'appels supplémentaires pour le sens à 15 min.** Après le même filtre local, ses probabilités directionnelles font légèrement mieux que le sens du modèle local mais restent derrière une fréquence horaire simple. Aucun des deux gains n'est démontré selon le critère prédéfini.

## Protocole et résultats

Sur les 1 300 fenêtres exploitables déjà utilisées pour le test local (12 octobre–6 décembre 2026 inclus), 357 passent le seuil fixé sur la seule validation : `P(achat ou vente net positif) ≥ 0,288138`. On retient 12 créneaux étalés par semaine sans tenir compte du sens ou de l'issue, 96 au total sur huit semaines. 58 cas n'ont aucun sens net positif ; **38** en ont un (19 achats, 19 ventes). Ce replay est exploratoire, pas un lot inédit ni un test d'exécution.

Les trois bras gardent la même probabilité de mouvement exploitable. Ils ne diffèrent que dans la répartition entre achat et vente. Le comparateur simple est la fréquence horaire de l'achat parmi les cas ayant un côté net positif, estimée uniquement en entraînement et lissée vers la fréquence globale. Jev voit le contexte antérieur sans date absolue, prix absolu ou issue. Sa question est conditionnelle au fait qu'un seul côté couvre les coûts à l'échéance.

| Choix du sens | Brier directionnel ↓ (38 cas) | Exactitude directionnelle | Brier 3 classes ↓ (96 cas, descriptif) |
|---|---:|---:|---:|
| Fréquence horaire simple | **0,25316** | 17/38 (44,7 %) | **0,55644** |
| Jev après le filtre local | 0,26070 | **19/38 (50,0 %)** | 0,55825 |
| Modèle local seul | 0,26477 | 18/38 (47,4 %) | 0,56068 |

| Comparaison sur le sens | Gain Brier (témoin − Jev) | IC descriptif 95 %, blocs hebdomadaires |
|---|---:|---:|
| Jev contre le sens local | +0,00407 | [−0,02369 ; +0,02470] |
| Jev contre la fréquence horaire | −0,00754 | [−0,02533 ; +0,00794] |

La couverture et la conformité du pilote passent. Pour justifier de nouveaux appels, il fallait un gain **≥0,005**, borne basse positive, face aux **deux** témoins. Le 50 % de bonnes directions n'est pas un avantage confirmé et ne prouve rien sur les gains de trading. Ce test isole le sens dans une sélection déjà filtrée ; il ne revalide pas le filtre lui-même, ne teste pas de seuil d'entrée, et ne mesure ni exécution ni P&L.

**Décision :** ne pas relancer de dépenses Jev pour cette combinaison et garder le filtre local comme piste de recherche. Si on le reprend, vérifier sa capacité à détecter un mouvement net sur un autre lot, sans lui attribuer une direction qu'il ne montre pas.

## Coût et vérification

**96/96 appels valides**, unique passe, Jev `typesafe/jev-1.14-20261014` et fournisseur TypeSafe vérifiés sur chaque réponse. Coût confirmé **2 520 µUSD = 0,002520 USD**, sans coût incertain ; réserve autorisée 1 057 056 µUSD. Les gardes de coût, d'identité et d'état du terminal ont été renforcées avant l'envoi après revue. Le modèle local, le seuil, les dossiers et les labels n'ont pas été retouchés. Même démo OANDA TMS, Jev 1.14 et Auto-trade avant et après. Aucun ordre ni réglage modifié. Audit indépendant des 96 réservations, labels, deux Brier et intervalles ; **793 tests Python réussis**.

Vérifier sans API depuis la racine : `PYTHONPATH=. .venv/bin/python data/analyses/2026-12-06-forex-local-jev-15m/audit_hybrid.py final`.

[Protocole](../superpowers/specs/2026-12-06-forex-local-jev-15m-design.md) · [Panneau](../../data/analyses/2026-12-06-forex-local-jev-15m/panel.json) · [Scores](../../data/analyses/2026-12-06-forex-local-jev-15m/scores.json) · [Audit](../../data/analyses/2026-12-06-forex-local-jev-15m/audit_hybrid.py).
