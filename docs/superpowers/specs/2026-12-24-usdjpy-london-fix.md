# USD/JPY : les fenêtres de fixing de Londres

Le [témoin refuge](../../recherche/2026-12-24-usdjpy-new-york-us500-refuge.md)
a épuisé sa piste. Krohn, Mueller et Whelan (*Foreign Exchange Fixings and
Returns Around the Clock*, Journal of Finance, 2024) décrivent une
**appréciation du dollar avant les grands fixings de référence** (Tokyo,
ECB, Londres), **suivie d'un repli**, attribuée aux déséquilibres d'ordres
absorbés par les banques d'intermédiation. Le
[fixing WMR de 16 h Londres](https://www.lseg.com/en/ftse-russell/benchmarks/wmr-fx-benchmarks)
est un taux de référence publié à **16:00 Londres**, pas une annonce
économique : la règle ne dépend d'aucune publication programmée.

**Fenêtres figées avant tout test** — vendre `USDJPY.pro` à
**16:05 London**, SL 20 pips, sans TP, sortie après une heure,
risque nominal 0,50 % et capital fictif 10 000 USD, délai 100 ms.
Fenêtre témoin **16:05** contre **15:05 London**, une heure avant le
fixing : sans lien avec le fixing, si le créneau du fixing n'améliore pas
le témoin, l'hypothèse est écartée. *Amendement avant exécution : le
témoin initialement prévu à 14:05 London tombe à 09:05 New York, avant
l'ouverture américaine et avant la fenêtre du choc ; il a été déplacé à
15:05 London, après la clôture de la fenêtre du choc, pour que les deux
passes partagent le même signal.* Le banc reste natif du Testeur, comme
les précédents essais USD/JPY.
Fenêtre du **01/01/2023 au 23/12/2026 exclu** ; les deux passes partagent
les données figées du banc refuge. Critères d'acceptation : au moins
100 trades, **30 par bloc**, PF > **1,30**, net **positif sous la
surcharge de +1,7 pip par trade** dans chaque bloc, DD d'équité < **10 %**
et pas de dépendance au meilleur jour. Toutes les dates sont déjà vues ;
un échec reste un échec. Aucune modification de la v0.1 Tokyo, du démo
ou des **2 % partagés** ; aucun ordre réel ; aucune autre optimisation.
