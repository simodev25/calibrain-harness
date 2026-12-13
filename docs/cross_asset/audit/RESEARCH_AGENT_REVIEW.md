# Agent de recherche — audit indépendant du 12 décembre 2026

**Verdict : recherche exploratoire réelle, autonomie partielle.** L’agent exécute des calculs reproductibles, reprend un journal et utilise des résultats passés pour modifier ses choix. La boucle s’arrête à une décision de développement. Sur 12 campagnes terminées, **156 décisions = 141 calculs hors cache + 15 réutilisations**. Parmi les 141, 95 ont au moins un pli évalué, 46 aucun ; 31 ont un gain MSE positif. **Tout est rejeté**, sans probabilité calibrée, validation indépendante ni promotion. Ces répétitions contrôlées représentent 76 signatures de règles, pas 141 découvertes indépendantes.

Périmètre : questions utilisateur §§9–10 selon le mandat ; référence `Calibrain-Cross-Asset-Intelligence-Master-Prompt.md` §§14–17, lignes 219–386. Les numéros de code ci-dessous sont relatifs à `ctb/cross_asset/`. Preuves : [synthèse et empreintes S](independent_20261212/agent_summary.json), [missions R](independent_20261212/agent_runs.json), [contre-épreuve mémoire M](independent_20261212/agent_memory.json). Les références de lignes concernent la capture livrée.

## Missions exécutées

Copies SQLite neuves, uniquement tables `instruments` et `bars` des archives publiques MT5 `xasset-llm` et `xasset-m15-followup`. La première, ancienne, ne comporte pas de table d’embargo ; celle de la seconde est vide. Aucun état de recherche importé. `Agent.advance` réel, et `Runtime._work_once(None)` pour la reprise de A et M15 ; cadence historique M15 appelée avec date de référence fixée. Aucun service lancé ou contacté, aucune connexion à un compte, aucun ordre, aucun appel réseau ou modèle. Disponibilité historique modélisée clôture +5 s, pas une preuve d’ingestion en temps réel (`data.py:20–22,185–197`, `quant.py:152–166`).

Intervalles UTC 2026, fin exclue. « Grille » = combinaisons examinées, y compris sans observations ; « scorés » = lignes avec `n>0`, cache compris. « Calculs » = `attempted` hors cache, même si les fenêtres sont insuffisantes.

| Mission | Fenêtre, instruments | Barres | Grille | Plans | Calculs | Scorés |
|---|---|---:|---:|---:|---:|---:|
| A, M5 | 19 oct.–2 nov., 4 | 11 078 | 48 | 12 | 12 | 8 |
| B, M5 | 2–16 nov., 4 | 11 126 | 48 | 12 | 12 | 8 |
| B_seed / B_cold, chacune | B, autre graine / journal vierge | 11 126 | 48 | 12 | 0 / 12 | 8 |
| B_plus | B + WTI | 13 885 | 80 | 12 | 12 | 9 |
| DSL | A + condition impossible injectée | 11 078 | 48 | 4 | 1 | 2 |
| Replay, M5 | 19 oct.–16 nov., 5 | 27 715 | 80 | 12 | 12 | 11 |
| M15 automatique | 19 nov.–3 déc., 8 | 7 353 | 224 | 8 | 8 | 5 |
| Empty, M15 | 13–14 sept., hors archive | 0 | 224 | 0 | 0 | 0 |
| prior, M5 | A sans US500 | 8 331 | 24 | 24 | 24 | 16 |
| warm / cold, chacune | B sans US500, avec / sans prior | 8 367 | 24 | 24 | 24 | 15 |

Sources : S:1003–fin ; M:209,3453,6736. A et B utilisent EURUSD, or, argent, US500. Les autres fenêtres se recouvrent ; les copies vierges réexécutent volontairement les essais. Les sondes annulées, en échec ou limitées à la file ne sont pas incluses.

## Constats prioritaires et tests correctifs

### P1 — Même expérience, autre intervalle de confiance (§§14.3, 16, 17)

Changer seulement la graine réutilise 12/12 preuves identiques. Ajouter WTI change l’empreinte du **panel entier**, donc la clé d’essai et la graine du bootstrap. Entre B et B_plus, sept règles communes gardent les mêmes contrôles et les mêmes plis ; aucune n’est réutilisée. Les quatre IC disponibles changent tous. Exemple `68b0b33f`, US500 → EURUSD, contrôle or : IC95 du gain MSE `[-3,613e-10 ; 8,039e-11]` puis `[-3,567e-10 ; 8,392e-11]`. Aucun verdict inversé ici. Risque de rééchantillonnage opportuniste et de surcomptage. S:424–721 ; R:2534,6935 ; `research.py:448–459,475–493`, `quant.py:369–382`.

**Test/correctif :** garder le manifeste global pour la sélection, mais calculer l’identité statistique sur les entrées effectivement utilisées, dates, contrôles, règle, code et politique. Exiger même graine, IC et référence de réemploi si seul un symbole étranger change ; invalider si un contrôle ou une observation utile change.

### P1 — La boucle de promotion n’est pas opérationnelle (§§14.1–3, 16–17)

`OBSERVE` regroupe découverte, hypothèses et plan ; `EXPERIMENT` traite un plan par pas, challenger compris ; `LEARN` marque la clôture. Les rejets n’arrêtent pas les plans suivants. Aucun passage automatique vers validation, enregistrement, suivi et reformulation. `Journal.record` refuse `ACTIVE` (S:934) ; `relationships()` du journal est vide. Le runtime lit séparément le registre du coffre et projette une dégradation. Les modes configurables sont `DISABLED`, `RESEARCH`, `SHADOW`, distincts des statuts des jobs. `research.py:236–244,255–283,332–334,438–495`, `runtime.py:39,379–401,423–452`.

Le coffre séparé exige un calendrier, des candidats et contrôles déclarés ; la qualification MT5 est explicitement **fausse**. Le chemin supervisé prévoit scellement futur, non-chevauchement, rapport réutilisé, BY et Holm sur la famille scellée, puis lecture du registre. Cela ne corrige pas la sélection adaptative du développement. Aucune isolation de permissions système entre acteurs n’a été démontrée ni aucun coffre ouvert ici. `validation.py:26,255–275,286–337,443–469,501–538,569–578`. **Conserver le verrou** ; tester une soumission unidirectionnelle supervisée sur environnement de qualification, avec refus des données exposées, du second scellement et de toute promotion par le chercheur. Journaliser les transitions et la prochaine action.

### P1 — Supervision : statut trompeur et blocage en tête (§14.6)

Après M15 `COMPLETED`, deux appels à la même cadence, dont un avec seulement deux symboles, rendent `SCHEDULED` et le même ID. La clé ignore l’univers et le budget ; le retour anticipé précède les contrôles de couverture. Pas de second calcul observé. Autre sonde : huit jobs en attente, bail du premier détenu ; après deux pas, les huit restent `OBSERVE`. Au relâchement seul le premier avance. Erreurs d’entrée connues traitées, mais la boucle générale journalise certaines exceptions toutes les 2 s sans compteur terminal visible. Ce dernier point relève de la lecture de code. S:936–956 ; M:3–29 ; `scheduling.py:12–29`, `research.py:124–168,214–226`, `runtime.py:379–418`.

**Test/correctif :** distinguer créé, déjà terminé, protocole différent et bloqué, sans rouvrir une fenêtre interdite. Réserver le premier job disponible avant proposition, borner retries et durée, tester deux workers, une erreur persistante et une reprise après expiration. `Runtime.start` protège une instance seulement (`runtime.py:204–206`) ; pas de test de deux services.

### P2 — Contradictions, provenance et motifs (§§14.4, 15, 17)

Le DSL v1 fermé contrôle types, symboles, horizons, opérateurs numériques, trois sources et trois conditions maximum. Les entrées invalides, statut et probabilité imposés sont refusés. `AND` seul ; pas de `OR`, `NOT`, sessions, régimes, classes UP/DOWN/FLAT ni cible de rupture dédiée. Rendement logarithmique continu uniquement. Les doublons exacts sont normalisés, pas les bornes redondantes. `return > 0 AND return <= 0` passe, donne **0 activation sur 2 704 chemins** avant contrôle et consomme un essai. La règle injectée manuellement reçoit `model-proposal`, comme le rejeu : **cette étiquette ne prouve pas une génération**. S:910–935 ; R:11074–11136 ; `quant.py:63–128,193–219`, `research.py:386–392`.

Sur les 69 calculs hors cache de R, les 20 sans score ont pourtant un contrôle planifié. La sortie sans pertes omet `comparison`, donc le challenger ajoute `MISSING_COMMON_FACTOR_BASELINE` et `UNSTABLE_ACROSS_WINDOWS` sans pouvoir mesurer la stabilité. Même tout rejeté, le résumé indique `INDEPENDENT_HOLDOUT_REQUIRED` ; B_seed affiche 12 rejets pour zéro calcul nouveau ; Empty est `COMPLETED/INSUFFICIENT_COVERAGE`. `quant.py:364–367`, `research.py:417–430,465–473`. **Tests :** intersecter les bornes avant allocation ; distinguer impossible, non mesuré, non robuste et déjà évalué ; utiliser une provenance liée à une réservation vérifiable et un statut `NO_CANDIDATE` distinct.

## Mémoire, diversité et réalité scientifique

- **Mémoire active mais étroite.** B charge douze signatures antérieures sans revisite ; même ordre et mêmes preuves que B_cold. Contre-épreuve à trois instruments : warm consulte 24 signatures, en revisite six ; 10 des 12 rangs `screen` diffèrent du témoin cold et six des 24 plans changent de signature. Pas de gain démontré. Seules les 512 dernières lignes admissibles, terminées avant la fenêtre, même marché et cadence, hors réemploi, alimentent le classement ; coefficient 0,7 sur certains rejets, sans pondération par leur nombre ni adaptation du modèle. La mémoire par signature ne distingue pas les contrôles. S:722–909 ; M:31–208,3453,6736 ; `research.py:312–330,350–381`. Tester antécédents contradictoires par contrôle/régime et version, et exclusion des fenêtres chevauchantes.
- **Diversité limitée.** Hors cache : 70 grilles linéaires, 15 variantes quadratiques, 52 chocs conditionnels dont 44 sans score, quatre suggestions externes dont une sonde manuelle. Aucune origine `reverse` dédiée : les deux sens sont dans la grille mais le remplissage antérieur peut épuiser le budget. Seuils fixes ±1,5 et 0, facteur supplémentaire et proxy par ordre lexical. Avec trois instruments, les 27 chocs à deux sources n’ont plus de quatrième instrument pour le contrôle pourtant requis. Tester faisabilité avant allocation, réserver les contre-exemples et mesurer la couverture des familles. `research.py:350–414`, `quant.py:252–281`. Le contexte LLM contient des comptes de chocs ; pas de recherche autonome de littérature, de graphe ou de contre-exemples dans ce chemin, ni de catalogue complet des 24 outils du §14.5 (`proposer.py:137–157`, `runtime.py:614–622`).
- **Calculs vérifiables.** Présélection avant la moitié, politique et plans persistés avant score ; les empreintes des données et du code sont revérifiées, pas de sceau cryptographique des plans eux-mêmes. Ridge, baselines historique/cible/facteur, plis chronologiques expansifs et glissants, purge, embargo d’une barre, tests sans chevauchement intra-pli, IC par blocs. Les assertions vérifient les dates des plis enregistrés. Challenger déterministe dans le même processus, sans campagne adverse indépendante ; `n` n’est pas une estimation complète d’effectif indépendant. Pas de calibration probabiliste, performance nette, stress fournisseurs ou preuve live. `research.py:17–20,236–244,417–430,448–493`, `quant.py:299–315,356–421`.
- **Reprise et budgets.** A : processus enfant arrêté normalement après pause à 2/12, tentative bloquée pendant pause, nouveau journal dans le parent, dix plans restants achevés. Bail acquis/refusé/récupéré à temps simulé +301 s. Annulation après gel : deux plans, zéro résultat. Retirer une barre après gel produit `FAILED/FROZEN_MANIFEST_MISMATCH`. Budgets 1 et 32 acceptés, 0 et 33 refusés ; neuvième job refusé. Pas de coupure brutale pendant écriture testée. S:386–423,957–1001 ; R:2–120 ; M:3–29 ; `research.py:67–77,145–150,198–226,462–464`.

## Propositions historiques et originalité

S:26–385 rapproche par signature les tables `research_proposals`, `research_experiments`, le journal et les exports JSON. Quatre traces locales `deepseek/deepseek-v4.1-flash` : M5 octobre 3 règles retenues/3 essayées ; M15 0/0 ; H1 automne 3/2 ; M5 décembre 0/0. Cinq essais historiques rejetés. Les deux derniers dossiers recoupent [AGENT_EVIDENCE.json](AGENT_EVIDENCE.json):20–60,82–123. Les coûts sont déclaratifs ; ni attestation fournisseur, ni preuve d’un nouvel appel. Le plafond de trois réservations sur 24 h est **par base**, pas global ; une réservation par run, budget ≥4, trois suggestions au plus, délai HTTP 35 s, 1 400 tokens de sortie. Quatre archives distinctes ne démontrent donc pas un dépassement local. Lecture seule de `proposer.py:15–39,53–76,91–136,162–172` ; quotas fournisseur non exercés.

**Rejeu actuel des trois règles M5 archivées** : même empreinte des données, code différent. Les horizons 6 et 8 et les combinaisons à trois sources dépassent les gabarits de base 1/3 ; originalité relative à la grille, pas preuve de nouveauté scientifique. `d626e18e` : n=238, gain MSE −1,522 % ; `c6a53eae` : n=289, +0,425 %, seulement 2/5 plis positifs, IC95 du gain absolu `[-5,38e-9 ; 9,19e-9]` ; `b96aef10` : n=0. Tous rejetés. S:28–151 ; R:12996–13390. Sur H1, la troisième proposition non exécutée est cohérente avec la limite actuelle `budget // 4` pour un budget de huit, sans inférer la cause historique exacte.

## Reproduction hors ligne

Depuis `calibrain-harness`, avec `.venv` Python 3.12.11 et les archives locales citées dans S (les deux dossiers du 12 décembre sont nécessaires à la première commande) :

```bash
.venv/bin/python -B docs/cross_asset/audit/independent_20261212/agent_probe.py
.venv/bin/python -B docs/cross_asset/audit/independent_20261212/agent_memory.py
```

[Sonde principale](independent_20261212/agent_probe.py):22–87,89–138,155–263 ; [contre-épreuve](independent_20261212/agent_memory.py):6–58. Les scripts réécrivent leurs JSON et nettoient leurs copies `agent_tmp_*`. Comparer signatures, décisions, métriques et empreintes, pas UUID, PID ou horodatages. S:1–25 identifie les fichiers réels ; le seul HEAD Git ne suffit pas à les identifier. Aucun changement produit.
# Addendum du réaudit local

Les nombres initiaux du rapport ci-dessous sont conservés : `before/agent_summary.json` et `before/agent_runs.json`. Le [rejeu après](independent_20261212/agent_after_replay.txt) vérifie à nouveau pause/reprise et mémoire de développement. Sur la variante avec un flux inutilisé, **7/7 règles communes** aux deux campagnes réutilisent désormais les mêmes IC et plis (contre 0 réutilisation et 4 IC modifiés avant). Les règles contradictoires sont rejetées par le DSL ; les bornes redondantes ont la même signature. La première réexécution du script s'est arrêtée sur la contradiction, comme attendu côté produit ; on a rendu la sonde capable de mesurer les deux comportements sans supprimer l'assertion côté produit. `SCHEDULED` sur une campagne terminée, soumission et usage des anomalies restent ouverts. Source des preuves : [avant](independent_20261212/before/agent_summary.json), [après](independent_20261212/agent_summary.json), [contre-épreuve de mémoire](independent_20261212/agent_memory.json).
