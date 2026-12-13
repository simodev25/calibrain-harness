# XASSET — décisions et preuves

## P0 — audit

| Réutiliser | Étendre | Créer | Ne pas modifier |
|---|---|---|---|
| MCP historique démo (`ctb/backtest/history.py`), horloge broker, aiohttp, SQLite, terminal Next.js, `ctb.quant.correlation` | Enregistrement des routes et navigation ; réutilisation future des scores et régimes | Journal XASSET isolé, protocole, exploration et API de recherche | Exécuteur, risque, Auto-trade, secrets, contrats Jev, journaux de trading et travaux utilisateur |

`ctb/evaluation` et `ctb/calibration.py` évaluent les probabilités des modèles existants. XASSET commence avec une cible de rendement continu, sans annoncer de calibration. `ctb/kairos` héberge notamment le client SystemOne/Jev : le nom du module ne prouve pas l'existence d'un modèle Kairos distinct évaluable. `ctb/supervisor` est un superviseur de positions, pas un runtime de recherche interchangeable. `research_dashboard.py` publie un rapport d'un autre laboratoire, sans scheduler réutilisable dans le serveur. CI desktop : pytest puis export Next.js.

Choix : monolithe modulaire derrière un flag plutôt que microservice ou framework quant complet. Journal séparé comme le backtest ; pas de migration du journal live. Exécution dans la branche locale existante car les dépendances MT5/Next et le code backtest contiennent du travail utilisateur non commité ; aucun stash, commit, push ni déploiement.

Baseline : frontend **93/93** ; `.venv/bin/python -m pytest -q tests --tb=no` **1 175 réussis, 2 ignorés**. `pytest -q` à la racine : **98 erreurs de collecte** avant changement, notamment fixtures de déploiement répliquées sous `data/` et scripts de recherche hors suite. Les rapports et copies préexistants n'ont pas été modifiés.

## Pistes open source (métadonnées GitHub consultées le 12 décembre 2026)

| Dépôt | Licence constatée | Décision et risque à vérifier avant réutilisation |
|---|---|---|
| AndrewFSee/cross-asset-lead-lag | MIT | Petit projet avec tests/CI détectés ; référence méthodologique seulement, vérifier construction des barres, sélection et exécution |
| ommaganti/cross-asset-anomaly | MIT | Aucun dossier de tests racine détecté ; vérifier estimation des seuils uniquement sur le passé |
| RasmusCodes/contagion-lab | MIT | Petit projet avec tests/CI détectés ; vérifier dépendance des événements et facteurs communs |
| aorso/Lead-Lag-Detection-in-Macro-Assets | Aucune détectée | Aucun code repris ; points de vigilance vintages et calendriers |
| stefanosbennett/mlj-lead-lag | MIT (fichier `MIT license.md`) | Projet ancien, aucun dossier de tests racine détecté ; vérifier turnover des clusters hors échantillon |
| jakobrunge/tigramite | GPL v3 (texte du dépôt) | Non intégré ; coût/conditions de causalité observationnelle |
| microsoft/qlib | MIT | Tests et CI détectés ; coût d'intégration et nécessité d'auditer les splits, coûts et calendrier |
| microsoft/RD-Agent | MIT | Tests et CI détectés ; redondant pour un premier orchestrateur explicite |
| statsmodels/statsmodels | BSD-3-Clause | Candidat ultérieur pour VAR/Granger ; vérifier stationnarité et multiplicité |
| OpenBB-finance/OpenBB | Apache-2.0 (texte du dépôt) | Non intégré ; les droits des flux sous-jacents sont distincts |
| networkx/networkx | BSD-3-Clause (texte du dépôt) | Non nécessaire pour une liste d'arêtes versionnée |

Audit préliminaire, pas une certification de qualité : présence de CI/tests ≠ qualité ni succès des tests distants. Aucun code, donnée ou chiffre de performance repris de ces dépôts.

La lecture des README précise les choix : `cross-asset-lead-lag` décrit lui-même son audit initial (sélection plein échantillon, coûts nuls, remplissage à la même clôture et macro remplie avant différenciation), et annonce un durcissement avec sélection walk-forward et délai d'exécution ; pas de rerun indépendant ici. `cross-asset-anomaly` travaille sur du Yahoo quotidien avec NumPy/pandas/SciPy, non transposable en M5. `contagion-lab` combine sources tierces et dépend de SciPy/Statsmodels/NetworkX ; ses caches de backtests et hypothèses d'identification doivent être audités avant toute reprise. Tigramite documente pour PCMCI des hypothèses de stationnarité causale et l'absence de variables cachées ; une antériorité conditionnelle ne suffit pas à démontrer une causalité de marché. Qlib ajoute notamment Cython et CVXPY ; Statsmodels dépend de NumPy/SciPy/pandas ; le chemin retenu n'ajoute pas ces dépendances au binaire Calibrain.

## Hypothèses et risques à tenir ouverts

- MT5 historique : la disponibilité est estimée après clôture, pas une capture historique de la publication ; les révisions antérieures au téléchargement ne sont pas observables. Confiance moyenne, impact élevé : résultats exploratoires seulement.
- Aucun prix synthétique sur une fermeture. Les trous peuvent mêler fermeture normale et incident ; ne pas annoncer un taux contractuel de disponibilité à partir d'une grille continue.
- Les noms canoniques ne définissent pas le sous-jacent d'un CFD ; conserver le symbole exact et la nature broker. DXY et DTWEXBGS ne sont pas substituables. Pas de FRED historique sans disponibilité/vintage vérifiés.
- La valeur predictive de prix de clôture n'est pas une valeur d'exécution. Aucun P&L, EV net ni droit de redistribution n'est déduit des données de démonstration.

## Architecture livrée

`HistorySource` (MCP démo lecture seule) → `data.py` (barres exactes dans un journal SQLite XASSET) → `quant.py` (features/alignement) → `research.py` (file, protocole, résultats) → API aiohttp et vue Next.js XASSET. `proposer.py` est un client facultatif sans outils : seules des règles validées par le parseur peuvent entrer dans la file. `validation.py` est **une commande distincte**, sans route d'écriture. Elle gèle les coefficients et la famille avant une fenêtre future, marque l'embargo dans la base de recherche, lit les barres prospectives à échéance et écrit les verdicts dans un coffre distinct. Le dashboard peut lire un registre projeté de ce coffre ; le chercheur n'en possède pas la capacité. Les opérateurs du même compte Unix ne constituent pas une séparation d'identités : pour une exploitation à plusieurs rôles, réserver l'écriture du coffre à un compte superviseur distinct et publier la projection par un canal restreint. Aucun candidat ni verdict positif ne peut devenir `ACTIVE` dans cette version.

- Les timestamps sont des secondes UTC, avec ouverture, clôture, disponibilité estimée et ingestion réelle distinctes. Les pages sont bornées à trois jours ; ambiguïtés DST via l'horloge existante, retries bornés, chevauchement de deux barres et protection contre les révisions contradictoires. Le journal est local, non redistribuable sans contrôle des droits du fournisseur. Aucune affirmation de continuité durant fermeture, jour férié ou incident.
- Les données de découverte sont limitées à la première moitié du protocole avant le repérage. La deuxième moitié sert à cinq folds développementaux, pas à un holdout final. Rendement continu `log(C[t+lag+horizon]/C[t+lag])` : lag ≥ un pas, horizon séparé, toutes les barres cible présentes. Les MSE comparent base historique, cible seule et, lorsque disponible, cible + un proxy de facteur commun. Le proxy est le premier instrument éligible par ID, une limite ; un contrôle causal complet, l'effet mécanique des indices et les différences de session ne sont pas prouvés.
- Les seuils robustes utilisent les 24 rendements **passés** contigus. La grille de repérage mesure deux sens sans fixer le signe ; le générateur propose aussi des déclencheurs asymétriques à deux facteurs. Les [règles v1](rule-v1.schema.json) sont un AND de 0 à 3 comparaisons allowlistées, sur rendement log, accélération ou z-score MAD, avec cible continue. Le parseur refuse les clés inconnues, les probabilités, les états, les symboles non autorisés et le retard nul. OR/NOT, DSL de session et cibles UP/DOWN/FLAT restent à faire.
- Les folds appliquent une purge selon la disponibilité du label et un embargo d'une barre. Les mesures de test ne se chevauchent pas ; bootstrap groupé par blocs fixes de 32 intervalles, comparaison train expansif et fenêtre roulante. Verdict exploratoire : au moins 200 observations scorées, 4 folds, baseline commune, CI positive, gain MSE > 0,1 % et stabilité. Les IC exploratoires ne corrigent pas la sélection sur la première moitié et ne justifient aucune promotion. BY au seuil 5 % est réservé à une famille prospective gelée ; son test bootstrap est approximatif, dépend de la taille des blocs et n'a pas été calibré sur plusieurs régimes réels.
- En prospectif, les entrées ne peuvent arriver après `close+45 s`. Une collecte tardive n'est pas transformée en preuve prospective. À défaut de données timely, le test s'abstient de valider. Les preuves sont versionnées ; le registre dérive l'expiration à 90 jours et affiche des relations informatives, jamais actives.
- Relecture indépendante : le sceau est désormais lié à l'identifiant du journal, aux mappings broker exacts et à une réservation antérieure au début. Le dashboard masque les barres et événements réservés. La pause invalide le travail de la génération précédente (sans réémettre un appel payé) et la collecte a sa propre tâche, pour ne pas attendre un modèle distant. Un test synthétique complet couvre la chaîne candidat → sceau → preuve, et le refus d'un journal de substitution.
- Observation : heatmap Pearson/Spearman sur rendements synchronisés, effectif brut, tendance et percentile de volatilité à partir de barres contiguës, chocs à `|z|≥3,5` avec un cooldown par instrument et suivi exploratoire séparé des ruptures de corrélation. Les dimensions de régime macro/risque restent inconnues. Le dashboard sépare fenêtre d'observation, expérimentations, registre et prédictions. Pas de flux SSE dédié ni de graphe causal.

## Fournisseurs et limitations

Le compte MT5 a été vérifié **démo et lecture seule**, horloge `Europe/Warsaw`. Univers exact : `EURUSD.pro`, `GBPUSD.pro`, `USDJPY.pro`, `GOLD.pro`, `SILVER.pro`, `US100.pro`, `US500.pro`, `OILWTI.pro`. Les instruments restent attribués au broker ; les indices, métaux et pétrole sont explicitement des contrats broker, pas des niveaux cash ni des futures continus. Les barres conservent OHLC, volume tick, volume réel tel que rapporté et spread en points (pas de cotation bid/ask historique d'exécution). Un volume réel à zéro ne prouve pas l'absence de transactions.

Fréquences du pont actuel : M1, M5, M15, H1, H4. Pas de M30 ou D1 dans le pipeline sans méthode de construction/audit supplémentaire. Bybit, FRED/ALFRED, Yahoo et OpenBB non activés : le README exclut Bybit du live Calibrain ; aucun historique macro avec vintages/droits vérifiés n'a été admis. En particulier, `DTWEXBGS` n'est pas DXY. Sans vérification des droits par série, ne pas ajouter ou redistribuer un flux tiers. Aucun univers de 30–50 actifs n'est annoncé.

Les [conditions FRED/ALFRED et API](https://fred.stlouisfed.org/legal/#prohibitions) consultées énoncent des restrictions sur l'utilisation de leurs services/contenus pour le développement ou l'entraînement logiciel/ML et sur leur stockage/archivage. Une clé ou la mention « Public Domain: Citation Requested » ne vaut pas autorisation contractuelle du canal pour cet usage. [DGS10](https://fred.stlouisfed.org/series/DGS10) est quotidien et attribué au Board of Governors ; [VIXCLS](https://fred.stlouisfed.org/series/VIXCLS) est quotidien à la clôture et sous copyright CBOE. L'inspection automatisée des autres fiches n'a pas abouti (timeout) ; aucune n'est réputée autorisée. Pour une extension, évaluer les sources primaires et leurs conditions propres plutôt qu'un alias FRED ou un autre indice.

## Campagnes réelles (développement, pas validation finale)

| Campagne M5, UTC `[début, fin)` | Barres | Essais de repérage | Expériences | Décision |
|---|---:|---:|---:|---|
| `5347b48a684f4e43bf98e3fdf307b48b`, 16 nov.–12 déc., 8 instruments, seed 42 | 44 281 | 224 | 16 | 16 rejetées |
| `d15052eaabc043798a5a5ff4016557d9`, 19 oct.–16 nov., 5 instruments, seed 41 | 27 715 | 80 | 12 | 12 rejetées, dont 3 propositions LLM |

Identifiants des données gelées : `0f452fb217d1cafbe89f94a0f02acf4fd04ed0e54e636b1c3cd3462f5126dda6` et `610003a5a4141c5cc9d8cb98c3795ededd57c8a585444257c99018f066434580` ; version du code expérimental exécuté `850a1390e1af74cdaad4daf10ef0b4f1ba695d0af73026a9df28652a32606b56` avant l'ajout du validateur prospectif. Les deux journaux SQLite et rapports JSON correspondants sont archivés sous `data/xasset-evidence/2026-12-12/` (ignoré de Git), préfixes `xasset-poc-2026-12-12` et `xasset-llm-2026-12-12`. Une nouvelle extraction n'est pas nécessairement identique (l'empreinte inclut l'ingestion). Les journaux n'ont pas été copiés vers le runtime de trading.

Contre-exemples :

- USDJPY → US100, délai 5 min, horizon 15 min : skill MSE **−0,76 %**, 678 fenêtres. Le repérage ne se confirme pas face à la baseline.
- WTI → US500, délai 5 min, horizon 15 min : **+0,21 %**, 678 fenêtres, IC de gain MSE traversant zéro. Pas de preuve robuste.
- USDJPY + EURUSD → US100 sous conditions asymétriques : **+3,90 %** sur **133** fenêtres, sous l'effectif minimal et sans stabilité. Ce n'est pas une découverte validée.
- Proposition DeepSeek `EURUSD + GOLD + SILVER → US500`, délai 5 min/horizon 30 min : **−1,52 %** (238 fenêtres). `GOLD + US500 + WTI → EURUSD` : **+0,42 %**, IC chevauchant zéro. `GOLD + SILVER → WTI` : pas de fold scorable après les conditions. La campagne LLM a consommé un appel OpenRouter, coût déclaré **0,00015969 USD** ; aucune donnée tenue pour test final, prix, identité de compte ou clé n'a été incluse dans le prompt.
- Collecte incrémentale démo séparée : 714 barres `EURUSD.pro` et 710 `GBPUSD.pro` à la première lecture ; zéro insertion et zéro ligne invalide sur la relance recouvrante.

**Résultat : zéro relation validée, zéro relation active et zéro prédiction.** Ces essais ne montrent pas qu'aucune relation n'existe dans d'autres périodes ou conditions.

## Guide exploitation

```sh
# Aucun flag nécessaire pour une campagne CLI, qui ne lance pas le robot.
.venv/bin/python -m ctb.cross_asset --database /chemin/poc.xasset.sqlite3 \
  campaign --start 2026-11-16 --stop 2026-12-12 --minutes 5 --budget 16 --seed 42 --key xasset-m5-poc-v1

# Variante données seulement ; aucune charge LLM.
.venv/bin/python -m ctb.cross_asset backfill --start 2026-11-16 --stop 2026-12-12 --minutes 5

# Campagne avec un essai OpenRouter facultatif, borné, avec la clé Calibrain existante.
.venv/bin/python -m ctb.cross_asset --database /chemin/llm.xasset.sqlite3 \
  campaign --start 2026-10-19 --stop 2026-11-16 --minutes 5 --budget 12 --seed 41 \
  --symbols gold-cfd,silver-cfd,eurusd-pro,wti-cfd,us500-cfd --key xasset-m5-llm-v1 --llm
```

Le fichier par défaut est `<base-live>.xasset.sqlite3`, près de la base Calibrain. Pour voir un backfill dans le dashboard, utiliser ce fichier par défaut ou préparer une copie locale du journal avant lancement. Ne pas remplacer un journal en cours d'utilisation.

`CTB_XASSET_MODE=RESEARCH` connecte le collecteur et le scheduler dans le processus Calibrain. `CTB_XASSET_LOCAL_CONTROL=1` autorise les commandes **seulement** sur une instance loopback et via une origine locale. `CTB_XASSET_MINUTES` fixe la cadence (défaut 5), `CTB_XASSET_INSTRUMENTS` accepte une liste JSON de 2 à 16 mappings exacts (ex. `{"instrument_id":"gold-cfd","asset_class":"metals","quote_currency":"USD","provider_symbol":"GOLD.pro","market_type":"CFD"}`). `CTB_XASSET_LLM_ENABLED=1` choisit DeepSeek V4.1 Flash par défaut ; un autre modèle autorisé et tarifé peut être spécifié avec `CTB_XASSET_LLM_MODEL`. Un appel par campagne, au maximum trois par 24 h par journal ; une réservation à issue inconnue n'est pas renvoyée. XASSET n'altère pas le modèle de trading. `SHADOW` émet et mesure des prévisions **informatives** seulement si une relation prospective est validée et rattachée au même journal. `PAPER` n'est pas implémenté.

Le scheduler importe au plus trois jours au démarrage puis repasse à la cadence. Utiliser un backfill CLI pour une campagne plus longue. Pause/annulation prend effet au checkpoint et refuse la persistance d'un travail en vol ; reprise avec la même version de données et de code, sinon échec explicite. Pour désactiver : retirer les flags XASSET ou choisir `CTB_XASSET_MODE=DISABLED` au prochain lancement habituel de Calibrain. Aucune donnée XASSET n'est nécessaire au moteur d'ordres, aucun secret nouveau.

Le superviseur peut exécuter `.venv/bin/python -m ctb.cross_asset.validation --research-db <fichier.xasset.sqlite3> --vault <coffre.sqlite3> seal --run <id> --start <UTC futur> --stop <UTC futur>` uniquement pour une campagne terminée avec candidats. Laisser le collecteur enregistrer les barres au fil de l'eau. Après l'échéance, même commande avec `score --seal <identifiant>`. Configurer `CTB_XASSET_VALIDATION_VAULT` en lecture seule pour exposer le registre. Aucun repêchage de résultats négatifs via le test final.

API `/api/cross-asset/v1/`: `overview`, `instruments`, `data-quality`, `regimes`, `correlations`, `events`, `breaks`, `relationships[/{id}]`, `graph`, `predictions`, `performance`, `macro`, `ablation`, `research/runs[/{id}]`. `POST research/runs` prend `request_key`, `days`, `budget`. `POST research/runs/{id}/{pause|resume|cancel}` exige `{}` et l'activation opérateur local. `predictions` et `performance` ne montrent que des enregistrements persistés et affichent l'abstention en leur absence.

## Suite : DeepSeek, shadow, ablation et alternative macro

- **M15 réel**, 14 sept.–12 déc. 2026 UTC, budget 20, seed 109, campagne `bc232b7944c84dfcb09f2b41f0e969c5` : 48 405 barres, 224 essais de repérage, **20 expériences rejetées**. Une plage DST ambiguë a été omise pour les huit instruments. EURUSD → WTI à 15 min de délai et 15 min d'horizon : gain MSE de l'ordre de **+0,011 %** et non robuste. OpenRouter a effectivement routé **DeepSeek V4.1 Flash** ; aucune proposition exploitable dans cet essai (`NO_ACCEPTED_RULE`, coût déclaré 0,000153028 USD). Le journal et le JSON sont sous `data/xasset-evidence/2026-12-12/xasset-m15-followup-2026-12-12.*`. Rejouer avec `campaign --start 2026-09-14 --stop 2026-12-12 --minutes 15 --budget 20 --seed 109 --key xasset-m15-followup-v1 --llm`. Rien à promouvoir ni à sceller sur ce résultat.
- **Shadow :** seulement en mode `SHADOW`, avec un artefact du coffre validé et non expiré, des barres arrivées à temps, une cotation cible non croisée de moins de 20 secondes et un horizon encore futur. Les contradictions de signe entraînent l'abstention. Les résultats s'appuient sur le chemin complet de clôtures, sans prétention d'exécution. Un remplissage tardif reste `MISSING_PATH`. Un intervalle empirique peut être calculé sur une tranche de développement distincte de l'ajustement ; il n'est ni une probabilité ni une garantie de couverture. Suspension par version d'évidence après 30 résultats non chevauchants si la MSE dépasse la baseline de plus de 5 % ; c'est un seuil opérationnel, pas un test de dérive confirmatoire. Les calendriers détaillés des cibles et leur usage pour les grilles H4 décalées restent à auditer.
- **Ablation :** `.venv/bin/python -m ctb.cross_asset.ablation --readiness` documente les motifs de blocage. `--file <json>` lit `protocol` (calendrier, versions A à F, baseline ex ante, bande neutre), `outcomes` (log-rendements à maturité) et `predictions` (vecteurs DOWN/FLAT/UP horodatés). Il produit Brier/BSS/RPS, log loss, calibration et écarts appariés par blocs de jours sur les événements communs. Vérifié sur jeux synthétiques ; le scorer n'est pas une preuve que les prédictions fournies sont signées ou indépendantes. Pas de bras Kairos distinct dans le catalogue actuel, pas de série réelle A–F à cible identique, et les points XASSET n'ont pas été artificiellement convertis en probabilités. **Aucun enrichissement ni résultat réel A–F.**
- **Macro :** `CTB_XASSET_TREASURY=1` affiche les taux par 2/10/30 ans du [flux XML officiel du Trésor américain](https://home.treasury.gov/treasury-daily-interest-rate-xml-feed), sans clé. Vérifié via le client réel sur l'observation quotidienne du 11 décembre 2026 : 4,74 %, 4,88 %, 5,26 %, pente 2s10s +14 pb. `available_at` = récupération effective, heure de publication inconnue. Contexte étiqueté, temporaire en mémoire, non transmis au LLM et exclu des backtests. Ce ne sont ni DGS10/FRED ni des cotations intraday ; FRED reste désactivé.
- **Ruptures de corrélation :** référence de 384 intervalles et fenêtre récente de 192 au timeframe de collecte, séparées de 16 intervalles. Seuil `abs(Δr) ≥ 0,35`, minimum 192/96 paires observées, bootstrap par blocs de 16 (IC exploratoire, non ajusté pour recherches multiples). Aucun effet sur l'activation. L'API persiste les observations avec un délai de 16 barres entre alertes par paire ; masque les fenêtres réservées. Replay descriptif M15 de l'archive aux 9, 10 et 11 décembre à 16:00:15 UTC, avec disponibilité de clôture **modélisée**, pas un événement live : respectivement 0, 0 et 3 paires. Les trois dernières : EURUSD/SILVER r **+0,104 → +0,606**, EURUSD/GOLD **+0,189 → +0,621**, GBPUSD/SILVER **+0,205 → +0,622** (182 paires récentes chacune). Une rupture de corrélation simultanée ne dit rien sur le sens de la prochaine réaction.
- **Campagnes récurrentes :** `CTB_XASSET_AUTO_DAYS=14`, par exemple, active en `RESEARCH` une campagne développementale de 12 expériences au plus sur la dernière fenêtre UTC complète, découpée à partir de l'époque Unix. Désactivé par défaut. Attente si manque de couverture, campagne déjà en attente/pause, fenêtre déjà essayée à la même fréquence ou holdout réservé. Reprise idempotente par journal, état visible dans l'onglet. Sur une copie du journal M15 réel, la planification a répondu `WINDOW_ALREADY_ATTEMPTED` sans créer de doublon. Pour une première fenêtre complète, faire un backfill via la commande existante ; le collecteur ne force pas de téléchargement massif. L'activation des appels payants continue de dépendre du choix opérateur, avec le budget existant. Ce scheduler n'ouvre aucun nouveau holdout ni ne promeut de règle.

## Vérification finale locale

- `.venv/bin/python -m pytest -q tests --tb=short` : **1 229 réussis, 2 ignorés** sur la suite locale actuelle. Un lancement intermédiaire a échoué sur `tests/test_scraper_gold_engine.py::test_full_parity_on_sg_ref2` (suite locale de recherche hors XASSET) ; le test isolé et le dernier lancement complet ont réussi sans modification de ce test ni de son moteur.
- `node --test --test-reporter=dot tests/*.cjs` depuis `web-next/` : **97 réussis** contre 93. `npm --prefix web-next run build` : export statique réussi.
- `.venv/bin/python tests/browser_xasset.py data/xasset-evidence/2026-12-12/xasset-poc-2026-12-12.xasset.sqlite3` : scénario Playwright (avec fixture de démarrage du terminal), sur un journal réel : onglet intégré, journal d'expériences réelles, abstention et commandes masquées. MT5 a été testé séparément en backfill et incrémental, sans activer Auto-trade.
- Playwright également réussi avec le journal M15. Un lancement isolé du collecteur en `SHADOW` a utilisé le véritable pont MT5 démo en lecture seule et s'est abstenu en l'absence de preuve liée au journal. Le chemin avec émission, maturation et suspension par dérive a été testé sur données synthétiques, pas présenté comme résultat de marché.
- Contrôle ciblé PyInstaller 6.22.3 : le binaire de sonde construit en répertoire temporaire a chargé les modules de recherche et de validation sans sources `.py` et produit les deux empreintes. Ce n'est pas un test de l'installateur Electron ni un déploiement.
- Relecture statique indépendante puis régressions : liaison du sceau et masque prospectif, reprise concurrente, cloisonnement de la cadence du collecteur et état distinct pour manque d'évidence. Pas de relecture de production ou de déploiement.
- Seconde relecture : revérification de l'horloge et des cotations sous verrou avant émission ; rejet d'une réponse cotation mal typée ; refus de fenêtres d'ablation dupliquées et IC masqué sur les frontières de bloc qui se chevauchent ; contrôle du verdict et du sceau lors de l'ouverture d'un artefact shadow.

## Statuts et backlog restant

| Phase | Statut | Preuve / restant |
|---|---|---|
| P0 Audit | PARTIAL | Baseline, matrice et licences documentées ; audit méthodologique exhaustif des dépendances/distants non réalisé |
| P1 Données | PARTIAL | Backfill réel et idempotence, UTC/DST et qualité ; calendriers complets, droits, vintages, flux supplémentaires et roll à traiter |
| P2 Quant | DONE pour le MVP | Features causales, Pearson/Spearman, lag exact et comparaisons sur données synthétiques/réelles ; méthodes avancées et event study complet restent ouverts |
| P3 Validation/registre | PARTIAL | Validation prospective indépendante, embargo, BY, registre et expiration testés synthétiquement ; pas de holdout réel ouvert, rôles système/drift à industrialiser |
| P4 Agent | PARTIAL | Deux cycles réels dont un LLM, pré-enregistrement, rejeux contrôlés, audit, mémoire et budgets ; pas d'outils de recherche web/Granger ni de cadence autonome de revalidation |
| P5 Live shadow | PARTIAL | Émission, maturation, performance MSE/intervalle et suspension de version implémentées et testées synthétiquement ; collecte réelle vérifiée en abstention, aucun signal réel éligible |
| P6 Dashboard | PARTIAL | Vue intégrée, état qualité/régime, heatmap, chocs, ruptures, résultats shadow, arêtes du registre et historique ; pas d'animation graphe ni fiches de distributions complètes |
| P7 Ablation | PARTIAL | Scorer A–F sur cohorte identique testé ; expérience réelle bloquée par les contrats de sortie distincts et les données manquantes, aucun changement Jev/Kairos/ensemble |
| P8 Industrialisation | PARTIAL | Tests locaux, provenance avec fallback code compilé et frontières d'autorisation ; pas de validation de charge, du binaire PyInstaller avec XASSET activé, ni de déploiement |

Prochain gate utile : valider une famille prospectivement avec données à l'heure et contrôles communs plus robustes, laisser le shadow accumuler des résultats réels, puis collecter les bras A–F sur la même définition de cible. Garder l'enrichissement des modèles désactivé tant que ce gate n'est pas franchi.
