# Benchmark FX hors ligne — aucune des douze hypothèses ne passe la réplication

**Résultat au 6 décembre 2026 :** sur EUR/USD, GBP/USD et AUD/USD, les douze portefeuilles testés perdent après coûts dans la validation chronologique 2021–2023. Onze perdent également sur le bloc final 2024–2025. La seule exception, l’impulsion H4 filtrée à 08 h UTC, gagne **0,53 % cumulé en deux ans**, mais perd **4,43 %** en validation et **0,92 %** sur le bloc final avec coûts stressés. Aucun portefeuille ne satisfait le critère gelé. Ces résultats ne justifient pas de retenir une règle pour le trading réel.

## Ce que les expériences départagent

- **Mieux prédire le sens ne suffit pas à payer l’aller-retour.** En H1, l’impulsion obtient **+0,66 point de base (pb) par jour** final au prix milieu sans frais, puis **−2,64 pb/j** après coûts ; l’inversion descend à **−3,97 pb/j**. Le contrôle acheteur systématique perd aussi en H1 et H4. Le cash, supposé non rémunéré, termine à zéro.
- **S’abstenir réduit surtout l’exposition.** En H1, filtrer les mouvements selon leur force et les coûts fait passer de 3 108 à 666 opérations et de −12,95 % à −2,06 % de rendement final ; l’espérance reste négative (−0,93 pb par opération). En H4, limiter ensuite les entrées à 08 h laisse 222 opérations sur 3 138 créneaux paire-horaire. Le résultat final de **+0,10 pb/j** a un IC 95 % de **[−0,39 ; +0,68]**, une p unilatérale brute de **0,344**, et une p corrigée de **1,000**. Trois de ses quatre semestres finaux sont négatifs. Par paire, les contributions au capital initial sont **+0,87 point** EUR/USD, **−0,02** GBP/USD et **−0,32** AUD/USD. Choisir EUR/USD seul après observation constituerait une nouvelle hypothèse.
- **Le signal non conventionnel ne se généralise pas.** Parier contre l’écart d’impulsion d’une paire par rapport aux deux autres donne, en final, **−0,87 % en H1** et **−1,01 % en H4** ; ces deux portefeuilles étaient déjà négatifs en walk-forward. On ne déduit pas de ce résultat que toute stratégie de valeur relative est déficitaire.

## Données, chronologie et exécution

**425 706 546 cotations bid/ask synchrones**, réparties en 207 fichiers paire-mois d’avril 2020 à décembre 2025 : [miroir public Dukascopy, révision épinglée](https://huggingface.co/datasets/expected-value/dukascopy-ticks/tree/2c91278a85c3479b0c3453eb8f3f3402f3b2ecf3). Nombre d’heures avec au moins une cotation : EUR/USD 35 689, GBP/USD 35 677, AUD/USD 35 689. Aucune cotation non finie, croisée, à prix non positif ou hors de son mois dans les fichiers retenus. Les heures sans tick restent absentes : elles incluent fermetures et éventuels trous de source. Pas de remplissage par le dernier prix pour simuler une exécution.

Le [protocole du 6 décembre](research/global_audit/benchmark/PROTOCOL_2026-12-06.md) visait 2018–2025. Après une limitation HTTP 429 sur les bougies directes, un [avenant antérieur à tout score](research/global_audit/benchmark/SOURCE_AMENDMENT_2026-12-06.md) a cadré l’historique commun disponible, sans modifier les règles ni le test final. Les **164 fragments directs EUR/USD** conservés fournissent un recoupement utile : sur 28 651 heures actives directes dans la période commune, 28 482 sont aussi présentes dans le miroir ; leurs 28 482 ouvertures bid et ask concordent exactement à la précision source. À la clôture, 28 456 bids et 28 458 asks concordent ; l’écart maximal atteint 7,3 pips. Les 169 heures absentes ne sont pas inventées. Ce contrôle ne couvre pas GBP/USD et AUD/USD.

| Période | Rôle et barrière temporelle |
|---|---|
| Avr.–déc. 2020 | Entraînement initial ; aucun rendement de cette période dans les scores |
| 2021–2023 | Six semestres testés dans l’ordre, 781 jours ouvrés. Au début de chaque semestre, calibrage par paire et TF sur les seuls créneaux disponibles **avant** ce semestre |
| 2024–2025 | Un bloc final de 523 jours ouvrés. Seuils figés à fin 2023 jusqu’à la dernière opération ; aucun gagnant choisi sur ce bloc |

Le test final est réservé **pour cette expérience**. Il s’agit d’un historique public, pas de résultats prospectifs ni d’une période dont on pourrait garantir que personne n’a vu les cours. Le panel MT5 local de 420 fenêtres d’essais en 2026, examiné pour sa provenance, était déjà sélectionné et réutilisé dans le projet ; il ne contribue à aucun résultat ci-dessous. Ce benchmark porte sur ses six règles explicites, pas sur les performances de JEV, Laya, FlyWire ou d’un modèle de l’application. [Détails de provenance et hashes](research/global_audit/benchmark/PROVENANCE.md).

**Règles.** À 08 h et 12 h UTC, du lundi au vendredi, les trois dernières bougies consécutives H1 ou H4 révolues déterminent l’impulsion. On compare un acheteur fixe, l’impulsion, son inverse, l’impulsion filtrée sur la force (quantile d’entraînement 65 %) et les coûts, puis ce même filtre à 08 h seulement. Une sixième règle prend le contrepied d’un écart à la moyenne des deux autres paires au-delà du quantile d’entraînement 80 %. Une H4 requiert quatre H1 valides consécutives ; trois H4 exigent donc douze H1. Les seuils utilisent les features passées, sans optimiser des profits d’entraînement. Chaque ligne est un portefeuille distinct sur trois paires, pas une occasion d'additionner leurs performances.

**Prix et frais.** Une décision attend la première cotation de l’heure qui commence, après les bougies de signal. Un long entre à l’ask et sort au bid (inverse pour un short), après 1 h ou 4 h. Sans cotation à l’entrée, pas de position ; sans cotation à la sortie prévue, liquidation à la prochaine ouverture disponible. Dans le test final, le délai médian jusqu’au premier tick d’entrée est d’environ 0,10–0,14 s selon la paire ; les spreads médians aux créneaux servis valent 0,3 / 0,7 / 0,9 pip pour EUR/USD, GBP/USD et AUD/USD. Une sortie H4 GBP/USD a dû attendre l’heure suivante. Aucune position exécutée n’a franchi le cut de financement de 17 h New York.

| Scénario | Hypothèse par ordre, appliquée sans changer le signal |
|---|---|
| Mid | Prix milieu ; ni spread, ni slippage, ni commission : décomposition, pas un scénario exécutable |
| Base | Spread historique entier payé sur l’aller-retour à spread constant ; slippage adverse de **0,10 pip par côté** + commission de **0,35 pb par côté** (3,50 USD pour 100 000 USD) |
| Stress | Spread ×2 autour du mid de chaque tick, slippage **0,30 pip par côté**, commission **0,70 pb par côté** |
| Retard | Mêmes frais que la base ; entrée **et sortie** reportées d’une heure entière pour mesurer la sensibilité au timing |

Un pip vaut ici 0,0001 USD par unité de devise de base. Financement modélisé à 3 % par an du notionnel par cut franchi, triple le mercredi ; hypothèse sans impact constaté. Capital USD normalisé à 1, dimensionnement de chaque paire à un tiers du capital de début de journée, pas de redistribution aux autres paires si abstention. Les PF par trade utilisent les P&L en USD ; l’espérance par trade utilise le rendement sur son notionnel. Les jours plats et jours fériés en semaine figurent dans les moyennes quotidiennes. Le taux sans risque est nul. Sharpe = moyenne/écart-type échantillonnal × √252 ; Sortino = moyenne/racine de la moyenne des rendements négatifs au carré (zéros pour les autres jours) × √252. Calmar = rendement annualisé composé / drawdown maximal quotidien ; un DD de 10 % représente une perte de 10 % depuis un pic de clôture, capital initial inclus. « Sem. + » = **semestres** strictement positifs, A/R = allers-retours.

### Walk-forward 2021–2023 · net, coûts de base

| Portefeuille | A/R | pb/A-R | pb/j | PF A/R | PF j | Sharpe | Sortino | DD % | Calmar | Sem. + | Cumul % |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| H1 · Acheteur fixe | 4674 | −1,85 | −3,68 | 0,72 | 0,61 | −2,79 | −3,44 | 25,16 | −0,37 | 0/6 | −25,13 |
| H1 · Impulsion | 4670 | −1,66 | −3,31 | 0,75 | 0,57 | −3,03 | −3,70 | 23,03 | −0,36 | 0/6 | −22,89 |
| H1 · Impulsion inversée | 4670 | −1,89 | −3,76 | 0,72 | 0,53 | −3,44 | −4,25 | 25,61 | −0,37 | 0/6 | −25,55 |
| H1 · Impulsion + coûts | 1462 | −2,06 | −1,28 | 0,72 | 0,65 | −2,00 | −2,55 | 9,62 | −0,34 | 1/6 | −9,57 |
| H1 · Coûts + 08 h | 680 | −1,54 | −0,45 | 0,77 | 0,76 | −1,03 | −1,45 | 3,50 | −0,33 | 2/6 | −3,45 |
| H1 · Retour relatif | 842 | −2,08 | −0,75 | 0,73 | 0,54 | −2,39 | −2,77 | 5,92 | −0,33 | 0/6 | −5,68 |
| H4 · Acheteur fixe | 4206 | −2,54 | −4,56 | 0,80 | 0,73 | −1,79 | −2,38 | 32,23 | −0,35 | 0/6 | −30,40 |
| H4 · Impulsion | 4206 | −1,81 | −3,24 | 0,85 | 0,75 | −1,56 | −2,07 | 23,30 | −0,35 | 1/6 | −22,70 |
| H4 · Impulsion inversée | 4206 | −1,70 | −3,05 | 0,86 | 0,77 | −1,47 | −1,94 | 22,00 | −0,35 | 0/6 | −21,55 |
| H4 · Impulsion + coûts | 1380 | −2,78 | −1,64 | 0,81 | 0,76 | −1,09 | −1,42 | 15,54 | −0,27 | 1/6 | −12,18 |
| H4 · Coûts + 08 h | 475 | −2,83 | −0,57 | 0,77 | 0,75 | −0,89 | −1,14 | 4,95 | −0,30 | 1/6 | −4,43 |
| H4 · Retour relatif | 858 | −1,98 | −0,72 | 0,87 | 0,74 | −1,28 | −1,66 | 6,25 | −0,30 | 1/6 | −5,52 |
| Cash | 0 | — | 0,00 | — | — | — | — | 0,00 | — | 0/6 | 0,00 |

### Test final 2024–2025 · net, coûts de base

| Portefeuille | A/R | pb/A-R | pb/j | PF A/R | PF j | Sharpe | Sortino | DD % | Calmar | Sem. + | Cumul % |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| H1 · Acheteur fixe | 3114 | −1,25 | −2,48 | 0,75 | 0,67 | −2,32 | −3,03 | 12,78 | −0,49 | 0/4 | −12,23 |
| H1 · Impulsion | 3108 | −1,33 | −2,64 | 0,74 | 0,55 | −3,30 | −4,17 | 13,23 | −0,51 | 0/4 | −12,95 |
| H1 · Impulsion inversée | 3108 | −2,00 | −3,97 | 0,63 | 0,41 | −4,95 | −5,49 | 18,78 | −0,53 | 0/4 | −18,78 |
| H1 · Impulsion + coûts | 666 | −0,93 | −0,40 | 0,83 | 0,78 | −1,07 | −1,41 | 2,81 | −0,37 | 2/4 | −2,06 |
| H1 · Coûts + 08 h | 354 | −1,37 | −0,31 | 0,75 | 0,73 | −1,16 | −1,47 | 2,01 | −0,40 | 1/4 | −1,60 |
| H1 · Retour relatif | 286 | −0,92 | −0,17 | 0,85 | 0,74 | −0,95 | −1,25 | 1,36 | −0,32 | 1/4 | −0,87 |
| H4 · Acheteur fixe | 2789 | −1,88 | −3,34 | 0,80 | 0,73 | −1,86 | −2,38 | 17,29 | −0,49 | 0/4 | −16,19 |
| H4 · Impulsion | 2787 | −1,34 | −2,38 | 0,86 | 0,76 | −1,57 | −2,09 | 12,24 | −0,50 | 0/4 | −11,82 |
| H4 · Impulsion inversée | 2787 | −1,99 | −3,54 | 0,79 | 0,66 | −2,35 | −2,95 | 18,45 | −0,48 | 0/4 | −17,03 |
| H4 · Impulsion + coûts | 652 | −2,04 | −0,85 | 0,82 | 0,77 | −1,06 | −1,48 | 4,63 | −0,48 | 0/4 | −4,37 |
| H4 · Coûts + 08 h | 222 | 0,73 | 0,10 | 1,09 | 1,10 | 0,29 | 0,48 | 0,93 | 0,29 | 1/4 | 0,53 |
| H4 · Retour relatif | 305 | −0,99 | −0,19 | 0,92 | 0,84 | −0,49 | −0,62 | 2,70 | −0,19 | 2/4 | −1,01 |
| Cash | 0 | — | 0,00 | — | — | — | — | 0,00 | — | 0/4 | 0,00 |

### Sensibilité et incertitude · test final

| Portefeuille | Exéc./créneaux | Mid pb/j | Base pb/j | Stress pb/j | Retard pb/j | IC 95 % base pb/j | p Holm | Mois + | DD MC p95 % | Ruine MC % |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| H1 · Acheteur fixe | 99,2 % | 0,83 | −2,48 | −6,22 | −3,49 | [−3,99 ; −1,04] | 1,000 | 11/24 | 10,63 | 0,00 |
| H1 · Impulsion | 99,0 % | 0,66 | −2,64 | −6,37 | −3,56 | [−3,77 ; −1,49] | 1,000 | 3/24 | 9,87 | 0,00 |
| H1 · Impulsion inversée | 99,0 % | −0,66 | −3,97 | −7,70 | −3,24 | [−5,11 ; −2,86] | 1,000 | 2/24 | 12,80 | 0,00 |
| H1 · Impulsion + coûts | 21,2 % | 0,29 | −0,40 | −1,17 | −0,63 | [−0,90 ; 0,12] | 1,000 | 13/24 | 2,79 | 0,00 |
| H1 · Coûts + 08 h | 11,3 % | 0,07 | −0,31 | −0,73 | −0,21 | [−0,61 ; −0,003] | 1,000 | 9/24 | 1,86 | 0,00 |
| H1 · Retour relatif | 9,1 % | 0,16 | −0,17 | −0,53 | −0,26 | [−0,39 ; 0,05] | 1,000 | 10/24 | 1,17 | 0,00 |
| H4 · Acheteur fixe | 88,9 % | −0,38 | −3,34 | −6,68 | −4,03 | [−5,85 ; −0,78] | 1,000 | 8/24 | 15,94 | 0,22 |
| H4 · Impulsion | 88,8 % | 0,58 | −2,38 | −5,71 | −3,54 | [−4,21 ; −0,49] | 1,000 | 7/24 | 11,82 | 0,00 |
| H4 · Impulsion inversée | 88,8 % | −0,58 | −3,54 | −6,88 | −2,39 | [−5,42 ; −1,71] | 1,000 | 6/24 | 14,28 | 0,00 |
| H4 · Impulsion + coûts | 20,8 % | −0,15 | −0,85 | −1,63 | −1,28 | [−1,85 ; 0,18] | 1,000 | 9/24 | 5,63 | 0,00 |
| H4 · Coûts + 08 h | 7,1 % | 0,35 | 0,10 | −0,17 | 0,01 | [−0,39 ; 0,68] | 1,000 | 11/24 | 1,56 | 0,00 |
| H4 · Retour relatif | 9,7 % | 0,15 | −0,19 | −0,58 | −0,07 | [−0,75 ; 0,28] | 1,000 | 12/24 | 2,58 | 0,00 |

## Ce que disent les tests de risque

Le test statistique porte sur la moyenne quotidienne nette contre le cash. Les IC percentile à 95 % sont **individuels**. Les p unilatérales proviennent de 5 000 réplications par blocs circulaires de dix jours, recentrées sous la moyenne nulle. La correction de Holm porte sur les douze combinaisons règle × TF séparément dans chaque période ; toutes les p ajustées valent 1. Elle ne couvre pas les recherches historiques du projet. Le critère de réplication imposait aussi une moyenne positive dans les deux périodes, un stress final positif et au moins quatre semestres walk-forward positifs. Le tableau de sensibilité ne constitue pas un nouvel espace de sélection.

La « ruine » est ici **le passage à 80 % ou moins du capital initial**, sur 252 clôtures quotidiennes simulées : ce n’est ni la perte totale, ni un appel de marge, ni un drawdown de 20 % depuis un pic ultérieur. Chaque trajectoire rééchantillonne des blocs de **rendements du portefeuille entier** ; les paires corrélées ne sont pas tirées comme trois paris indépendants. Exemple : pour l’acheteur H4, 11/5 000 trajectoires finales franchissent la barrière (**0,22 %**) contre 303/5 000 (**6,06 %**) en walk-forward. Le drawdown p95 vaut respectivement 15,94 % et 21,00 %. Pour la règle H4 de 08 h, les fortunes terminales finales p05/médiane/p95 sont 0,9881 / 1,0019 / 1,0196 pour 1 initial. Zéro franchissement observé ne signifie pas risque nul : crises absentes, changements de régime, dépendance au-delà de dix jours et drawdowns intrajournaliers échappent au modèle.

**Portée pratique.** Les cotations sont observées mais leurs exécutions sont simulées : pas de profondeur, d’ordre en file d’attente, de rejet pour taille ni de latence propre au courtier. Il s’agit de trois paires qui partagent l’USD et de deux horaires fixes ; ce n’est pas une preuve sur l’ensemble du FX. Une nouvelle sélection d’horaire, de paire ou de seuil utiliserait désormais un holdout déjà vu et demanderait une nouvelle période indépendante. **Aucune rentabilité en conditions réelles n’est établie.**

**Reproduction :** [commandes, environnement et dictionnaire](research/global_audit/benchmark/README.md) · [manifeste des sources](research/global_audit/benchmark/tick_manifest.csv) · [seuils train-only](research/global_audit/benchmark/outputs/fits.csv) · [métriques et CAGR](research/global_audit/benchmark/outputs/metrics.csv) · [bootstrap et ruine](research/global_audit/benchmark/outputs/bootstrap.csv) · [empreintes de livraison](research/global_audit/benchmark/ARTIFACTS.sha256).
