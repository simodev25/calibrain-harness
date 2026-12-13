# 963 : réessai après refus et réentrée après clôture

**Statut :** témoin exploratoire **conditionné** à un premier signal et à l'état des positions du journal. Ni règle interne identifiée, ni intégration au portefeuille autonome. Lecture seule côté MT5 ; `GOLD.pro`, Mode 38, observations du 7 septembre au 4 décembre 2026, heure serveur. L'historique antérieur ne sert qu'à la chauffe.

## Le même mouvement de prix, trois états différents

Le 9 octobre, l'achat porte le SL initial **4 167,40** (niveau projeté **4 182,40**, pivot H4 brut **4 184,39**). A et B ont les mêmes réglages de testeur, sauf le lot fixe de base (0,01 contre 0,12). Les essais B à 0,06 ont le demi-lot attendu pour 963 ; les deux messages de refus de marge ne donnent toutefois ni SL ni magic. L'archive longue utilise le même modèle de cotations OHLC M1, pas le même portefeuille ; les refus de volume avec le même stop et sans TP sont des signatures compatibles avec 963, pas des magics lus.

| Heure | A, fixe 0,01 | B, fixe 0,12 | Archive OHLC longue |
|---|---|---|---|
| 06:21:00 | Achat `#99`, ouvert jusqu'à 07:04:40 | Refus de marge achat 0,06 | Refus de volume, SL 4 167,40 |
| 06:22:00 | Position 963 ouverte | Refus de marge achat 0,06 | Refus de volume, même SL |
| 06:23:00 | Position 963 ouverte | Rien de visible ; excédent de marge estimé à 2 033,62 USD | Rien de visible |
| 06:24:00 | Position 963 ouverte | Achat `#119` | Refus de volume, même SL |
| 06:25:00 | Position 963 ouverte | Fermeture explicite de `#119` à perte | Pas de fill 963 à clôturer |
| 06:25:20 | Position 963 ouverte | Rien de visible ; excédent estimé à 2 031,27 USD | Refus de volume, même SL |
| 06:29:20 | Position 963 ouverte | Achat `#122` | Achat `#353572` |

L'excédent vient du rejeu du solde, du flottant et du carnet, moins le maximum des réservations directionnelles après ajout du lot demandé. Le rejeu retrouve la marge publiée à 06:21, 06:22 et 06:25 à trois centimes près. Avant la clôture de `#117` à 06:22:40, l'excédent estimé est négatif (−477,69 USD) ; juste après, il est déjà positif (+2 032,21 USD). À 06:23 et 06:25:20, B a les mêmes volumes ouverts et en attente qu'avant l'achat accepté de 06:24. « Réessayer dès que la marge revient » ne reproduit donc pas le journal. L'annuel OHLC à lot dynamique de 3,89 ouvre lui aussi à 06:21 et reste ouvert jusqu'à 07:04:40 malgré un `Skip SELL` à 06:25 : ce `Skip` ne suffit pas à expliquer la clôture dans B.

## Rejeu des nouvelles demandes : prix, délai, état et mémoire

Rejouer les cotations du cache M1 épinglé dans l'ordre observé (`bull_low_first` dans `short_audit.tape`). Considérer les secondes strictement postérieures à la première demande, pendant au plus **une heure**, et pour le même couple sens/SL. Pour le premier signal, garder la règle existante de `market_transfer` (pivot 8+6, profondeur 48 H4, exclusions calendaires exploratoires). On ne remplace pas cette règle par le seuil ajusté sur les réessais.

Témoin construit sur l'épisode du 9 octobre : croisement dans le sens de l'entrée d'un seuil **20 centimes avant le niveau projeté**, lu sur le **bid pour l'achat**, puis demande **deux observations plus tard**. Utiliser symétriquement l'ask pour les contrôles de vente, sans positif de réessai vendeur pour le valider. Le couple sens/SL doit être sans position **à la fois lors du franchissement et lors de la demande** (fill natif non encore effectué à la seconde de sa demande ; clôture de même seconde conservée comme occupée dans ce test). Décalage et comptage de ticks sont des propriétés du témoin, pas des paramètres connus du robot.

| Bid avant → après au croisement | Seconde du croisement | Demande proposée | Verdict |
|---|---|---|---|
| 4 179,45 → 4 182,53 | 06:20:40 | 06:21:00 | Première demande, déjà couverte par le modèle de première entrée |
| 4 181,62 → 4 182,80 | 06:21:40 | 06:22:00 | Visible dans B et l'archive, bloquée dans le témoin A déjà en position |
| 4 182,19 → 4 182,73 | 06:23:40 | 06:24:00 | Entrée B et refus dans l'archive |
| 4 182,04 → 4 182,45 | 06:24:59 | 06:25:20 | Archive seulement ; B est encore en position **à 06:24:59** |
| 4 181,99 → 4 182,27 | 06:28:59 | 06:29:20 | Achats B et archive |

Sur les trois journaux du 9 octobre, ce témoin trouve les **7 réessais visibles après la première demande**, sans surplus dans la fenêtre 06:21–06:30. Si la présence de position n'est testée qu'à la demande, il ajoute un essai absent dans B à 06:25:20. Dans la famille de seuils constants à deux ticks, les seuils bid au centime **4 182,20 à 4 182,22** et des variantes milieu bid/ask donnent les mêmes instants. L'ajout d'une cotation de confirmation au-delà du seuil ne change pas ce résultat. Une attente fixe en secondes, une revue à chaque M1, ou le franchissement exact du projeté sans cet ajustement ne reproduisent pas tous les instants.

**Transfert : le prix et la position ouverte ne suffisent pas.** Rejouer ce seuil après les autres premiers signaux produit **56** demandes supplémentaires sans trace dans l'archive (17 épisodes) et **29** en novembre (7 épisodes), sur une heure par épisode. Ces deux corpus se recouvrent ; ne pas additionner leurs dénominateurs. Le 9 novembre à **21:17:59**, par exemple, la position 963 est clôturée depuis 21:17:00, le rejeu donne encore **8 370,02 USD** d'excédent pour le lot 963, et le journal reste silencieux.

**Témoin de mémoire du pivot :** arrêter les réessais dès que la cotation touche le **pivot brut**, y compris si ce contact se produit pendant la première cassure, avant l'émission initiale. Ce témoin conserve 4/4 réessais archivés et 3/3 dans B, sans demande supplémentaire trouvée dans A, B, l'archive ou les passages novembre/décembre sur les fenêtres testées. Dans 16 des 17 épisodes archivés, le pivot brut est déjà touché lors de la première cassure. Le seul épisode restant est celui du 9 octobre où le contact brut n'arrive qu'à **06:33:40**. Un témoin concurrent plus simple — n'autoriser les réessais que si la première cassure dépasse le niveau projeté de **moins de 1 USD** — donne **exactement les mêmes résultats**. Les deux côtés de cotation pour le contact brut sont également indiscernables ici. Le seuil décalé n'est pas une bonne règle de première entrée : l'appliquer à la détection initiale n'en retrouve que 15/17, contre 17/17 pour le témoin sans décalage. Ne pas confondre ces résultats conditionnels avec une reconstitution autonome, ni transformer un silence du journal en preuve d'absence d'une intention interne.

## Contrôle sur un autre débit de cotations

Le run terminé `every tick generating` fournit **16 signatures** sens/SL communes au corpus OHLC (6 exécutions sans TP et 10 refus de volume), toutes dans **la minute précédente**, de **21 à 58 secondes** plus tôt. Aucune signature répétée dans ce run sur la fenêtre. Le 9 octobre, la trace à SL 4 167,40 est un achat à **06:20:39**, contre 06:21:00 en OHLC M1 ; ce n'est pas un backtest en ticks réels et le carnet diffère. Le témoin « attendre l'ouverture de la M1 » n'est donc **pas** une horloge générale. Les cotations exactes de chaque tick de ce run n'étant pas exportées dans les journaux, ce contrôle ne valide pas le mécanisme « deux ticks ». Pour départager les modèles de mémoire, il faut un épisode où le dépassement initial de 1 USD et le contact brut ne coïncident pas, ou le journal d'un retry identifiable de l'autre côté avec ses cotations.

## Provenance

Les bornes ci-dessous sont inclusives et les empreintes des blocs utilisent `attribution.run_digest`. Les premiers niveaux et ancres viennent de `market_transfer.causal_signals`; les positions sont rapprochées par ticket avec `market_pivot_lifecycle.extract` et, pour A/B, le magic des exports `Trades.csv`; novembre/décembre viennent de `passage_source.read_period`.

| Journal sous `Tester/` | Lignes | SHA-256 du bloc |
|---|---|---|
| Agent 3000, `logs/20261207.log`, A | 68951–69504 | `bb7236c82fb0f2ca16dbc2c760b409a87786527c42255cf1a00b470bba587412` |
| Agent 3000, `logs/20261207.log`, B | 69521–70252 | `ae478703c5479242498adfe8afdefd8ccfeea6eee9f08178df97d5c56bf955b2` |
| Agent 3000, `logs/20261207.log`, annuel OHLC | 4816–38296 | `f520d2a3a23eb53ee98502232287ca8a2e639f086cd9e66c887f3f95e648a123` |
| Agent 3001, `logs/20261206.log`, OHLC long | 13821–484584 | `efecd7405e103f371689fb2d31b53034b4c0805b10aee9e96b3408523a441703` |
| Agent 3000, `logs/20261206.log`, tous ticks générés | 37056–84592 | `8a39d2a55125dc203075b2450f43a99e9fd011df87d1e1677b59cd1f51a14e3f` |

Empreintes brutes des exports `Bober_GOLD.pro_Mode38_r01_Trades.csv` (A) et `…_r02_Trades.csv` (B) : `1207096abbdcb03e75b2b2b63205a2acc742f1d690a2a71dbce57ee2efdbbe10` et `3396c08ab664ca777ec017868141d95ff65d93f6471b41e187a9d29e1a6b3ebb`. Cache `2026.hcc` épinglé : `06c3a52f384ca0725e3add0aa7a7379d74b3a4fbfb91f36d823d95f027309eba`.
