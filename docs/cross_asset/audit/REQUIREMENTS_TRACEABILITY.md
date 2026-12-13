# XASSET — matrice de traçabilité du Master Prompt, §§1–27

**12 décembre 2026 · Verdict : recherche exploratoire intégrée ; qualification prédictive de marché bloquée.** Le critère décisif n’est pas le nombre de découvertes (§25, L544). Le cycle de développement fonctionne sur fixtures ; l’agent ne remet pas automatiquement ses candidats au validateur, la politique interdit le scellement MT5 et la publication de règles de marché, et le comparatif de modèles n’a pas de cohorte réelle commune. Deux contre-exemples locaux concernent l’unicité du holdout et la concordance des calendriers (S2–S3).

**Réaudit.** Les statuts détaillés ci-dessous décrivent l'état initial de cette mission. Pour l'état final, appliquer les deltas suivants aux lignes correspondantes ; tous les autres statuts restent inchangés. L'intégration serveur/UI isolée (1c) et l'observation Treasury réelle (2c, 6i) sont `IMPLEMENTED_AND_VERIFIED` dans le périmètre précisé. S2/16.1d : `IMPLEMENTED_AND_VERIFIED` **sur un journal unique** ; entre journaux physiques/coffres d'identités distinctes, `IMPLEMENTED_NOT_VERIFIED`. S3/18.3b : `IMPLEMENTED_AND_VERIFIED` **sur calendrier synthétique**, mais l'origine et l'identité du calendrier réel restent `BLOCKED`. 6k/8c/11c incluent maintenant les essais aux bornes temporelles ; l'IC de rupture reste exploratoire. 14.3.2 et 15a vérifient désormais les bornes contradictoires ou redondantes et le rejeu d'un même échantillon malgré un instrument inutilisé. 16.1e reste `PARTIALLY_IMPLEMENTED` : projection API retirée en recherche, isolation OS et visibilité par cohortes distinctes non attestées. 20 : pannes, faux vides, contrôle des commandes et replay revalidés dans Chromium ; les limites de vues/filtrage ne changent pas. Voir [preuves et réserves](BEFORE_AFTER_COMPARISON.md), [constats](FINDINGS_REGISTER.json) et [rapport final](FINAL_AUDIT_REPORT.md).

## Périmètre et convention de preuve

- **Source primaire**, lue comme spécification : `/Users/mbensass/Downloads/Calibrain-Cross-Asset-Intelligence-Master-Prompt.md`, 564 lignes, SHA-256 `6ef3040b9a30449872e85e9bce399d6ab0178bce76c5916dc59750b08fffa0cf`. Les numéros **L** ci-dessous sont ceux de ce fichier, première ligne vide comprise. Les exemples et méthodes conditionnelles sont signalés comme tels.
- **Objet** : arbre de travail local `calibrain-harness`, HEAD `c59019c7c68f6b1b179468da70c3cb0eadebcbb7` **plus** modifications et fichiers non indexés. Repères de début d’audit : [empreintes](independent_20261212/initial.sha256), [ancienne matrice](independent_20261212/previous/REQUIREMENTS_TRACEABILITY.md). Le commit seul ne décrit pas XASSET. Les lignes visent le code lu, avant éventuelles corrections parallèles.
- **Chemins** : `nom.py:N` = `ctb/cross_asset/nom.py:N` sauf chemin explicite ; `T/nom:N` = `tests/cross_asset/test_nom.py:N` ; `UI:N` = `web-next/components/XAsset.tsx:N` ; `W:N` = `web-next/tests/xasset.cjs:N` ; `D/` = `docs/cross_asset/` ; `H/` = `docs/cross_asset/audit/independent_20261212/previous/`. Les rapports H et `D/report.md` sont **historiques**, pas une réexécution. Une référence de test voisin délimite la couverture, sans prouver la partie absente.
- **Statuts** : `IMPLEMENTED_AND_VERIFIED` = assertion bornée exécutée ici sur fixture ; `IMPLEMENTED_NOT_VERIFIED` = code ou livrable présent, comportement non qualifié ici ; `PARTIALLY_IMPLEMENTED` = sous-ensemble ; `INCORRECTLY_IMPLEMENTED` = contradiction démontrée ; `NOT_IMPLEMENTED` = chemin absent du périmètre ; `BLOCKED` = prérequis, autorisation, données ou preuve externe manquants. Les statuts d’ensemble ne s’obtiennent pas par moyenne. Un test de refus réussi ne qualifie pas le traitement qu’il interdit.

### Exécutions propres à cette matrice

Sans réseau, service, instance existante, donnée de compte, MT5 ni appel LLM. Tests sur entrées construites et bases temporaires isolées. Depuis la racine du dépôt, sous bash, avec `TMPDIR` pointant sur le répertoire temporaire isolé de la session :

```bash
env -i PATH="$PATH" HOME="$HOME" TMPDIR="$TMPDIR" CTB_ENV_FILE=/dev/null PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 \
  .venv/bin/python -B -m pytest -p no:cacheprovider -q --tb=short \
  tests/cross_asset/test_{data,macro,quant,research,correction_research,recurring,monitoring,validation,qualification,inference_qualification,session_data_quality,shadow,validator_isolation,ablation,ablation_attestation,feasibility,provenance}.py \
  tests/cross_asset/test_proposer.py::test_pause_revokes_paid_response_but_does_not_make_it_retryable \
  tests/cross_asset/test_audit_invariants.py::test_observed_design_never_uses_a_dependency_ingested_after_decision \
  tests/cross_asset/test_audit_invariants.py::test_two_ids_cannot_resolve_to_same_physical_symbol_across_imports \
  tests/cross_asset/test_audit_invariants.py::test_affine_duplicate_source_does_not_improve_ridge_shrinkage
```

**82 réussites en 6,31 s**. Depuis `web-next/` : `node --test --test-reporter=spec tests/xasset.cjs` : **13 réussites, 0 échec, 0 ignoré** (rendu statique et fonctions, pas navigateur). Seuls ces sélecteurs et les sondes suivantes ont été exécutés pour cette matrice. `T/runtime`, `T/cli`, les autres sélecteurs de `T/proposer` et `T/audit_invariants`, CI et Playwright sont des références lues, pas des succès revendiqués.

| Sonde locale exécutée | Reproduction synthétique et observation | Portée |
|---|---|---|
| S1 · corrélation et admissibilité | `T/quant:10` pour construire 600 rendements M5 gaussiens σ=0,002, `random.Random(22)` ; aa=x, bb=−x, cc=tirage suivant indépendant. `quant.py:237` donne n=599, Pearson −1 à l’arrondi, Spearman −1. `research.py:350` sur `Protocol("demo",5,0,180006,("aa","bb","cc"),budget=8)`, sans suggestion : 24 lignes de grille, 8 plans dont 3 conditionnels, **8 EXPLORATORY_PROXY, 0 DECLARED**. | Réaction inverse simultanée et effet de la configuration par défaut, pas validation économique. |
| S2 · unicité inter-coffres | Dans `T/validation:134–198`, à l’appel réussi L177, exécuter aussi le même `seal_campaign` réel avec un second `HoldoutVault` temporaire, même journal, campagne, début, calendrier, fin diminuée de 300 s. **Deux sceaux distincts acceptés**, fenêtres imbriquées. Autre essai via `HoldoutVault.seal` + `embargo_window` + `bind_holdout`, deux runs, deux coffres, même plage : **2** lignes `research_seal_bindings`. | `validation.py:299–305,422–438,496–498` : unicité locale au coffre ; les réservations du journal n’interdisent pas un autre sceau concurrent. Pas de second résultat de marché ni de démonstration de fuite effective. |
| S3 · calendrier validation/shadow | `T/shadow:13` ; `SessionCalendar.parse` v1 UTC, aa ouvert [0,8400], bb et cc [0,10800], barres synthétiques présentes à 9000. `_planned_closes(c,spec.rule,spec.controls,0,10800)` exclut 9000. `ShadowRunner(store).tick("market",5,[spec],{"bb":9013},now=9015,calendar=c,require_calendar=True)` renvoie **SHADOW_FORECAST**. | `validation.py:361–372` vérifie les entrées ; `shadow.py:155–174` vérifie le calendrier de la cible seule. Incohérence si calendrier et barres source divergent, démontrée sur le moteur, pas sur un marché. |

## Index transversal — 19 familles de l’audit

Les 19 repères F01–F19 sont un regroupement opérationnel des contrôles de l’audit ; ils ne sont pas une numérotation du Master Prompt. Les exigences élémentaires, zones non testées, gates et livrables sont détaillés ensuite.

| Famille | § / L | Statut | Preuve pivot et limite |
|---|---|---|---|
| F01 Architecture, intégration, conventions et dépendances | 1–4,7,21 · 4–63,106–133,447–474 | PARTIALLY_IMPLEMENTED | `ctb/server.py:110–115,950–961`, `D/report.md:3–33` ; revue tierce incomplète. |
| F02 Univers, symboles et fournisseurs | 5–6 · 65–91 | PARTIALLY_IMPLEMENTED | `data.py:51–98`, `T/data:43` ; huit CFD, limite 16. |
| F03 Ingestion, qualité, UTC, sessions et point-in-time | 6,23 · 95–104,501 | PARTIALLY_IMPLEMENTED | `data.py:119–294`, `sessions.py:62–103`, `T/session_data_quality:13–66` ; provenance calendrier à attester, S3. |
| F04 Features et normalisation | 8 · 137–139 | PARTIALLY_IMPLEMENTED | `quant.py:17–60`, `T/audit_invariants:19` ; trois features de règles. |
| F05 Corrélations dynamiques et ruptures | 8,11 · 141–145,189 | PARTIALLY_IMPLEMENTED | `quant.py:237–249`, `monitoring.py:79–125`, S1, `T/monitoring:11` ; pas de corrélation partielle. |
| F06 Lead-lag, causalité et hypothèses économiques | 9–10 · 147–179 | PARTIALLY_IMPLEMENTED | `lead_lag.py:9–25`, `quant.py:252–281`, `T/qualification:58,152` ; pas de distribution des lags. |
| F07 Chocs, événements et anomalies | 11 · 181–189 | PARTIALLY_IMPLEMENTED | `runtime.py:128–133,315–339`, `T/replay_preview:56` ; rendement extrême principalement. |
| F08 Régimes et stabilité | 12 · 191–200 | PARTIALLY_IMPLEMENTED | `runtime.py:114–127`, `ctb/quant.py:335–355` ; macro et risque inconnus. |
| F09 Conditionnel, non-linéaire, graphe et contagion | 13 · 202–217 | PARTIALLY_IMPLEMENTED | `research.py:393–406`, `T/correction_research:9,22`, `W:72` ; pas de propagation testée. |
| F10 Agent, LLM, outils, autonomie et budgets | 14 · 219–284 | PARTIALLY_IMPLEMENTED | `proposer.py:20–32,100–172`, `research.py:433–495`, `T/research:9` ; fin au développement. |
| F11 DSL et contrôle des candidats | 15 · 286–328 | PARTIALLY_IMPLEMENTED | `quant.py:64–136`, `T/quant:47` ; AND continu uniquement. |
| F12 Backtests, challenger, baselines, coûts et biais | 16 · 332–347 | PARTIALLY_IMPLEMENTED | `quant.py:299–421`, `research.py:417–430`, `T/quant:62` ; pas de preuve après coûts. |
| F13 Validation indépendante, multiplicité et puissance | 16 · 335–366 | BLOCKED | `validation.py:26,286–289`, `T/inference_qualification:37`, S2 ; politique de marché non qualifiée. |
| F14 Registre, preuves, mémoire et revalidation | 17 · 368–386 | PARTIALLY_IMPLEMENTED | `validation.py:537–586`, `T/validation:63`, `T/qualification:75,167` ; pas de revalidation automatique. |
| F15 Prédictions, maturation, drift et abstention | 18 · 388–402 | PARTIALLY_IMPLEMENTED | `shadow.py:95–261`, `T/shadow:26–95`, S3 ; marché bloqué. |
| F16 Kairos, Jev, ensemble, calibration et ablation | 19 · 404–421 | BLOCKED | `ablation.py:52–138`, `T/ablation:22` ; aucun jeu réel A–F. |
| F17 Dashboard, UX, API et supervision | 20–21 · 423–445,476–483 | PARTIALLY_IMPLEMENTED | `UI:209–285`, `runtime.py:614–622`, `W:19–132` ; tests de rendu, filtres incomplets. |
| F18 Sécurité, permissions, modes et isolation | 21–22 · 481–493 | PARTIALLY_IMPLEMENTED | `release.py:39–81`, `runtime.py:464–476`, `T/validator_isolation:11–65` ; séparation OS non établie. |
| F19 Performance, exploitation, tests, CI et reproductibilité | 21,23–27 · 485,495–564 | PARTIALLY_IMPLEMENTED | `runtime.py:219–239`, `.github/workflows/xasset.yml:30–40`, `T/provenance:7` ; pas de requalification complète. |

## §§1–4 — mission, démarche, architecture existante et recherche externe

| ID · L | Exigence | Statut | Preuve, test et écart |
|---|---|---|---|
| 1a · 4–10 | Découvrir, tester, mémoriser puis réévaluer en continu ; quantifier le supplément prédictif | PARTIALLY_IMPLEMENTED | `research.py:350–495`, `quant.py:364–391`, `T/research:9` ; récurrence par fenêtres, aucune boucle systématique de revalidation live. L’or est un exemple. |
| 1b · 12–14 | Règles produites par la recherche ; multivarié, asymétrie, régime | PARTIALLY_IMPLEMENTED | S1, `research.py:383–412`, `T/correction_research:9` ; paires apprises, gabarits ±1,5 et choix lexical du facteur supplémentaire, pas de régime conditionnel. |
| 1c · 16 | Extension du produit existant | IMPLEMENTED_NOT_VERIFIED | `ctb/server.py:110–115,950–961`, `web-next/components/Terminal.tsx:110`, `tests/browser_xasset.py:69–88` ; parcours serveur complet non lancé. |
| 2a · 20–23 | Audit préalable, préservation, backlog et décisions, itérations | PARTIALLY_IMPLEMENTED | `D/report.md:3–13,126–140`, `H/REMEDIATION_PLAN.md:5–19`, `D/audit/CORRECTION_REPORT_R2.md:3–29` ; historique documenté, chronologie et intégrité antérieures non certifiées. |
| 2b · 24,28 | Déduplication, limites, arrêt, échec utile et reprise | PARTIALLY_IMPLEMENTED | `research.py:67–77,246–295,462–493`, `proposer.py:115–132`, `T/correction_research:32`, `T/research:38` ; pas de budget CPU/temps global ni stratégie systématique après échec. |
| 2c · 25 | Alternative légitime et limites explicites | IMPLEMENTED_NOT_VERIFIED | `treasury.py:18–66`, `D/report.md:54–60,112`, `T/macro:17,26` ; parseur testé, source et droits non revérifiés. |
| 2d · 26–27 | Secrets, permissions, contrats, absence d’actions irréversibles | PARTIALLY_IMPLEMENTED | `runtime.py:45–60,410–412`, `proposer.py:53–81,137–147`, `__main__.py:110–112` ; clé injectée par paramétrage, aucun audit exhaustif de l’historique des opérations. |
| 3a · 30–39 | Cartographie du dépôt, points de réemploi, Kairos/Jev, baseline et échecs | PARTIALLY_IMPLEMENTED | `D/report.md:3–13`, `ctb/models.py:1–48`, `ctb/quant.py:335–370`, `ablation.py:19–20` ; baseline rapportée, pas de réexécution de l’état antérieur. |
| 3b · 41 | Matrice réutiliser / étendre / créer / ne pas modifier | IMPLEMENTED_NOT_VERIFIED | `D/report.md:5–11` ; correspondances `data.py:17–18`, `quant.py:14`, `runtime.py:19–35` ; absence générale de duplication non démontrée. |
| 4a · 43–45,49–53 | Lead-lag, anomalie, contagion, macro, clusters | PARTIALLY_IMPLEMENTED | `D/report.md:19–23,31–33` : AndrewFSee, ommaganti, RasmusCodes, aorso, stefanosbennett ; métadonnées et risques, licence non trouvée pour aorso, tests amont non rejoués. |
| 4b · 54–59 | Tigramite, Qlib, RD-Agent, Statsmodels, OpenBB, NetworkX | PARTIALLY_IMPLEMENTED | `D/report.md:24–33` ; licences rapportées, dépendances et méthodes partiellement étudiées ; pas d’audit complet des six implémentations. |
| 4c · 61–63 | Choix simple, licences données distinctes, biais et coûts, pas de performance importée | PARTIALLY_IMPLEMENTED | `quant.py:4–18,299–348`, `D/report.md:31–40,60` ; ridge indépendant, réemploi interne. Droits par flux et diligence sur construction des barres/exécution incomplets. |

## §§5–7 — univers, données et chaîne fonctionnelle

| ID · L | Exigence | Statut | Preuve, test et écart |
|---|---|---|---|
| 5a · 65–67,81 | Registre extensible, type, négociabilité, identité, devise, unité, calendrier, horloge, fréquence, disponibilité | PARTIALLY_IMPLEMENTED | `data.py:31–42,51–98` ; prix MT5, unité price, UTC, calendrier broker-observed ; fréquence sur barre, pas sur instrument ; 2–16, pas de type future/macro. |
| 5b · 71–74 | FX, métaux, indices, énergie | PARTIALLY_IMPLEMENTED | `data.py:77–86` : EURUSD, GBPUSD, USDJPY, GOLD, SILVER, US100, US500, OILWTI `.pro` CFD ; pas d’équivalence implicite avec cash, DXY ou futures. |
| 5c · 75–76 | Taux, courbe, obligations, volatilité et crédit | PARTIALLY_IMPLEMENTED | `treasury.py:44–47`, `T/macro:17` ; 2/10/30 ans US et pente 2s10s en observation ; pas de crédit, volatilité implicite, taux réels/Japon/Bund dans la recherche. |
| 5d · 77–79 | Crypto, actions/secteurs et macro | PARTIALLY_IMPLEMENTED | `data.py:68–85`, `runtime.py:348–357` ; classes crypto/equities configurables, pas de panier livré ni calendrier de surprises macro. |
| 5e · 83 | Refus de substitution silencieuse et de doublon exact persistant | IMPLEMENTED_AND_VERIFIED | `data.py:158–171,237–243` ; `T/data:43`, `T/audit_invariants:34` : symbole voisin refusé, alias inter-import refusé. Pas un contrôle d’équivalence économique. |
| 6a · 85–89 | Réutilisation des fournisseurs et du mécanisme de secrets | PARTIALLY_IMPLEMENTED | `runtime.py:45–52,241–252,405–412,430–437`, `data.py:212–236` ; historique existant + Trésor public, pas d’adaptateur XASSET Bybit/Yahoo/OpenBB ; disponibilité réelle hors périmètre. |
| 6b · 91 | Vérifier les 16 séries FRED/ALFRED et leurs droits | BLOCKED | `D/report.md:58–60` : examen partiel DGS10/VIXCLS, pas d’autorisation établie ; DGS2, DGS30, DFII10, DFF, T10Y2Y, T10YIE, DTWEXBGS, DCOILWTICO, DCOILBRENTEU, CPIAUCSL, UNRATE, M2SL, WALCL, BAMLH0A0HYM2 non qualifiées. `treasury.py:1,44` n’est pas FRED. |
| 6c · 95 | Pagination, incrément, retries, backoff et limitation | PARTIALLY_IMPLEMENTED | `data.py:218–294`, `runtime.py:241–250` ; pages 3 j, 3 tentatives, pauses exponentielles, 50 ms entre pages, recouvrement par défaut 2 barres ; pas de reprise durable de chaque page ni quota partagé. |
| 6d · 95 | Idempotence, conservation du premier reçu et trou dans le recouvrement | IMPLEMENTED_AND_VERIFIED | `data.py:158–183,244–246` ; `T/data:13,25,57` : première insertion unique, conflit refusé, trou récupéré avec **24** barres de recouvrement sur source factice. |
| 6e · 96 | UTC, DST, fermeture, jour férié et intersection de sessions fournie | IMPLEMENTED_AND_VERIFIED | `sessions.py:24–45,62–103`, `validation.py:361–372`, `T/session_data_quality:13,21,40`, `T/qualification:16` ; calendrier synthétique et heure ambiguë. |
| 6f · 96,99 | Exploitation réelle de ces calendriers | PARTIALLY_IMPLEMENTED | `runtime.py:73–89,107,281–288`, `UI:308–318` ; trous affichés fermetures incluses, origine du calendrier non attestée ; S3. |
| 6g · 97–98 | Horodatages événement, clôture, publication, réception, OHLCV, spread, cotations | PARTIALLY_IMPLEMENTED | `data.py:20–22,102–136`, `T/data:13,36`, `shadow.py:72–81`, `T/shadow:86` ; volumes tick/réel distincts ; +5 s modélisé, bid/ask ponctuel, pas de publication historique observée. |
| 6h · 99 | Trous, obsolescence, prix aberrants, contrats et ajustements | PARTIALLY_IMPLEMENTED | `data.py:119–136`, `runtime.py:102–127`, `T/data:36` ; enveloppe OHLC positive finie et fraîcheur ; pas de roll, splits, ajustements actions ni classification robuste des outliers économiques. |
| 6i · 100,104 | Macro : date de disponibilité, refus du futur et des conflits | IMPLEMENTED_AND_VERIFIED | `treasury.py:18–47`, `T/macro:17,26` ; disponibilité à réception, publication inconnue, D1 observation seule. |
| 6j · 100–104 | Vintages, absence de répétition M1, réduction explicite | PARTIALLY_IMPLEMENTED | `runtime.py:63–70,348–357`, `treasury.py:44–47` ; contexte hors entraînement, pas de base millésimée ; réduction par disponibilité/couverture, pas d’optimisation dynamique des horizons. |
| 6k · 101 | Pas de remplissage à travers un trou ; entrées observées disponibles à décision | IMPLEMENTED_AND_VERIFIED | `quant.py:42–56,159–219`, `T/quant:36`, `T/audit_invariants:19`, `T/validation:51`, `T/qualification:26` ; chemin incomplet exclu, dépendance tardive filtrée en mode observé. |
| 6l · 102 | Manifestes, couverture et qualité par actif/fréquence | PARTIALLY_IMPLEMENTED | `research.py:451–464`, `runtime.py:121–127`, `T/research:38` ; hash et effectifs par campagne, pas de manifeste indépendant versionné de chaque extraction. |
| 7a · 106–116 | Fournisseur → quant → observation → agent → expérience | PARTIALLY_IMPLEMENTED | `runtime.py:241–264,379–401`, `proposer.py:137–147`, `T/research:9` ; panel partagé, mais les événements persistés ne déclenchent pas une investigation. |
| 7b · 117–122 | Challenge → validation → registre → monitor → prédiction | PARTIALLY_IMPLEMENTED | `research.py:488–493`, `validation.py:443–534`, `release.py:128–141`, `T/validation:134` ; supervision externe requise, aucune activation automatique. |
| 7c · 123–130 | Retour modèles, calibration, registre, mémoire, dashboard | PARTIALLY_IMPLEMENTED | `shadow.py:120–129`, `runtime.py:442–452`, `UI:231–245`, `T/qualification:167` ; retour de drift, pas de boucle modèle/calibration → chercheur. |
| 7d · 133 | LLM limité aux propositions, calculs et décisions séparés | PARTIALLY_IMPLEMENTED | `proposer.py:20–32,78–97`, `research.py:255–257,490–493`, `T/quant:47`, `T/proposer:42` ; pas de statistiques LLM admises, isolation des données/permissions à compléter. |

## §§8–13 — moteurs quantitatifs

| ID · L | Exigence | Statut | Preuve, test et écart |
|---|---|---|---|
| 8a · 137–139 | Rendements log, accélération, z MAD sans normalisation future | IMPLEMENTED_AND_VERIFIED | `quant.py:32–60`, `T/quant:36`, `T/audit_invariants:19` ; historique contigu, médiane/MAD sur passé, reprise après disponibilité des dépendances. |
| 8b · 137–139 | Volatilité réalisée, rangs, ATR, bp, volume relatif, momentum, spread, session | PARTIALLY_IMPLEMENTED | `runtime.py:114–127`, `quant.py:17`, `treasury.py:47` ; volatilité 12 rendements et rang pour l’observation, pente macro seulement ; autres transformations non offertes au DSL. |
| 8c · 141–143 | Pearson et Spearman simultanés sur rendements synchronisés | IMPLEMENTED_AND_VERIFIED | S1, `quant.py:223–249`, `ctb/quant.py:361–370` ; vérification inverse avec n connu, pas d’inférence prédictive. |
| 8d · 141–143 | Rolling, stabilité, changement, IC, n effectif, régime et qualité | PARTIALLY_IMPLEMENTED | `runtime.py:134–141,536–551`, `monitoring.py:89–125`, `T/monitoring:11` ; fenêtres et ruptures, pas de trajectoire rolling complète ni d’IC/n effectif par cellule. |
| 8e · 141–143 | EWMA, partielle, information mutuelle, cointégration et stationnarité ; Kendall/DCC si utiles | NOT_IMPLEMENTED | `quant.py:237–239,312–333` : deux méthodes seulement ; orthogonalisation interne ≠ corrélation partielle. Extensions conditionnelles non requises sans bénéfice établi. |
| 8f · 145 | Fréquences réellement supportées | PARTIALLY_IMPLEMENTED | `data.py:20`, `quant.py:93–97`, `UI:301–302` : M1, M5, M15, H1, H4 ; M30 et D1 prix absents. |
| 9a · 149–151 | A→B/B→A, lag positif et horizon distinct sur grille, trous | IMPLEMENTED_AND_VERIFIED | `quant.py:206–219,252–281`, `T/quant:20`, `T/qualification:152`. Pour k=h=1, rendement entre clôtures t+1 et t+2 ; signal inverse injecté à t+2 retrouvé. |
| 9b · 149–153 | Simultané, délai négatif placebo et réaction immédiate | IMPLEMENTED_AND_VERIFIED | `lead_lag.py:9–25`, `T/qualification:58`, `W:62` ; offsets −1/0/+1, dernier à visée descriptive uniquement. |
| 9c · 149–157 | Grille minute/jour, groupes, absence, distribution, amplitude et stabilité | PARTIALLY_IMPLEMENTED | `research.py:350–365,398–414`, `quant.py:364–391` ; grille automatique 1 ou 3 barres, H4 1 seule, horizon distinct ; signe empirique, n, gain et folds, pas de distribution du délai ni null systématique par paire. |
| 9d · 155,159 | Études d’événements, Granger/VAR/IRF, entropie, PCMCI, stationnarité | NOT_IMPLEMENTED | `lead_lag.py:9–25`, `quant.py:252–296` ; corrélation décalée et filtres d’événements ≠ event study complet. Méthodes lourdes conditionnelles, aucune identification causale prétendue. |
| 9e · 155–159 | Non-linéarité, facteurs communs, désynchronisation, coûts | PARTIALLY_IMPLEMENTED | `quant.py:284–348`, `T/correction_research:9,22`, `T/audit_invariants:95` ; termes carrés, alignement exact et contrôle de redondance ; ni marché asynchrone modélisé ni coûts. |
| 10a · 161–168 | DXY/or, DXY/EUR, taux réels/or, US10Y/2Y/Nasdaq | BLOCKED | `data.py:77–86`, `treasury.py:44–47` ; DXY et taux admissibles au backtest absents. Aucune substitution par un indice FRED. |
| 10b · 169–172 | Pétrole/CAD, cuivre/AUD, VIX/SP500, Nasdaq/BTC | BLOCKED | `data.py:77–86`, `D/report.md:56–60` ; paires complètes absentes du jeu par défaut. |
| 10c · 173 | Or/argent dans les deux sens | PARTIALLY_IMPLEMENTED | `data.py:81–82`, `quant.py:271–280`, `T/qualification:152` ; seulement CFD identifiés, grille générique, pas d’étude dédiée des mécanismes. |
| 10d · 174–177 | Crypto triple, différentiel US/Japon, transmission de sessions, crédit/indices | BLOCKED | `data.py:68–86`, `runtime.py:348–357` ; facteurs et actifs complémentaires manquants. |
| 10e · 179 | Pas de signe ou probabilité forcés ; dépendances mécaniques et contre-exemples | PARTIALLY_IMPLEMENTED | `research.py:357–381,402–410,491–493`, `T/qualification:97`, `T/quant:62` ; contrôle déclaré possible, pas de cartographie devise/indice/ETF/options ni de décompte économique indépendant. |
| 11a · 181–185 | Rendement anormal, accélération, volume, volatilité, breakout, divergence, synchronisme, macro | PARTIALLY_IMPLEMENTED | `runtime.py:41,128–133`, `monitoring.py:79` ; choc de rendement à z robuste absolu ≥3,5 et rupture ; accélération calculée mais pas de détecteur complet, ni CUSUM/ATR/EWMA par session. |
| 11b · 185–187 | Événements traçables, conditions, régime, qualité et cooldown configurable | PARTIALLY_IMPLEMENTED | `runtime.py:131–133,315–339`, `T/replay_preview:56` ; ID, actif, heure, rendement, z et anti-doublon 3 barres, pas de contexte complet ni réglage opérateur. |
| 11c · 189 | Comparaison récente/historique, incertitude, fraîcheur, déduplication et embargo | IMPLEMENTED_AND_VERIFIED | `monitoring.py:32–60,79–125`, `T/monitoring:11,23,31`, `W:52` ; bascule de signe détectée, périmé écarté ; IC exploratoire non ajusté, pas de retour à la moyenne forcé. |
| 12a · 191–198 | Réutilisation et dimensions coexistantes | PARTIALLY_IMPLEMENTED | `runtime.py:114–127`, `ctb/quant.py:335–355` ; volatilité high/normal/low, tendance up/down/range, pas de transition explicite ; HMM/clustering facultatifs. |
| 12b · 195–196 | Risque, liquidité et macro | NOT_IMPLEMENTED | `runtime.py:127` fixe `risk` et `macro` à `unknown` ; taux observés ≠ régime. |
| 12c · 200 | Scores causaux, fraîcheur, abstention et relation selon régime | PARTIALLY_IMPLEMENTED | `runtime.py:102–127`, `ctb/quant.py:338–355`, `quant.py:79–99` ; percentile et ratio d’efficience, aucun conditionnement du signe ou du délai par régime. |
| 13a · 204–213 | Exploration asymétrique, règles multifactorielles, divergence et rattrapage | PARTIALLY_IMPLEMENTED | S1, `research.py:398–406`, `proposer.py:20–32` ; conjonctions de chocs ; questions L208–213 illustratives, pas de campagne explicite sur rattrapage, session ou divergence persistante. |
| 13b · 215 | Parcimonie, régularisation dans les folds et comparaison non linéaire | PARTIALLY_IMPLEMENTED | `quant.py:89–99,299–348,388–390`, `T/correction_research:9,22` ; ≤3 sources, ridge local, carrés vs linéaire ; pas d’interactions croisées ni sélection de variables par fold. |
| 13c · 217 | Graphe dirigé dynamique, attributs et niveaux de preuve | PARTIALLY_IMPLEMENTED | `runtime.py:527–531`, `UI:126–141`, `W:72` ; arêtes validées avec ID et lag, pas de signe/force/régime/version dans le flux graphe. |
| 13d · 217,525 | Hypothèse indépendante de contagion multi-sauts | NOT_IMPLEMENTED | `runtime.py:528–530`, `shadow.py:194–199` ; pas de test de chemin ni multiplication de probabilités ; extension post-MVP. |

## §14 — agent, responsabilités, cycle et interfaces

| ID · L | Exigence | Statut | Preuve, test et écart |
|---|---|---|---|
| 14.0 · 219–221 | Orchestrateur persistant réellement appelé par le runtime | IMPLEMENTED_NOT_VERIFIED | `runtime.py:153,341–346,379–418`, `ctb/server.py:950–961`, `T/runtime:55` ; pas de service démarré ici. |
| 14.1a · 225 | Observer | PARTIALLY_IMPLEMENTED | `research.py:448–455`, `proposer.py:137–144` ; données et chocs agrégés, ni historique de régimes ni diagnostic des changements de couverture par le chercheur. |
| 14.1b · 226 | HypothesisGenerator | PARTIALLY_IMPLEMENTED | `research.py:350–414`, S1 ; grille dynamique, conditionnel, quadratique, propositions filtrées ; originalité économique non mesurée. |
| 14.1c · 227 | ExperimentPlanner | PARTIALLY_IMPLEMENTED | `research.py:17–20,57–93,236–244,368–381`, `T/qualification:97` ; plan avant évaluation, règles de split et métriques surtout dans le code versionné. |
| 14.1d · 228 | ExperimentRunner déterministe et contrôle de rejeu exact | IMPLEMENTED_AND_VERIFIED | `research.py:462–493`, `T/research:9,38`, `T/correction_research:32` ; manifeste divergent refusé, essai identique réutilisé. |
| 14.1e · 229 | ScientificChallenger indépendant | PARTIALLY_IMPLEMENTED | `research.py:417–430,488–493` ; fonction déterministe distincte du LLM, intégrée au même agent, pas de recherche autonome de contre-explications. |
| 14.1f · 230 | Learning & Memory | PARTIALLY_IMPLEMENTED | `research.py:312–330,357–363`, `T/qualification:75` ; jusqu’à 512 lignes antérieures, rejet pondéré, pas d’agenda des questions ouvertes. |
| 14.1g · 231–233 | IndependentValidator, permissions et données | PARTIALLY_IMPLEMENTED | `validation.py:255–275,443–498`, `release.py:39–81`, `T/validation:134`, `D/validator-operations.md:3–14` ; coffre distinct, journal brut commun, séparation OS non démontrée, S2. |
| 14.2 · 235–239 | Prompt système effectif adapté au projet | PARTIALLY_IMPLEMENTED | `proposer.py:20–32,60–64,91–97` ; interdits, JSON, réfutabilité ; mémoire, budget et reprise délégués au code, pas de plan/justifications d’expérience dans la sortie LLM. |
| 14.3.0 · 241–245 | Cycle complet OBSERVE → LEARN | PARTIALLY_IMPLEMENTED | `research.py:148–150,242–244,280–283,465–473` ; états persistés OBSERVE, EXPERIMENT, LEARN. Découverte/challenge internes, pas de VALIDATE → REGISTER → MONITOR autonome. |
| 14.3.1 · 247 | Ressources et couverture | PARTIALLY_IMPLEMENTED | `research.py:139–168`, `runtime.py:63–70`, `T/recurring:37` ; vérification automatique, couverture minimale pas systématique pour les runs manuels. |
| 14.3.2 · 248 | Mémoire antérieure non chevauchante et signature | IMPLEMENTED_AND_VERIFIED | `quant.py:119–128`, `research.py:312–330`, `T/quant:47`, `T/qualification:75`, `T/correction_research:32`. |
| 14.3.3 · 249 | Pistes multiples, anomalies, historique, zones inexplorées | PARTIALLY_IMPLEMENTED | `research.py:383–412`, `proposer.py:137–158`, S1 ; pas d’articles ni carte explicite des lacunes. |
| 14.3.4 · 250 | Priorisation nouveauté/coût/incertitude et exploration | PARTIALLY_IMPLEMENTED | `research.py:357–365,383–411` ; classement par corrélation absolue pondérée et quotas, pas d’utilité/coût estimés ; budget parfois épuisé avant la boucle inverse. |
| 14.3.5 · 251 | Pré-enregistrement et gel | PARTIALLY_IMPLEMENTED | `research.py:236–244,379–381,456–464`, `T/research:38,63` ; transactions et empreinte de code, pas de signature du plan développemental ni vérification indépendante de chaque critère. |
| 14.3.6 · 252 | Conserver calculs, versions et erreurs | PARTIALLY_IMPLEMENTED | `research.py:255–310,456–472`, `runtime.py:394–418`, `T/research:38` ; certaines exceptions seulement loguées, pas de journal exhaustif des essais interrompus. |
| 14.3.7 · 253 | Soumission au challenger puis au validateur | INCORRECTLY_IMPLEMENTED | `scheduling.py:20`, `runtime.py:597–605` créent un protocole sans contrôles déclarés ; `research.py:370–381` produit un proxy, exclu par `validation.py:466–468`. S1 confirme. Seule la CLI `__main__.py:51–72,106` offre `--controls` ; blocage indépendant du verrou MT5. |
| 14.3.8 · 254 | Rejeter, reformuler avec justification ou enregistrer | PARTIALLY_IMPLEMENTED | `research.py:490–493`, `validation.py:537–586`, `T/research:9` ; rejet/candidat, pas de reformulation liée ni inscription directe par l’agent. |
| 14.3.9 · 255 | Mémoire, priorités et prochaine action | PARTIALLY_IMPLEMENTED | `research.py:312–330,465–480` ; pending et résumé, pas de plan adaptatif après le verdict final ou le drift. |
| 14.3.10 · 256–258 | Reprise et récurrence sous limites | PARTIALLY_IMPLEMENTED | `scheduling.py:12–29`, `runtime.py:379–418`, `T/recurring:21,37`, `T/research:9` ; campagnes historiques 7–60 j opt-in, pas de revalidation/investigation événementielle automatique. |
| 14.4a · 260–265 | Exploration déterministe et guidée | PARTIALLY_IMPLEMENTED | `research.py:350–414`, S1 ; pas de clusters, graphe, régimes ni relations dégradées utilisés pour guider la recherche. |
| 14.4b · 266–268 | Génération LLM bornée, même traitement empirique | IMPLEMENTED_NOT_VERIFIED | `proposer.py:91–102,137–172`, `research.py:386–392,483–493`, `T/proposer:11` non lancé ; `T/proposer:42` teste uniquement le retrait d’une réponse après pause. |
| 14.6a · 280–282 | Dix modes opérationnels de l’agent | PARTIALLY_IMPLEMENTED | `runtime.py:39,164–171`, `research.py:148,198–212,280–283` ; pause/échec et shadow présents, pas d’automate distinct BOOTSTRAP, DISCOVERY, LIVE_OBSERVATION, EVENT_INVESTIGATION, REVALIDATION, CHALLENGE, IDLE. |
| 14.6b · 284 | File, checkpoints, bail, pause/reprise et concurrence de workers | IMPLEMENTED_AND_VERIFIED | `research.py:198–244`, `T/research:9,53,63`, `T/recurring:21` ; révocation du travail en vol et récupération après bail. |
| 14.6c · 284 | Scheduler unique, annulation, retries bornés, durée et parallélisme configurables | PARTIALLY_IMPLEMENTED | `runtime.py:204–217,359–418`, `data.py:256–269`, `proposer.py:15–19,69,126–132` ; singleton par objet, bail par run, pas de verrou global collecteur ; un job traité, pas de plafond global de réessais de la boucle. |

### §14.5 — les 24 outils demandés, L270–278

Le contrat demandé est une **interface typée pour l’orchestrateur**. Un équivalent métier interne est signalé comme partiel ; ce n’est pas une preuve d’exposition sous le nom demandé. `proposer.py:60–81` n’offre aucun appel d’outil au modèle et rejette `tool_calls`.

| L274 · outil | Statut | Équivalent réel / test ou lacune |
|---|---|---|
| `list_market_symbols` | PARTIALLY_IMPLEMENTED | `data.py:234–243`, `runtime.py:507–508` ; catalogue résolu vs liste configurée, `T/data:43`. |
| `get_market_history` | PARTIALLY_IMPLEMENTED | `data.py:185–197`, `runtime.py:63–70`, `T/data:13` ; historique interne, filtre d’embargo porté par l’appelant. |
| `get_market_snapshot` | PARTIALLY_IMPLEMENTED | `runtime.py:92–142,219–239`, `T/observation_cache:10` ; snapshot pour le dashboard. |
| `get_macro_context` | PARTIALLY_IMPLEMENTED | `runtime.py:348–357,491–493`, `T/macro:17` ; observation D1 hors agent. |
| `get_market_regime` | PARTIALLY_IMPLEMENTED | `runtime.py:114–127` ; deux dimensions inconnues, non utilisées dans le planner. |
| `detect_market_anomalies` | PARTIALLY_IMPLEMENTED | `runtime.py:128–133`, `monitoring.py:79–125`, `T/monitoring:11`. |
| `compute_correlation` | PARTIALLY_IMPLEMENTED | `quant.py:237–249`, S1 ; résultats internes sans enveloppe complète de preuve. |
| `compute_lead_lag` | PARTIALLY_IMPLEMENTED | `quant.py:252–281`, `lead_lag.py:9–25`, `T/qualification:58,152`. |
| `compute_partial_correlation` | NOT_IMPLEMENTED | `quant.py:312–333` orthogonalise des colonnes de ridge, ne fournit pas cette mesure. |
| `run_granger_test` | NOT_IMPLEMENTED | `lead_lag.py:9–25` ne fournit que des corrélations. |
| `run_causal_discovery` | NOT_IMPLEMENTED | `research.py:350–414` ; pas de graphe causal estimé. |
| `run_event_study` | NOT_IMPLEMENTED | `quant.py:198–219` filtre des déclenchements, pas d’étude événementielle dédiée. |
| `find_similar_market_events` | NOT_IMPLEMENTED | `runtime.py:331–339` liste les derniers chocs sans recherche de similarité. |
| `generate_candidate_rule` | PARTIALLY_IMPLEMENTED | `research.py:368–406`, `proposer.py:145–158`, S1 ; génération interne. |
| `plan_experiment` | PARTIALLY_IMPLEMENTED | `research.py:236–244,350–381`, `T/qualification:97` ; protocole interne. |
| `run_backtest` | PARTIALLY_IMPLEMENTED | `research.py:483–493`, `T/quant:20` ; prévision de rendements, sans exécution économique. |
| `run_walk_forward` | PARTIALLY_IMPLEMENTED | `quant.py:402–421`, `T/quant:20` ; runner interne. |
| `evaluate_prediction` | PARTIALLY_IMPLEMENTED | `shadow.py:95–117,249–261`, `T/shadow:26` ; service autonome. |
| `compare_with_baseline` | PARTIALLY_IMPLEMENTED | `quant.py:356–391`, `T/quant:62` ; comparaison intégrée au runner. |
| `detect_data_leakage` | PARTIALLY_IMPLEMENTED | `quant.py:159–219,411–412`, `T/audit_invariants:19` ; garde-fous distribués, pas de diagnostic unifié. |
| `submit_for_validation` | NOT_IMPLEMENTED | `research.py:468–473`, `validation.py:589–615` ; commande superviseur distincte, aucune soumission autonome. |
| `search_experiment_memory` | PARTIALLY_IMPLEMENTED | `research.py:246–253,312–330`, `T/qualification:75` ; index et mémoire bornée. |
| `get_research_budget` | PARTIALLY_IMPLEMENTED | `research.py:57–77`, `proposer.py:115–132`, `UI:373` ; pas de solde consolidé temps/tokens/coûts. |
| `get_experiment_status` | PARTIALLY_IMPLEMENTED | `research.py:180–196,228–234,302–310`, `runtime.py:560–567` ; détail de campagne. |
| L276 · droits `promote_relationship` / `invalidate_relationship` | PARTIALLY_IMPLEMENTED | `research.py:255–257`, `release.py:128–141`, `T/validator_isolation:46` ; promotion interdite au chercheur, révocation globale et drift, pas de cycle ACTIVE/invalidation individuel complet. |
| L278 · allowlist, ressources, erreurs, versions et références | PARTIALLY_IMPLEMENTED | `quant.py:103–117`, `proposer.py:43–81,137–160`, `T/quant:47` ; JSON strict, pas de schéma commun d’entrées/sorties ni de preuves par outil. |

## §§15–16 — DSL, challenger et validation scientifique

| ID · L | Exigence | Statut | Preuve, test et écart |
|---|---|---|---|
| 15a · 286–290 | Schéma versionné et interprétation déterministe, refus d’état/opérateur injecté | IMPLEMENTED_AND_VERIFIED | `D/rule-v1.schema.json:5–30`, `quant.py:64–128,198–203`, `T/quant:47` ; test du parseur, signature indépendante de l’ordre des conditions, pas d’évaluation de code. |
| 15b · 290 | Symboles, plages, unités, disponibilité, taille, AND/OR/NOT, session/régime | PARTIALLY_IMPLEMENTED | `quant.py:17–18,70–99,152–203` ; 1–3 sources, 0–3 comparaisons AND, bornes par feature et fréquence ; pas de OR/NOT, arbre, session ou régime. Aucun chemin d’exécution de code généré nécessitant une sandbox. |
| 15c · 292–328 | Exemple non normatif, règle candidate sans probabilité, preuves séparées | PARTIALLY_IMPLEMENTED | `research.py:490–493`, `T/research:9`, `T/quant:47` ; statut externe au document, rejet possible, `calibrated_probability` et preuve nulles au développement ; lag 0 de l’exemple interdit. |
| 15d · 328 | Continu, UP/DOWN/FLAT et ruptures non directionnelles | PARTIALLY_IMPLEMENTED | `quant.py:215–219`, `ablation.py:77–86`, `monitoring.py:120–124` ; seul le continu est une cible DSL ; classement hors ligne et rupture descriptive distincts. |
| 16.1a · 334 | Label, latence, neutralité, coûts et taux | PARTIALLY_IMPLEMENTED | `quant.py:152–157,180,215–219`, `T/quant:20` ; log-retour de t+k à t+k+h, délai historique +5 s, entrée future ; bande neutre seulement `ablation.py:57–60`, aucun label taux/coûts. |
| 16.1b · 335 | Découverte, train, validation chronologique purgée, embargo et fit local | IMPLEMENTED_AND_VERIFIED | `research.py:350–353`, `quant.py:299–307,394–421`, `T/quant:20,36,62`, `T/validation:26,134` ; 5 folds sur seconde moitié si effectifs, label train strictement avant borne moins un pas, tests non chevauchants. Portée : fixtures. |
| 16.1c · 335,341 | Scellement prospectif, délai, liaison des données, embargo et idempotence dans un coffre | IMPLEMENTED_AND_VERIFIED | `validation.py:286–337,391–417,443–534`, `T/validation:14,42,112,125,134` ; refus avant échéance, journal étranger écarté et preuve synthétique non active. |
| 16.1d · 341 | Unicité de la période finale entre campagnes/coffres | INCORRECTLY_IMPLEMENTED | S2 ; `research.py:48–52`, `validation.py:301–305,431–438` ; le coffre contrôle ses propres intervalles, pas ceux réservés par un autre coffre dans le même journal. |
| 16.1e · 341 | Confidentialité du holdout vis-à-vis du chercheur | PARTIALLY_IMPLEMENTED | `data.py:185–197`, `research.py:171–178,312–330`, `runtime.py:442–452,520–532` ; masquage applicatif et mémoire développementale, barres dans le journal partagé et rapport détaillé si coffre configuré. Pas de preuve d’isolation physique. |
| 16.1f · 336 | Dépendance, bootstrap, IC et taille effective | PARTIALLY_IMPLEMENTED | `quant.py:370–387`, `validation.py:153–194,206–252`, `T/inference_qualification:7,23,30` ; blocs 32/64, HAC et stabilité par quarts, pas de qualification multi-session réelle. |
| 16.1g · 337 | Correction des familles gelées, rejets compris | IMPLEMENTED_AND_VERIFIED | `research.py:337–347`, `validation.py:83–89,327–335`, `T/research:49`, `T/validation:79,134` ; BY sur famille complète, garde Holm et contrôle du verdict ; pas de garantie de validité marginale. |
| 16.1h · 337 | Comptabilisation exhaustive des essais adaptatifs | PARTIALLY_IMPLEMENTED | `research.py:456–459,475–480`, `validation.py:459–468` ; grille et réutilisations enregistrées, correction seulement sur candidats retenus par famille ; pas de budget d’erreur inter-campagnes. |
| 16.1i · 338 | Historique conditionnel, cible seule, facteur commun, gain OOS | PARTIALLY_IMPLEMENTED | `quant.py:284–296,356–391`, `validation.py:66–71,138–152`, `T/quant:62`, `T/qualification:97` ; moyenne conditionnelle continue, trois références, proxy par défaut et non contrôle économique généralisé. |
| 16.1j · 339 | Contre-exemples et robustesse | PARTIALLY_IMPLEMENTED | `research.py:417–430`, `T/qualification:113`, `T/inference_qualification:7`, `T/audit_invariants:95` ; inversion, outlier, redondance, fenêtres ; pas de stress inter-fournisseur ni inventaire mécanique exhaustif. |
| 16.1k · 340 | Frais, bid/ask, slippage, liquidité et horaires d’exécution | NOT_IMPLEMENTED | `shadow.py:72–81,103–109`, `quant.py:215–219` ; cotation de fraîcheur et label de clôture future, pas de P&L ; exigible pour toute prétention économique. |
| 16.2a · 345 | Brier/BSS/RPS/log loss/calibration/couverture | PARTIALLY_IMPLEMENTED | `ablation.py:19,97–129`, `T/ablation:22,51` ; calcul hors ligne sur probabilités fournies ; pas de calibration prospective des prédictions continues. |
| 16.2b · 345–347 | Continu, gain et IC, drift, taux de signaux et calibration stratifiée | PARTIALLY_IMPLEMENTED | `quant.py:364–391`, `shadow.py:120–129,249–261`, `T/shadow:26,71` ; MSE, skill, IC et effectifs ; pas de MAE/RMSE exposés, taux rapporté aux opportunités ou calibration par régime/horizon/classe. |
| 16.2c · 345 | EV, profit factor, drawdown et net après coûts | NOT_IMPLEMENTED | `shadow.py:249–261` : MSE uniquement ; aucune preuve économique déduite des essais. |

### §16.3 — paramètres initiaux, L349–366

| L | Cible indicative | Statut | Réalité |
|---|---|---|---|
| 353 | 30–50 instruments | PARTIALLY_IMPLEMENTED | `data.py:77–98`, `research.py:73` ; 8 par défaut, plafond 16. |
| 354 | Jusqu’à 5 ans | PARTIALLY_IMPLEMENTED | `data.py:223–225`, `research.py:72`, `runtime.py:67–68` ; 93 j max par période et 20 000 pas de recherche. |
| 355 | Sept fréquences | PARTIALLY_IMPLEMENTED | `data.py:20` : cinq, voir 8f. |
| 356 | Seuil facultatif de corrélation 0,40 | IMPLEMENTED_NOT_VERIFIED | `research.py:357–365` ; pas de filtre universel, tri par amplitude ; aucun seuil 0,40 paramétrable. |
| 357 | FDR 5 % préspécifiée | IMPLEMENTED_AND_VERIFIED | `validation.py:70–71,330–335`, `T/research:49`, `T/validation:134` ; seuil dans le code, pas une garantie de taille. |
| 358 | 200 observations effectives et puissance | PARTIALLY_IMPLEMENTED | `research.py:19,365`, `validation.py:24,174–175` ; 120 paires brutes au repérage, 200 scores, 24 blocs effectifs minimum. `T/feasibility:6,15` teste la capacité, pas la puissance. |
| 359 | 5 folds si couverture | IMPLEMENTED_AND_VERIFIED | `quant.py:407–415`, `T/quant:20` : cinq folds effectivement scorés ; `research.py:19` en exige quatre pour la présélection. |
| 360 | IC 95 % | IMPLEMENTED_AND_VERIFIED | `quant.py:375–387`, `T/quant:20`, `T/monitoring:11` ; intervalle calculé, couverture fréquentiste non qualifiée. |
| 361 | Gain adapté robuste | PARTIALLY_IMPLEMENTED | `research.py:417–430`, `validation.py:54–71`, `T/qualification:113` ; skill MSE >0,001, IC positif et stabilité ; marché non qualifié. |
| 362 | Net positif si trading | NOT_IMPLEMENTED | `shadow.py:245–261` ; sorties informatives uniquement. |
| 363 | Deux ou trois facteurs | IMPLEMENTED_AND_VERIFIED | `quant.py:89–99`, `T/quant:47`, S1 ; conjonction à deux observée et cap à trois, monofacteur aussi admis. |
| 364 | Démarrage conservateur | IMPLEMENTED_NOT_VERIFIED | `runtime.py:39,174–179` ; DISABLED par défaut, RESEARCH/SHADOW explicites ; `T/runtime:24` non lancé. |
| 366 | Seuils versionnés par famille, incertitude sans promotion | PARTIALLY_IMPLEMENTED | `research.py:17–20`, `validation.py:24–30,59–71`, `T/inference_qualification:23,30` ; politiques globales versionnées, pas de justification spécifique par famille. |

## §§17–19 — registre, shadow et ablation

| ID · L | Exigence | Statut | Preuve, test et écart |
|---|---|---|---|
| 17a · 370–372 | Stockage relationnel et 14 objets logiques | PARTIALLY_IMPLEMENTED | `data.py:23–47` instruments, événements ; `research.py:21–52` runs/manifeste, plans/hypothèses, expériences/résultats, audit/mémoire ; `validation.py:31–37,537–586` rapports, relations/versions projetées ; `shadow.py:19–40` prédictions, résultats, suspensions. Pas de mémoire scientifique ni de journal de drift complets. |
| 17b · 376 | Identité, sources, cible, signe, conditions, temps et contexte | PARTIALLY_IMPLEMENTED | `quant.py:79–99`, `validation.py:568–575`, `T/validation:63` ; signature, règle et version, pas de signe de relation, session ou régime explicites. |
| 17c · 377–378 | Statistiques, preuves, provenance, incertitude, dates et motifs | PARTIALLY_IMPLEMENTED | `validation.py:40–51,488–492,557–585` ; skill, IC, q, Holm, n, blocs, artefacts et expiration ; pas de distribution calibrée, valeur économique, chronologie complète ni motif riche de rejet. |
| 17d · 380–384 | Transitions, expiration et dégradation par version | PARTIALLY_IMPLEMENTED | `research.py:255–257,332–334`, `validation.py:568–583`, `runtime.py:442–452`, `T/validation:63`, `T/qualification:167` ; projection du dernier verdict, jamais ACTIVE ; pas de machine TESTED → SHADOW → ACTIVE ni de revalidation périodique. |
| 17e · 386 | Mémoire négative et essais partiels | PARTIALLY_IMPLEMENTED | `research.py:255–330,357–365`, `T/correction_research:32`, `T/qualification:75` ; réemploi exact et pénalité des rejets, pas de collection structurée des contre-exemples ou des familles non explorées. |
| 18.1 · 392 | Qualité, fraîcheur, régime à événement | PARTIALLY_IMPLEMENTED | `runtime.py:258–264`, `shadow.py:139–169`, `T/shadow:48,86` ; contrôles activés à la collecte, pas de liaison causale événement/régime. |
| 18.2 · 393 | Relations actives admissibles | BLOCKED | `runtime.py:273–279,439`, `release.py:56–57`, `validation.py:575–578` ; artefact signé requis, aucune règle MT5 non vide recevable, zéro ACTIVE. |
| 18.3a · 394 | Cible ouverte, échéance future et cotation valide | IMPLEMENTED_AND_VERIFIED | `shadow.py:155–174,206–218`, `T/qualification:45`, `T/shadow:86,95` ; refus de fermeture traversée, cotation croisée ou écriture tardive. |
| 18.3b · 392–394 | Calendrier de toutes les entrées conforme au modèle validé | INCORRECTLY_IMPLEMENTED | S3 ; `validation.py:361–372` vs `shadow.py:172–174`, `runtime.py:281–288` ; l’origine du calendrier live reste non attestée. |
| 18.3c · 394 | Vérifier que la cible n’a pas déjà réagi | NOT_IMPLEMENTED | `shadow.py:155–177` ; le retour cible est un prédicteur, pas un veto de réaction déjà consommée. |
| 18.4 · 395 | Distribution et agrégation calibrée | PARTIALLY_IMPLEMENTED | `validation.py:97–109`, `shadow.py:188–199,219–224`, `T/shadow:26` ; point et bande résiduelle empirique éventuelle ; représentant par échéance puis signature, pas de fusion calibrée. |
| 18.5 · 396 | Contradictions, baseline et invalidation | PARTIALLY_IMPLEMENTED | `shadow.py:149–154,188–205`, `T/shadow:62,71` ; abstention si signes contradictoires par cible, même entre horizons distincts ; pas de comparaison complète des scénarios. |
| 18.6 · 397 | Émission antérieure à l’entrée, déduplication et abstention | IMPLEMENTED_AND_VERIFIED | `shadow.py:191–229`, `T/shadow:26,48,62,95` ; fixture : émission 9015, entrée 9300, fin 9900 ; refus en cas de retard ou conflit. Immutabilité applicative, pas de stockage inviolable. |
| 18.7 · 398 | Maturité, chemin manquant, baseline et suspension | IMPLEMENTED_AND_VERIFIED | `shadow.py:95–129,249–261`, `T/shadow:26,48,71` ; en attente à 9902, scoré à 9910, backfill tardif exclu, suspension après 30 pertes appariées agrégées au-delà de 105 % de la MSE de base. |
| 18.8 · 400 | Contrat de prédiction complet | PARTIALLY_IMPLEMENTED | `shadow.py:231–247`, `UI:143–165` ; ID, preuve, version, horodatage, cible, prévision, baseline, bande et issue ; pas d’ID choc, sources explicites, régime, confirmations, contradictions, qualité complète ni journal d’abstention par événement. |
| 18.9 · 402 | Affichage zéro relation, sans invention | IMPLEMENTED_AND_VERIFIED | `UI:63–85`, `W:19,93` ; rendu à zéro et politique non qualifiée, même si les statuts de données diffèrent. |
| 19a · 406–408 | Interface typée de contexte vers modèles, flag spécifique et repli | NOT_IMPLEMENTED | `ctb/server.py:110–115`, `runtime.py:174–202`, `ctb/models.py:27–48` ; flag du module, aucun branchement d’enrichissement des décisions Kairos/Jev/ensemble. |
| 19b · 410–419 | Appariement des six bras sur issues communes fournies | IMPLEMENTED_AND_VERIFIED | `ablation.py:52–129`, `T/ablation:22–58`, `T/ablation_attestation:24` ; 31/32 événements appariés, ΔBrier B−A = −0,18 **sur fixture**, rejets des doublons et informations futures. |
| 19A · 414 | Kairos sans XASSET | BLOCKED | `ctb/models.py:1–48`, `ablation.py:132–138`, `H/MODEL_COMPARISON_REPORT.md:7` ; pas de bras Kairos distinct qualifié. |
| 19B · 415 | Kairos avec XASSET | NOT_IMPLEMENTED | Idem A et aucun injecteur de contexte (`runtime.py:423–452`). |
| 19C · 416 | Jev sans XASSET | BLOCKED | `ctb/models.py:45–48`, `ablation.py:22–32`, `H/MODEL_COMPARISON_REPORT.md:9` ; Jev existant, contrat et cohorte ternaires comparables absents. |
| 19D · 417 | Jev avec XASSET | NOT_IMPLEMENTED | `runtime.py:410` réemploie la clé pour le proposant, pas un contexte Jev ; `ablation.py:61` vérifie des identités fournies. |
| 19E · 418 | XASSET seul comparable | BLOCKED | `shadow.py:245–246`, `T/shadow:26` ; retour continu sans probabilités ternaires ni cohorte réelle. |
| 19F · 419 | Ensemble calibré sur train/validation | NOT_IMPLEMENTED | `ablation.py:87–96,112–128` valide et score F fourni ; pas d’entraînement de F. |
| 19c · 421 | Gain, calibration, coût, latence, couverture, double comptage et activation | PARTIALLY_IMPLEMENTED | `ablation.py:99–150,160–205`, `T/ablation:58`, `T/ablation_attestation:24` ; attestations de producteurs, temps non certifié indépendamment, ni coût/latence comparés ni contrôle de redondance des features Jev ; aucune activation. |

## §§20–22 — terminal, API, exploitation et sécurité

| ID · L | Exigence | Statut | Preuve, test et écart |
|---|---|---|---|
| 20a · 423–425 | Navigation et intégration au terminal | IMPLEMENTED_NOT_VERIFIED | `web-next/components/TopBar.tsx:40,67`, `web-next/components/Terminal.tsx:110`, `UI:4–6`, `tests/browser_xasset.py:69–88` non lancé. |
| 20.01 · 429 | Global Market Overview | PARTIALLY_IMPLEMENTED | `UI:298–320` ; instruments, variation, dernière clôture, état, structure et volatilité, sessions absentes. |
| 20.02 · 430 | Correlation Heatmap | PARTIALLY_IMPLEMENTED | `UI:89–107,301–306,321–323`, `W:29` ; zéro distinct de manquant, n, méthode, fenêtre et fréquence ; pas d’évolution historique. |
| 20.03 · 431 | Market Relationship Graph | PARTIALLY_IMPLEMENTED | `UI:126–141`, `W:72` ; liste de 24 relations dirigées groupées, rejets écartés ; pas de signe, force, voisinage ou filtres du graphe. |
| 20.04 · 432 | Lead-Lag Radar | PARTIALLY_IMPLEMENTED | `UI:109–124,380–402`, `W:62` ; corrélations immédiates et placebos, skill développemental ; pas de distribution ou stabilité par lag. |
| 20.05 · 433 | Market Shock Monitor | PARTIALLY_IMPLEMENTED | `UI:334–338`, `runtime.py:331–339` ; z, actif affecté et heures, pas de liste de cibles potentielles. |
| 20.06 · 434 | Regime Monitor | PARTIALLY_IMPLEMENTED | `UI:314–318,326–333` ; tendance/volatilité et courbe séparée, pas de probabilités macro/risque ou de transitions. |
| 20.07 · 435 | Correlation Break Detector | PARTIALLY_IMPLEMENTED | `UI:168–180`, `W:52` ; comparaison, effectifs et intervalle, pas de rattachement des ruptures aux suspensions. |
| 20.08 · 436 | Predictive Signals | PARTIALLY_IMPLEMENTED | `UI:143–157`, `W:41` ; prévision, baseline et intervalle si disponible, horaire de fin, pas de probabilité ni d’expiration de la preuve sur la ligne. |
| 20.09 · 437 | Relationship Explorer | PARTIALLY_IMPLEMENTED | `UI:339–353` ; version, n, q, échéance, ID preuve ; pas d’historique graphique, contre-exemples ni distribution conditionnelle. |
| 20.10 · 438 | Research Agent | PARTIALLY_IMPLEMENTED | `UI:360–403` ; planification, budget et journal ; pas de mission personnalisée ni de budget API/temps restant. |
| 20.11 · 439 | Experiment History | PARTIALLY_IMPLEMENTED | `UI:378–403` ; empreintes, contrôles et résultats y compris rejets ; pas de reproduction directement depuis la vue ni détail complet des folds. |
| 20.12 · 440 | Model Performance | PARTIALLY_IMPLEMENTED | `UI:158–165,356–359` ; MSE, maturités, dégradation et motifs de blocage A–F, pas de comparaison calibrée réelle. |
| 20.13 · 441 | Data Quality | PARTIALLY_IMPLEMENTED | `UI:308–318`, `runtime.py:121–127`, `W:84,102–132` ; fraîcheur et trous, pas de détail des incidents ni couverture par séance attendue. |
| 20b · 443 | Filtres transversaux et fiche relation | PARTIALLY_IMPLEMENTED | `UI:199–203,288–291,301–306,344–352,381–383` ; classe, fréquence, fenêtre et décision ; symbole, régime, période absolue, session et fiche comparative absents. |
| 20c · 443 | Démarrer, suspendre, reprendre, arrêter et auditer | IMPLEMENTED_NOT_VERIFIED | `UI:265–285,364–377,403`, `runtime.py:578–612`, `T/research:9,63` couvre le journal, pas le parcours UI/HTTP complet. |
| 20d · 445 | Séparer observation, hypothèse, preuve, prévision et démo | PARTIALLY_IMPLEMENTED | `UI:63–85,339–361`, `web-next/components/TopBar.tsx:257–261`, `W:19,41,52,72,93,139` ; statuts et déclassement explicites sur fixtures, environnement réel non contrôlé ici. |
| 21a · 447–474 | Structure adaptée, monolithe, stockage, cache et réemploi | IMPLEMENTED_NOT_VERIFIED | `ctb/server.py:110–115,950–961`, `runtime.py:219–239,341–346`, `data.py:139–156`, `T/observation_cache:10` ; modules plats et CLI `__main__.py`, répertoire `scripts/cross_asset` indicatif. |
| 21b · 476–478 | GET instruments, data-quality, regimes, correlations, graph, events | IMPLEMENTED_NOT_VERIFIED | `runtime.py:37,502–551,614–617` ; version `/api/cross-asset/v1`, régimes dans qualité ; `T/runtime:36` non exécuté. |
| 21c · 479 | GET relations, détail, prédictions, performance | IMPLEMENTED_NOT_VERIFIED | `runtime.py:514–532,569–576,617–619`, `T/runtime:75` ; handlers présents, HTTP non exercé. |
| 21d · 480 | GET runs, hypothèses et expériences | IMPLEMENTED_NOT_VERIFIED | `runtime.py:553–567,618–620` ; hypothèses/expériences imbriquées dans le détail, routes indicatives. |
| 21e · 481 | POST autorisés, idempotents, bornés et auditables | PARTIALLY_IMPLEMENTED | `runtime.py:464–476,578–622`, `research.py:124–151,198–212`, `T/research:9` ; opt-in loopback, clé de requête et contrôle de transition, pas d’identité opérateur forte. |
| 21f · 483 | SSE/WebSocket ; MCP lecture seule facultatif | NOT_IMPLEMENTED | `UI:209–263` interroge toutes les 6 s, `runtime.py:614–622` REST seul ; aucun besoin MCP supposé. |
| 21g · 485 | Paramétrage, cadence, promotion et budgets | PARTIALLY_IMPLEMENTED | `runtime.py:174–202`, `research.py:17–20,352–353`, `shadow.py:17–18` ; flags et cadence configurables, grilles, seuils et promotion surtout constants, aucune cadence de revalidation. |
| 21h · 485 | Métriques, logs structurés, charge, cardinalité | PARTIALLY_IMPLEMENTED | `runtime.py:121–127,367–368,416–440`, `proposer.py:168–170`, `shadow.py:249–261` ; comptes et états, pas de télémétrie unifiée de durée/latence/quotas. `D/audit/CORRECTION_LOAD_PROFILE_R1.md` historique, charge non rejouée. |
| 22a · 489 | DISABLED, RESEARCH, SHADOW et PAPER explicite | PARTIALLY_IMPLEMENTED | `runtime.py:39,174–179,258–260,381–382` ; PAPER absent et non recevable ; CLI de recherche séparée du flag serveur. |
| 22b · 491 | Aucun chemin d’ordre ou compte réel pour la recherche | IMPLEMENTED_NOT_VERIFIED | `runtime.py:45–50,245–250,296`, `data.py:212–215,227–233`, `proposer.py:80–81`, `shadow.py:246` ; `allow_trading=False`, vérification démo lecture seule après lecture d’identité. Aucune instance vérifiée ici ; préservation globale des gardes non certifiée. |
| 22c · 491 | Authentification, moindre privilège, limites et secrets | PARTIALLY_IMPLEMENTED | `runtime.py:464–476,582–585`, `proposer.py:53–81,115–144`, `T/proposer:42` ; origine locale ou client local sans Origin, pas de RBAC XASSET ni de quotas distribués ; pas de code généré exécuté. |
| 22d · 491 | Signature, expiration, révocation, anti-rejeu après redémarrage | IMPLEMENTED_AND_VERIFIED | `release.py:39–81,97–125`, `T/qualification:131`, `T/validator_isolation:11,25,37,46,65` ; watermark local, publication en lecture seule et révocation. |
| 22e · 491 | Cloisonnement effectif des identités de validation | BLOCKED | `D/validator-operations.md:3–14` requiert zéro accès du runtime au coffre, mais `runtime.py:190,442–446,520–526` le lit pour le registre. Publication signée ≠ projection publique complète ; aucune preuve d’ACL séparées. |
| 22f · 493 | Abstention par défaut | PARTIALLY_IMPLEMENTED | `shadow.py:133–174,191–229`, `runtime.py:307–312`, `T/shadow:48,62,95`, `T/inference_qualification:37` ; refus périmé/conflit/preuve absente, pas de régime requis dans la DSL ; exception calendrier S3. |

## §23 — tests exigés et reproductibilité

| ID · L | Exigence | Statut | Tests et limites |
|---|---|---|---|
| 23a · 499 | Unitaires symboles, DST, features, DSL, labels, baselines, calibration et états | PARTIALLY_IMPLEMENTED | `T/data:43`, `T/session_data_quality:21`, `T/quant:20–62`, `T/ablation:22`, `T/research:9,63` ; pas de vérification exhaustive de calibration ou d’automate ACTIVE. |
| 23b · 500 | Séries synthétiques, faux positifs, signe et lags | PARTIALLY_IMPLEMENTED | `T/quant:20,62`, `T/validation:134`, `T/monitoring:11`, `T/qualification:45,58,152`, `T/correction_research:9,22` ; tailles/puissances du banc R2 non recalculées ici. |
| 23c · 501 | Point-in-time, normalisation, chevauchement, asynchronie, clôture et macro | PARTIALLY_IMPLEMENTED | `T/quant:36`, `T/validation:51,125`, `T/audit_invariants:19`, `T/macro:26`, `T/qualification:26,45` ; pas de vraie histoire révisée millésimée, S3 non couvert par ces tests. |
| 23d · 502 | Déduplication, FDR, purge, embargo, holdout, interdiction de promotion, expiration | PARTIALLY_IMPLEMENTED | `T/research:49`, `T/correction_research:32`, `T/validation:14,42,63,79,134`, `T/validator_isolation:25` ; cas inter-coffres S2 non couvert. |
| 23e · 503 | Intégration fournisseur réel, persistance, scheduler, agent, API, reprise, quotas et secrets | PARTIALLY_IMPLEMENTED | `T/data:57` factice, `T/recurring:21,37`, `T/proposer:42`, `T/research:9`, `T/validator_isolation:37` ; `T/runtime:24–75`, `H/FINAL_AUDIT_REPORT.md:13–17` non reproduits. |
| 23f · 504 | E2E observation → registre → dashboard ; shadow → mesure | PARTIALLY_IMPLEMENTED | `T/validation:134–198` couvre le transfert avec superviseur explicite, `T/shadow:26` une spécification injectée, `tests/browser_xasset.py:47–88` scénario distinct ; pas de bout en bout unique. |
| 23g · 505 | Non-régression générale backend/frontend, flag désactivé | IMPLEMENTED_NOT_VERIFIED | `T/runtime:24`, `W:19`, `.github/workflows/xasset.yml:30–40` ; seule la partie ciblée SSR exécutée, pas de suite globale ni de comparaison de décisions Jev ici. |
| 23h · 507 | Seed, configuration, modèle, empreintes, rapport, commandes | PARTIALLY_IMPLEMENTED | `research.py:57–65,104–105,456–459,475–493`, `proposer.py:35–39`, `T/provenance:7`, `D/report.md:81–105` ; bootstrap dev dérivé de l’essai, pas du seed seul ; versions externes et réextraction non figées. |

## §24 — implémentations et gates séparés

L511,525 : démarrage par sous-ensemble documenté (`D/report.md:62–79`), ordre historique des travaux non certifié ; extension à 30–50 impossible sous le plafond actuel. Une gate peut avoir une preuve plus étroite que sa phase. Les mentions d’essais réels sont des traces historiques, pas des tests de cette revue.

| Phase · L | Implémentation | Statut phase | Gate de sortie | Statut gate | Preuve / condition résiduelle |
|---|---|---|---|---|---|
| P0 · 515 | Cartographie, baseline, licences, fournisseurs | PARTIALLY_IMPLEMENTED | Plan et risques documentés | IMPLEMENTED_NOT_VERIFIED | `D/report.md:3–40`, `H/REMEDIATION_PLAN.md:5–19` ; diligence amont partielle. |
| P1 · 516 | Registre, ingestion, UTC, qualité | PARTIALLY_IMPLEMENTED | Échantillon réel reproductible | IMPLEMENTED_NOT_VERIFIED | `D/report.md:62–69,83–95`, `T/data:57` ; données réelles non relues, récupération simulée seulement. |
| P2 · 517 | Features, corrélations, lead-lag, baselines, event study | PARTIALLY_IMPLEMENTED | Synthétique et expériences réelles exécutés | PARTIALLY_IMPLEMENTED | S1, `T/quant:20`, `D/report.md:66–76` ; synthétique rejoué, campagnes réelles historiques, étude d’événement complète absente. |
| P3 · 518 | Walk-forward, holdout, FDR, états et preuves | PARTIALLY_IMPLEMENTED | Aucune promotion sans validation indépendante | PARTIALLY_IMPLEMENTED | `T/validation:79,134`, `T/inference_qualification:37` ; verrou de marché et absence d’ACTIVE ne prouvent pas l’indépendance ; S2 et ACL. |
| P4 · 519 | Outils, DSL, scheduler, mémoire, challenge | PARTIALLY_IMPLEMENTED | Un cycle autonome complet traçable | PARTIALLY_IMPLEMENTED | `T/research:9` boucle développementale, `T/validation:164–184` étapes superviseur manuelles ; S1, aucune remise automatique. |
| P5 · 520 | Observation, activation, prévision, mesure | PARTIALLY_IMPLEMENTED | Prévision datée puis résultat **ou** abstention motivée | IMPLEMENTED_AND_VERIFIED | **Gate fonctionnelle synthétique seulement** : `T/shadow:26,48,62,95` ; le déploiement prédictif MT5 reste bloqué (`release.py:56–57`), S3 ouvert. |
| P6 · 521 | Vues, graphe, journal, performance | PARTIALLY_IMPLEMENTED | Interface réelle connectée aux API | IMPLEMENTED_NOT_VERIFIED | `UI:219–245`, `runtime.py:614–622`, `tests/browser_xasset.py:69–88` ; 13 tests SSR ne prouvent pas le raccordement navigateur. |
| P7 · 522 | Comparatif modèles et ensemble | PARTIALLY_IMPLEMENTED | Rapport d’ablation reproductible et activation conservatrice | BLOCKED | `ablation.py:132–150`, `T/ablation:22,58`, `H/MODEL_COMPARISON_REPORT.md:3–16` ; pas de cohorte réelle. |
| P8 · 523 | Observabilité, sécurité, charge, reprise, documentation | PARTIALLY_IMPLEMENTED | Non-régression et critères opérationnels satisfaits | BLOCKED | `D/validator-operations.md:3–14`, `D/audit/CORRECTION_REPORT_R2.md:23–29,41`, `T/validator_isolation:11` ; capacité, isolation et calendrier non qualifiés. |

## §25 — critères d’acceptation individuels

| Critère · L | Contrat | Statut | Justification et preuve |
|---|---|---|---|
| C01 · 529 | Intégré, configurable, sans régression | PARTIALLY_IMPLEMENTED | `ctb/server.py:110–115,950–961`, `runtime.py:174–202`, `W:19` ; aucune comparaison globale flag OFF ici. |
| C02 · 530 | Historique et incrément réels, qualité, provenance et sessions | PARTIALLY_IMPLEMENTED | `data.py:218–294`, `T/data:57`, `H/FINAL_AUDIT_REPORT.md:13` ; réception simulée, couverture de séances réelle non qualifiée. |
| C03 · 531 | Candidats bidirectionnels et conditionnels non figés | IMPLEMENTED_AND_VERIFIED | `quant.py:271–280`, `research.py:383–411`, `T/qualification:152`, S1 ; deux sens au repérage, 3 plans conditionnels générés sur instruments synthétiques. Pas de promesse de tester chaque sens après limitation du budget. |
| C04 · 532 | Agent original, planification et outils autonomes | PARTIALLY_IMPLEMENTED | `research.py:438–493`, `T/research:9`, `proposer.py:137–158` ; automatisation développementale, originalité LLM et accès aux 24 outils incomplets. |
| C05 · 533 | Résultats négatifs, contre-exemples, non-répétition et poursuite bornée | PARTIALLY_IMPLEMENTED | `research.py:255–274,312–330,475–480`, `T/correction_research:32`, `T/qualification:75` ; motifs persistés, pas de stratégie systématique de réfutation et reprise après toutes les erreurs. |
| C06 · 534 | Challenger et validateur indépendants ; promotion impossible sans preuves | PARTIALLY_IMPLEMENTED | `research.py:417–430,490–493`, `validation.py:255–337`, `T/validation:79,134` ; pas de promotion directe, challenger interne, S2 et séparation OS ouverts. |
| C07 · 535 | Reproductibilité et maîtrise des fuites et sélections | PARTIALLY_IMPLEMENTED | `quant.py:394–421`, `T/quant:36`, `T/audit_invariants:19`, `T/validation:134` ; S2, dépendance et multiplicité adaptative résiduelles. |
| C08 · 536 | Versionner, réévaluer et désactiver après expiration/drift | PARTIALLY_IMPLEMENTED | `validation.py:568–585`, `T/validation:63`, `T/shadow:71` ; pas de revalidation automatique des versions, rejets de développement conservés par run. |
| C09 · 537 | Prévisions avant issue, maturité, baseline et aucune probabilité inventée | IMPLEMENTED_AND_VERIFIED | **Contrat shadow synthétique** : `shadow.py:95–117,206–261`, `T/shadow:26,48,95` ; émission, attente, MSE relative et probabilité nulle observées ; aucune prévision de marché revendiquée. |
| C10 · 538 | Dashboard réel, états et commandes agent | PARTIALLY_IMPLEMENTED | `UI:219–285,339–403`, `W:19,41,72`, `tests/browser_xasset.py:69–88` ; vues présentes, commandes et données réelles non exercées ici. |
| C11 · 539 | Apport évalué **ou blocage documenté**, pas d’enrichissement par défaut | IMPLEMENTED_NOT_VERIFIED | Branche documentaire satisfaite par `H/MODEL_COMPARISON_REPORT.md:3–16`, `ablation.py:132–150` ; `T/ablation:58` ne teste pas toutes les décisions du produit. L’expérience reste bloquée. |
| C12 · 540 | Suites unitaires, intégration, E2E, non-régression et antériorité des défauts | PARTIALLY_IMPLEMENTED | 82 + 13 ici ; `D/report.md:13,116–124`, `H/INITIAL_AUDIT_REPORT.md:7–15` historiques ; suites globales et navigateur non relancés. |
| C13 · 541 | Clés, permissions et garde-fous préservés | IMPLEMENTED_NOT_VERIFIED | `runtime.py:45–60`, `proposer.py:53–81`, `T/validator_isolation:37` ; contrôles ciblés seulement, aucun audit de secrets ou d’ACL réels. |
| C14 · 542 | Aucun ordre réel par XASSET ou le chercheur | IMPLEMENTED_NOT_VERIFIED | `data.py:212–215`, `runtime.py:45–50,245,296`, `proposer.py:80–81`, `shadow.py:246` ; chemin lu sans capacité d’ordre, absence globale non démontrée dynamiquement. |
| C15 · 544 | Zéro relation validée acceptable, sans résultat forcé | IMPLEMENTED_AND_VERIFIED | `research.py:468–473`, `T/research:9`, `W:19` ; clôture de développement sans activation et affichage zéro. N’atteste pas la suffisance de la campagne scientifique. |

## §26 — livrables, un par ligne

| ID · L | Livrable | Statut | Pièce et limite |
|---|---|---|---|
| D01 · 548 | Code intégré | IMPLEMENTED_NOT_VERIFIED | `ctb/server.py:110–115,950–961`, `web-next/components/Terminal.tsx:110` ; arbre de travail local, application non démarrée. |
| D02 · 548 | Migrations nécessaires et réversibles | PARTIALLY_IMPLEMENTED | `data.py:23–47,139–146`, `research.py:21–53`, `validation.py:255–275`, `shadow.py:19–40` ; création idempotente de bases dédiées, pas de migration live requise identifiée ni de procédure versionnée aller/retour testée. |
| D03 · 548 | Configuration | IMPLEMENTED_NOT_VERIFIED | `runtime.py:174–202`, `__main__.py:91–106` ; variables et options présentes, déploiement non testé. |
| D04 · 548 | Script de collecte | IMPLEMENTED_NOT_VERIFIED | `__main__.py:41–69,95–100`, `T/cli:5` ; commande `backfill`, pas de collecte réelle ici. |
| D05 · 548 | Script de recherche | IMPLEMENTED_NOT_VERIFIED | `__main__.py:70–88,101–106`, `T/cli:5` ; commande `campaign`, exécution hors ligne du moteur uniquement. |
| D06 · 548 | Schéma de règles | PARTIALLY_IMPLEMENTED | `D/rule-v1.schema.json:1–32`, `quant.py:64–117`, `T/quant:47` ; schéma v1 documenté, bornes supplémentaires au parseur, capacités §15 incomplètes. |
| D07 · 548 | Prompt runtime | IMPLEMENTED_NOT_VERIFIED | `proposer.py:20–32,60–64,91–97` ; adaptation réellement référencée, envoi non exécuté. |
| D08 · 548 | Contrats d’outils | PARTIALLY_IMPLEMENTED | §14.5 ci-dessus, `proposer.py:80–81`, `research.py:433–495` ; fonctions internes, contrat unifié absent. |
| D09 · 548 | Contrats API | PARTIALLY_IMPLEMENTED | `runtime.py:479–622`, `UI:10–51`, `D/report.md:105` ; routes et types, inventaire documentaire incomplet notamment `/timing`. |
| D10 · 548 | Tests | PARTIALLY_IMPLEMENTED | `tests/cross_asset/`, `web-next/tests/xasset.cjs`, `tests/browser_xasset.py`, `.github/workflows/xasset.yml` ; exécutions et lacunes §23. |
| D11 · 548 | Dashboard | PARTIALLY_IMPLEMENTED | `UI:53–408`, `W:19–132` ; détail des treize vues §20. |
| D12 · 550 | Architecture et décisions | IMPLEMENTED_NOT_VERIFIED | `D/report.md:3–11,42–52`, `H/ARCHITECTURE_REVIEW.md`, `D/validator-operations.md:5–14` ; versions historiques à confronter à la publication signée actuelle. |
| D13 · 551 | Inventaire, limitations, licences | PARTIALLY_IMPLEMENTED | `D/report.md:15–40,54–60`, `H/DATA_QUALITY_REPORT.md` ; droits par série et sources alternatives incomplets. |
| D14 · 552 | Catalogue d’hypothèses, registre d’expériences et preuves | PARTIALLY_IMPLEMENTED | `research.py:228–244,302–330`, `D/report.md:62–76`, `D/audit/AGENT_EVIDENCE.json` ; traces par campagne, pas de catalogue global reliant toutes les familles et contre-exemples. |
| D15 · 553 | Rapport OOS et contre-exemples | PARTIALLY_IMPLEMENTED | `D/report.md:71–79`, `H/SCIENTIFIC_VALIDATION_REPORT.md`, `D/audit/CORRECTION_REPORT_R2.md:7–29` ; OOS développemental et simulation, aucun verdict prospectif réel qualifié. |
| D16 · 554 | Comparaison Kairos/Jev/XASSET | BLOCKED | `D/ablation-contract.md`, `H/MODEL_COMPARISON_REPORT.md:3–16`, `ablation.py:132–138` ; rapport de blocage et scorer, pas d’ablation réelle. |
| D17 · 555 | Guide installation, lancement, supervision, pause/reprise, dépannage, désactivation | INCORRECTLY_IMPLEMENTED | `D/report.md:81–105` : commande de scellement L103 sans `--calendar` obligatoire (`validation.py:601`), coffre seul insuffisant en shadow (`runtime.py:273–308`). `D/validator-operations.md:16–21` complète publication/révocation mais ne corrige pas cette commande. |
| D18 · 556 | Rapport de clôture, résultats, commandes, blocages et backlog | PARTIALLY_IMPLEMENTED | `D/report.md:116–140`, `H/FINAL_AUDIT_REPORT.md:3–39`, `D/audit/CORRECTION_REPORT_R2.md:23–43` ; plusieurs instantanés, l’ancien constat d’absence du Master Prompt est caduc. |
| D19 · 558 | État par phase avec preuves, sans surestimation | PARTIALLY_IMPLEMENTED | `D/report.md:126–138` et §24 ici ; évaluation historique P2 plus large que les preuves actuelles sur l’event study. Les statuts de la présente revue suivent la nomenclature d’audit demandée. |

## §27 — responsabilité finale

| ID · L | Exigence | Statut | Décision |
|---|---|---|---|
| 27a · 560–562 | Audit, incréments, tests, corrections, documentation des blocages et poursuite | PARTIALLY_IMPLEMENTED | `H/INITIAL_AUDIT_REPORT.md:7–15`, `H/REMEDIATION_PLAN.md:12–19`, `D/audit/CORRECTION_REPORT_R2.md:23–43` ; traces historiques, pas de garantie rétrospective sur toutes les opérations. |
| 27b · 564 | L’agent génère, le quant mesure, le validateur décide, le registre conserve, l’UI explique | PARTIALLY_IMPLEMENTED | `research.py:350–414,488–493`, `validation.py:443–586`, `UI:339–403`, `T/validation:134` ; composants présents mais transfert manuel, admissibilité par défaut absente, S2–S3, pas de qualification marché ni réévaluation autonome complète. |

**Décisions à traiter en priorité** : rendre l’unicité des plages indépendante du coffre (S2) et vérifier la concordance des calendriers de toutes les entrées (S3) ; raccorder les contrôles économiques et la soumission supervisée (§14.3.7) ; démontrer la séparation des identités (§22e) et la puissance sur une fenêtre réalisable. Le banc R2 décrit 3 072 blocs de 64 minutes, soit 136,53 jours continus contre 93 autorisés (`D/audit/CORRECTION_REPORT_R2.md:23–29`, `feasibility.py:4–18`) : ce résultat de simulation ne qualifie pas la politique v5. L’ablation A–F demande ensuite des prédictions comparables, horodatées et appariées, pas la conversion arbitraire d’un rendement en probabilité.
