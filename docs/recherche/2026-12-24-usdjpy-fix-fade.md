# USD/JPY New York : le contre-mouvement du fixing de Londres est écarté

**Décision : aucune branche NY retenue.** Contrer le mouvement d'USD/JPY
de 15 h à 16 h Londres perd nettement dans le Testeur MT5. Le témoin
qui suit ce mouvement perd aussi : sur nos prix, l'heure du fixing ne
donne pas de direction exploitable dans l'après-midi de New York.

| Testeur MT5, mêmes 1 020 signaux | Net USD | PF | DD d'équité | Avec +1,7 pip/trade | Pips nets/trade |
|---|---:|---:|---:|---:|---:|
| **Contre le mouvement** | **−3 848,26** | **0,80** | **41,15 %** | −6 887,25 | −1,84 |
| Suite du mouvement (témoin) | −2 565,91 | 0,89 | 34,99 % | −6 658,17 | −1,07 |

| Bloc | Contre : trades / net / PF / stress | Suite : trades / net / PF / stress |
|---|---:|---:|
| 2023–2024 | 512 / −3 263,26 / 0,71 / −4 954,78 | 512 / +238,54 / 1,02 / −2 035,90 |
| 2025–22/12/2026 | 508 / −585,00 / 0,92 / −1 932,47 | 508 / −2 804,45 / 0,75 / −4 622,27 |

Aucun critère d'admission n'est atteint. Les deux sens perdent en
moyenne : l'écart de 0,77 pip/trade entre eux reste inférieur aux coûts
déjà payés dans le Testeur. Diagnostic de fin de mois (47 trades, non
décisionnel) : +65,95 USD pour la passe contre, −73,75 USD sous stress.

## Défaut d'exécution signalé

Sur **34 vendredis** de la passe contre et **40** du témoin, surtout en
2023, l'historique du courtier ne contient aucune cotation après
**16:55 New York**. La sortie horaire n'a pas pu partir avant la
fermeture du marché : MT5 a refusé 369 et 457 tentatives (code 10018,
marché fermé) puis fermé ces positions à la réouverture, après le
week-end ou Noël. Ces trades contredisent le protocole, qui excluait les
positions pendant Tokyo et le week-end. Ils ne changent pas le verdict :
**hors de ces trades, la passe contre fait −4 018,98 USD, PF 0,78**
(−2,02 pips/trade), contre +170,72 USD pour les 34 positions concernées.
Pas de nouvelle passe avec une autre heure de sortie : ce serait un réglage
choisi après lecture, et aucune correction de ces seuls vendredis ne peut
rendre la stratégie admissible.

## Données et rapprochement

Testeur MT5 isolé, **01/01/2023–23/12/2026 exclu**, dernier tick au
22/12/2026 à 23:59:58 serveur, **285 599 539 ticks** USD/JPY et **99 %
de ticks réels** par passe, 10 000 USD fictifs, risque demandé 0,50 % au
stop, délai simulé 100 ms. Sur 1 037 journées observées : 17 sans
cotation dans la fenêtre d'entrée, aucune bougie manquante, aucun
mouvement nul, **1 020 signaux** exécutés dans les deux passes.

Les deux passes ont les mêmes dates, heures, mouvements et cotations de
décision, avec des sens opposés. Toutes les entrées ont lieu à 16:05
Londres, au plus 3,1 pips de la cote de décision ; les stops sont à
20 pips de cette cote ; les sorties horaires, hors défaut ci-dessus, ont
lieu à 16:55 New York, y compris pendant les semaines où New York et
Varsovie n'ont pas la même heure d'été. Les soldes se rapprochent au cent
près.

Les copies figées des données de ce test et des précédents tests NY ont
en partie été effacées par le nettoyage du dossier temporaire de macOS.
Les 56 fichiers ont été retrouvés à l'identique par leurs empreintes
SHA-256 et la provenance est consignée dans `data-origin.txt`.

Aucun ordre hors Testeur, aucune annonce, aucune modification de Tokyo
Nikkei v0.1, du démo ou des **2 % partagés**.

[Protocole avant résultats](../superpowers/specs/2026-12-24-usdjpy-fix-fade-design.md).
Preuves locales : `usdjpy-fix-fade-vieUWazv/result-m6msjvw0` (sources,
binaire, presets, rapports HTML, journaux, trades CSV, empreintes et
`metrics.json`).
