# Tokyo Nikkei v0.1 : un binaire vérifié en M5 et M15

**Fusion de compatibilité terminée.** Le même binaire du Testeur MT5
fonctionne en **M5** et en **M15**. Les deux presets utilisent le stop et
le filtre dollar. Il n'y a qu'un signal et au plus une entrée par jour,
pas deux stratégies à cumuler. Seule la garde d'unité du graphique est
élargie ; le mode graphique, l'optimisation et les autres unités restent
refusés.

| Testeur MT5, 10 000 USD fictifs | Trades | Net USD | PF | DD d'équité | Avec +1,7 pip/trade |
|---|---:|---:|---:|---:|---:|
| Binaire commun, preset M5 | 62 | +432,93 | 2,38 | 1,30 % | +168,12 |
| Binaire commun, preset M15 | 62 | +432,93 | 2,38 | 1,30 % | +168,12 |

Les **129 signaux et décisions**, tous les ordres et les deals coïncident
entre les deux nouvelles passes et leurs références respectives. Chaque
passe garde 62 signaux, en rejette 17 et constate 33 cotations manquantes
et 17 désynchronisations. Même historique apparié, **108 215 939 ticks
USD/JPY** et qualité déclarée **100 % ticks réels**. Dernier tick joué le
22/12/2026 à 23:59:58 serveur, pour un an demandé du 24/12/2025 au
24/12/2026 exclu.

Hors du **3 août**, la passe donne **+110,98 USD, PF 1,35**, mais
**−149,46 USD** après surcharge. Les résultats des deux unités ne
s'additionnent pas ; la parité ne constitue pas un nouveau test sur des
dates indépendantes. Le signal reste **09:15–09:30 JST**, le stop
**20 pips**, la sortie **15 min après exécution** et le risque demandé
**0,50 %** par entrée dans le Testeur.

**Livraison locale, sans ZIP :** [guide et fichiers](../../mql5/releases/TokyoNikkei-v0.1-filtre-dollar-M5-M15/README.md).
Le [binaire](../../mql5/releases/TokyoNikkei-v0.1-filtre-dollar-M5-M15/TokyoNikkeiResidualLab.ex5)
est celui des deux passes, compilé sans erreur ni avertissement. Rapports
[M5](../../mql5/releases/TokyoNikkei-v0.1-filtre-dollar-M5-M15/TRBoth_sd95nlor_M5.htm)
et [M15](../../mql5/releases/TokyoNikkei-v0.1-filtre-dollar-M5-M15/TRBoth_sd95nlor_M15.htm),
avec les images originales et le manifeste historique. Les 2 232 tests
du projet ont réussi et 10 ont été ignorés. Revue indépendante sans
point bloquant. Les versions antérieures, le démo, les **2 % partagés**
et le relevé prospectif programmé restent inchangés.
