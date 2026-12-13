# EURUSD.pro M15 — référence contextuelle pour l'amplitude et apport de Jev

**But.** Test de prévisions exclusivement. Construire une référence qui varie avec la volatilité et les séances traversées, puis déterminer si Jev 1.14 améliore cette référence sans toucher à la politique, au filtre Explore, au TP/SL ni au live. Pas de calendrier archivé. Ne pas refaire la correction fixe rejetée ni chercher un meilleur poids sur ce nouveau lot.

## Protocole figé avant résultats

- [x] Troisième période réservée : **30 mars 2026 00:00 au 11 mai 2026 00:00 UTC, fin exclue**. Six semaines UTC antérieures aux deux lots de mai–juin et juillet–août. Aucun horizon ne peut toucher un autre lot. Test rétrospectif séparé, pas une validation prospective. Prévoir les mêmes questions et le même profil de référence ; départ sur le close `Last` M15, franchissement d'une distance de stop dans l'un ou l'autre sens avant échéance à partir de chemins `Last` M1 reconstruits des ticks du même courtier. Contrôler OHLC M5, ne pas inventer des minutes ni des prix exécutables. Échantillonnage par maturité la plus proche, au plus six par semaine et deux par jour, horizons disjoints et couverts ; seuil de 30 fenêtres et cinq semaines avant tout appel.
- [x] Référence contextuelle : reprendre les départs du calcul de fréquence actuel (jusqu'à 600, même stop et même horizon, parcours M15 terminé et contigu), et vérifier la reproduction de sa fréquence arrondie. Pour chaque départ historique, calculer la RMS des **16 rendements log M15 clôturés** (16 pas contigus) et les fractions du futur horizon dans quatre états de séance connus à l'avance : Londres et New York ouvertes 08:00–17:00 dans leur heure locale, chacune seule, les deux ou aucune. La proximité vaut `exp(-0.5 * (log(rv_i/rv_t)/log(1.5))² - 0.5 * (L1(fractions_i,fractions_t)/0.5)²)`. Utiliser la moyenne des issues pondérées, ramenée vers la fréquence historique par une force de 30 observations pondérées. Si la volatilité actuelle est inconnue ou qu'aucun analogue n'est utilisable, rester à la fréquence initiale. Paramètres déterminés avant toute lecture des résultats du troisième lot, pas de fit global sur ses observations. Seules des issues historiques arrivées avant la décision peuvent contribuer.
- [x] Nouveau fichier verrouillé : référence contextuelle, provenance, dates, paramètres et hash sur chacun des mêmes instants retenus. Utiliser le runner Jev original/miroir déjà vérifié, dans un nouveau journal, **72 appels ou 792 792 µUSD maximum**, sans retry, version résolue vérifiée. Garder le dossier Jev identique au protocole précédent pour isoler le changement de référence ; ne pas lui fournir les issues futures ni remplacer sa fréquence historique par la nouvelle dans le prompt.
- [x] Critère primaire : gain Brier du **50/50 contexte + Jev miroir brut** contre le **contexte seul**. Comparaisons préétablies : historique seul, historique + Jev (50/50 déjà testé), contexte seul, contexte + Jev (50/50) et contexte + constante (50/50, constante égale à la moyenne brute Jev de juillet–août, 0,6152702702702703, sans modulation). Mesurer aussi contexte contre historique et nouveau mélange contre ancien mélange. Incertitude descriptive à 90 % par blocs hebdomadaires. Ne conclure à un apport démontré que si le gain primaire est entièrement positif, sans dégradation face à l'historique seul ; examiner le témoin constant sans en faire un poids réglable. Une amélioration de la référence seule n'est pas attribuée à Jev.

**Exécution.** Analyse locale isolée, pas de changement produit. Réutiliser l'import, la sélection, le runner et le calcul Brier des essais précédents. Vérifier le filtrage temporel avec une série synthétique, la volatilité contiguë, la séparation originale/miroir, le budget réservé et les scores indépendamment. Écrire ici les résultats, limites, coût et décision de recherche. Artefacts : `data/analyses/2026-12-05-jev-amplitude-contextuelle/` (nouveau dossier).

Deux diagnostics rétrospectifs sans coût : appliquer la même recette figée aux paires de mai–juin et juillet–août, sans en tirer de paramètre ni les joindre au test primaire. C'est une vérification de stabilité sur des lots déjà examinés ; le témoin constant est construit à partir de juillet–août, donc sa mesure sur ce lot n'est pas hors échantillon. Les heures de séance sont des repères de volatilité, pas une règle de négociabilité ; les poids des anciens départs ne sont pas un nombre de fenêtres indépendantes.

Import du troisième lot : **43 004 minutes Last** et **8 610 / 8 610** groupes OHLC M5 concordants. SHA-256 `9cdd6d57c5a897387c8cf0d3bd8c86c3df096907c11b872ea839534b131a2e71`. Six ticks sans Bid/Ask valides n'autorisent aucune hypothèse d'exécution. Les dates sont absentes des journaux principaux de décisions Jev et de replays EURUSD M15. Les sept tests synthétiques couvrent les 16 rendements, les trous, les frontières de séances et les changements d'heure, le retrait vers le témoin, l'alignement des fréquences et l'exclusion du futur.

**Diagnostics secondaires, sans appel :**

| Lot déjà examiné | Historique | Historique + Jev | Contexte | Contexte + Jev | Contexte + constante |
|---|---:|---:|---:|---:|---:|
| Juillet–août (37) | 0,26660 | 0,25475 | 0,25019 | 0,24367 | 0,24783 |
| Mai–juin (42) | 0,28470 | 0,26384 | 0,29342 | 0,26687 | 0,26532 |

Le contexte sans Jev ne gagne pas sur les deux lots. L'ajout de Jev bat le contexte au point estimé, mais sur mai–juin la constante le bat à son tour : remonter une moyenne n'est pas la même chose que mieux classer les fenêtres. Aucun seuil ni poids n'est modifié à la lumière de ces diagnostics. **776 tests passés** (suite Python du projet + 7 vérifications contextuelles).

Sélection gelée **36 fenêtres, 6 par semaine**, et référence calculée avant lancement du fournisseur. SHA-256 des entrées `b69d2c0e35e29eb7799b5ee52c9b72ca06cf7e5794740d77417157d3b1d72266` ; SHA-256 du contexte `ded47c19eea286cfcaa68632b4ed17690bc7d3e056fbf3f38e046c5552130638`. Six retours à l'historique faute de 16 rendements clôturés contigus. L'archive contient 8 940 019 ticks ; ce sont les prix Last seuls, pas des prix d'exécution.

## Résultat sur le troisième lot

**36/36 fenêtres notées, 12 mouvements (33,3 %).** Les scores ont été reproduits indépendamment par semaine et au total. Brier plus bas = meilleur.

| Prévision | Brier | Moyenne prédite |
|---|---:|---:|
| Historique seul | 0,242125 | 44,69 % |
| Historique + Jev miroir (50/50) | 0,273101 | 53,79 % |
| Contexte seul | **0,234983** | 45,05 % |
| Contexte + Jev miroir (50/50) | 0,266983 | 53,97 % |
| Contexte + constante (50/50) | 0,254147 | 53,29 % |

- **Jev vs contexte (primaire)** : gain −0,03200, intervalle descriptif à 90 % [−0,06250 ; −0,00141] ; 3/6 semaines dans le bon sens, mais pertes plus fortes que les gains. Le bras Jev ne remplit pas le critère.
- **Contexte vs historique** : gain +0,00714, [−0,03598 ; +0,04691] et 3/6 semaines ; meilleur sur ce lot mais pas de supériorité robuste. La recette ne gagne pas sur chacun des anciens lots.
- **Jev vs constante** : gain −0,01284, [−0,01957 ; −0,00574] et 1/6. Même un relèvement constant des probabilités, lui-même moins bon que le contexte seul, fait mieux que la variation fenêtre par fenêtre introduite par les réponses Jev. La probabilité Jev symétrisée brute vaut 62,89 % en moyenne, contre 33,33 % de mouvements observés.

**Décision.** Ne pas ajouter Jev à cette référence ni déployer le contexte seul. Garder les fréquences historiques comme témoin et arrêter la recherche de poids pour la formulation `big_move` actuelle. Une expérience distincte serait de changer l'information que Jev reçoit ou de décomposer la question, à comparer sur un autre lot à un témoin statistique inchangé. Pas de modification de produit ni d'exécution. **72/72** appels valides, **0,012208 USD** confirmés, aucun coût incertain ; compte démo, modèle et Auto-trade inchangés. Les résultats par semaine, les deux diagnostics et la vérification indépendante sont dans le dossier d'artefacts.
