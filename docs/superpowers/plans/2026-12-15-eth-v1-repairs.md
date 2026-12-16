# Réparations ETH V1 — plan d’implémentation

> Exécution directe sur la branche locale, sans commit, push ni redémarrage.

**Objectif :** réparer l’armement et la traçabilité du pilote avant de tester un signal propre à ETH.
**Architecture :** garder le moteur historique intact. Une intention révélée par la M1 close n’est armée que sur une cotation fraîche, avec un nouveau point de départ réel. Un journal SQLite dédié conserve les références textuelles, séparément des tickets et de leurs résultats.
**Référence :** `docs/superpowers/specs/2026-12-14-eth-v1-demo-design.md`.

## Contraintes

- ETHUSD démo uniquement ; pas de sortie, d’ordre forcé ni de changement de réglage pour vérifier le patch.
- Ne pas modifier le moteur commun, les autres routes ou le protocole prospectif.
- Ne jamais exploiter un franchissement antérieur à l’armement ni rattraper une minute après une coupure.

## Tâches

- [x] Reproduire le refus du créneau M1 au premier tick après clôture, la reprise tardive et le niveau déjà franchi. Adapter `PilotPlanner.live_intents(rows, ticks, quote)` : accepter uniquement la minute qui vient de clore (15 s maximum après clôture), fixer `armed_ms` au tick d’activation et attendre un tick strictement ultérieur. Aligner la lecture M1 d’ETH sur la minute UTC et réinitialiser les intentions actives après un trou de cotations de plus de 30 s.
- [x] Reproduire le défaut sur vrai SQLite avec une référence `scraper-eth:…`. Utiliser `EthPilotJournal` : tracer l’intention avant l’appel, l’issue et le ticket séparément, ne pas renvoyer une référence persistante et suspendre les nouvelles entrées si le résultat reste indéterminé.
- [x] Exécuter les tests ciblés puis toute la suite. Relire le diff et vérifier les logs démo en lecture seule. Pas de mise en service si les contrôles du design n’ont pas été qualifiés.
- [ ] Garder le signal ETH calibré hors ligne : cassure du range récent, normalisation par volatilité disponible à la décision, bilan par session UTC et mesures du bid/ask. Comparer à V1 à sortie et coûts identiques ; ne pas modifier la collecte ou les règles prospectives figées.

## Vérification

- Suite complète : 1 515 tests réussis, 7 ignorés.
- Rejeu ETHUSD du 10/12/2026, première cotation archivée de chaque seconde :
  26 intentions armées, aucune confirmation prête à soumettre. Ce contrôle
  vérifie l’armement sur données historiques, pas les fills ni la rentabilité.
- Non déployé : le contrôle de prix et de risque à la frontière MT5 et le
  rapprochement des écritures incertaines doivent encore être qualifiés.
