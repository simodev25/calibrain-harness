# Pourquoi le journal démo perd-il de l’argent ?

**Constat principal.** Sur l’instance 8800, les **61 positions clôturées perdent 305,34 €**. Toutes ont été ouvertes en exploration alors que la règle stricte indiquait `flat`. Pour **57/61**, le modèle estimait, dès la décision, que **les deux sens avaient une espérance nette négative**. Ces 57 positions ont perdu 288,37 €. L’explication la mieux étayée est donc le choix de prendre une préférence *relative* pour un signal d’entrée, alors qu’aucun avantage *absolu* n’était validé. Cela explique pourquoi ces risques ont été pris ; cela ne prouve pas que chaque perte individuelle soit prévisible.

L’exécution a aussi des défauts mesurables : trois sorties à échéance ont attendu plus de 32 heures, et deux instances servant le même marché n’offraient pas la même fraîcheur. **Les données ne désignent toutefois ni le slippage ni les pannes comme cause dominante du déficit.** Dans les 49 positions pour lesquelles on peut comparer la trajectoire simulée et la position démo, les signes concordent 47 fois. À l’inverse, il n’existe encore *aucune* fenêtre indépendante évaluable dans le suivi prospectif des refus à forte EV.

## 1. Dénominateurs et rapprochement

Coupe SQLite : **6 décembre 2026, 14:32:00,960 UTC**, événement 8800 n° 81 558. Les labels écrits après la coupe sont masqués même si la ligne existait déjà. Toutes les heures sont UTC, sauf mention contraire. Données démo en EUR ; les backtests, sondes miroir, répétitions, autres instances et opérations du desk ne sont pas des positions supplémentaires.

| Population | Couverture et usage |
|---|---|
| `data/ctb.db`, toutes origines | 17 658 lignes de décision du 24/11 au 06/12, 72 symboles : 8 624 primaires, 8 624 miroirs, 410 répétitions. 264 primaires sans `market_id`, dont 48 directionnelles et 1 erreur de crédits : exclues du rapprochement MT5. |
| 8800, marché MT5 identifié, `probe IS NULL` | **8 360 décisions**, 50 symboles, Jev 1.14, run 7 ; du 26/11 13:45 au 06/12 14:30. 8 208 `flat`, 82 `short`, 70 `long` ; les 4 analyses identifiées comme manuelles sans exécution sont `flat`. Les **8 360** ont `strict_action=flat`. |
| Signal → position | 152 directionnelles, **61 entrées (40,1 %)**, 91 non exécutées. 61 jointures exactes par décision, symbole, marché et sens ; 61 identifiants de position distincts, 61 tickets, 61 requêtes, 61 clôtures avec protection native et prix de sortie. 24 symboles effectivement tradés. |
| Les 91 non-exécutions | 44 plafond de positions, 23 plafond dans le même sens, 22 observation seule, 1 portefeuille changé pendant le dimensionnement, 1 volume minimum supérieur au budget. Pas de clé de décision dans `events` : appariement au même symbole et sens dans les 30 s suivant la décision, **91 événements uniques pour 91 décisions**, décalage maximal 4,62 s. Ce sont des motifs de non-entrée ; une limite de risque fonctionne comme prévu lorsqu’elle refuse un ordre. |

**Résultat réalisé du journal :** 18 gains (+319,13 €), 43 pertes (−624,47 €), profit factor **0,51**, −10,003 R de budget au total (−0,164 R par position). Les 61 entrées se concentrent sur **quatre dates**, dont 31 le 3 décembre. Les 50 M15 font −332,39 €, les 11 M5 +27,05 €. Les deux sens perdent : longs −102,92 € (28), shorts −202,42 € (33). Ces sous-groupes ne constituent pas une validation du M5 ou du sens inverse. Un seul marché démo, périodes, symboles et expositions corrélés : un intervalle de confiance supposant 61 essais indépendants serait trompeur.

## 2. Ce qui était connu avant l’ordre

| EV nette du sens exécuté, telle qu’archivée à la décision | Entrées | Gains | P&L démo |
|---|---:|---:|---:|
| Négative | 57 | 17 | −288,37 € |
| 0 à < +0,15 R | 3 | 1 | +12,04 € |
| ≥ +0,15 R | 1 | 0 | −29,01 € |

- **Mécanisme établi.** Dans [`ctb/policy.py`](ctb/policy.py), `explore_allowed` exige l’absence de veto dur et de filtre de marché, puis utilise l’écart entre les deux sens (`lean`). La meilleure des deux EV peut rester négative. Sur les 61 entrées, sens exécuté = sens préféré **61/61** ; EV moyenne −0,104 R ; validation absente/insuffisante **61/61**, seuil d’EV refusé 60/61, qualité du setup insuffisante 41/61, alarme de dérive 32/61. Ces motifs se recouvrent ; ils ne s’additionnent pas. Le code décrit le mécanisme ; les champs stockés établissent son application historique.
- **Pourquoi si peu de validations ?** Dans le périmètre des 8 360 décisions, 3 416 indiquent qu’il n’existe pas encore de validation pour le symbole et 4 944 qu’il manque des fenêtres indépendantes. Sur les 61 exécutions, c’est respectivement 10 et 51 (1 à 16 fenêtres déclarées, seuil 30). `not validated` signifie ici *preuve insuffisante*, pas rejet statistique d’un avantage. Le journal mentionne aussi une meilleure EV sous le seuil sur 8 007 décisions, aucun événement de marché sur 6 935, un spread au-dessus du seuil sur 3 568 et un motif calendrier sur 2 757 ; ce ne sont pas 4 catégories exclusives.
- **Stops plus fréquents qu’anticipé.** Somme des probabilités préalables du sens choisi : 11,18 stops, 7,99 objectifs ; constat natif : 22 stops et 5 objectifs. Indice de sous-estimation du risque sur cette sélection ; le prix de départ, les sorties manuelles, les échéances et la dépendance entre positions empêchent d’en faire une preuve de mauvaise calibration générale. Les 22 stops représentent **−476,76 €**, les 5 objectifs **+164,36 €**, les 31 sorties à échéance **+56,44 €**, les 2 manuelles **−20,37 €**, la clôture courtier non classée **−29,01 €**. Supprimer le stop ne supprime pas le mouvement défavorable.

## 3. Exécution : coûts et latence mesurables

Quantiles empiriques interpolés. **1 pb = 0,01 %**. Slippage signé : positif = défavorable. Les mesures ont des origines différentes ; les colonnes ne forment pas une décomposition additive.

| Mesure | n | Médiane | P95 | Maximum | Référence |
|---|---:|---:|---:|---:|---|
| Latence modèle, décisions MT5 primaires | 8 360 | 243 ms | 782 ms | 123,81 s | 7 observations > 60 s ; zéro `error_kind` terminal dans ces lignes. Les cas bloqués avant appel n’y entrent pas. |
| Latence modèle, entrées exécutées | 61 | 254 ms | 949 ms | 1,20 s | Ne mesure pas la latence courtier. |
| `opened_ts − decisions.ts` | 61 | 0,743 s | 1,879 s | 2,574 s | Horodatage journal de décision → persistance de l’intention ; pas l’heure du fill. |
| Confirmation RPC d’entrée | 54/61 | 120 ms | 489 ms | 1,79 s | `entry_latency_ms`, absente sur les 7 premières. |
| Spread bid/ask observé à la décision, entrées | 61/61 | 1,74 pb | 4,72 pb | 4,86 pb | `decision_json.meta.costs.spread_bp` ; sur les 8 360 primaires, médiane 4,35 pb. Filtrage et mix d’instruments différents. |
| Écart prix médian décision → fill, orienté | 61/61 | +0,89 pb | +2,43 pb | +4,43 pb | Inclut demi-spread, déplacement du prix et latence. Ce n’est pas le slippage isolé. |
| Slippage entrée vs dernière référence exécutable | 54/61 | 0 pb | +0,22 pb | +0,69 pb | Moyenne −0,068 pb ; améliorations et dégradations. |
| Slippage sortie vs seuil natif | 27/61 | 0 pb | +1,37 pb | +7,58 pb | 22 stops et 5 objectifs seulement ; 34 autres clôtures sans référence comparable. |

`trades.book_spread_bp` est vide **61/61** : le spread au moment exact des deux fills n’est pas récupérable ainsi. `fees` est renseigné et nul **61/61** ; les prix réalisés intègrent déjà le spread. Le rapprochement de deals [archivé au 04/12](data/analyses/2026-12-04-jev-entrees-sorties/rapport.md) vérifiait 56 clôtures sur 61 (−288,54 €, dont −3,94 € de swaps). Les cinq alors ouvertes ont ajouté −16,80 €. En complément de cette enquête SQLite, le [rapprochement direct du 06/12](GLOBAL_AUDIT.md) a confirmé les **61** montants individuels, −3,94 € de swaps en tout, et zéro commission/frais explicites. Cela n'identifie pas exactement la part due à l'exécution. Voir [`ctb/broker/mt5_executor.py`](ctb/broker/mt5_executor.py).

**Échéance calendaire ≠ sortie disponible.** Sur 31 `time_stop`, le retard médian `closed_ts − deadline_ts` est de 3,24 s, mais 8 dépassent 60 s, 5 dépassent 5 min et 3 dépassent un jour : GBPJPY **47,89 h**, EURUSD **45,51 h**, EURGBP **32,27 h**. Échéances vendredi soir/samedi pour ces trois positions, sorties dimanche vers 22 h ; net cumulé **−13,49 €**. Compatible avec une fermeture du marché, une reprise tardive du moteur ou les deux. Sans historique ordonné des tentatives et des cotations exécutables à l’échéance, on ne connaît pas le prix de sortie alternatif. Deux écarts négatifs de moins d’une seconde sont compatibles avec les secondes entières de `closed_ts`.

## 4. Labels, trajectoires et refus : jusqu’où peut-on conclure ?

| Décisions MT5 primaires | Total | Label numérique | Marquées inexploitables | Pas de label à la coupe |
|---|---:|---:|---:|---:|
| Toutes | 8 360 | **4 360 (52,2 %)** | 2 069 | 1 931 |
| Entrées exécutées | 61 | 49 | 12 | 0 |
| Directionnelles non exécutées | 91 | 73 | 12 | 6 |
| `flat` | 8 208 | 4 238 | 2 045 | 1 925 |

La couverture chiffrée varie de **178/194 en M1**, **774/1 375 en M5**, **3 408/6 791 en M15**. Parmi les 1 931 absentes, 1 029 étaient déjà matures selon `ts + horizon_min × 60 + 90 s`, 902 pas encore. La dernière ligne de queue (n° 81 558) signalait 400 examinées, 0 scorée, 400 avec trou, 0 erreur de récupération et **2 108 matures en attente, sondes comprises**. La queue recompte des lignes entre ses passages. [`labeler.py`](ctb/evaluation/labeler.py) exige un chemin M1 intégral, sans minute manquante, à partir de la minute suivante ou exactement alignée ; au-delà de trois jours un chemin toujours incomplet devient `unlabelable`. Une fermeture de séance légitime, un historique tronqué et une panne de collecte ne sont pas distinguables dans ce booléen. L’archive [de récupération du 27/11](data/label-queue-20261127/live-recovery.json) documente +84 labels après balayage, **seulement 41 primaires**, et le [replay séparé](data/label-queue-20261127/replay.json) +82 : ces récupérations ne s’ajoutent pas au journal de production.

**Signal vs exécution sur mêmes entrées.** Sur les 49 entrées avec label numérique, le sens choisi donne 15 labels positifs et 34 négatifs, moyenne **−0,241 R de bracket**. Sur ces mêmes entrées, **−0,137 R de budget** démo en moyenne ; **47/49 signes concordants**. Pour les sorties : 17 `stop_first`/stop natif, 4 `target_first`/objectif natif, 26 `neither`/échéance ; deux divergences de motif. Les R ne sont pas sur le même dénominateur : **ne pas soustraire les moyennes pour estimer le coût d’exécution**. Les 12 positions exclues comprennent les deux sorties manuelles et la sortie courtier non classée : couverture sélective. Pour les 73 directionnelles non exécutées avec label, 35 positives, 38 négatives, moyenne **−0,067 R simulé**. Les plafonds changent l’occupation du portefeuille : ce résultat n’est pas un portefeuille alternatif exécutable.

**Refus à forte EV.** Le [protocole prospectif](data/suivi-refus-2026-12-02/protocole.json) suit 29 instruments, Jev 1.14 M15, décisions automatiques, sens modèle, EV ≥ +0,15 R après coûts. Au point publié **06/12 14:27:36 UTC** ([bilan](data/suivi-refus-2026-12-02/bilan.md), [lignes CSV](data/suivi-refus-2026-12-02/signaux.csv)) : **5 refus / 2 359 décisions (0,21 %)** ; 4 fenêtres indépendantes par symbole ; 2 inexploitables, 2 échues sans résultat, **0 évaluée**. Aucune des 4 n’est sans veto dur ni filtre de marché. Le cinquième refus chevauche une fenêtre EURCAD ; le témoin GBPCAD antérieur est hors bilan. Le 7 et le 8 décembre sont encore à venir. **Impossible de chiffrer un manque à gagner des refus** ; ce sous-ensemble n’est pas celui des 91 décisions déjà directionnelles.

## 5. Pannes, fraîcheur des instances et journal parent

**Avant le signal.** Sur 81 558 événements SQLite, 11 304 `model_blocked` : 6 137 `stale_quote`, 5 167 `mt5_disconnected`, sur 50 symboles. Il y a aussi 17 118 `model_request` et 17 118 `model_response`. Le moteur [groupe les transitions répétées](ctb/engine.py) par symbole ; un incident peut générer des dizaines de lignes et une cotation fermée peut être légitimement périmée. Ces compteurs ne mesurent ni le temps de disponibilité, ni des ordres perdus. 136 alertes d’historique pour ambiguïté horaire `Europe/Warsaw`, 32 alertes de queue d’évaluation, 30 alertes de statut calendrier. 50 événements `started` et 47 `trading_toggled` sur toute l’histoire ; l’état Auto actuel ne décrit pas l’ensemble de la période.

**Recoupement indépendant des logs.** Dix archives `data/mt5*.log` (25–28/11) et 16 fichiers `data/deploy-*/{runtime,release}.log` examinés. Signatures distinctes : 19 `IndexError` dans le handler `perf` (`data/mt5-runtime-20261125.log`, affichage), 14 échecs d’attachement/autorisation du terminal (`data/deploy-big-move-87es1qgi/runtime.log`), 2 exceptions de bougies à heure ambiguë lors de prévisualisations de backtest (`data/deploy-jev-backtest-mz_qizq3/release.log`), 1 erreur de démarrage du bridge (`data/deploy-jev-replay-cadences-20261204-134336/release.log`). Elles prouvent des défaillances de composants différents ; aucune jointure aux 61 P&L. Dans 16 journaux natifs clos du terminal Wine parent (20/11–05/12), 5 982 lignes, dont 5 471 `Network` : **884** « connection … lost » et **892** « authorized on ». Pour les 884 paires temporelles perte → autorisation suivante, médiane 0,75 s, P95 1,94 s, 13 > 60 s, maximum 79,9 min. C’est le journal d’un terminal partagé : l’intervalle entre messages n’est ni une durée d’arrêt de toute l’application ni une preuve que l’ordre en cours a échoué.

**Supervision des sorties.** 108 analyses : 60 `hold` acceptés, 8 `adjust` acceptés, 5 abstentions et 35 invalides (24 réponses modèle invalides, 9 compte à rebours non conforme, 2 références de preuve inconnues). 80 738 observations de cotation sur 46 positions, et des analyses sur 45 positions. Une proposition acceptée n’est pas un changement de protection exécuté ; aucune économie ni perte évitée n’est imputée au superviseur.

**Captures runtime réellement accessibles.** Deux serveurs locaux desservent le runtime MT5 parent sous Wine ; `GET /api/health` puis `GET /api/overview` lisent le cache applicatif ([champs retenus, sans identifiant](research/global_audit/forensics-runtime.json)). À **14:38:09 UTC** les deux déclaraient le même marché, mode démo EUR :

| Instance | Configuration observée | Qualité du snapshot |
|---|---|---|
| 8800 | Run 7, Jev 1.14, M15, 19 symboles, Auto et Explore actifs | Dernière synchro il y a 3,8 s, sans erreur ; 0 position affichée, 0 intention d’ouverture. |
| 8801 | Run 9, Jev 1.13, M5, 30 symboles, Auto inactif, accès en lecture seule | Transport affiché connecté **mais** erreur de synchronisation du compte ; 7 positions en cache, dernière synchro le 04/12 15:46:21 (**46 h 52 min**). Ne pas les traiter comme des positions présentes. À 14:31 son évaluateur indiquait 5 476 lignes matures et 13 erreurs d’historique sur le lot. |

`lsof` identifie les bases ouvertes : 8800 = `data/ctb.db` ; 8801 = worktree `compare-mt5-mcp-8801/data/compare-8801/ctb.db`. Sur 20 771 lignes de la seconde base, **8 628 identiques** selon `(id,ts,symbol,model_id)` et **15/15 positions** déjà présentes dans la première selon `(market_id,broker_position_id)`. Les runs 8/9 du comparateur ont 336 + 5 582 primaires `flat` et zéro position propre. Ces chiffres ne s’additionnent pas ; l’instance 8801 n’est pas un témoin indépendant. Ce sont des lectures locales du runtime rattaché au courtier, pas une interrogation directe d’un serveur de deals éloigné.

**Contrôle ultérieur, 14:53 UTC :** `:8800` déclarait à son tour un timeout de son bridge et Auto-trade inactif ; la lecture directe du compte par un autre client restait disponible. Voir [l'audit global](GLOBAL_AUDIT.md). L'événement SQLite 81601 à 14:52:36 contient 19 erreurs d'historique dans le lot d'évaluation, pas 19 erreurs d'ordre. Ne pas confondre disponibilité du terminal, transport du client de l'application et intention de trading.

**Desk parent.** Six fichiers `../runtime_log/2026-11-{20,23,25,26,27,30}.jsonl`, **22 entrées**. Le 25/11 : le desk rapporte deux stops sur US30 et GB100 (−124,99 € et −122,81 €, slippages de 1 et 0,2 point d’indice) et un autre rapprochement antérieur évoque une clôture manuelle. Le 26/11 quatre ordres conditionnels sont acceptés à la demande ; le 27/11 le journal documente leur annulation sans exécution, sur un compte partagé, puis trois analyses sans nouvel ordre les 27 et 30. La proximité de requêtes génériques `CallToolRequest` ne révèle **ni leur méthode ni l’auteur des annulations**. Ne pas imputer −247,80 € du desk au harnais ni confondre accusé d’ordre en attente et position remplie. [`../desk.json`](../desk.json) définit une autre politique (35 instruments, 0,5 % par trade, 2 % de risque total, 4 positions, spread/stop ≤ 20 %, RR ≥ 2) ; elle n’est pas la configuration des 61 entrées.

## 6. Comment reproduire et départager les hypothèses

Depuis la racine, [script d’agrégation](research/global_audit/forensics.py), bibliothèque standard, sortie stdout seulement. Chaque base est ouverte par URI `mode=ro`, `PRAGMA query_only=ON`, transaction de lecture ; aucun accès au MCP MT5, aux clés ni à la configuration privée. Les journaux natifs facultatifs se trouvent sous `~/Library/Application Support/net.metaquotes.wine.metatrader5/drive_c/Program Files/MetaTrader 5/logs/` ; seuls les comptages sont affichés. Les bases de replay ne sont pas agrégées au réalisé : `data/ctb.db.backtests.sqlite3` comprend 14 runs (9 terminés, 5 arrêtés, 2 321 issues d’appel `ok`), `data/analyses/` contient aussi 16 bases SQLite d’études et `data/label-queue-20261127/replay.db` une copie de travail.

```sh
python3 -B research/global_audit/forensics.py
python3 -B research/global_audit/forensics.py --logs --compare-db \
  "$HOME/.local/share/opencode/worktree/adf55a/compare-mt5-mcp-8801/data/compare-8801/ctb.db"
```

Requête de contrôle autonome (`sqlite3 'file:data/ctb.db?mode=ro'`, depuis la racine) :

```sql
PRAGMA query_only=ON;
BEGIN;
SELECT t.mode, json_extract(d.decision_json,'$.strict_action') AS strict,
       CASE WHEN t.ev_r<0 THEN 'negative' WHEN t.ev_r<0.15 THEN '0..0.15' ELSE '>=0.15' END AS ev,
       count(*) AS clotures, sum(t.realized_pnl>0) AS gains, round(sum(t.realized_pnl),2) AS net_eur
FROM trades t JOIN decisions d ON d.id=t.decision_id AND d.market_id=t.market_id
 AND d.symbol=t.symbol AND d.action=t.side
WHERE d.probe IS NULL AND t.venue='mt5' AND t.status='closed' AND t.closed_ts<=1796567520.9603672
GROUP BY 1,2,3;
ROLLBACK;
```

**Les mesures qui changeraient le diagnostic :** (1) comparer sur de futures séances la sélection actuelle et une EV positive validée, avec mêmes limites d’occupation et mêmes coûts, en comptant aussi les abstentions ; (2) archiver bid/ask horodatés et premier prix exécutable après l’échéance pour séparer coût du spread, glissement et fermeture de séance ; (3) distinguer minute de marché fermée, minute ouverte manquante et échec d’API dans les labels, puis publier la couverture par instrument et horizon. Ces trois observations permettraient de distinguer un mauvais choix d’entrée, une exécution pénalisante et un biais de mesure. Aucune n’est reconstituable en supposant qu’une valeur manquante vaut zéro.
