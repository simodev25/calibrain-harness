# Tokyo Nikkei v0.1 + filtre dollar : parité M5/M15

**Le passage du Testeur MT5 de M15 à M5 ne change aucun trade.** Dans une
copie isolée du banc, seule la garde d'unité du graphique passe de M15 à
M5 dans le source. Le signal 09:15–09:30 JST, les barres M1 du Nikkei,
le filtre dollar, les entrées sur ticks, le stop 20 pips, la sortie à 15
minutes et le risque nominal de 0,50 % restent identiques. Ce n'est pas
une nouvelle règle de signal calculée sur une fenêtre de cinq minutes.

| Testeur MT5, 10 000 USD fictifs | Trades | Net USD | PF | DD d'équité | Avec +1,7 pip/trade |
|---|---:|---:|---:|---:|---:|
| M15 + filtre dollar, témoin annuel | 62 | +432,93 | 2,38 | 1,30 % | +168,12 |
| **M5 + filtre dollar** | **62** | **+432,93** | **2,38** | **1,30 %** | **+168,12** |

Les **129 signaux et décisions**, les ordres et les deals coïncident
exactement. Dans chaque passe : 62 gardés, 17 rejetés, 33 cotations
manquantes et 17 désynchronisations. Même manifeste historique,
**108 215 939 ticks USD/JPY** et qualité affichée **100 % ticks réels**.
Période demandée 24/12/2025–24/12/2026 exclu ; dernier tick réellement
joué le 22/12/2026 à 23:59:58 serveur, comme en M15.

Hors du 3 août, le résultat reste **+110,98 USD, PF 1,35**, mais
**−149,46 USD** après surcharge. Les mêmes dates ne constituent pas une
validation indépendante. Pas de nouvelle optimisation ni de conclusion
sur une éventuelle stratégie à fenêtre de signal cinq minutes.

[Référence M15](2026-12-23-tokyo-nikkei-residu-mt5-an.md). Preuves locales :
`tokyo-nikkei-v01-filtre-m5-lOBcc6p1/result-mtmwbnla` (`m5.htm`, `m5.ini`,
`m5.log`, `metrics.json`, `data.sha256`, sources et compilation).
Le binaire M5 est un artefact du banc uniquement. Aucune modification du
paquet v0.1 livré ni du démo, des **2 % partagés** ou du relevé armé.
