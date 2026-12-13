# XASSET — Plan de correction et de qualification

> **Exécution ultérieure :** utiliser `executing-plans` pour les lots locaux après validation de ce document. Un test rouge avant chaque changement de comportement ; preuve verte et décision explicite à la sortie de chaque lot. Aucun commit ni déploiement implicite.

**Objectif :** fermer les points d'audit restants et prouver, indépendamment de la rentabilité, que XASSET sait distinguer une relation vérifiée d'un résultat non concluant.

**Architecture retenue :** conserver Calibrain, SQLite, le collecteur MT5 lecture seule et la publication Ed25519. Préférer un durcissement progressif à une réécriture : les défauts prioritaires concernent l'inférence, la provenance et les frontières d'accès. Faire évoluer la recherche et le dashboard sans exposer les chemins d'ordres.

**Références :** [registre XA-01 à XA-15](../../cross_asset/audit/FINDINGS_REGISTER.json), [suivi de qualification](../../cross_asset/audit/QUALIFICATION_FOLLOWUP.md), [comparaison des notes](../../cross_asset/audit/BEFORE_AFTER_COMPARISON.md), [contrat A–F](../../cross_asset/ablation-contract.md). Le fichier Master Prompt n'était pas disponible lors de l'audit : si la version canonique est retrouvée, comparer au référentiel utilisé avant la clôture.

## Contraintes et décision actuelle

- Dernière note d'audit indépendante publiée : **5,55/10**. Le **10/10** est la cible de qualification, pas une conclusion attendue. Aucun barème ou seuil ne doit être ajusté après lecture du jeu d'évaluation.
- **NO GO prédictif ; GO conditionnel pour la recherche locale en lecture seule.** Aucun ordre, changement d'Auto-trade, activation d'enrichissement Jev, déploiement, changement de droits OS ou modification de secrets sans autorisation appropriée.
- Séparer trois preuves : conformité du logiciel, contrôle du risque statistique, valeur prédictive prospective. Un résultat négatif bien documenté peut qualifier la plateforme de recherche, jamais prouver un avantage prédictif.
- Le dernier stress test a donné **3 faux verdicts sur 160 nuls**, **64/64** effets forts retrouvés ; ce petit échantillon ne démontre ni le contrôle par type de nul, ni la puissance aux effets utiles. Les deux passes précédentes utilisent des graines différentes, donc ne pas attribuer leur écart au correctif.
- Hors de ce plan d'écriture : achat/licence, création de comptes techniques et collecte continue sans autorisation. Ces dépendances sont des blocages, pas des raisons pour substituer un fournisseur ou fabriquer une preuve.

## Ordre d'exécution et sortie des lots

| Lot | Priorité | Dépend de | Effort d'ingénierie indicatif | Sortie observable |
|---|---|---|---:|---|
| 0. Baseline immuable | P0 | — | 0,5–1 j | Version code/data/test figée ; statut de chaque XA confirmé |
| 1. Validateur statistique | P0 | 0 | 3–5 j | Comparaison appariée sur stress inédit, taille et puissance par scénario |
| 2. Calendrier et qualité | P1 | 0, en parallèle de 1 | 2–4 j | Calendrier broker vérifié, couverture et ruptures de données auditables |
| 3. Droits et preuve signée | P1 | 0 ; vérification avec 2 | 2–4 j + accès | Séparation vérifiée sous deux identités, pas seulement dans des fixtures |
| 4. Prospective réelle | P1 | 1–3 + candidat admissible | 1–2 j de préparation + maturation | Test non réutilisé, rapport signé, résultat positif ou négatif réel |
| 5. Science et autonomie | P1 | 0 ; nouvelles validations après 1 | 3–5 j | Méthodes et revisites reproductibles ; pas de prétention causale |
| 6. Comparaison modèles | P1 | 4 + contrat/capacité Kairos | 2–4 j + collecte | Prédictions A–F appariées ou blocage factuel ; aucun faux bras |
| 7. Exploitation et réaudit | P2 | 0 ; clôture après les lots requis | 2–4 j | CI, package, charge, relecture indépendante et verdict par périmètre |

**Ordre de grandeur : 15,5–29 jours d'ingénierie cumulés**, soit environ 18–34 avec marge de 15 %, hors délais externes et attente de données. Ce n'est pas une date de mise en service. La maturation se chiffre par cadence, sessions ouvertes, horizon, nombre de candidats et dépendance — pas par durée nominale de calendrier. Ne pas sceller un H4 irréalisable sous le cap actuel de 93 jours.

## Points à contrôler en priorité

1. Des séries nulles à queues lourdes ou à volatilité changeante ne doivent pas passer parce que seul un résultat groupé est bon ; un vrai effet faible ne doit pas être masqué par un validateur qui s'abstient toujours.
2. Une session fériée ou une heure DST ambiguë est différente d'une barre attendue manquante. Une barre tardive ou corrigée ne devient pas rétroactivement disponible.
3. Un runtime ne doit pas pouvoir signer ni réutiliser un rapport expiré, révoqué ou antérieur à la dernière version acceptée.
4. Un protocole effectivement signé ne prouve pas l'identité, l'heure ou le contenu des prévisions : chaque bras doit livrer sa propre preuve datée.
5. Un redémarrage ou un échec de worker ne donne pas le droit de reproduire un test final ou de rejouer une campagne identique sur les mêmes données.

## Tâches de correction

### 0. Figer la référence — XA-01, XA-02, XA-04 à XA-09

**Entrées :** archives M5/M15/H1, JSON d'audit, suites `tests/cross_asset/`, `web-next/tests/xasset.cjs`, `tests/browser_xasset.py`.

- [ ] Enregistrer commit, empreintes des fichiers locaux XASSET et des archives, versions Python/Node, sorties de tests et un identifiant de campagne sans réécrire les preuves existantes.
- [ ] Rejouer `python -m pytest -q tests`, `npm --prefix web-next test`, `npm --prefix web-next run build` et `python tests/browser_xasset.py` ; comparer aux résultats historiques (1 255 Python, 2 ignorés ; 99 frontend). Expliquer les écarts, ne pas les déclarer à priori régressions.
- [ ] Pour tout point déjà marqué corrigé, repasser son test existant (PIT, redondance affine, alias, payload, H4, file, coverage, statuts). Si rouge, corriger et figer un nouveau témoin avant de poursuivre.

### 1. Qualifier l'inférence — XA-03, XA-08

**Fichiers :** `ctb/cross_asset/validation.py` (`score_models`, `_verdict`), `docs/cross_asset/audit/qualification_stress.py`, nouveau `tests/cross_asset/test_inference_qualification.py`.

- [ ] Rédiger et figer avant exécution le plan de simulations : nuls saisonniers et persistants, changements de variance, queues lourdes, valeurs influentes, données manquantes par session, effets faibles et modérés injectés. Utiliser des graines distinctes pour mise au point et évaluation. Conserver la même graine et les mêmes données pour comparer les méthodes sur une réplication donnée.
- [ ] Ajouter `test_single_regime_or_outlier_cannot_promote` et `test_missing_inputs_do_not_inflate_skill` ; provoquer une divergence par rapport au contrat de seuils. Comparer le validateur actuel à un test apparié avec blocs adaptés à la cadence et à la dépendance, calculés sur données de développement. Évaluer faux verdicts, abstentions, puissance et leur intervalle, par scénario et taille, pas seulement en moyenne.
- [ ] **Critères proposés à approuver et à sceller avant simulation** : alpha nominal 5 %, borne supérieure unilatérale simultanée à 95 % de la fréquence de faux verdicts ≤ 7,5 % pour chaque famille de nuls autorisée, et puissance ≥ 80 % pour l'effet minimal pertinent défini avant test. Fixer la taille des répétitions pour estimer ces bornes (viser au moins 1 000 réplications par famille, puis calcul de précision). Compter les abstentions parmi les effets manqués. Si un scénario ne passe pas : restreindre explicitement le périmètre avant un nouveau test indépendant ou garder le NO GO ; ne pas reclasser ses résultats.
- [ ] Rejouer l'archive et le handoff synthétique. Toute modification du contrat de verdict, d'échantillonnage ou d'effet doit changer la version du validateur. Les relances sous version précédente restent consultables mais non actionnables.

### 2. Qualifier calendrier et données — XA-06, XA-08, XA-10, XA-15

**Fichiers :** `ctb/cross_asset/sessions.py` (`SessionCalendar`), `data.py` (ingestion, timestamps et provenance), `quant.py` (`rows_for`), nouveau `tests/cross_asset/test_session_data_quality.py`.

- [ ] Obtenir et archiver source, période et autorisation du calendrier pour chaque couple broker/instrument retenu : ouverture/fermeture, fériés, pauses, DST. Vérifier les observations à cheval sur une fermeture réelle et un changement DST. Distinguer horizon scientifique et horaire d'exécution ; sans calendrier exact pour un actif et un horizon, abstention.
- [ ] Tester `test_holiday_differs_from_missing_expected_bar`, `test_dst_fold_does_not_invent_an_interval` et `test_provider_revision_does_not_backdate_availability`. Ajouter au rapport des compteurs séparés : fermé, attendu, observé à temps, tardif, chemin futur manquant et réellement scoré. Fermer explicitement la couverture sessions/roll pour les instruments retenus ; exclure les autres plutôt que masquer une rupture.
- [ ] Publier par fournisseur une fiche droits, fréquence, unités, mapping, latence de publication, disponibilité et vintages. MT5 démo et Trésor quotidien sont les sources disponibles déjà vérifiées. **FRED/ALFRED ne passe en recherche qu'avec droit confirmé et mécanisme de millésime as-of testé** ; à défaut, maintenir le blocage ou choisir une source primaire autorisée. Jamais de répétition d'une série D1 à chaque barre intraday.

### 3. Séparer les accès et éprouver le cycle du valideur — XA-08, XA-13

**Fichiers :** `ctb/cross_asset/release.py` (`read_publication`, `build_publication`), `runtime.py`, nouveau `tests/cross_asset/test_validator_isolation.py`, runbook d'exploitation à créer sous `docs/cross_asset/`.

- [ ] Préparer un environnement approuvé à deux identités. Le runtime n'a que la clé publique et la lecture de la publication ; le validateur détient la clé de signature et le coffre. Définir les écritures permises dans le journal de collecte, l'emplacement du watermark, les garanties contre rollback et le chemin de rotation/révocation.
- [ ] Tests de comportement : `test_runtime_cannot_write_validator_artifacts`, `test_expired_or_revoked_release_cannot_issue` et `test_restart_preserves_release_watermark`. Vérifier sous les **identités réellement distinctes** le refus d'accès en écriture et l'arrêt des émissions après révocation ; couvrir aussi la reprise des résultats déjà émis. Ne pas confondre test de signature avec test des droits OS.
- [ ] Runbook de redémarrage, rotation, indisponibilité/coffre, et panne de session. Pas de provisionnement réel ni de permission modifiée dans le dépôt ou sur la machine avant accord.

### 4. Sceller puis attendre la preuve de marché — XA-10

**Entrées :** calendrier vérifié, fenêtre future admissible, contrôle économique déclaré avec `campaign --controls`, artifact et code versionnés, superviseur distinct. **Interface :** `seal_campaign` / `validate_campaign` dans `ctb/cross_asset/validation.py`, puis shadow lecture seule.

- [ ] Avant de lancer une collecte, documenter instruments, contrat du rendement, baselines, seuil, taille nécessaire en blocs, dépendance, causes d'abstention et critères d'arrêt. En l'absence de candidat recevable — dernier H1 **8 rejets** — conserver le NO GO, chercher sur des fenêtres disjointes et ne pas allonger/change le protocole après observation.
- [ ] Simuler d'abord `test_sealed_run_refuses_early_or_repeated_evaluation` et `test_shadow_emits_before_entry_and_scores_only_when_mature`. Sceller ensuite une cohorte **future** réellement alimentée. Après échéance, produire MSE/skill, IC, couverture, dégradation et abstention avec références et comparaison aux baselines. Un résultat négatif est enregistré comme tel ; aucun raccourci vers l'activation.
- [ ] Après une validation réelle seulement, ouvrir une période shadow indépendante et évaluer chaque émission arrivée à maturité. Pas de prédiction probabiliste à partir d'un point de rendement non calibré. Aucun ordre.

### 5. Compléter science et autonomie — XA-12, XA-13

**Fichiers :** `ctb/cross_asset/lead_lag.py`, `quant.py`, `research.py` (`prior_evidence`, `_make_plans`), `monitoring.py`, `web-next/components/XAsset.tsx`.

- [ ] Préenregistrer un modèle non linéaire parcimonieux (terme quadratique ou interaction; sélection train uniquement) et des placebos à délai inversé/perturbation en séance. Tests : effet quadratique injecté retrouvé, facteur commun sans valeur incrémentale rejeté, leader inverse correctement orienté, effet qui disparaît rejeté hors échantillon. La comparaison doit distinguer prévision, causalité et co-mouvement ; ne pas déclarer une contagion sans test sur une famille distincte.
- [ ] Dédoublonner les revisites sur la combinaison période/données/règle/méthode, pas sur la seule signature de règle. Autoriser une revisite sur nouvelles données avec justification. Test `test_restart_does_not_repeat_same_frozen_trial_but_accepts_new_snapshot` ; conserver raisons des rejets, budget CPU/appels, épuisement et mémoire de développement non chevauchante. Ne jamais donner à l'agent le contenu d'un test final réservé.
- [ ] Exposer dans XASSET : qualité par source, statut du validateur et de son calendrier, graphe dirigé lié aux preuves, filtres d'actif/période/session et journal de revisites. Test navigateur sur refus, absence, données périmées et états concurrents. Les estimations non confirmées portent un état distinct.

### 6. Mesurer les modèles sur la même cohorte — XA-11

**Fichiers :** `ctb/cross_asset/ablation.py` (`inspect_cohort`), `docs/cross_asset/ablation-contract.md`, `tests/cross_asset/test_ablation.py`.

- [ ] Vérifier fournisseur, licence et version du **Kairos distinct** ; ne pas assimiler Jev/System One ou DeepSeek à Kairos. Geler A–F, cible DOWN/FLAT/UP ou autre cible réellement partagée, budget, source horodatée des prédictions/outcomes, latence maximale, et calendrier de cohorte. Définir la traduction ou le recalibrage des réponses sur train uniquement ; ne pas classer le rendement ponctuel XASSET comme probabilité.
- [ ] Ajouter un test refusant un bras absent, une réponse tardive, un horodatage non prouvé ou un export rejeté par la provenance. L'empreinte externe du protocole ne suffit pas à attester les réponses. Mesurer aux mêmes instants Brier/BSS, calibration, couverture et abstentions par bras, IC appariés, latence et coût. Présenter succès **ou** dégradation, jamais un score sur une union de cohortes.
- [ ] Si Kairos ou la cible commune reste indisponible, tenir le comparatif **A–F bloqué**. Un éventuel comparatif réduit nommé différemment ne ferme pas ce point. Aucun enrichissement Jev par défaut.

### 7. Exploitation, non-régression et nouvel audit — XA-09, XA-14 et clôture

**Fichiers :** `.github/workflows/xasset.yml`, `tests/browser_xasset.py`, `docs/cross_asset/audit/` (nouveau rapport daté, sans écraser l'audit).

- [ ] Exécuter la CI hermétique sur les plateformes supportées, tester l'installation du package dans un environnement de qualification, vérifier les dépendances d'outillage (notamment les avis `pip` documentés), capturer la charge runtime concurrente au cap de 16 instruments et seulement ensuite envisager l'extension. Séparer microbenchmark, latence API et ingestion live. Documenter CPU/RSS, p95, requêtes, erreurs, taille stockage et arrêt/reprise ; seuils d'exploitation fixés avant la charge.
- [ ] Rejouer la régression complète, smoke UI sur archive et fixture, puis smoke MT5 démo lecture seule (`python docs/cross_asset/audit/live_smoke.py`) sans activation d'ordres. Garder les résultats négatifs et expliquer toute différence. Vérifier que XASSET désactivé ne modifie pas l'exécution Calibrain.
- [ ] Exiger un réaudit indépendant reprenant **les dix dimensions et les poids existants**. Référencer une preuve par XA, et ne fermer un point que si sa preuve passe. Tout P0 non résolu interdit le GO opérationnel. Séparer le verdict « plateforme de recherche » du verdict « moteur prédictif » ; une note révisée découle des preuves, jamais de la cible demandée.

## Dépendances qui peuvent arrêter le chemin critique

| Dépendance | État avant lancement | Action si elle manque |
|---|---|---|
| Référentiel indépendant, archives et suites existantes | Disponibles localement sauf Master Prompt exact | Continuer sur référentiel de la conversation avec réserve explicite ; incorporer le fichier exact si fourni |
| Calendrier et droits de données, vintages | Calendrier réel à obtenir ; droits FRED de recherche non confirmés | Limiter l'univers et dissocier le flux facultatif ; pas de cohortes inventées |
| Identités distinctes et emplacement d'évidence | Architecture et signatures testées, séparation réelle à approuver | Tests locaux de code possibles ; ne pas déclarer la séparation déployée |
| Candidat recevable et données futures mûres | Aucune relation réelle validée | Geler un test seulement quand faisable ; conserver NO GO en attendant ou si résultat négatif |
| Kairos distinct et cible commune | Pas de fournisseur distinct vérifié dans le catalogue | Aucun A–F réel ; poursuivre les tâches indépendantes |

**Séquence conseillée après approbation : lots 0 et 1 d'abord ; préparer 2 et 3 en parallèle, sans action sensible ; engager 4 seulement après leurs preuves.** Les lots 5 et 7 peuvent progresser sans attendre une issue positive des marchés.
