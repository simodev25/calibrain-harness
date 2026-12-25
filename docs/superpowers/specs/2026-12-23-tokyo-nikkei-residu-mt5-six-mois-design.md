# Tokyo Nikkei : test natif du résidu dollar sur six mois

## Avant le résultat

- Fenêtre de six mois calendaires **du 23/06/2026 au 23/12/2026 exclu**,
  jusqu'au dernier jour complet joué dans la passe v0.1. Fenêtre déjà
  examinée ; pas de validation hors échantillon.
- Deux passes du Testeur MT5 isolé, ticks réels OANDA, 10 000 USD fictifs,
  délai 100 ms. La [v0.1 protégée](../../../mql5/releases/TokyoNikkei-v0.1/README.md)
  sert de témoin sur toutes les dates. La seconde ajoute exclusivement le
  filtre du [plan 3](2026-12-23-tokyo-nikkei-plans-3-4-design.md).
- Pour EUR/USD et GBP/USD, chercher le dernier tick bid/ask **strictement
  avant** chacune des bornes 09:15 et 09:30 JST, âgé d'au plus 5 s. Par
  borne, écart d'au plus 2 s entre les paires. Valeur causale :
  `log(USDJPY_fin/initial) + (r_EURUSD + r_GBPUSD)/2`. Conserver uniquement
  si son signe confirme le signal initial et si les quatre cotations sont
  disponibles et synchronisées. Aucun secours sans filtre, pas de signal
  d'annonce, pas de seuil ou de fenêtre ajusté après résultat.
- Même stop natif de 20 pips, pas de TP, sortie au premier tick après
  15 min depuis l'exécution, risque nominal **0,50 %** et lots arrondis
  vers le bas. Les lots sont recalculés sur l'équité de chaque passe, et
  non repris du journal historique. Rapporter le **DD d'équité MT5**.
- En plus de la comparaison des passes complètes, isoler l'effet du filtre
  sur le sous-ensemble des signaux du témoin dont les contrôles étaient
  exploitables, avec les lots du témoin. Ce dernier calcul est un diagnostic
  de P&L apparié, pas un DD d'équité composé. Afficher net, PF, nombre,
  surcharge de 1,7 pip par trade et résultat hors 3 août en diagnostic.

Aucun déploiement, aucune intégration au partage du risque et aucune
modification de la v0.1, du démo ou du relevé prospectif programmé.
