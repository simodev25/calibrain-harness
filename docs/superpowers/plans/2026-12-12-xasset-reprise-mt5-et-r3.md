# XASSET — Reprise MT5 démo et préparation R3

> Exécution ultérieure, après accord : `executing-plans`. Utiliser des tests de régression avant les changements de code ; vérifier indépendamment chaque décision de qualification. Aucun ordre, push, déploiement externe ou changement d'identité système implicite.

**Objectif :** passer de l'aperçu sur archives à un pilote de recherche sur données MT5 démo réellement observées, puis décider s'il est possible de dimensionner un test prospectif crédible.

**Approche retenue :** ne pas remplacer les instances Calibrain en service. Garder l'aperçu sur archives au port 8812 et préparer un pilote séparé, en lecture seule, avec son propre journal. En parallèle, préparer une méthode de Monte Carlo qui reflète les séances réellement disponibles, sans l'intégrer au moteur de décision. Attendre une validation complète avant d'envisager tout changement de qualification.

**Références :** [plan d'audit](2026-12-12-xasset-plan-correction-finale.md), [rapport R2](../../cross_asset/audit/CORRECTION_REPORT_R2.md), [calendrier broker partiel](../../cross_asset/audit/BROKER_CALENDAR_R1.md), [séparation du validateur](../../cross_asset/validator-operations.md).

## Départ et règles

- Dernier état vérifié : DeepSeek V4.1 Flash a répondu dans l'aperçu archives ; une de ses propositions a été testée, les huit règles de la campagne ont été rejetées. Les appels via OpenRouter et la connexion MT5 sont deux dépendances distinctes. Ne pas demander une nouvelle clé pour réparer le pont MT5.
- Dernière sonde du pont local : `(-10001, 'IPC send failed')`. Le fait qu'elle ait échoué ne prouve pas que MT5 est définitivement indisponible. Reprendre les diagnostics depuis l'état courant avant de conclure.
- Le résultat R2 est **synthétique** : **3 072 blocs M1 de 64 min**, soit **136,53 jours d'horloge minimum sans fermetures**, contre **93 jours** actuellement. Il ne démontre pas la puissance d'un effet utile avec les fermetures du compte. La politique de marché reste `NOT_QUALIFIED`.
- Aucune modification d'Auto-trade, de clé, de contrat Jev, de publication de signal, ou des instances 8800/8801. Aucune fusion des journaux live et archives. Démo **vérifiée par le pont**, jamais supposée à partir du nom du compte. Si le marché réel est détecté, se déconnecter du pilote et ne rien activer.

## Lots et critères de sortie

| Ordre | Action | Preuve de sortie |
|---|---|---|
| 1 — immédiat | Restaurer l'attachement MT5 sur le pont local en lecture seule. | Identité démo vérifiée + lecture réelle de bougies et, en séance, cotation fraîche. Aucun ordre et aucun processus existant redémarré sans accord. |
| 2 — dès que le pont répond | Lancer un pilote XASSET distinct avec horodatage et provenance réels. | Source signalée explicitement, fraîcheur visible ; reprise après panne ; une campagne de recherche reproductible et **zéro signal marché**. |
| 3 — en parallèle | Confirmer les calendriers, tester la puissance sur les séances effectives. | Rapport indépendant permettant de choisir entre une méthode compatible avec 93 jours, une cohorte plus longue à autoriser ou un maintien du NO GO. |
| 4 — conditionnel | Préparer validation indépendante et futur shadow. | Identités séparées vérifiées, protocole scellé avant sa fenêtre, conclusion positive **ou** négative après maturité ; aucun ordre. |

### 1. Pont MT5 démo fiable

**Points de contrôle existants :** `ctb/cross_asset/runtime.py:broker_source`, `ctb/cross_asset/data.py:market_key`, `docs/cross_asset/audit/live_smoke.py`.

- [ ] Identifier le terminal MT5 attendu, le binaire du pont et les contextes Wine du terminal et du pont ; comparer au lancement documenté. Capturer uniquement codes d'erreur, horodatages, versions et indicateurs `demo/read_only`, sans identifiant de compte ni secret.
- [ ] Sondage borné via le pont local du projet avec `allow_trading=False`. Attendu : compte **démo** et **lecture seule**, puis bougies fermées pour EURUSD.pro, GBPUSD.pro et USDJPY.pro (si présents dans le catalogue exact). En séance, vérifier une cotation valide et fraîche ; en période fermée, constater la fermeture et différer cette preuve, sans confondre absence de tick et panne IPC. Sans attachement, garder 8812 sur archives et documenter le blocage ; une ouverture ou relance du terminal existant est une décision opérateur si elle est nécessaire.
- [ ] Si un défaut du code du pont est prouvé, ajouter une régression simulée qui échoue d'abord : IPC indisponible → état dégradé, retries bornés, aucune bascule compte réel. Repasser le test après correction et exécuter la sonde réelle séparément. Ne pas créer une autre instance du robot pour « tester » les ordres.

### 2. Pilote de recherche sur données reçues en direct

**Points de contrôle :** `ctb/cross_asset/runtime.py` (modes et collecte), API `/api/cross-asset/v1/overview`, `research/runs`, `predictions`. Journal distinct et port loopback libre (par exemple 8813, à vérifier), sans réutiliser un journal de trading ni remplacer celui de l'aperçu.

- [ ] Démarrer XASSET en recherche seule sur un petit univers de symboles exacts, avec moteur d'ordres absent ou routes d'ordre bloquées. Commencer sans planification LLM automatique ; vérifier la provenance et les horodatages du pilote avant toute dépense. DeepSeek V4.1 Flash reste le proposeur ; un test OpenRouter, si lancé, est limité à **une campagne**, sans réessai automatique.
- [ ] Vérifier sur **deux séances ouvertes**, quand elles sont disponibles : barres attendues, reçues à temps, tardives et manquantes par symbole ; passage du flux frais à périmé, déconnexion/reprise, reprise incrémentale sans doublons. Journaliser les états et ne jamais enregistrer une archive importée comme donnée reçue en direct. Une campagne avec zéro règle validée reste un résultat valide.
- [ ] Contrôle navigateur et API : aperçu 8812 contient toujours la campagne précédente et affiche « archives » ; le nouveau pilote n'utilise l'étiquette « direct » que pendant une réception justifiée ; API des prévisions vide avec statut explicite `NOT_QUALIFIED`. Aucun bouton de trading actif. Si un changement d'UI est nécessaire, ajouter le test à `web-next/tests/xasset.cjs` avant correction.

### 3. Calendrier et test de puissance R3

**Points de contrôle :** `ctb/cross_asset/sessions.py:SessionCalendar`, `ctb/cross_asset/feasibility.py:cohort_budget`, banc `docs/cross_asset/audit/correction_stress_r2.py`. Tout nouvel essai de simulation sera documenté dans un fichier R3 distinct, avant lecture des résultats.

- [ ] Documenter, pour le compte exact et les seuls symboles du pilote, le fuseau du serveur, les horaires ordinaires, pauses, fériés et maintenances attestables, plus les changements DST. L'annonce publique de fêtes d'OANDA Europe est une source partielle, pas un calendrier complet du compte. Séparer fermeture connue, observation attendue mais absente et maintenance non documentée ; ne pas déduire les horaires d'une absence de bougies.
- [ ] Recalculer le nombre de décisions et blocs non chevauchants disponibles sous **93 jours**, avec l'intersection réelle des séances des sources et de la cible, chauffe et horizon requis. Produire un budget d'horloge et un budget de couverture distincts. Aucun remplissage de trous, aucune assimilation de barres M1 supplémentaires à des observations indépendantes.
- [ ] Figer une évaluation indépendante avec **gain en erreur de prévision de 5 %**, seuil d'inférence minimal de 0,1 % non abaissé, scénarios nuls à ce seuil (et à gain nul), effet utile sous dépendance série + fermetures réelles, pertes de séances contiguës, faux verdicts par famille. Comparaison sur les mêmes réplications, graines inédites séparées pour développement et évaluation. Conserver les critères déjà figés : borne supérieure simultanée ≤ 7,5 % pour chaque famille nulle acceptée et borne basse unilatérale ≥ 80 % pour l'effet utile, abstentions incluses. Ne pas réutiliser l'évaluation de R2 comme cible d'ajustement.
- [ ] **Décision documentée avant test de marché :** si la puissance ne tient pas dans 93 jours, comparer une méthode mieux dimensionnée à un protocole plus long nécessitant accord et disponibilité de collecte. Si aucun ne passe, rester en recherche exploratoire et garder le NO GO ; ne pas relever le plafond juste pour faire entrer un calendrier.

### 4. Préparer la preuve de marché, sans l'anticiper

- [ ] Avec autorisation, vérifier réellement avec deux identités en environnement de qualification : le runtime ne peut ni lire la clé privée ni remplacer la publication ou la clé publique, et le validateur journalise les preuves. Le runbook signé existant n'est pas une preuve d'isolation entre comptes.
- [ ] Ouvrir une **cohorte future scellée** seulement si calendrier confirmé, méthode qualifiée, capacité faisable, contrôle économique déclaré et candidat réel recevable. Fixer taille, conditions, métriques et seuils avant exposition. Attendre les outcomes ; rédiger le résultat, y compris négatif ou insuffisant. Une phase shadow sans ordres ne vient qu'après preuve recevable et approbation.
- [ ] Garder le comparatif **A–F bloqué** tant qu'il manque un Kairos distinct, une cible réellement partagée ou des prédictions authentifiées. Le comparatif n'est pas requis pour rétablir la collecte en lecture seule et ne doit pas retarder le pilote.

**Priorité recommandée : lots 1 et 2, puis décision chiffrée au lot 3.** L'accès au terminal, les séances ouvertes et un calendrier attesté conditionnent le délai ; ce plan ne fixe pas de date de validation ou de mise en service.
