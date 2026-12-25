# USD/JPY New York : contre-mouvement après le fixing de Londres

## Sources et hypothèse

- [Melvin et Prins, *Equity hedging and exchange rates at the London 4 p.m. fix*, Journal of Financial Markets (2015)](https://doi.org/10.1016/j.finmar.2014.11.001) :
  le mouvement de 15 h à 16 h Londres est en partie repris après le
  fixing, **tous les jours**, et environ deux fois plus en fin de mois
  (2004–2012, données interbancaires).
- [Krohn, Mueller et Whelan, *Foreign Exchange Fixings and Returns Around the Clock*, Journal of Finance (2024)](https://www.banqueducanada.ca/2021/10/document-travail-personnel-2021-48/) :
  le dollar monte avant les grands fixings puis se replie, effet attribué
  aux stocks des banques intermédiaires (1999–2019).

Hypothèse testée : une partie du mouvement d'USD/JPY pendant l'heure du
fixing est un déséquilibre de flux, qui se résorbe pendant l'après-midi
de New York. Ce n'est pas une annonce économique. Les études ne
garantissent ni l'effet après la réforme du fixing de 2015, ni sa
rentabilité aux prix de ce courtier.

## Approches écartées avant test

- Faiblesse du dollar pendant les heures de New York ([Breedon et Ranaldo](https://www.snb.ch/public/asset/en/www-snb-ch/publications/research/working-papers/2011/working_paper_2011_04/publications0_en/working_paper_2011_04.n.pdf)) :
  non significative pour USD/JPY en séance américaine et négative après frais.
- Effet des expirations d'options à 10 h New York : prix d'exercice et
  montants indisponibles ici, résultats publiés contradictoires.
- Momentum intraday : étudié sur RUB/USD, surtout en crise.
- Couverture de fin de mois seule : environ 47 signaux sur la période,
  sous le minimum de 100 trades. Conservée comme diagnostic.

## Règle figée avant résultats

- `USDJPY.pro`, Testeur M15, chaque jour de semaine avec cotations, sans
  calendrier de jours fériés ni filtre d'annonce (choix du banc).
- Mouvement = clôture de la bougie M15 15:45–16:00 Londres − ouverture de
  la bougie 15:00 Londres. Les quatre bougies doivent être consécutives et
  contenir des ticks, sinon abstention. Londres et le serveur (Varsovie)
  changent d'heure le même jour : fenêtre 16:00–17:00 serveur toute l'année.
- Décision au premier tick entre **16:05:01 et 16:05:05 Londres**.
  Passe **contre** : vendre si le mouvement est positif, acheter s'il est
  négatif. Mouvement nul : abstention. Témoin **suite** : mêmes jours,
  même entrée, sens inverse.
- Stop **20 pips** depuis la cote d'entrée, pas de TP, sortie au premier
  tick à partir de **16:55 New York**. Écart avec l'annonce (« au plus tard
  17 h ») : la cotation USD/JPY du courtier s'interrompt de 22:59 à 23:05
  serveur, soit 17:00 New York la plupart de l'année ; 16:55 évite aussi
  le rollover. Aucune position pendant la séance de Tokyo.
- Risque demandé **0,50 %** au stop, lots arrondis vers le bas, notionnel
  ≤ 10×, **10 000 USD** fictifs, ticks réels OANDA, délai **100 ms**,
  période **01/01/2023–23/12/2026 exclu**, données figées du banc refuge.

## Décision

Retenir comme candidat seulement si la passe contre réunit : au moins
**100 trades** et **30 par bloc**, **PF > 1,30** et net **positif avec
+1,7 pip/trade** en 2023–2024 **et** en 2025–22/12/2026, **DD d'équité
< 10 %**, net stressé positif sans le meilleur jour. Diagnostics non
décisionnels : fin de mois (dernier jour de semaine du mois), pips moyens
par trade, écart avec le témoin.

Si elle échoue : pas de réglage de seuil ou d'heure sur ces dates déjà
vues. Si elle passe : validation sur des séances nouvelles, sans ordre,
puis comparaison Tokyo seul, New York seul et Tokyo + New York au même
budget de risque. Aucun ordre hors Testeur, aucun changement du démo, de
Tokyo Nikkei v0.1 ou des **2 % partagés**.
