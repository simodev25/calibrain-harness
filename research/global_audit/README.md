# Reproduire l'audit sans ouvrir de position

Commencer par [l'audit](../../GLOBAL_AUDIT.md) ou [la décision](../../FINAL_RECOMMENDATIONS.md). Les neuf documents demandés sont à la racine. Ce dossier rassemble les vérifications et les nouvelles expériences ; leur périmètre et leurs unités ne sont pas interchangeables.

| Question | Source principale | Où trouver le calcul |
|---|---|---|
| Quelles stratégies ont réellement existé ? | Études locales, Git, desk parent, worktrees | [Inventaire TSV](historical_inventory.tsv), [historique du desk et des branches](LEGACY_AND_ARCHITECTURE.md) |
| Combien a perdu le robot ? Que faisaient les deux instances ? | Deals du compte démo + SQLite et journaux | [Capture de rapprochement](event_quotes.json), [script de rapprochement](event_pilot.py), [agrégats forensiques](forensics.py), [snapshots applicatifs datés](forensics-runtime.json) |
| Les signaux de prix battent-ils l'absence de position ? | EUR/USD, GBP/USD, AUD/USD, **Dukascopy** sur source publique ; portfolio USD sans taux d'intérêt | [Benchmark et reproduction](benchmark/README.md), [règles gelées](benchmark/PROTOCOL_2026-12-06.md), [métriques](benchmark/outputs/metrics.csv) |
| Les signaux réellement émis fonctionnent-ils à l'envers ? | 120 déclenchements sur 23 instruments TMS ; bid/ask historique | [Protocole et résultats d'inversion](counterfactual/RESULTS.md) |
| La protection USD/CAD se réplique-t-elle ? | Entrées à 14 h UTC en 2025, sur la démo TMS ; données antérieures et disjointes pour cette règle | [Résultats et reproduction](usdcad/RESULTS.md) |
| Peut-on prévoir le dépassement de stop ? | Trois panels USD/CAD déjà connus, une touche au plus par entrée | [Étude A1](stop_tail/RESULTS.md) |
| Le prix manquant inverse-t-il un classement ? | Prévisions gelées des arbres EUR/USD et références horaires/globales | [Étude A2](missingness/RESULTS.md) |
| Deux sources faibles créent-elles une bonne direction ? | Même panel +15 min que A2 ; notionnel fixe et placebo à rotation égale | [Expérience de consensus](ensemble/RESULTS.md) |
| Jev sait-il reconnaître ses mauvais cas ? | Primaire et miroir du **même** modèle, semaine déjà auditée | [Pilote D](DIRECTOR_PILOTS.md), [script](mirror_pilot.py) |
| Faut-il sortir avant l'annonce ? Le spread change-t-il ? | Opportunités démo déjà en portefeuille (un horaire groupé) ; série séparée de publications et placebos | [Pilote E, cotations et comparaison](DIRECTOR_PILOTS.md), [étude du coût des annonces](macro_cost/RESULTS.md) |
| Y a-t-il un avantage au fixing qui subsiste après coûts ? | Frontières bid/ask TMS en heure de Londres, USD par nominal fixe | [Étude X4](fixing/RESULTS.md), [reproduction](fixing/REPRODUCTION.md) |

### Vérifier avant de régénérer

Depuis la racine du dépôt :

```sh
python3 -B research/global_audit/mirror_pilot.py
python3 -B research/global_audit/event_pilot.py
python3 -B research/global_audit/fixing/verify.py
python3 -B research/global_audit/macro_cost/verify.py
python3 -B research/global_audit/stop_tail/verify.py
shasum -a 256 -c research/global_audit/usdcad/SHA256SUMS
```

Pour le benchmark, `seal.py` **sans argument**, `checks.py` et `verify_results.py`, exécutés avec l'environnement du [README dédié](benchmark/README.md), contrôlent l'intégrité, les fills et les agrégats archivés. Les commandes de génération d'un rapport peuvent écrire les sorties : les lancer dans une copie pour une comparaison indépendante. Pour les expériences qui utilisent les artefacts préexistants `data/analyses` et les caches `data/`, vérifier les empreintes au préalable ; ces fichiers peuvent ne pas être inclus dans un clone Git. Pour les fichiers SQLite, employer les scripts en `mode=ro` à leur date de coupe. Une nouvelle capture du courtier peut différer de l'archive sans que le score calculé sur l'archive soit incorrect.

**Unités.** EUR réalisés après swap, CAD/USD de simulation à nominal fixe, pourcentage d'un portefeuille simulé, points de base par jour/opération, Rprix de bracket, Rbudget du robot et Brier de prévision désignent des quantités différentes. Un « 0 » de cash est une décision définie ; un résultat manquant n'est pas un « 0 ». Les différents protocoles font des hypothèses distinctes sur le glissement : leur stress doit se lire dans le rapport concerné, pas comme un tarif universel du courtier.
