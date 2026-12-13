# XASSET — audit indépendant de performance, 12 décembre 2026

**Au plafond configuré de 16 instruments**, l’observation locale M5 sur 1 000 barres prend **682 ms** avec le diagnostic lead-lag. Une mission de huit expériences consomme **2,79 s** de travail local, hors attentes du scheduler. L’émission simultanée de 16 prévisions synthétiques prend **16,74 ms** en médiane et leur évaluation **23,89 ms**. Ces chronométrages isolent le traitement local ; ils ne qualifient ni la disponibilité des données ni le délai réel événement → prédiction du §18.

**50, 100 et 250 instruments sont refusés** par les deux contrôles exécutés (`ctb/cross_asset/data.py:89-98`, `research.py:67-77`). À ces tailles, seuls les calculs directs, le stockage et une règle témoin ont été exercés. À 250, la grille exploratoire atteint déjà **8,67 s pour seulement 80 barres**. Conserver la limite de 16.

**Échantillon indépendant des conditions réelles.** Les exécutions `data_check.py --remote` ajoutent au benchmark synthétique un aller-retour réseau réel en lecture seule : M5, 8 symboles, 2 236 bougies ; 0,869 s avant / 0,803 s après sur le passage complet, 0,795 s / 0,679 s en incrémental, aucun doublon. Une observation par état : ne pas en déduire un gain de vitesse. Les secondes mesurées et les appels d'archives ne sont pas des délais événement→prévision en marché ouvert.

**Réaudit sur sources corrigées.** [Résultats après](independent_20261212/perf_after.json) ; les tableaux ci-dessous conservent le relevé initial. À 16 : snapshot avec timing **654,73 ms**, campagne **2 765,81 ms**, émission des 16 cibles **17,56 ms** en médiane, pic RSS **148,56 Mio**. À 250×80 : Pearson **1 987,44 ms**, timing **6 555,63 ms**, grille **9 012,06 ms**, pic **133,36 Mio**. Les 620 prévisions injectées maturent encore. La première tentative de rejeu a correctement refusé une fixture qui ne déclarait que les heures de la cible ; on a complété le calendrier des sources et contrôles, sans réduire les assertions. Ces petites différences entre passages ne sont pas une promesse de vitesse ni un argument pour dépasser 16 actifs.

## Protocole et reproductibilité

- Référentiel : `Calibrain-Cross-Asset-Intelligence-Master-Prompt.md:388-402` (§18, émission, abstention et maturité), `:24,421` (budgets et coûts). Aucun seuil de latence de service n’est déduit de ces lignes.
- [Script](independent_20261212/perf_bench.py) · [mesures brutes et SHA-256](independent_20261212/perf_results.json) · [lecture des archives](independent_20261212/perf_archives.py) · [coûts et empreintes des archives](independent_20261212/perf_archives.json). Depuis `calibrain-harness`, sorties JSON sur stdout :

```sh
.venv/bin/python -IB docs/cross_asset/audit/independent_20261212/perf_bench.py
.venv/bin/python -IB docs/cross_asset/audit/independent_20261212/perf_archives.py
```

Darwin 25.6.0 x86_64, Python 3.12.11, SQLite 3.51.3. Début 14:35:08 UTC. Un processus neuf par taille, en série, priorité réduite, bibliothèques numériques limitées à un fil, 100 s CPU et 150 s murales maximum par cas, surveillance RSS à 320 Mio toutes les 50 ms (arrêt réactif). CPU cumulé des cinq processus : **65,67 s**. Bases d’essai créées en répertoires temporaires puis supprimées. Aucun service lancé, aucun accès réseau, MT5, ordre ou appel fournisseur.

Flux synchrones continus : 80 ou 1 152 barres M5 par actif depuis l’époque Unix 1 767 571 200, prix initial 100, log-rendements gaussiens indépendants d’écart-type 0,002, graine `20261212 + index`. Disponibilité clôture +5 s, ingestion +10 s (hors simulation de collecte par page). Aucun trou, changement d’heure, délai variable ou concurrence. Le choix de 80 barres facilite la comparaison des noyaux ; il est insuffisant pour la sélection des expériences (`research.py:350-365`).

Temps mural `perf_counter_ns`, CPU processus `process_time_ns`, pic RSS `ru_maxrss` incluant interpréteur, imports et allocations précédentes. Médiane de trois exécutions sur les mêmes données, sans préchauffage séparé, sauf indication. Les sorties sont matérialisées ; génération, vérifications et sérialisation des preuves sont hors chronométrage des fonctions. Pas d’extrapolation à un historique pluriannuel.

## 1. Noyaux M5 × 80 — millisecondes murales / CPU

| Actifs | Features | Pearson | Lead-lag descriptif | Screening (1,1) | Grille 2 × 2¹ | Pic RSS à ce stade, Mio |
|---:|---:|---:|---:|---:|---:|---:|
| 10 | 4,36 / 4,36 | 3,80 / 3,79 | 9,31 / 9,29 | 3,63 / 3,62 | 13,19 / 13,17 | 31,81 |
| 16 | 6,88 / 6,88 | 9,41 / 9,40 | 24,78 / 24,74 | 9,06 / 9,05 | 34,25 / 34,23 | 32,18 |
| 50 | 21,71 / 21,71 | 97,52 / 97,44 | 257,08 / 256,79 | 90,24 / 90,09 | 358,31 / 357,46 | 38,12 |
| 100 | 46,69 / 46,62 | 393,31 / 392,93 | 1 073,01 / 1 071,88 | 368,33 / 367,93 | 1 420,92 / 1 420,12 | 51,90 |
| 250 | 112,57 / 112,50 | 2 345,01 / 2 342,80 | 6 500,27 / 6 492,70 | 2 232,92 / 2 230,24 | 8 667,77 / 8 654,40 | 133,16 |

¹ Une exécution de la grille complète par taille. Pearson : `N²` cellules, 79 rendements. `timing_diagnostics` : décalages −1/0/+1, 78 ou 79 observations. `screen` : rendement de la cible entre l’entrée différée et la sortie, 77 observations pour (1,1), 73/75/77 pour `{1,3} × {1,3}`. Ce sont deux mesures différentes. À 250, respectivement 62 500, 186 750, 62 250 et 249 000 lignes vérifiées, toutes les corrélations finies (`perf_bench.py:99-123`, `perf_results.json:2286-2405`). Le temps du screening (1,1) est cohérent avec le relevé post-optimisation de 2,17 s dans [QUALIFICATION_FOLLOWUP.md:13](QUALIFICATION_FOLLOWUP.md#L13), plutôt qu’avec l’ancien relevé de 22,68 s.

## 2. Collecte locale et stockage

`collect` réel, **source en mémoire**, une page par instrument, horloge fixe, UTC, catalogue fictif, SQLite et temporisation inclus. Un passage complet puis un incrémental sans nouvelles données (`perf_bench.py:169-192`). À 10 : **538,16 / 27,16 ms** murales/CPU puis **528,12 / 18,69 ms** ; à 16 : **860,08 / 43,44 ms** puis **846,43 / 30,68 ms**. Insertion de 800 et 1 280 barres, puis zéro dans les deux cas. La pause de 50 ms par page représente déjà 500 ou 800 ms (`data.py:239-250,283-290`). Aucun temps de transport broker mesuré.

Ci-dessous, `MarketData.ingest` direct sur les 80 barres, une transaction par instrument, une mesure par passage ; zéro réinsertion lors du rejeu complet. Taille logique des fichiers SQLite et annexes présents après fermeture des connexions ; journal vide de 118 784 octets inclus. Ce n’est ni le pic du WAL ni le volume d’écritures physiques.

| Actifs | Barres | Insertion ms | Rejeu ms | Après insertion, octets | Pic RSS de tout le cas, Mio |
|---:|---:|---:|---:|---:|---:|
| 10 | 800 | 18,50 | 11,03 | 225 280 | 127,90 |
| 16 | 1 280 | 26,73 | 17,60 | 299 008 | 155,93 |
| 50 | 4 000 | 81,71 | 57,67 | 659 456 | 38,46 |
| 100 | 8 000 | 173,21 | 123,72 | 1 200 128 | 51,90 |
| 250 | 20 000 | 449,79 | 319,30 | 2 842 624 | 133,16 |

Les processus 10 et 16 exécutent aussi la collecte et la recherche longue, d’où les pics non monotones. À 250, le surcroît net du journal est de 136,2 octets/barre, métadonnées et index compris, sous cette distribution uniquement.

## 3. Observation et expériences dans les limites du produit

Une mission par taille, historique de 1 152 barres/actif. `observation` directe avec fenêtre de 1 000, hors cache/API ; `Journal.start` puis dix couples `study_series` + `Agent.advance` (plan, huit essais, clôture), sans proposition externe. Les totaux additionnent les temps de ces appels, lectures incluses ; ils excluent chargement initial, snapshots, polling et attente entre étapes (`perf_bench.py:195-232`).

| Actifs | Observation sans / avec timing, ms | Plan ms | 8 essais cumulés ms | Médiane par essai ms | Clôture ms | Mission murale / CPU ms | Dont relectures ms |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 10 | 174,61 / 309,81 | 307,35 | 1 369,76 | 152,04 | 121,91 | 1 800,99 / 1 775,70 | 422,56 |
| 16 | 334,94 / 682,13 | 575,36 | 2 018,72 | 227,07 | 193,74 | 2 789,85 / 2 762,78 | 686,53 |

Pour 360 puis 960 lignes de présélection : **chaque mission** a évalué quatre règles linéaires et une quadratique avec 285 observations chacune en fenêtres croissantes et glissantes. Trois essais conditionnels par mission sans observation scorée. Huit rejets, zéro réutilisation, zéro activation par mission. Les médianes mélangent donc deux niveaux de travail. Stockage avant → après mission : 1 601 536 → 1 703 936 et 2 498 560 → 2 732 032 octets. Preuves `perf_results.json:669-725,1512-1568`.

Le scheduler attend deux secondes après chaque pas (`runtime.py:389-418`) : neuf intervalles entre dix pas impliquent **18 s d’attente théorique supplémentaire**, hors file, pour une campagne seule. Ce délai n’est pas une mesure de bout en bout.

## 4. Prédiction et maturité (§18)

`ShadowRunner.tick` direct, 20 cycles successifs par configuration. Par cycle : abstention sans règle, émission avec une règle par cible, puis évaluation deux barres plus tard sans nouvelle règle. Calendrier UTC, horloge, cotations, coefficients et intervalle **fictifs** ; vraies lectures filtrées par date d’ingestion, calculs et écritures SQLite. Aucun artefact validé, chargement de publication signée ou flux de cotations réel. Le scénario à une cible lit seulement trois instruments, quelle que soit la taille du journal.

| Actifs stockés / cibles | Abstention médiane ms | Émission médiane / p95 ms | Maturité médiane / p95 ms | Prévisions évaluées |
|---:|---:|---:|---:|---:|
| 10 / 1 | 0,43 | 3,65 / 4,35 | 1,66 / 1,91 | 20 |
| 16 / 1 | 0,45 | 3,55 / 4,18 | 1,62 / 1,86 | 20 |
| 50 / 1 | 0,44 | 3,53 / 4,21 | 1,61 / 2,00 | 20 |
| 100 / 1 | 0,48 | 4,06 / 4,69 | 1,81 / 2,04 | 20 |
| 250 / 1 | 0,43 | 3,51 / 4,21 | 1,63 / 1,90 | 20 |
| 10 / 10 | 0,48 | 10,86 / 12,87 | 14,75 / 15,70 | 200 |
| 16 / 16 | 0,51 | 16,74 / 17,28 | 23,89 / 24,78 | 320 |

p95 empirique : 19ᵉ sur 20, par lot. **620/620** lignes avec intervalle et issue `SCORED`, horodatées avant entrée, évaluées au plus tôt à la sortie (`perf_bench.py:126-166`). À 16 cibles, CPU médian émission/maturité 16,23 / 22,20 ms ; croissance de 208 896 octets pour 320 issues avec prévisions et intervalles. Les 20 cycles par règle n’atteignent pas la fenêtre de dérive de 30 (`shadow.py:17-18,119-129`). La qualité prédictive, la calibration et la tenue des échéances avec retard du fournisseur restent à établir.

## 5. Coûts observables

Sept archives locales du 12 décembre, 25 493 504 octets de fichiers principaux, WAL absents ou vides, lecture SQLite `mode=ro&immutable=1`, empreintes vérifiées avant/après. Quatre campagnes distinctes avec coûts déclarés `deepseek/deepseek-v4.1-flash` : H1 0,000143088 USD ; M5 0,000110860 ; archive `xasset-llm` 0,000159690 ; M15 0,000153028. **Total documenté : 0,000566666 USD** (`perf_archives.json:16-23,38-45,76-83,98-105,116-119`), dont 0,000253948 recoupés dans [AGENT_EVIDENCE.json](AGENT_EVIDENCE.json). Les trois autres archives n’ont pas de table de propositions. Ce relevé n’est pas une facture exhaustive. **Tokens historiques inconnus** ; 1 400 est une limite de sortie, pas une consommation. Coût fournisseur de cet audit : zéro.

## 6. Anomalies, corrections et tests proposés

Les chemins ci-dessous sont relatifs à `ctb/cross_asset/`. Aucun changement produit dans cet audit.

1. **Priorité haute — temps de première observation.** Le cache mutualise les lecteurs par tranche de 5 s, mais force `include_timing=True` même pour la seule qualité ou corrélation (`runtime.py:219-235,544-551`). À 16, écart médian de **347 ms** avec le diagnostic. Calculer le diagnostic à la demande sur le même panneau immuable. Étendre `tests/cross_asset/test_observation_cache.py:10-31` : huit lecteurs qualité sans calcul timing, puis huit demandes timing avec un seul calcul, renouvellement à la tranche suivante. Mesurer séparément premier accès et cache chaud. Le p95 agrégé historique de 6,394 ms pour 160 requêtes en 0,77 s masque un p95 qualité de 687,127 ms ([preuve R1](CORRECTION_LOAD_R1.json)).
2. **Priorité haute — relectures de campagne.** Les dix relectures représentent **24,6 %** du temps à 16, avant même le recalcul du condensat de toutes les barres à chaque pas (`runtime.py:63-70,389-401`, `research.py:448-465,481-484`). Partager un instantané borné et versionné, invalider sur modification pertinente, maintenir les contrôles d’embargo et d’intégrité. Tester reprise après ajout tardif, changement de code et réservation de holdout ; vérifier le refus attendu et l’identité des décisions sur données stables.
3. **Priorité moyenne — croissance quadratique.** Pearson recalcule les deux triangles ; les décalages inverses du diagnostic sont symétriques (`quant.py:237-249`, `lead_lag.py:17-25`). Calculer une fois par paire puis restituer les deux sens dans l’ordre actuel. Tester parité des effectifs, trous, séries constantes, horaires de disponibilité et tolérance numérique. Ne pas appliquer cette symétrie au screening directionnel (`quant.py:252-281`). Comparer CPU/RSS sur les cinq tailles.
4. **Priorité moyenne — maturité et retard.** Le traitement précède l’émission, plafonne à 128 issues et ouvre des connexions par issue (`shadow.py:95-117,131-146,206-215`). Les 23,89 ms mesurées à 16 cibles ne couvrent pas un arriéré. Grouper les lectures et écritures en lots bornés, conserver le contrôle de fraîcheur à l’insertion. Tester 129 échéances, chemins tardifs, absence de doublons et dépassement des 20 s de cotation / 45 s d’ingestion (`validation.py:29`).
5. **Priorité moyenne — traçabilité budgétaire.** `proposer.py:15-19,35-39,77-89,162-170` conserve le coût mais perd les compteurs ; une réponse mal formée peut être rejetée avant lecture de l’usage. Conserver séparément les nombres de tokens d’entrée/sortie et le coût si disponibles, sans texte fournisseur. Tester par réponses locales valides, incomplètes et invalides, distinction zéro/inconnu et déduplication par campagne.
