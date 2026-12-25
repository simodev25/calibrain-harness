# Tokyo Nikkei : filtre dollar dans le Testeur MT5 sur six mois

**Le filtre améliore le DD d'équité sur la fenêtre testée : 0,77 % →
0,59 %.** Les deux passes sont natives, avec lots recalculés sur leur
équité, stop 20 pips et sortie à 15 minutes. Pas de déploiement.

| Testeur MT5, 10 000 USD fictifs | Trades | Net USD | PF | DD d'équité | Stress +1,7 pip/trade |
|---|---:|---:|---:|---:|---:|
| V0.1 sans filtre | 73 | +355,93 | 2,01 | 0,77 % | +42,43 |
| **V0.1 avec filtre dollar** | **31** | **+409,77** | **4,05** | **0,59 %** | **+275,78** |

Même période, **23/06/2026–22/12/2026 inclus**, 60 241 643 ticks USD/JPY
et qualité affichée **100 % ticks réels** dans chaque passe. Les dates,
sens et prix d'entrée/sortie du témoin correspondent aux trades de la
v0.1 annuelle sur ce sous-ensemble. Les 73 signaux initiaux sont
identiques dans les deux journaux. Aucun stop déclenché dans ces deux
passes, malgré la protection jointe à l'ordre.

Sur 73 signaux, **40** sont comparables : 31 conservés et **9 rejetés**.
Pour les **33** autres : 22 avec cotation manquante, 11 non synchronisés.
Toujours aux lots du **témoin**, les 40 comparables donnent **+329,69 USD**
(+157,66 sous stress) ; garder les 31 sélectionnés donne **+410,04 USD**
(+276,59 sous stress). Les neuf signaux rejetés valaient **−80,35 USD**
avant surcharge. C'est le diagnostic apparié, pas une autre courbe de DD.

Le filtre garde le **3 août** (+321,95 USD, environ 79 % du net). Sans
lui, il reste **+87,82 USD, PF 1,65**, mais **−41,80 USD** sous stress.
Les 31 trades sont trop peu nombreux et la période a déjà été observée.
Garder la v0.1 inchangée et poursuivre seulement l'observation à l'avance.

[Protocole avant résultats](../superpowers/specs/2026-12-23-tokyo-nikkei-residu-mt5-six-mois-design.md).
Le calcul et les bornes du résidu passent les tests synthétiques ; les 73
décisions, les horodatages et les trades des rapports ont été rapprochés.
Preuves locales : `tokyo-nikkei-residu-mt5-kJp6rTvZ/result-r_jvk2il`
(`temoin.htm`, `residu.htm`, journaux, décisions, trades, `metrics.json`,
sources et empreintes des données). Aucun ordre hors Testeur, pas de
nouvel EA sur le démo, **2 % partagés** et relevé programmé inchangés.
