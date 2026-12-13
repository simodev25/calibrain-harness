# Plan de correction — Scraper Gold et ses cinq clones

> **Exécution ultérieure :** utiliser `superpowers:executing-plans` en direct, ou `superpowers:subagent-driven-development` si la délégation est choisie. Chaque lot commence par un test qui reproduit le défaut et se termine par sa vérification. Ce document ne lance ni déploiement ni opération MT5.

**But.** Séparer définitivement la simulation historique des ordres MT5, rétablir un Backtest reproductible et vérifier chaque modèle avec ses propres contraintes de marché.

**Architecture proposée.** Conserver le moteur de rejeu et les paramètres par modèle. Pour le direct, remplacer l’envoi d’actions issues d’un rejeu complet par une boucle qui décide sur des cotations nouvelles et sur un état confirmé par le courtier. Partager la définition du symbole, des unités et du modèle, pas l’état simulé du portefeuille. Un simple changement de libellé ou un filtre supplémentaire sur la trace ne résout pas les écritures croisées ni les doublons.

**Tech stack.** Python, SQLite, pont MCP/MT5, pytest, Next.js et Playwright.

**Spec.** [Routage par symbole](../specs/2026-12-13-symbol-model-routing-design.md) et [qualification MT5](2026-12-13-scraper-gold-demo-qualification.md). La revue du 13 décembre invalide les affirmations antérieures de couverture complète de Stop all et de préparation à l’exécution. Le périmètre de ce plan est `GOLD.pro`, `ETHUSD`, `BTCUSD`, `SOLUSD`, `US100.pro`, `US500.pro`.

## Contraintes communes

- MT5 **démo uniquement**, compte vérifié et identité figée à chaque reprise. Aucun repli vers Jev, aucun changement de ses réglages ou de l’Auto-trade global. Ne pas toucher aux ordres non attribués avec certitude.
- Pas de changement de paramètres de stratégie pour faire passer un test d’intégration. Préserver la référence Gold, le rejeu bougie par bougie, les dates libres dans l’historique couvert et les journaux existants. Pas de commit, push ou merge.
- Un lot vert hors ligne ne suffit pas à réarmer un modèle. Aucun ordre envoyé pendant la rédaction, les tests hermétiques ou la qualification en observation.

## Points de vigilance

1. Même référence locale sur ETH et Gold, ticket réutilisé ou compte changé après reconnexion : aucun ordre étranger ne doit être modifié (lot 1).
2. Réponse perdue, ordre exécuté pendant une annulation, ou fermeture refusée : conserver la preuve et ne pas renvoyer en aveugle (lots 1–2).
3. Auto-trade OFF, Stop all et retrait d’un symbole concurrents avec un envoi : aucune nouvelle entrée et aucune exposition non résolue annoncée comme clôturée (lot 2).
4. Heure répétée, marché fermé, trou de ticks ou facteur non égal à 1 : pas de prix erroné ni de rattrapage d’ordres (lot 3).
5. Paramètres ou historique M1 changés entre Preview et Run : pas de résultat silencieusement différent (lot 4).

## Phase A — Bloquer les ordres à risque et fiabiliser le circuit MT5

### Lot 0 — Mise en observation ciblée (priorité immédiate)

**Surfaces :** configuration `CTB_GOLD_EXECUTION`, instance Calibrain concernée et lecture MT5 des ordres/positions.

- [ ] Après approbation du plan, relever le compte démo, les affectations, l’Auto-trade et les ordres/positions Scraper observables. Passer **les Scrapers seuls** en observation (`CTB_GOLD_EXECUTION=0`) et vérifier la valeur effective, pas seulement le fichier de configuration. Si un redémarrage est nécessaire, ne cibler que l’instance concernée et rétablir l’état global d’Auto-trade après vérification du compte démo.
- [ ] Comparer avec le relevé courtier et signaler tout ordre encore en attente ou d’attribution incertaine. **L’observation n’annule pas un ordre déjà placé.** Ne pas se fier à Stop all pour ce contrôle tant que le lot 2 n’est pas validé. Critère : mêmes affectations et réglages Jev, nouvelles écritures Scraper bloquées, exposition existante explicitement recensée ou marquée inconnue.

### Lot 1 — Identité durable et confirmation du courtier (P0)

**Fichiers :** `ctb/scraper_gold_journal.py`, `ctb/scraper_gold_executor.py`, `ctb/broker/mt5_bridge.py`, `scripts/mt5_mcp_server.py`. **Tests :** `tests/test_scraper_gold_executor.py`, `tests/test_scraper_gold_execution.py`.

- [ ] Tests rouges : même `ref=1` sur Gold et ETH ; redémarrage ; changement de compte ; réponse de placement perdue ; placement `10008` ; fermeture `not_submitted`. Attendu : aucun appel au mauvais ticket, aucun renvoi automatique, preuve de propriété conservée tant que l’état n’est pas confirmé.
- [ ] Identifier chaque intention par **compte, modèle, symbole et identifiant stable**. Persister l’intention avant envoi ; vérifier propriétaire, symbole et identité du ticket au point d’écriture. Réconcilier ordre, position et deal ; traiter `PLACED` comme ordre placé à vérifier, pas comme un fill. Mettre les anciennes lignes non attribuables en quarantaine, sans effacement ni adoption automatique.
- [ ] Vérifier sur faux courtier : un ordre refusé ne devient jamais une position ; une réponse incertaine bloque la reprise de cette intention jusqu’au rapprochement ; aucune position Jev ou manuelle n’est touchée.

### Lot 2 — Cycle d’ordre, risque et commandes d’arrêt (P0)

**Fichiers :** `ctb/scraper_gold_driver.py`, `ctb/scraper_gold_executor.py`, `ctb/engine.py`, `ctb/server.py` ; réutiliser les contrôles de `ctb/broker/mt5_executor.py` et `ctb/broker/mt5_bridge.py` sans affaiblir Jev. **Tests :** `tests/test_scraper_gold_driver.py`, `tests/test_symbol_models.py`, `tests/test_mt5_api.py`.

- [ ] Tests rouges : deux cycles avec les mêmes ticks, reconnexion sans services actifs, fill reçu pendant OFF, annulation refusée alors qu’un autre ticket est annulable, retrait/bascule de modèle avec une position native. Attendu : aucun doublon, aucune nouvelle entrée après la prise en compte d’OFF, vérification de tous les tickets et liste des non résolus.
- [ ] Couper le lien « trace historique → écriture ». Les fills et l’exposition en direct dérivent des confirmations MT5, pas de la simulation. Après coupure ou redémarrage, rapprocher l’état avant de reprendre et ne jamais envoyer les actions ratées en retard.
- [ ] Appliquer avant soumission les protections communes : risque réel au stop en devise du compte, risque agrégé avec les ordres en attente, plafonds de pertes/exposition/marge, sens autorisé, cotation fraîche et règles de calendrier applicables. Bloquer si un contrôle indispensable ne peut pas être évalué.
- [ ] Sérialiser les nouvelles entrées avec OFF, Stop all et les changements de route. Le nettoyage relit journal et courtier même si la boucle du modèle n’existe plus. Une opération refusée ou incertaine reste visible ; l’échec d’un ticket n’empêche pas les vérifications des autres. Confirmer les résultats par un nouveau relevé courtier avant d’annoncer un arrêt complet.

### Lot 3 — Prix, volumes, horloge et reprise du flux (P0/P1)

**Fichiers :** `ctb/scraper_gold_driver.py`, `ctb/scraper_gold_ticks.py`, `ctb/engine.py`, `ctb/broker/mt5_clock.py`, `ctb/backtest/scraper_gold.py`, `ctb/backtest/scraper_clone.py`. **Tests :** `tests/test_scraper_gold_driver.py`, `tests/test_scraper_gold_tick_stream.py`, `tests/test_scraper_gold_broker_reads.py`.

- [ ] Tests rouges : fixture Gold M1 décimale et ticks équivalents ; clone de facteur différent de 1 avec une chauffe distincte du départ ; bougie encore ouverte ; spread en points ; cotations de même milliseconde ; passage d’heure et trou dépassant le recouvrement.
- [ ] Une conversion par instrument pour OHLC, Bid/Ask et spread. Calculer le facteur sur des bougies closes **avant** la borne de décision. Reconvertir entrée, SL, TP et trailing en prix natifs avant arrondi au pas MT5 et recalcul du risque. Vérifier taille de contrat, pas de lot et conversion en devise ; une donnée inconnue bloque l’écriture.
- [ ] Utiliser l’heure du courtier pour la stratégie et UTC pour l’ordre et la fraîcheur des données. Distinguer fermeture connue et absence de données ; reprendre après rapprochement sans envoyer de rattrapage. Critère : même ordre causal sur les fixtures, aucune décision passée modifiée par l’ajout de données futures, aucun changement des régressions M1 Gold.

## Phase B — Backtest reproductible et états lisibles (P1)

### Lot 4 — Launch des clones et retest à paramètres figés

**Fichiers :** `ctb/backtest/{runtime,service,journal,scraper_gold,scraper_clone}.py`, `web-next/lib/backtest.ts`, `web-next/components/Backtest.tsx`. **Tests :** `tests/test_scraper_gold_backtest.py`, `tests/test_backtest_jobs.py`, `tests/browser_backtest.py`, `web-next/tests/backtest.cjs`.

- [ ] Tests rouges : les cinq clones avec Preview local à `0 USD` ; paramètres édités entre Preview et Run ; M1/spread modifié à M15 identique ; Run/Resume ; position ouverte avant Control et clôturée après. Attendu : bouton actif pour chaque preview valide, exécution sur la version scellée ou demande explicite d’un nouveau Preview, résultat à cheval signalé.
- [ ] Publier le type de rejeu et l’ID exact dans le Preview ; appliquer la règle budgétaire locale et le libellé du bon modèle, y compris pour les erreurs. Sceller paramètres effectifs, version du moteur, facteur, historique M1/spreads/chauffe. Si une entrée scellée n’est plus disponible, refuser plutôt que relire silencieusement l’état courant. Laisser les anciens runs consultables.
- [ ] Séparer coupure de rapport et test hors échantillon. Documenter les positions à cheval et préciser ce qui est exclu du score hors échantillon. Corriger le facteur basé sur la période évaluée dans le mode Scraper Gold non-or, sans changer le facteur `1.0` de `GOLD.pro`.

### Lot 5 — États et journaux par modèle

**Fichiers :** `ctb/symbol_models.py`, `ctb/config.py`, `ctb/engine.py`, `ctb/server.py`, `web-next/components/{Modals,Monitor,Views}.tsx`. **Tests :** `tests/test_symbol_models.py`, `tests/browser_symbol_models.py`, `web-next/tests/symbol-models.cjs`.

- [ ] Tester les six routes sur démarrage, attente de cotations, première erreur, répétition, récupération, refus et succès. Attendu : le bon `kind` et le bon symbole dans le journal persistant ; aucun `scraper_gold` pour `US500.pro` ; aucune erreur masquée par un événement de démarrage positif.
- [ ] Une définition modèle → symbole/libellé pour catalogue, routage, budgets et interface. Distinguer **observation**, **données indisponibles**, **blocage de risque** et **exécution prête** d’après l’état réel, pas le drapeau global. Les clones ne montrent ni contrôle Jev ni consommation OpenRouter. Préserver les anciens événements et les comportements de Jev.

## Phase C — Qualification et réglages, séparément par actif

- [ ] **Avant toute amélioration :** versionner les réglages initiaux de chaque modèle. Les cinq clones commencent comme transferts expérimentaux de Gold. Tester explicitement horaires, week-end crypto, liquidité, spreads, financement, slippage et taille de contrat par symbole. Ne pas retoucher les seuils pour masquer une erreur d’intégration. Distinguer P&L normalisé et P&L instrument ; ne pas annoncer une rentabilité si les intrants de coûts manquent.
- [ ] **Validation :** comparer hors ligne, sans ordres, à une référence adaptée au symbole. Geler les paramètres et le protocole avant de lire la période finale ; séparer réglage et validation chronologiques sans chevauchement des résultats de trades, avec coûts et ticks observés lorsque disponibles. Les anciennes fenêtres déjà examinées restent exploratoires ou de régression. Mesurer les écarts d’ordre, de prix et de coûts, le net, le drawdown et les refus, pas seulement le total des gains.
- [ ] **Critère d’ouverture d’un pilote démo :** tests ciblés, suite Python (`.venv/bin/python -B -m pytest -q tests`), suite web et build (`npm --prefix web-next test`, `npm --prefix web-next run build`), tests navigateur, revue indépendante et preuve observation seule sur le même compte démo. Prouver les scénarios redémarrage, refus, doublon, OFF et Stop all ; consigner les limites de la comparaison prix/ticks. Pilote borné **un seul symbole à la fois**, jamais activé par la seule sélection dans Edit list. Si un contrôle manque, garder le symbole en observation. Aucune activation n’est comprise dans la rédaction du présent plan.

### Vérifications ciblées avant de passer au lot suivant

Depuis `calibrain-harness`, exécuter `.venv/bin/python -B -m pytest -q` avec les fichiers indiqués pour chaque lot. Vérifier d’abord que le nouveau test échoue pour le défaut visé, puis que le lot est entièrement vert. Pour les lots 4–5, lancer aussi `npm --prefix web-next test` et, après le build, les scénarios concernés avec `PYTHONPATH="$PWD" .venv/bin/python -B tests/browser_backtest.py` et `PYTHONPATH="$PWD" .venv/bin/python -B tests/browser_symbol_models.py` sur leur serveur de test. Noter les échecs et tests ignorés ; ne pas les interpréter comme une qualification.
