# Jev Forex Read-Only Observer Implementation Plan

> **For agentic workers:** use `superpowers:executing-plans` inline; `- [ ]` tracks each step.

**Goal:** Mesurer la première visibilité réelle des décisions M15 et enregistrer les états et cotations de contrôle sans intervenir sur MT5.

**Architecture:** Processus autonome de recherche, uniquement des GET vers l’API loopback du moteur. SQLite privé, filtre Forex compte/modèle/cadence, horodatage après réception et validation en fin de fenêtre. La sonde n’importe aucun client d’inférence ou d’ordre. Aucun déploiement dans le moteur.

**Tech Stack:** Python, aiohttp, SQLite, pytest.

**Spec:** [protocole prospectif](../specs/2026-12-17-jev-forex-prospective-preflight.md).

## Global Constraints

- 17 paires Jev 1.14, démo vérifiée, lecture seule. Pas de modification active, d’ordre, de push ou de redémarrage.
- Mesurer la disponibilité réelle, seuil clôture +20 s ; aucun label capturé, aucun horodatage rétrospectif.
- Sonde réussie seulement avec au moins 16/17 états complets à temps sur chacune de trois clôtures consécutives. Une observation ancienne ou un changement de compte ne peut faire passer la sonde.
- La phase payante reste bloquée sans sonde suffisante et sans implémentation testée des plafonds et de l’évaluateur bid/ask. Pas de démarrage avant les dates scellées.

## Review Focus

1. Repli hors démo, changement de compte, de route ou de cadence : refuser.
2. Horodatage d’envoi différent de la première disponibilité : ne pas antidater.
3. Décision incomplète ou d’un autre horizon : différencier disponibilité et admissibilité.
4. Bid/ask ancien ou croisé, label et état privé : ne pas les exporter comme données utilisables.
5. Rediffusion / perte de connexion : pas de doublon et pas de résultat « vert » fabriqué.

### Task 1: Observation et journal

**Files:** `research/jev_forex_observer.py`, `tests/test_jev_forex_observer.py`.

**Interfaces:** `observe_bar(source, journal, study, bar, *, clock, wait, grace_s=60)` enregistre exactement une ligne par paire ; `Study` fixe la liste et l’identité déjà vérifiée. `HttpSource` ne sait lire que l’API locale et ne suit pas les redirections.

- [x] Tests : +20/+21 s de visibilité ; primaire incomplète/retry ; ancien timestamp, mauvais modèle/compte, M5 ou manuel ; compte changé au contrôle final ; bid/ask propre, croisé ou périmé ; stockage sans label et aucun doublon.
- [x] Lancer les tests : échecs attendus avant le module.
- [x] Implémenter le plus petit observateur avec source et horloge injectables. Fermer chaque barre avec les manquants explicites ; ne conserver que les champs nécessaires de l’état. Vérifier la démo avant toute lecture de décision ou de prix.
- [x] Revue indépendante : bloquer si la liaison MT5 ou la synchronisation du compte échoue, vérifier l’état complet et projeter explicitement les sous-champs avant stockage. Anciens résultats de l’observateur non qualifiants.
- [x] Contrôle ciblé (124 réussis) et suite officielle (1 899 réussis, 7 ignorés) ; aucun code du moteur modifié.

### Task 2: Mesure sur le compte démo

- [x] Démarrer la sonde renforcée sans modèle sur trois clôtures ou arrêter tôt si une clôture ne peut plus atteindre le seuil.
- [x] Consigner le nombre de paires à temps, tardives et manquantes, provenance et limites ; ne pas assimiler un timelapse de cotations agrégées à un parcours intégral d’exécution.
- [x] Interdire la phase payante après la clôture bloquante de 10:15 UTC. Un contrôle de diagnostic distinct peut localiser l’incident mais ne remplace pas une qualification complète.

### Task 3: Rejeu des coûts hors ligne

**Files:** `research/jev_forex_paths.py`, `tests/test_jev_forex_paths.py`.

**Interface:** `quote_outcome(snapshot, quotes, *, received_at, covered) -> Outcome | None`. Entrées stationnées au même instant pour A/B/C, prix broker simulés, aucun accès terminal depuis ce module.

- [x] Tests sur les deux côtés du spread, ordre des temps, trous >60 s, limites de 30 s à l’entrée/sortie, écart de stop, et stop/target ambigus au même horodatage.
- [x] Voir le rouge, puis fournir une fonction pure. Refuser les horizons au rollover ; ne pas déduire une couverture à partir des prix eux-mêmes quand la preuve de source manque.
- [x] Vérifier que le résultat s’intègre à `Outcome` sans ajouter une deuxième fois le spread ; garder le stress +1 pb dans l’évaluateur existant.
- [x] Revue indépendante : préserver l’ordre prouvé du broker et décliner l’entrée si un même horodatage n’a pas de quote commune prouvable. Frontières testées.

### Task 4 : Préparer le budget et les requêtes sans les lancer

**Files:** `research/jev_forex_budget.py`, `research/jev_forex_predictions.py` et leurs tests.

- [x] Tests rouges puis verts pour journal de réservations, aucune réexpédition, arrêt sur coût/identité inconnus, longueur JSON, une question par bras et vrais coûts confirmés.
- [x] Gardes locales : 3 400 appels au plus à réserve unitaire 0,001 USD, calendrier figé, TypeSafe seul, aucun retry ni fallback ; la version datée est imposée dans le corps transmis et vérifiée dans la réponse. Le test intercepte le POST sans réseau et vérifie aussi l’absence de renvoi après HTTP 429 et le refus d’un état tronqué.
- [ ] Confirmer l’acceptation effective du modèle daté par System One seulement après validation de la source, sans renvoi sur l’alias. Le GET public du catalogue ne remplace pas ce contrôle.

### Task 5 : Point d’entrée prospectif

**Files:** `research/jev_forex_runner.py`, `tests/test_jev_forex_runner.py`.

**Interface :** `dispatch_close(journal, store, book, study, run_id, close, ask, *, clock) -> list[str]` ; `require_qualified(journal, bars)` ; `snapshot_for(run_id, row, close, market_id)`.

- [x] Tests : refus sans trois clôtures qualifiées, une seule réservation par paire admissible, A/B facturés et C gratuit, paire inadmissible ignorée, réservation non expédiée marquée `interrupted` et jamais refacturée, entrée verrouillée sans `JEV_FOREX_RUN_APPROVED=1`.
- [x] Voir le rouge, puis le plus petit planificateur. Le budget refuse toute clôture hors fenêtre figée ; `run_session` observe avec `grace_s=20` pour respecter l’échéance +30 s.
- [x] Suite officielle verte (1 910 réussis, 7 ignorés). Aucun appel réseau dans les tests ; aucun code du moteur modifié.
- [ ] Démarrage réel : interdit tant que `require_qualified` échoue sur trois clôtures consécutives.

### Correctif d’instrument — 17 décembre 2026

- L’observateur revérifiait `/api/overview` (point lourd : `COUNT` sur `decisions`, vues
  compte) à chaque tour d’une seconde. Pendant la rafale de clôture, ce point ralentit et
  faisait perdre des tours, gonflant la latence mesurée (11/17 à 10:30 au lieu de 17/17).
- Corrigé sous TDD : `/api/mt5` (identité légère) à chaque tour, contrôle complet au départ
  et à la fin avec réessai borné, et refus de sceller si le contrôle final échoue. La source
  n’est pas assouplie ; seule la mesure cesse de se tromper.


## Journal d’exécution — 17 décembre 2026

- À 10:15 UTC, `observer-probe-v2` s’est arrêté avant de sceller la première barre sur un contrôle de cohérence. L’ancien message ne permet pas de désigner le contrôle fautif.
- Le témoin GET indépendant a constaté **0/17 lignes primaires visibles à +20 s et 0/17 à +75 s**. La lecture ultérieure a corroboré l’absence des lignes M15 de 10:15, alors que le schéma des 17 lignes de 10:00 passe le parseur. La qualification de la source échoue, indépendamment du contrôle MT5 du collecteur.
- Le journal HTTP du moteur confirme 143 réponses 200 à la liste des décisions entre 10:15:00 et 10:15:20 UTC, sans lecture de détail issue de ces listes dans cette fenêtre. Les événements Forex ne montrent aucune demande modèle déclenchée pour cette clôture ; la cause précise de l’interruption MT5 reste non confirmée.
- `path-smoke.json` : un chemin EURUSD historique de 240 min vérifié en lecture seule sur démo, 25 tranches valides, 27 228 cotations, sans inclusion dans la réserve. Ni la couverture future ni le rendement ne sont estimés par ce contrôle.
- Le diagnostic sans modèle `observer-diagnostic-v3` distingue les causes de refus sans baisser les seuils ; le témoin bougie/décision vérifie si le prix M15 est visible avant la ligne du moteur. Il ne valide pas rétroactivement la clôture échouée.
- **Cause identifiée** : la clôture de 10:15 n’a produit **aucune** décision, pas un retard. La liaison MT5 du moteur a décroché (barre clôturée figée à 10:00 à 10:16 et 10:20, `stale_quote` 31–37 s, aucun événement Forex). Les clôtures saines (10:00, 10:30) rendent les 17 décisions visibles en 5–16 s.
- Une nouvelle sonde `observer-probe-v4` démarre sur 10:45, 11:00 et 11:15 avec l’instrument corrigé.
- **Faisabilité de la sélection** : sur les 42 clôtures déjà présentes (680 lignes primaires, 17 paires), 136 lignes portent un événement et 134 passent aussi les gardes dures, soit ≈3,2 opportunités par clôture. Sur 71 clôtures par séance, cela dépasse le plafond de 5 fenêtres par paire et par jour (85/jour). La rareté des événements n’est donc pas le facteur limitant attendu ; le plafond et la disponibilité de la source le sont.
- `observer-probe-v4` à 10:45 : 5/17 à temps, 12 tardives, 0 manquante, 2 admissibles, bloqué. Or la base du moteur montre les **17 lignes visibles entre +16,47 s et +18,37 s**, donc toutes dans l’échéance. **L’écart vient encore de l’instrument, pas de la source.** Mesure en cours de la latence réelle des points d’API pendant la rafale avant toute nouvelle correction.
- Règle : ne pas relâcher l’échéance +20 s. Tant que l’observateur ne mesure pas la source fidèlement, il ne peut ni qualifier ni disqualifier.
- Aucun lancement payant, manifeste scellé, ordre ou déploiement. La réserve de janvier est intacte, et aucun verdict économique n’est possible.
- Le [catalogue public OpenRouter du modèle daté](https://openrouter.ai/api/v1/models/typesafe/jev-1.14-20261014/endpoints) annonce TypeSafe `20261014`, à 0,042 USD/million de tokens d’entrée et 0 en sortie. La [documentation System One](https://openrouter.ai/docs/guides/community/typesafe-sdk#model-ids) indique que les identifiants qualifiés sont transmis tels quels. L’acceptation du POST daté n’a pas encore été testée côté fournisseur ; le test local confirme uniquement le contenu envoyé.

### Options écartées à ce stade

- Utiliser `decision.ts` ou rejouer une ligne plus tard reviendrait à antidater la disponibilité. Impossible de compter ces décisions.
- Attendre au-delà de +20 s ou déplacer le point d’entrée changerait l’expérience. Cela ne qualifie pas la variante convenue et n’a pas été fait.
- Lire la bougie ou l’aperçu M15 est un témoin indépendant utile, mais cet aperçu n’est pas une preuve que les gardes de la décision primaire étaient disponibles. Ne pas s’en servir pour alimenter A/B.
- Publier localement un événement complet avant l’appel du moteur pourrait découpler un futur essai de la réponse Jev de production. C’est une autre source, hors du périmètre « sans modification du moteur » ; aucun changement n’a été effectué.

### Diagnostic de latence — 17 décembre 2026

Mesure en lecture seule sur la base du moteur, sans appel de modèle. Pour chaque clôture,
l’instant de première visibilité est `ts + latency_ms` (la ligne est écrite après le retour
du modèle ; `ts` seul la daterait trop tôt).

| Clôture UTC | Décisions écrites | Début `decide()` | Première visibilité | > 20 s |
|---|---:|---:|---:|---:|
| 10:00 | 17/17 | +4,76 à +5,06 s | +5,12 à +6,09 s | 0 |
| 10:15 | **0/17** | — | — | — |
| 10:30 | 17/17 | +10,88 à +13,94 s | +11,55 à +15,58 s | 0 |

- La clôture de **10:15 n’a produit aucune décision**, pour aucune paire : ce n’est pas un
  retard mais une interruption. Entre 10:14 et 10:22, aucun événement Forex ; `COTTON.pro`
  signale encore à 10:16 et 10:20 que la dernière barre clôturée est celle de **10:00**, et
  `stale_quote` (31–37 s) à 10:17 et 10:21. La liaison MT5 du moteur a décroché autour de
  10:15, puis s’est rétablie avant 10:30.
- Les clôtures saines (10:00, 10:30) rendent les 17 décisions visibles bien avant +20 s.
- La première mesure de l’observateur à 10:30 (11/17 à temps) était **biaisée par l’instrument** :
  il revérifiait `/api/overview`, un point lourd, à chaque tour. Corrigé : identité revérifiée
  par `/api/mt5` à chaque tour, contrôle complet au départ et à la fin, avec réessai borné.
  Le défaut était dans la mesure, pas dans la source.
- Conséquence : la qualification échoue sur **une clôture réelle manquée**, pas sur un retard
  généralisé. Elle reste non acquise tant que trois clôtures consécutives ne passent pas.
