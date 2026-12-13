# EURUSD.pro M15 : test Explore/EV et test d'amplitude

**Objectif.** Évaluer séparément une règle de sélection des trades et la valeur ajoutée de Jev 1.14 pour une probabilité de mouvement. Rapport d'expérience, pas changement logiciel ou live. MT5 démo, archives en lecture seule, pas d'archive économique, pas de retouche après lecture des scores. Les fenêtres des autres protocoles 0/10 restent réservées.

## Test A — Filtrer les entrées Explore

- [x] Reproduire les deux bras stockés par le moteur `mt5-replay-v2` — Explore original et Explore si EV nette strictement positive — sur le run intégral du 2 au 20 novembre (1 433 réponses), puis sur le second run intégral de référence du 27 novembre au 3 décembre (480 décisions prévues). Exclure les runs arrêtés, Laya, les autres instruments et les setups en compte démo réel. Les périodes ne se chevauchent pas ; elles ont toutefois été inspectées dans d'autres travaux, ce n'est pas une validation prospective.
- [x] Vérifier ordre des candidats, identité du modèle, version de questions et calendrier désactivé uniquement en simulation, réponses et données figées, résultats re-calculés conformes aux résumés. Chaque bras garde son propre verrou d'occupation du symbole ; ne pas prétendre simuler l'ensemble du portefeuille multi-actifs. Aucun nouvel appel. Rapporter décisions/chiffres par semaine et par run : signaux, fills, sorties chiffrées/inconnues, R net mesuré, drawdown, comparaison des instants communs et re-sélection. Ne pas imputer les sorties. Qualifier explicitement la convention M1 du simulateur historique (approximation Bid/spread alors que cet instrument publie des bougies Last), et ne pas inférer un prix exécutable précis ni conclure à une rentabilité.

## Test B — Jev prédit-il l'amplitude ?

- [x] Réplication descriptive sans frais sur les 57 fenêtres miroir déjà examinées et les 1 433 réponses de novembre sans miroir. Dans le flux dense, choisir une fenêtre chronologiquement, puis attendre sa maturité avant d'en choisir une autre ; ne pas choisir sur la base de l'issue ou refixer le poids. Le second replay est aussi rapporté séparément à titre descriptif.
- [x] Nouveau lot rétrospectif : les sept UTC semaines 2026-07-13 à 2026-08-31 exclu, antérieures aux cohortes Jev examinées pour l'amplitude et aux dates d'entraînement Laya. Reconstruire en lecture seule le `Last` M1 de `EURUSD.pro` à partir des ticks `COPY_TICKS_ALL` sur le même serveur démo. Geler le fichier et le hash, contrôler les prix OHLC sur les M5 natives, sans concaténer de prix entre minutes manquantes. Garder les M15/H1/H4 natives comme contexte fermé. Si l'archive est insuffisante, rapporter le blocage plutôt que de relâcher la couverture.
- [x] Réutiliser le profil de référence EURUSD et la question `big_move` originale (même distance de stop et horizon par décision). Aligner la jauge sur `Last` : `last_price` = clôture native Last ; référence historique = champ `moved_at_least_one_stop_either_way` des mêmes bougies M15, arrivé à maturité avant décision ; résolution de l'issue = Last M1 complet. À l'entrée, n'utiliser que la barre M15 close, son écart bid–ask enregistré comme coût indicatif, et les barres passées. Prédiction sans calendrier ; pas d'exécution dans ce test. Choisir les fenêtres avec historique suffisant, couverture M1 sur tout l'horizon et maturité dans la même semaine, par maturité la plus proche (puis départ le plus tôt), deux par jour et six par semaine au maximum ; exclure les chevauchements. Aucun choix à partir d'un résultat observé. Vérifier et geler les entrées avant tout appel. Minimum 30 fenêtres réparties sur au moins cinq semaines.
- [x] Une paire originale/miroir par fenêtre, au plus 42 paires et 924 924 µUSD confirmés + réservés à 11 011 µUSD par tentative ; pas de retry. Comparaison primaire prédéfinie : **100 % du Jev symétrisé** vs **100 % de la fréquence historique**. Secondaires prédéfinies : Jev original seul et 50/50 historique–Jev miroir. Agréger sur exactement les mêmes paires, avec Brier binaire, gain par semaine, couverture, intervalle descriptif à 90 % ré-échantillonné par semaine. Ne pas modifier un poids TP/SL ni activer un filtre. Une amélioration exploratoire n'est crédible sur ce lot que si ≥30 paires, ≥5 semaines et intervalle entièrement positif ; un seul lot historique ne justifie aucun déploiement.

Artefacts locaux (nouveau dossier) : `data/analyses/2026-12-05-jev-explore-amplitude/`.

### Journal de vérification

- Ruling: l'archive de prévision Last ne certifie pas Bid/Ask. Le premier import a bloqué sur une cotation de réouverture sans bid/ask (0/0) mais avec un Last fini. Le second import comptabilise ces ticks séparément et ne conserve l'OHLC Last que dans des groupes qui égalent les M5 natives. Les sept ticks concernés ne sont jamais utilisés comme prix exécutables. L'archive partielle du premier essai est conservée séparément.
- [x] Les 7 semaines sont importées et contrôlées : 7 568 163 ticks, 50 141 minutes Last vérifiées ; 10 045/10 045 OHLC M5 concordent au pas courtier. SHA-256 `24ea25f6ee5158adae66ba3efd586a7903e9836cc06419820e83ed0f42efd69d`.
- [x] Suite Python : 769 tests réussis (dont 16 tests ciblés de replay, exécution et amplitude, également relancés seuls). Le scoreur apparié a reproduit le cas binaire Brier 0,25 contre 0,0625, gain 0,1875, et sept semaines au gain identique donnant un intervalle ponctuel. Vérification séparée des questions inchangées sous miroir et de l'agrégation des probabilités.
- [x] Le replay offline reproduit exactement les 1 913 décisions, les deux bras de stratégie et les résumés stockés dans leurs archives. Les mêmes entrées ne sont pas toujours reprises : les fenêtres originales / EV seules / communes sont documentées dans `cached-results.json`.
- [x] Validation du budget par essai local sans fournisseur : doublon d'ordinal refusé, réservation conservée pour un appel indéterminé, plafond d'essais strict. La réponse API doit confirmer l'identifiant résolu `typesafe/jev-1.14-20261014`, le même que dans les journaux de référence ; sinon le run s'arrête.
- [x] Lot B figé avant requêtes : 37 fenêtres sur 7 semaines (6/5/6/6/6/5/3) ; SHA-256 `fc66ee30a5e9c9f66f62feca924018d6446359e50e8e860cdbb93cab2f2ab69e`. Plafond réduit à 74 tentatives et 814 814 µUSD pour ce lot. Le premier pré-calcul a dépassé l'enveloppe shell à 120 s et n'avait ni gelé le plan ni envoyé d'appel ; même sélection relancée avec seulement une durée plus longue.
- [x] Contrôle de gel : 37 chemins exhaustifs et disjoints, échéances de 240 à 1 380 minutes (médiane 735), fréquence historique et seuil identiques sur les deux requêtes. Le critère de couverture favorise les horizons intra-session sans interruption ; la portée ne s'étend pas automatiquement aux nuits ni aux week-ends. Réponse à l'amplitude évaluée à part, sans règle de direction ou de position.

### Test A : chiffres connus, hors sorties indéterminées

| Période UTC | Fills Explore / EV+ | Sorties inconnues | Net connu Explore / EV+ | Drawdown mesuré Explore / EV+ |
|---|---:|---:|---:|---:|
| 2–20 novembre | 31 / 14 | 6 / 4 | −0,428 R / −1,443 R | 5,318 R / 3,654 R |
| 27 novembre–3 décembre | 10 / 3 | 5 / 2 | −2,664 R / −1,218 R | 2,664 R / 1,218 R |

Même manifeste dans les deux runs. Le filtre sélectionne deux nouveaux fills dans chacun ; ce n'est pas un sous-ensemble (12 et 1 fills communs). Le recul sur trajectoire connue baisse, mais le P&L connu change en sens opposé d'une période à l'autre. Les sorties inconnues et l'approximation M1 du simulateur interdisent un verdict de supériorité ou de profitabilité. Les absences d'entrée ne sont pas comptées comme des gains, et aucun R n'est attribué à un fill sans sortie.

Localisation de chacun des 17 premiers trous (occurrences par bras) dans `unknown-exits.json` : **15** sont la même structure de rupture, 21:59 à 22:05 UTC sur différents jours. Deux sont d'autres trous, de 1 et 3 minutes. Ce constat guide un futur contrôle par ticks exécutables, mais ne démontre pas qu'un stop ou un objectif aurait été touché ; les sorties restent inconnues.

Sondage MT5 en lecture seule : pour les deux trous irréguliers et une occurrence du trou de 21:59, le courtier renvoie des cotations aux frontières mais aucune cotation Bid/Ask dans les intervalles. Cela ne rend pas le chemin reconstructible via des bougies artificielles ; une simulation future pourra distinguer l'absence de cotation vérifiée et la source manquante, avec une règle explicite pour la première cotation au retour.

Victoires sur les clôtures connues : 12/25 et 5/10 (2–20 novembre), puis 1/5 et 0/1 (27 novembre–3 décembre). R net moyen des seules clôtures connues : −0,0171 et −0,1443, puis −0,5328 et −1,2179. Le filtre ne démontre donc pas ici de meilleure qualité par trade. Sur le premier run, le brut simulé était positif dans les deux bras (+4,8424 et +0,7800 R), mais inférieur aux coûts simulés (5,2699 et 2,2235 R). Sur le second, le brut était déjà négatif dans les deux bras.

### Test B : contrôle sur archives déjà examinées

- Novembre 2–20, sans miroir : 18/34 fenêtres sélectionnées hors chevauchement ont une issue. Brier 0,2421 historique, 0,2294 Jev seul, 0,2347 pour le mélange 50/50 ; 2/3 semaines dans le bon sens.
- Novembre 27–décembre 3, sans miroir : 3/11 seulement ; 0,1751 historique et 0,2003 Jev seul. Lot trop petit.
- Ancien lot de 57 : historique 0,2420 / mélange 50/50 Jev miroir 0,2397 ; 5/10 semaines, intervalle de gain à 90 % [−0,0077, +0,0130]. Ne pas mettre ces lots en commun : dates, miroir, et base de prix peuvent différer.

### Test B : résultat sur le nouveau lot juillet–août

37 fenêtres notées sur 37 ; 12 franchissements (32,43 %), 25 non. 74 réponses valides, aucune tentative indéterminée ; 12 590 µUSD confirmés ($0,012590), sur 814 814 µUSD de plafond. Modèle et Auto-trade inchangés au contrôle de fin.

| Prévision | Brier | Probabilité moyenne | Semaines devant l'historique | Gain Brier sur l'historique, intervalle descriptif à 90 % |
|---|---:|---:|---:|---:|
| Fréquences historiques | 0,2666 | 34,40 % | — | — |
| Jev symétrisé seul (primaire) | 0,2925 | 61,53 % | 2/7 | −0,0259 [−0,1026 ; +0,0641] |
| Jev original seul | 0,2947 | 61,51 % | 2/7 | −0,0281 [−0,1066 ; +0,0634] |
| 50 % historique, 50 % Jev symétrisé | 0,2547 | 47,97 % | 4/7 | +0,0119 [−0,0320 ; +0,0609] |

**Conclusion.** Explore avec EV positive a réduit les entrées et le drawdown des seules sorties connues, sans gain de P&L reproductible. Jev seul ne bat pas les fréquences pour l'amplitude ; le 50/50 est une piste incertaine, pas un filtre validé. La différence principale est la surestimation du taux de mouvement de Jev brut, malgré son ancrage aux fréquences. Aucun changement live. Pour une suite, garder Jev amplitude en mesure seule et tester une formulation/correction entraînée ailleurs, contre le même témoin, sans choisir le coefficient sur ce lot ; pour l'exécution, travailler sur la couverture Bid/Ask et les réouvertures avant de conclure sur la performance de la règle.
