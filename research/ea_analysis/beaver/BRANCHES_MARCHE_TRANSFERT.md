# Gold Beaver Mode 38 : deux branches au marché, première pose et reprise

**But :** distinguer signal, tentative, admission et sortie. Étude des journaux déjà présents, sans lancer MT5, sans accès compte, sans décompiler. Le modèle de novembre est confronté à début décembre et à un autre passage archivé aux dates **7 septembre–31 octobre 2026** (moins de trois mois d'observations au total). Les variantes proposées après lecture du contrôle sont **exploratoires**. Les ticks sont ceux du témoin synthétique OHLC M1, pas des quotes réelles. Pour les refus de l'archive, la signature publique identifie un groupe plausible, pas un magic. Les résultats ne sont pas des performances de trading.

## 962 : approche du haut ou du bas de la veille, une fois par sens

1. Ancre = plus haut / plus bas **bid** du dernier jour coté. Le signal regarde **l'ask à l'achat et le bid à la vente**, dans une bande de 1 USD à l'intérieur de cet extrême. Ce n'est pas le côté du calcul de protection, qui reste **bid achat / ask vente** pour 4 USD de SL et 51 USD de TP.
2. Première cotation qui satisfait la condition dans chaque sens. La branche sait tenter les deux sens un même jour : le 2 décembre, les deux requêtes sont visibles dans l'archive. Le record intraday et le saut de 1,50 USD n'aident pas la sélection sur novembre et décembre ; le contrôle en contient un qui est perdu avec le filtre de saut. À l'inverse, supprimer le verrou fait apparaître 50 739 propositions en novembre. Cela ne prouve pas à quel événement interne le verrou est pris (éligibilité, demande ou refus).
3. Un veto aux journées des publications NFP ou de décision FOMC explique une grande part des silences, sans éliminer une demande vraie sur ces dates. C'est une **hypothèse de filtre**, pas une preuve de sa source ni du motif interne. [BLS, calendrier 2026](https://www.bls.gov/schedule/2026/home.htm) : NFP des 2 oct., 6 nov., 4 déc. ; [Federal Reserve, calendrier](https://www.federalreserve.gov/monetarypolicy/fomccalendars.htm) : décisions des 16 sept. et 28 oct. Consultés le 7 décembre. Ces documents ne prouvent pas un blocage dès minuit, et un premier vendredi donne la même prédiction ici. Bloquer tous les vendredis ou décaler les publications à la veille est contredit par des demandes réelles.

Les horaires observés bornent une distance commune sur le côté exécutable à **0,98–1,01 USD** (achat 0,98–1,03, vente 0,92–1,01) si l'on suppose un premier rapprochement journalier. La distance constante est impossible sur le côté de liquidation : l'intersection est vide de chaque côté. Ces bornes proviennent des **positifs** et ne rendent pas les silences explicables à elles seules.

| Fenêtre | Demandes observées et retrouvées | Propositions sans filtre calendrier | Avec veto NFP + décision FOMC |
|---|---:|---:|---:|
| 3–30 novembre, union archive et tickets locaux | 17/17 | 18 | 17 |
| 1–4 décembre, union | 4/4 | 6 | 4 |
| 7 sept.–31 oct., demandes à prix explicites de l'archive | 36/36 | 42 | 37 |
| **Total** | **57/57** | **66** | **58** |

Les **57 demandes** ne sont pas 57 positions exécutées : une soumission refusée pour volume est aussi une intention observée. Les cotations imprimées des 30 ouvertures marché du passage (toutes signatures) concordent avec la bande synthétique. Sur les 7 intentions présentes dans l'archive qui ne donnent pas de fill 962 dans le petit compte novembre/décembre, toutes ont un `Skip` du même côté et à la même seconde. En rejouant l'état natif **après les fills de stops et les sorties SL/TP déjà visibles à cette seconde**, elles échouent toutes à la condition de marge pour le lot 962, alors que les 14 fills 962 ont le budget nécessaire (contrôle chronologique, pas attribution du `Skip` au magic). Deux des sept auraient de la marge si on utilisait le carnet **avant** ces fills ; la chronologie importe donc. Le 4 décembre à 20:09:40, autre cas sans requête 962 explicite, quatre stops s'exécutent simultanément ; pas de `Skip`. Ne pas transformer ces silences en demandes établies.

**Cas manquant : 26 octobre, achat candidat à 00:00:40, pas de marché ni de refus visible.** La référence est la séance du dimanche 25, **55 bougies M1 seulement** (haut bid 4 004,34 ; bas 3 993,07). Ignorer les petits dimanches résoudrait ce faux signal mais supprimerait aussi la vraie vente de **00:45:40**, qui s'explique par ce même bas du dimanche. Aucun simple veto « ignorer la séance incomplète » n'explique donc les deux sens. Le calendrier n'est pas une excuse pour ajouter une exception à cette date.

## 963 : pivot de déclenchement, puis un autre calcul pour la position

### Première demande

Sur les huit positions locales, un témoin sans carnet choisit le dernier pivot H4 strict, confirmé par huit barres à gauche et à droite et non dépassé en H4 closes, dans les 48 H4 précédentes. Il sélectionne le pivot avant la cassure, entre au premier open M1 après celle-ci et calcule un **niveau projeté** avec un décalage de 475 ppm pour achat (vers le bas) ou 610 ppm pour vente (vers le haut). Stop initial = niveau projeté moins 15 USD côté risque, sans TP serveur. L'ask décide la cassure à l'achat, le bid à la vente. Le pivot brut et projeté coïncident comme déclencheurs sur les huit positions locales ; la lecture de septembre/octobre les sépare.

| Témoin 963 | Nov., vrais magics | Déc., vrais magics | Sept.–oct., première demande par (sens, SL) |
|---|---:|---:|---:|
| 48 H4, pivot brut, 8+8 | 7/7 | 1/1 | 6 sur 9 (8 propositions) |
| 48 H4, pivot projeté, 8+8 | 7/7 | 1/1 | 7 sur 9 (9 propositions) |
| 48 H4, pivot projeté, 8+6 | 7/7 | 1 sur 1 (2 propositions) | 9 sur 9 (11 propositions) |
| 48 H4, pivot projeté, 8+6 et même calendrier que 962 | 7/7 | 1/1 | 9 sur 9 (9 propositions) |

Critère strict : seconde, sens et prix exact du SL. Le 23 septembre et le 7 octobre, les pivots n'ont que 6 ou 7 H4 closes après eux : **8 H4 à droite n'est pas universel**. Imposer 6 fait surgir une entrée de trop le 4 décembre. Les deux faux signaux de septembre/octobre du modèle 8+6 tombent un jour FOMC / NFP ; le faux signal de décembre du même modèle tombe aussi le jour NFP. Cette coïncidence incite à comparer les calendriers, pas à conclure au filtre exact. Sans distinction des premières poses et tentatives répétées, le témoin original 48 H4 brut n'atteint que **6/13** sur l'archive, et les modèles suivants ne doivent pas être crédités pour les re-tentatives.

Avec ce calendrier, **8+5 et 8+6** donnent les mêmes premières demandes : l'architecture n'est pas départagée. Le **2 novembre**, hors des fenêtres initiales, donne zéro proposition et zéro requête visible pour chacune des deux branches ; c'est un contrôle de silence, pas un nouveau test positif. Les **17 premières** requêtes (nov./déc. plus archive sept.–oct.) n'impliquent pas 17 trades, et quatre réessais tarifés supplémentaires ne sont toujours pas expliqués.

### Après le refus

Le **9 octobre**, à `06:21`, `06:22`, `06:24` et `06:25:20`, Gold Beaver demande le même achat sans TP, stop **4 167,40**. Les quatre tentatives sont refusées pour limite de volume. À **06:29:20**, il obtient ce même ordre. Une règle « un seul signal à l'ouverture M1 » est donc fausse sous refus. Tester le tick suivant les traversées du niveau projeté retrouve seulement **1/4** des quatre réessais qui suivent le premier refus, avec **10** propositions supplémentaires ; traverser le pivot brut ne retrouve rien. La mémoire de l'intention existe, le déclencheur précis de réessai reste indéterminé.

**Complément A/B :** [réessais, réentrée et contrôle en ticks générés](REESSAIS_963_AB.md). Un deuxième témoin reproduit les 7 réessais observés, conditionnellement au premier signal, à l'état natif et à un filtre de mémoire ; les variantes de mémoire restent indiscernables. Les premières demandes du run en ticks générés ne sont pas synchronisées sur l'ouverture M1.

### Après le fill

Le rejeu transmet seulement entrée, sens et stop initial, puis lit les cotations. À la prochaine ouverture M1, il resserre vers **15,05 USD du prix exécuté** si valide, et ferme si la position est en perte. La cible est virtuelle, environ **13,60 USD au-delà du niveau projeté**, pas au-delà du prix effectivement payé. Un profit verrouillé d'environ **0,0335 % du fill** sur ouverture M1 après activation explique trois modifications archivées différentes et celle de novembre. Deux seuils d'activation sont indiscernables ici : **5,30 USD** ou **0,125 % du prix exécuté**. C'est une découverte exploratoire issue de l'archive, non validée sur une autre fenêtre. Ne pas substituer une formule exacte du robot à deux témoins compatibles.

| Sorties, à vrai fill fourni : seconde + prix + motif | Petit compte nov./déc. (magic 963) | Archive sept.–oct. (compatible sans TP) |
|---|---:|---:|
| Modèle avec verrou relatif après seuil | **8/8** | **6/6** |
| Modifications de stop (seconde, prix) | **6/6** | **6/6** |
| Archive sans ce nouveau verrou | — | 4 sorties / 6, 3 modifications / 6 |

Le 9 octobre, le vrai fill arrive à `06:29:20`, ce qui interdit de supposer que toute la branche agit uniquement aux ouvertures M1. À quantité : **962 = lot plein**, **963 = moitié avant arrondi au centième** (`solde × 0,0000058` sous le réglage du test). Les **14/14 et 8/8** lots locaux sont reproduits avec le solde réalisé natif à la seconde précédant les actions. Cette conversion ne s'applique pas au micro-lot d'initialisation 909 ou à d'autres paramètres inconnus.

## Pourquoi ces tests apportent plus qu'un P&L proche

Deux questions : quelle famille de prix fait apparaître une **intention** ; quel état permet de la transformer en **deal**. Assumptions testées contre des négatifs : ancre intraday vs séance précédente ; même côté de cotation pour décision et protection ; une ouverture par jour au lieu d'une par sens ; tous les vendredis vs calendrier publié ; cassure brute vs projetée ; confirmation symétrique vs asymétrique ; ordre uniquement au début d'une M1 ; pivot consommé par une tentative même si celle-ci échoue ; sortie à une distance du fill vs du pivot ; perte testée à première minute ou en glissant ; stop cash fixe ou proportionnel ; filtre de marge au début du tick au lieu d'après les exécutions. Ces contrastes séparent extraction du signal, files d'attente et gestion de position. Pas d'extension à l'assemblage autonome du portefeuille à partir de ces résultats.

Reproduction `.venv/bin/python -B -m research.ea_analysis.beaver.<module> --verify` : [day_breakout](results_day_breakout_quotes.json), [market_pivot](results_market_pivot.json), [market_transfer](results_market_transfer_calendar.json), [market_pivot_lifecycle](results_market_pivot_profit_lock.json), [market_gate](results_market_gate.json). Figures exactes, tentatives sans correspondance et chronologies incluses dans les JSON. Protocoles : [962 première règle](SEUIL_962_PROTOCOLE.md), [962 cotation](SEUIL_962_COTES.md), [admission 962](ADMISSION_962_PROTOCOLE.md), [963 première règle](PIVOT_963_PROTOCOLE.md), [transfert et calendrier](MARCHE_TRANSFER_PROTOCOLE.md), [963 sorties](SORTIES_963_TRANSFER_PROTOCOLE.md). La [fiche officielle de mise à jour](https://www.mql5.com/en/market/product/177869/updates) indique l'introduction de Combo Scalper en 5.58 et le groupement des mises à jour de stop, pas les règles par magic.
