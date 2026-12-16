# ETH V1 order qualification Implementation Plan

> Exécution directe sur la branche locale. Pas de commit ni de push.

**Goal:** tracer et tester les mutations démo de la V1 à pivots, de la
confirmation à la clôture, sans élargir le périmètre des ordres.
**Architecture:** RPC distincts réservés à ETHUSD V1 avec contrôles finaux
dans le processus MT5 ; journal SQLite et rapprochement par identité
courtier avant toute nouvelle écriture.
**Tech Stack:** Python, MT5 MCP, SQLite, pytest.
**Spec:** `docs/superpowers/specs/2026-12-14-eth-v1-demo-design.md`.

## Global Constraints

- Signal pivot, double confirmation bid/ask, spread ≤10 % de R, confirmation
  ≤2 s et quote ≤1 s. Risque et marge existants, volume normal du modèle.
- ETHUSD uniquement, compte OANDA TMS démo hedging exact, SL/TP natifs,
  sortie 15 min depuis le fill ou protection ; pas de nouvelles entrées
  à compter du 20/12/2026 23:59 UTC.
- Pas d’ordre forcé, de nouveau signal, de mutation des autres routes,
  du terminal principal, de l’Auto-trade global, ou du protocole prospectif.

## Tâches

- [x] Tester puis ajouter `Mt5Bridge.place_eth_v1_order` : quote et risque
  après `order_check`, prix identique à la requête validée, identité
  épinglée, marge et risque portefeuille natifs, ETH sans exposition tierce.
- [x] Tester puis utiliser `close_eth_v1_position` : ref et ticket exacts,
  sortie à échéance du fill ou protection manquante. Distinguer une
  soumission d’une clôture comptabilisée.
- [x] Connecter la boucle et le journal : tracer armement, confirmation,
  refus et résultat ; préserver une écriture incertaine après redémarrage,
  rapprocher avec les positions/deals du compte exact.
- [x] Tests SDK simulé et suite complète, branchement en lecture seule
  vérifié sur OANDA démo. Aucun ordre créé pour le test.
- [x] Déployer seulement si la reprise des autres routes et leurs protections
  restent intactes. Sur le compte partagé, une position ETH V1 confirmée est
  désormais reconnue par le portefeuille de Jev et comptée dans ses limites
  (`_eth_v1_risk_rows`), sans être ajoutée à son registre `trades` ni à sa
  gestion de positions. Une position ETH inconnue, non protégée ou d’identité
  divergente continue de bloquer les entrées.

## Revue de code et correctifs (15/12, après la revue fraîche)

- **Critique — double clôture.** `_place_protected_order` ne déclenche plus sa
  clôture d’urgence automatique quand la passerelle ETH V1 possède la requête
  (`native_guard` non nul) : le journal enregistre le fill et reste seul
  propriétaire d’une unique clôture. Une réponse perdue ne peut plus produire
  une seconde demande. Test : `test_missing_stop_is_returned_to_journal_owner_without_a_native_auto_close`,
  `test_lost_emergency_close_ack_blocks_repeat_after_restart`.
- **Important — entrée de Jev sur écriture ETH non résolue.** `Mt5Executor.open`
  refuse toute nouvelle entrée tant que le journal ETH garde une ligne
  `sending/uncertain/closing/close_uncertain`. Tests paramétrés sur les quatre
  états.
- **Important — clôture d’une position divergente.** Le rapprochement compare
  désormais ticket, identifiant, sens et volume au fill journalisé
  (`_matches`), et `close_eth_v1_position` reçoit cette identité attendue.
  Tests : tickets/sens/volume/identifiant divergents.
- **Important — Stop-all balayait ETH.** `_scraper_executors(skip_eth=True)`
  exclut la route V1 de la clôture générique ; `_eth_v1_kill` ferme uniquement
  les positions inscrites au journal, via la passerelle protégée. Un ticket ETH
  étranger n’est jamais touché.
- **Important — marge non finie acceptée.** Le contrôle natif ETH valide
  `margin_free` et `margin` (finis, positifs) avant toute comparaison.
- **Important — signal pouvant abandonner une position.** Le cycle ETH
  rapproche le journal même quand l’historique M1 manque, et un changement de
  route ETHUSD est refusé tant qu’une requête V1 est active.

## Vérification

- **1 573 tests réussis, 7 ignorés** (`pytest -q tests`). Le test de bout en
  bout va de trois cotations à l’envoi protégé, puis de la sortie horaire au
  P&L confirmé dans les deals du SDK simulé.
- Contrôle OANDA TMS du 15 décembre : même compte démo hedging que Calibrain ;
  passerelle de contrôle sans outil d’écriture ; quote ETHUSD fraîche, aucun
  ordre ni position ETH.

## Déploiement (15/12)

- Release locale `data/deploy-eth-v1.xuytaj2u/release`, construite depuis
  l’ancienne release `deploy-scraper-review.bfefHHDX` (conservée) plus les
  fichiers V1 et leur raccord au risque portefeuille. `CTB_ETH_PILOT_EXECUTION=1`,
  miroir de recherche désactivé, aucun nouveau signal.
- **Détail opérationnel :** le processus doit être lancé en arm64
  (`arch -arm64 <python 3.11>`) ; le shell par défaut est x86_64 et le
  `pydantic_core` installé est arm64. Sans cela l’import échoue.
- Redémarrage de Calibrain uniquement ; terminal MT5, collecte prospective et
  tickets existants inchangés. Contrôle après reprise : même compte démo, mêmes
  routes, mêmes 5 ordres GOLD en attente, 0 position, Auto-trade restauré à ON,
  ETH `ready`, outils V1 enregistrés côté natif.
- Le protocole prospectif demeure inchangé et séparé.

