# Tokyo Nikkei : la volatilité robuste conserve le gros gain du 3 août

**Décision : observer, pas intégrer.** Le proxy inspiré de la variation
bipuissance donne le meilleur résultat stressé des trois passes, mais ne
retire pas la dépendance au meilleur jour. Il échoue au minimum d'effectif
figé dans le protocole.

| Testeur MT5, mêmes dates et même risque | Trades | Net USD | PF | DD d'équité | Avec +1,7 pip/trade |
|---|---:|---:|---:|---:|---:|
| v0.1 protégée | 129 | +262,65 | 1,34 | 2,08 % | −282,32 |
| Filtre écart-type D1 | 59 | +272,27 | 1,69 | 1,59 % | +22,77 |
| **Filtre bipuissance D1** | **53** | **+264,15** | **1,74** | **1,60 %** | **+39,83** |

Le filtre robuste garde 53 signaux, en écarte 76 et ne signale aucun
historique manquant. Les deux filtres partagent **50 dates** : 9 sont
propres à l'écart-type et 3 au filtre robuste. Avant juillet, la variante
robuste perd **80,42 USD** (−185,29 sous stress) ; à partir de juillet, elle
gagne **344,57 USD** (+225,12 sous stress).

Le trade du **3 août** vaut **+321,95 USD** et reste admis. Sans lui :
**−57,80 USD, PF 0,84 et −277,75 USD sous stress**. Ce diagnostic ne
remplace pas le résultat complet. Les **53 trades** sont sous les **60**
requis. Moins pondérer les sauts dans la mesure de volatilité ne garantit
pas que les gains de trading sont mieux répartis.

Testeur MT5 isolé, mêmes **108 215 939 ticks USD/JPY**, qualité rapportée
100 %, du 24/12/2025 au 22/12/2026 inclus, 10 000 USD fictifs, délai simulé
100 ms. Le témoin reproduit les ordres et les deals de la v0.1 protégée.
Le calcul sur clôtures D1 sans la bougie courante a été vérifié sur des
séries synthétiques, puis les 129 décisions du filtre ont été rapprochées
du journal natif. Aucun changement de seuil, annonce, ordre hors Testeur
ou modification de la v0.1, du démo ou des **2 % partagés**.

[Protocole avant résultats](../superpowers/specs/2026-12-23-tokyo-nikkei-plans-1-2-design.md).
Preuves : `tokyo-nikkei-plans-1-2-wDJuzL3S/result-nrutr29z` dans le dossier
temporaire OpenCode (rapports, décisions, trades, chiffres et empreintes).
