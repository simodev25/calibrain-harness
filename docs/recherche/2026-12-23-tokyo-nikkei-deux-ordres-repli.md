# Tokyo Nikkei : deuxième ordre sur repli dans MT5

**Le deuxième ordre part bien plus tard, mais seulement sur 10 des 62
signaux.** Le drawdown baisse avec l'exposition effectivement prise ; le
net est inférieur à celui des deux entrées immédiates.

| Testeur MT5, budget nominal par signal de 0,50 % | Signaux | Trades | Net USD | PF par signal | DD d'équité | Avec +1,7 pip/trade |
|---|---:|---:|---:|---:|---:|---:|
| Un ordre de 0,50 % | 62 | 62 | +432,93 | 2,38 | 1,30 % | +168,12 |
| Deux ordres de 0,25 % immédiats | 62 | 124 | +437,46 | 2,43 | 1,27 % | +176,85 |
| **0,25 % puis 0,25 % sur repli** | **62** | **72** | **+235,15** | **2,42** | **0,79 %** | **+84,54** |

- Les **10** seconds ordres ont tous été intégralement exécutés, sans
  refus. Sur les **52** autres signaux, la fenêtre de cinq minutes a expiré.
  Les tentatives du second ordre ont eu lieu entre **11,644 s et 266,576 s**
  après le premier remplissage, après un repli coté d'au moins cinq pips.
- Risque moyen estimé aux stops sur les tailles exécutées : **0,283 %**
  par signal sur repli, contre **0,485 %** pour les deux ordres immédiats.
  Les deux variantes réservent le même plafond nominal mais ne prennent
  pas la même exposition. Le PF de la passe repli calculé par **signal**
  est de 2,42 ; celui du rapport MT5 par **trade** est de 2,34.
- Le 3 août contribue **+160,97 USD** à la passe repli. Sans ce jour,
  elle donne **+74,18 USD**, ou **−74,24 USD** sous la surcharge. Ce test
  n'établit pas d'amélioration du signal ni de rentabilité indépendante.

MT5 isolé, `USDJPY.pro`, qualité rapportée **100 % ticks réels**, mêmes
108 215 939 ticks USD/JPY que les témoins, capital fictif 10 000 USD.
Période demandée du 24/12/2025 au 24/12/2026 exclu, dernier tick joué le
22/12/2026 à 23:59:58 serveur. Les trois scénarios partagent les mêmes
62 journées de signal et le même sens. Les décisions et exécutions du
second ordre ont été rapprochées jour par jour. Le 5-pips est une
condition sur la cotation au déclenchement, pas une garantie de prix
après le délai simulé de 100 ms.

[Protocole avant résultats](../superpowers/specs/2026-12-23-tokyo-nikkei-deux-ordres-repli-design.md).
Preuves locales : `tokyo-nikkei-repli-qNFvtZzT/result-4r1xysg7`
(`repli.htm`, `repli.log`, `repli-day.csv`, `metrics.json`, compilation,
sources et empreintes d'entrée). Aucun ordre hors Testeur ni changement
de la v0.1, du démo ou des **2 % partagés**.
