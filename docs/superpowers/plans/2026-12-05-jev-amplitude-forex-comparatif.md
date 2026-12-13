# Jev 1.14 — comparatif d'amplitude sur EUR/USD, USD/CAD et CAD/CHF M15

**But.** Trouver sur quelles paires Jev prévoit le mieux un déplacement d'au moins une distance de stop, et vérifier si la fiche « niveaux + volatilité » l'améliore. Étude de probabilités uniquement : pas de sens d'entrée, de TP/SL, de résultat en euros, d'ordre, ni de modification live. Jev 1.14 est le seul modèle ; les fréquences/calculs historiques servent de témoins. Pas de calendrier économique archivé.

- [x] **Geler la période avant import : 3 novembre 2025 inclus – 22 décembre 2025 exclu (UTC)**. Sept semaines complètes antérieures aux expériences Jev existantes. Trois symboles exacts : `EURUSD.pro`, `USDCAD.pro`, `CADCHF.pro`, compte OANDA TMS démo vérifié. Charger le contexte natif avec la même chauffe et reconstruire les M1 à partir du prix officiel du graphique du symbole, `Last` ou `Bid` selon ses propriétés. Valider chaque groupe M5 contre l'OHLC natif ; écarter les minutes non confirmées. Ne pas traiter les chemins comme des cotations d'exécution. Même profil EURUSD de décision appliqué aux trois paires, dont le stop et l'horizon sont calculés depuis leur propre volatilité et spread connus avant décision. Pas de réglage par paire après lecture.
- [x] **Sélection appariée sans regarder les issues.** Pour chaque paire : maturité la plus proche, horizons complets non chevauchants, au plus deux départs par jour et cinq par semaine, matures avant la fin de la semaine. Seuil de 30 fenêtres et cinq semaines par paire avant appels ; si une paire ne passe pas, pas d'appel sur cette paire et pas de remplacement. Geler les sept questions (dont `big_move` oui/non), le dossier A standard et V = A avec le seul bloc « niveaux + volatilité » de l'ablation, la fréquence historique propre à la paire et la référence contextuelle non-IA. Pas de miroir, analogues ajoutés au prompt ou nouvelle formulation. Les variantes sont scorées sur la même issue binaire. Une route Jev résolue `typesafe/jev-1.14-20261014`, sans nouvel essai après erreur ; deux requêtes par fenêtre avec alternance de l'ordre ; 210 tentatives au maximum et **1 USD** confirmé + réservé pour toute l'étude ; 11 011 µUSD max par tentative.
- [x] **Rapport.** Comparer Brier de Jev standard, Jev V, historique propre à chaque paire et contexte seul. Paires séparées d'abord ; global à poids égal par paire et bootstrap de blocs de semaines synchronisés entre paires (≥5 semaines communes et ≥30 paires de réponses par symbole pour un verdict global). Rapporter aussi la couverture, le taux réalisé et les probabilités moyennes. Classement descriptif par Brier absolu et amélioration face à son propre témoin : « meilleur score » et « meilleur apport » ne sont pas synonymes. Précondition à tout gain déclaré : au moins 30 fenêtres sur cinq semaines et intervalle descriptif à 90 % entièrement positif pour V face à A et à son historique. Si les résultats sont mixtes, ne rien promouvoir ni rerégler.

Entrées, digests, journal et résultats isolés dans `data/analyses/2026-12-05-jev-amplitude-forex-comparatif/`. Les anciens artefacts restent en lecture seule. Vérifier prix exacts, chronologie, comparabilité des deux requêtes et scores par calcul indépendant.

### Préparation : archives vérifiées

Les trois symboles sont classés FX et utilisent tous **Last**. Compte OANDA TMS démo, Jev 1.14 et Auto-trade inchangés entre contrôles. Aucun run EURUSD/USDCAD/CADCHF M15 des journaux principaux ne chevauche les dates réservées ; les premières décisions Jev démo sur ces paires sont en novembre **2026**, un an après ce lot.

| Paire | Groupes M5 conformes / natifs | Minutes Last retenues |
|---|---:|---:|
| EUR/USD | 10 045 / 10 045 | 50 176 |
| USD/CAD | 10 045 / 10 045 | 50 180 |
| CAD/CHF | 10 008 / 10 008 | 49 821 |

Digests de provenance dans `archive-lock.json`. Sept ticks par paire sans Bid/Ask exploitable ; aucun prix d'exécution n'est reconstruit. Les quatre tests synthétiques couvrent la sélection avant frontière de semaine, la limite par jour, l'appariement A/V et l'ordre alterné, le seuil inclusif et les trous M1, la moyenne à poids égal par symbole et son intervalle de blocs synchronisés. Ils échouent avant présence du module puis passent.

**799 tests réussis.** Vérification locale des réservations : 90 tentatives sans coût confirmé réservent 990 990 µUSD, la 91e est refusée par le plafond de 1 USD, ainsi que tout doublon d'ordinal. Le runner vérifie les trois portées de compte avant appel et ne relance aucune requête incertaine.

Contrôles supplémentaires : A et V reconstruits sont exactement les mêmes sur 33/33 dossiers EURUSD de l'ablation précédente, sans réutiliser ses fenêtres de score pour ce lot. Quatre semaines communes donnent un résultat descriptif sans intervalle global, et un lot vide ne produit aucun score.

**Gel avant requête :** 102 fenêtres, 204 requêtes maximales, SHA-256 `e40af241d83aa4e99927f1c595a3365b8ebd09af8dd5192cb1b649a19c2472aa`. EUR/USD : 35 ; USD/CAD : 32 ; CAD/CHF : 35. Toutes les paires sont présentes dans les sept blocs hebdomadaires. Les deux requêtes d'une fenêtre sont toujours adjacentes et le premier bras alterne par symbole.

Vérification du gel : symbole correct dans chaque état et exactement la fiche « niveaux + volatilité » comme différence A/V. « M15 » est la cadence ; les horizons médians sont **13 h 30** sur EUR/USD, **17 h 30** sur USD/CAD et **9 h** sur CAD/CHF. Seuils médians : 22,9 / 22,9 / 24,2 points de base. Le profil est commun mais les niveaux et horizons ne sont pas identiques, d'où la nécessité de juger Jev contre le témoin propre à chaque paire plutôt que sur un classement brut seul.

La volatilité réalisée sur 16 rendements est indisponible sur sept fenêtres de chacune des paires ; elle reste `null`, et le témoin contextuel y revient à la fréquence historique. Ces fenêtres restent admissibles car la trajectoire future de référence et l'horizon demandé sont complets. Les résultats ne couvrent ni les indices ni la crypto.

Le ré-échantillonnage utilise les mêmes semaines pour les trois paires afin de ne pas compter les chocs partagés comme indépendants. C'est un intervalle descriptif sur seulement sept blocs historiques, sans extrapolation à tout le Forex. Les départs sont sélectionnés séparément par paire ; les semaines communes ne signifient pas que les départs ou seuils coïncident. Le comparatif A/V, lui, est strictement apparié à l'intérieur de chaque paire.

La vérification hors ligne se relance depuis la racine :

```sh
PYTHONPATH=. .venv/bin/python data/analyses/2026-12-05-jev-amplitude-forex-comparatif/verify_study.py
```

Elle n'ouvre pas de connexion au fournisseur et ne renvoie aucun dossier Jev.

### Résultats — 102 / 102 fenêtres évaluées

Un Brier inférieur est meilleur. Les taux globaux sont calculés à poids égal par paire (42 mouvements en comptage brut sur 102 fenêtres, mais 39,0 % à poids égal).

| Paire | Fenêtres / mouvements d'au moins un stop | Historique | Contexte sans Jev | Jev A standard | Jev V niveaux + volatilité |
|---|---:|---:|---:|---:|---:|
| EUR/USD | 35 / 16 | 0,24880 | **0,24817** | 0,27581 | 0,25439 |
| USD/CAD | 32 / 10 | **0,26851** | 0,27827 | 0,35734 | 0,28774 |
| CAD/CHF | 35 / 14 | **0,25978** | 0,26322 | 0,29113 | 0,27406 |
| Global, même poids par paire | 7 semaines communes | **0,25903** | 0,26322 | 0,30809 | 0,27207 |

| Paire | Gain V contre A, intervalle à 90 % | Semaines où V bat A | Gain V contre historique, intervalle à 90 % |
|---|---|---:|---|
| EUR/USD | +0,02142 [+0,00539 ; +0,03634] | 5/7 | −0,00559 [−0,02818 ; +0,02041] |
| USD/CAD | +0,06959 [+0,03646 ; +0,09715] | 6/7 | −0,01923 [−0,04853 ; +0,02266] |
| CAD/CHF | +0,01707 [−0,00441 ; +0,03673] | 6/7 | −0,01428 [−0,05793 ; +0,03149] |
| Global | +0,03603 [+0,02371 ; +0,04788] | — | −0,01303 [−0,03113 ; +0,00615] |

**EUR/USD** a le meilleur score Jev absolu et le plus petit écart défavorable face à sa fréquence historique. **USD/CAD** bénéficie le plus de la fiche mais reste la moins précise des trois sur le lot. La meilleure paire repérée sur l'audit d'une semaine en 2026 ne se généralise pas au présent lot, avec des horizons et conditions différents. Jev standard prévoit 63,8 % de mouvements en moyenne à poids égal, V 56,4 %, pour 39,0 % observés : la fiche réduit la surestimation, sans la supprimer. Les valeurs par paire sont dans `scores.json`.

**Décision.** La fiche améliore les probabilités de Jev sur ce lot, surtout sur EUR/USD et USD/CAD, mais aucune paire ne bat son historique au point estimé. Les intervalles n'établissent ni un gain contre l'historique ni un classement qui se reproduirait sur d'autres périodes. Garder Jev 1.14 et les réglages existants ; EUR/USD est la meilleure piste de recherche parmi ces trois sur ce lot, pas une paire validée pour trader. Aucun TP/SL, direction, ordre ou P&L testé.

**204/204 appels valides, 0,034970 USD confirmés**, 0 incertain, aucune fenêtre exclue. Mode démo, modèle et Auto-trade inchangés. Les 102 issues et les quatre Brier par paire et global ont été recalculés indépendamment à partir du prix et des réponses stockées. Les plans des essais précédents sont restés inchangés au contrôle de leurs digests.
