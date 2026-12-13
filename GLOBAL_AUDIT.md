# Audit mondial des stratégies — synthèse au 6 décembre 2026

**Aucun résultat historique du projet ne suffit à établir un avantage de trading durable.** L'observation la mieux vérifiée est plus précise : les 61 positions Calibrain sur la démo OANDA ont perdu **305,34 €** ; les 61 ont été ouvertes en mode Explore alors que la politique stricte proposait `flat`. Le problème visible est le choix de prendre une exposition insuffisamment justifiée. Les données ne disent pas qu'un modèle seul, le spread seul, ou les stops seuls ont causé ces pertes.

## 1. Quel argent, pour quelle stratégie ?

Requête MT5 `get_account_info`, `get_orders` et `get_deals`, du 01/01/2020 au 07/12/2026 (dernier deal observé : 04/12), lecture du 06/12. Compte démo, EUR. 151 deals : un dépôt de 50 000 €, 150 exécutions sur 75 positions fermées. 160 ordres : 150 remplis, 10 annulés. Les volumes d'entrée et de sortie concordent pour chaque position ; aucune position ouverte au relevé. Attribution par **deal d'entrée** avec `magic=261124071` et commentaire `cb:` ; les commentaires modifiés par le courtier à la clôture ne changent pas le propriétaire.

| Population | Positions | Gains / pertes | Somme gains / pertes | Net, swap inclus |
|---|---:|---:|---:|---:|
| Compte entier | 75 | 24 / 51 | +831,62 / −1 350,57 € | **−518,95 €** |
| Calibrain, 26 nov.–4 déc. | 61 | 18 / 43 | +319,13 / −624,47 € | **−305,34 €** |
| Autres entrées du compte | 14 | 6 / 8 | +512,49 / −726,10 € | **−213,61 €** |

50 000 − 518,95 = **49 481,05 €**, solde et équité constatés. Pour Calibrain : profit des deals −301,40 €, swap −3,94 €, commission/frais explicites 0 €, espérance observée **−5,01 €/position**, PF **0,511**, gains dans 29,5 % des cas. Drawdown maximal **324,08 € sur la courbe des clôtures du robot** (hors autres entrées et positions ouvertes, donc pas le drawdown intratrade). Quatre dates d'entrée, six dates de clôture UTC : annualiser celles-ci ou ajuster une loi de ruine sur 61 observations supposées indépendantes serait trompeur.

Le [rapprochement par identifiant et net au centime](research/global_audit/event_pilot.py) a été fait entre MT5 et SQLite, sans attribution par proximité d'heure ; [empreinte du résultat](research/global_audit/event_quotes.json). Le flux MT5 brut peut afficher l'heure serveur : les horodatages de marché des études utilisent l'horloge normalisée du bridge. L'ancien [instantané à 56 clôtures](data/analyses/2026-12-04-jev-entrees-sorties/rapport.md) (−288,54 €) omettait **cinq positions encore ouvertes**, désormais clôturées à −16,80 € au total. Les [46 clôtures de la dernière semaine](docs/recherche/2026-12-05-audit-hebdomadaire-jev.md) à −168,53 € sont un sous-ensemble des 61. **Ne pas sommer** ces trois bilans. Les tickets du desk manuel et des autres outils ont eux aussi pu toucher ce même compte : un journal de desk n'est pas une nouvelle poche de capital.

Contrôle complémentaire du compte partagé : les cinq résultats des [notes du desk](research/global_audit/LEGACY_AND_ARCHITECTURE.md) correspondent chacun, par symbole, date de clôture et montant, à un deal hors Calibrain (GOLD −125,36 €, GBPJPY +113,45 €, US500 −135,28 €, US30 −124,99 €, GB100 −122,81 €). Leur **−394,99 €** est déjà inclus dans les 14 autres positions ; les neuf restantes totalisent **+181,38 €**. Cela explique pourquoi la perte du desk seul est supérieure à la perte des 14 ensemble.

## 2. Décision, conditions du marché et exécution

- Sur **57/61** entrées, le meilleur des deux sens avait une EV estimée négative après coûts ; net réalisé de ces 57 : **−288,37 €**. Les quatre autres ont perdu 16,97 €. L'EV est une estimation du système, pas une vérité de marché. Sur **49/61**, le poids de Jev pour les probabilités de barrière du côté choisi était **zéro** (net −299,91 €) ; d'autres questions IA pouvaient encore influer sur la sélection. Les 12 autres n'établissent pas qu'augmenter le poids serait bénéfique.
- **Concentration** : 61 positions mais seulement **34 minutes distinctes de décision**. Seize minutes comportent au moins deux entrées ; le journal recense jusqu'à **10 positions simultanées** sur les intervalles `opened_ts`–`closed_ts`. Un écart-type calculé sur 61 résultats supposés indépendants sous-évaluerait le risque de chocs communs. Il faut rejouer l'occupation pour juger ce qui aurait pris la place d'un ordre refusé.
- Sorties : 22 stops −476,76 € ; 5 objectifs +164,36 € ; 31 échéances +56,44 € ; 2 manuelles −20,37 € ; 1 autre clôture courtier −29,01 €. Le contrat [d'EV](ctb/costs.py) suppose un mouvement brut moyen nul si aucune barrière n'est atteinte. Ce terme mérite un test conditionnel ; remplacer sa valeur par le rendement moyen **observé après sélection** introduirait un biais.
- Latences archivées sur ces entrées : appels primaires médiane **254 ms** (61/61) ; envoi/exécution d'entrée **120 ms** (54/61 renseignées). Ce sont deux durées distinctes, qui n'incluent pas nécessairement la file, le miroir et la préparation. Slippage d'entrée médian **0 pb sur 54**, de sortie connu pour **27/61** seulement ; pire sortie mesurée **7,58 pb**. Impossible de déduire le gain d'une exécution instantanée de ces médianes. Sur **14** clôtures chiffrées du replay US500, la perte était déjà **−3,634 R brut**, puis **−5,057 R net** : dans ce replay, les coûts aggravent un mauvais mouvement de prix.
- **Coût d'inférence déclaré**, distinct du compte courtier : `SUM(json_extract(usage_json,'$.cost'))` pour `market_id IS NOT NULL AND ts<=1796567520.9603672`, groupé par `probe` dans `data/ctb.db`, donne **1,5301 USD** pour 8 360 primaires, **1,4109 USD** pour 8 360 miroirs et **0,0729 USD** pour 398 répétitions : **3,0139 USD** sur ces 17 118 lignes. Le superviseur comptabilise séparément 0,01735 USD pour 108 analyses. Ce sont les coûts consignés, pas la facture intégrale du projet. Ils ne sont pas débités des euros du compte MT5 dans les calculs ci-dessus. Les miroirs coûtent presque autant que les primaires, sans preuve d'une amélioration comparable de la décision.

**Le dénominateur compte.** Dernière semaine, 5 484 décisions primaires de 43 instruments (4 analyses manuelles incluses), et non 5 484 paris : 5 364 `flat`, 120 directions, 46 fills. Les 5 484 miroirs et 274 répétitions ne sont pas d'autres opportunités. Recalcul des catégories enregistrées au moment de la décision, à partir de [decisions.csv](data/analyses/2026-12-05-jev-semaine/decisions.csv), joint à [entrees-verifiees.csv](data/analyses/2026-12-05-jev-semaine/entrees-verifiees.csv) par `id` :

| Segment archivé | Décisions | Labels de barrières mesurables | Signaux directionnels | Fills | Net démo |
|---|---:|---:|---:|---:|---:|
| Asie | 84 | 64 | 2 | 0 | — |
| Europe | 2 327 | 1 671 | 68 | 28 | −131,45 € |
| US | 2 877 | 1 703 | 50 | 18 | −37,08 € |
| Fin US | 196 | 38 | 0 | 0 | — |
| Forex | 1 732 | 1 114 | 56 | 15 | −3,40 € |
| Indices | 2 257 | 1 521 | 43 | 21 | −128,46 € |
| Matières premières | 937 | 781 | 21 | 10 | −36,67 € |
| Crypto sur MT5 | 558 | 60 | 0 | 0 | — |

Ne pas additionner les axes. En régime `range/normal_vol` : 22 entrées, −209,41 € ; `range/high_vol` : 18, −36,28 € ; `trend_down/normal_vol` : 6, +77,16 €. Les six positions de ce dernier groupe ne sont pas six régimes indépendants. Le régime, le symbole, la date, les plafonds et la politique d'entrée varient ensemble. L'absence de fills en Asie n'est pas la preuve d'opportunités perdues. La disparition des labels est très inégale (60/558 en crypto) ; une comparaison naïve des scores des familles mélange sélectivité et difficulté.

## 3. Cartographie et limites d'exhaustivité

| Couche | Trace utilisée | Interprétation permise |
|---|---|---|
| Prédécesseur Jev spot, Kairos sur perps, testnet Bybit, transition Demo | Historique Git amont, README datés, méthodes de labellisation ; [audit historique](research/global_audit/LEGACY_AND_ARCHITECTURE.md) | Tester la sensibilité à la place et au type d'ordre ; un P&L USDT testnet n'est ni un P&L EUR ni un test FX. Certains registres bruts ne sont pas versionnés. |
| Desk OANDA, analyse discrétionnaire, EA EMA/ATR | Journaux du projet parent ; MQL5, preset et documentation | Séparer limits non remplis, veto, interventions humaines et sorties constatées. Une compilation ou une fiche d'analyse n'est pas un backtest. |
| Jev strict/exploration et superviseur | SQLite, CSV des entrées et refus, dossiers primaires/miroirs, ordres/deals | Attribution monétaire du robot et raisons de la décision ; [causes et incertitudes](FAILURE_ROOT_CAUSES.md). |
| Replays, variantes de prompts, calibrage, direction, amplitude, Londres, Laya, réseaux locaux/FlyTrader | Répertoires `data/analyses`, `docs/recherche`, plans, scores, snapshots, bases isolées ; [catalogue des stratégies](STRATEGY_KNOWLEDGE_BASE.md) | Une réplication au sein d'un fichier, une amélioration de Brier et un rendement exécutable sont trois niveaux différents. |
| Expériences de cet audit | [Benchmarks financiers](BENCHMARK_RESULTS.md), [pilotes désaccord et annonce](research/global_audit/DIRECTOR_PILOTS.md) | Pour chaque résultat : opportunités, dates, témoin, incidence des coûts, données manquantes et unité de compte. |

La mission porte sur les preuves **accessibles** au 6 décembre, branche `feature/jev-backtest` à `c59019c` avec travaux locaux déjà présents. Plusieurs études et caches sous `data/` sont ignorés par Git : un clone vierge ne reproduit pas leur contenu. L'absence de carnet central OTC, de fills alternatifs, d'horloges de réception complètes ou de publications point-in-time ne peut pas être comblée par un récit macro rétrospectif. L'état des logiciels et les seuils ont changé : utiliser les informations historiques propres à chaque expérience, pas la configuration actuelle pour toute la période.

**Étendue de l'inventaire.** [66 entrées documentaires](research/global_audit/historical_inventory.tsv), 32 dossiers locaux d'études et 18 notes de recherche antérieures. La base principale de replay contient 14 runs, dont 5 arrêtés. Les deux worktrees comparateurs ajoutent **6 131 décisions primaires** propres, aucune position supplémentaire : les mêmes 15 positions antérieures sont copiées dans chacun. Sur `:8801`, les 5 918 décisions propres ont toutes subi un veto dur ; sur `:8081`, 4/213 ont passé le filtre en observation seule. Aucune barre commune à marché/symbole/cadence identiques sur les segments propres : ces serveurs ne constituent pas un essai A/B. Les totaux de décisions du runtime sont datés au point de coupe de [l'audit opérationnel](FAILURE_ROOT_CAUSES.md).

**Deux contrôles qui ont réellement changé les chiffres.** Le contradicteur a distingué l'heure de requête de l'heure où le sens et l'EV devenaient disponibles : dans la première analyse, 52 des 66 refus mesurables bénéficiaient d'un prix antérieur à la dernière réponse modèle. Sur les mêmes ticks, le [rejeu corrigé](research/global_audit/counterfactual/RESULTS.md) ramène le gain de l'inversion sur 112 occasions de +0,951 à **+0,00285 R cumulé** avec spread seul ; sous stress fort il tombe à **−16,96 R**. Le calcul exact des égalités au seuil du miroir porte la [détérioration de Brier](research/global_audit/DIRECTOR_PILOTS.md) à **0,02526**. Les traces initiales ne sont pas des variantes d'investissement parmi lesquelles choisir.

**État opérationnel constaté à la fin des lectures.** À 14:38 UTC l'instance `:8800` affichait une connexion démo synchronisée et Auto-trade actif. À **14:53 UTC**, elle affichait `connected=false`, une erreur `MT5 MCP timeout` et `trading_enabled=false`, tandis que la lecture directe via le MCP distinct renvoyait le compte démo à **49 481,05 €**, aucune position ni ordre en attente. Aucun ordre ni basculement d'Auto-trade n'a été demandé par l'audit ; le journal ne permet pas d'attribuer le timeout à une cause précise. Le snapshot initial ne décrit donc pas l'état final de cette instance.

## 4. Parcours de lecture

La mise à l'épreuve dépasse la période des fills : [425,7 millions de cotations sources, 12 portefeuilles H1/H4](BENCHMARK_RESULTS.md), [755 jours GBP/USD du fixing](research/global_audit/fixing/RESULTS.md), [70 entrées USD/CAD hors des lots ayant motivé le seuil](research/global_audit/usdcad/RESULTS.md) et [1 300 occasions d'accord ou de désaccord entre deux experts](research/global_audit/ensemble/RESULTS.md). Ces dénominateurs ne s'additionnent pas : ils répondent à des questions différentes.

1. [Recommandations et classement](FINAL_RECOMMENDATIONS.md) pour la décision ; [résultats chiffrés](BENCHMARK_RESULTS.md) pour le niveau de preuve.
2. [Connaissances par stratégie](STRATEGY_KNOWLEDGE_BASE.md) et [causes des échecs](FAILURE_ROOT_CAUSES.md) pour vérifier le diagnostic.
3. [Sources externes commentées](RESEARCH_FINDINGS.md), [registre des hypothèses](OUT_OF_THE_BOX_HYPOTHESES.md), [protocoles](EXPERIMENTATION_PLAN.md) et [feuille de route](RESEARCH_ROADMAP.md) pour organiser la suite.
