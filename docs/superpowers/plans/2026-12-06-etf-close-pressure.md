# X21 ETF close pressure Implementation Plan

> Recherche locale suivant le protocole accepté ; vérification empirique en lecture seule, puis contre-revue. Les étapes désignent des livrables de recherche, pas des changements au terminal.

**Goal:** tester le gain incrémental des encours déjà publiés sur US500.pro à 15:45 NY.

**Architecture:** trois extractions datées séparées (actifs nets, activité SPY, bid/ask CFD), une jointure causale et un score hors ligne. **Tech Stack:** Python, CSV, zones IANA, NumPy. **Spec:** [protocole](../../../research/etf_close_pressure/PROTOCOL.md).

## Global Constraints
Compte démo, une règle, aucune recherche de seuil sur la période finale, pas d'ordre ni de changement de configuration.

## Review Focus
Date de diffusion vs mesure ; dernière minute close vs future ; volume du jour vs volume historique ; côté liquidable, glissement et DST ; fréquence/exposition du placebo et jours censurés.

### Étapes
- [x] Constituer `funds/fund_assets.csv`, `volume/spy.csv`, `quotes/broker.csv` sous `research/etf_close_pressure/` ; vérifier leurs preuves de datation et d'identité.
- [x] Tester indépendamment les contraintes de publication, formule des ETF inverses, normalisation et exécution aux deux côtés ; réaliser la jointure dans `study.py`.
- [x] Produire les résultats, contrôles d'intégrité, différences appariées et bilan des limites dans `RESULTS.md` ; documenter la commande de reproduction sans terminal.
