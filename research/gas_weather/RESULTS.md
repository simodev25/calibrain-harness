# X22 — météo froide et gaz naturel US : piste rejetée avant le test complet

**Décision (6 décembre 2026) : ne pas exécuter la règle prévue au [protocole](PROTOCOL.md).** La barrière de coût de l'instrument est trop élevée pour l'effet visé, et l'idée est l'une des plus encombrées du domaine. Le rejet a lieu **avant** tout score d'entrées/sorties : ce n'est pas un résultat de performance, c'est une décision de faisabilité économique.

## Ce qui tranche : le coût d'exécution

Analyse de **6 495 cotations** `NATGAS.pro` réellement relevées (`quotes/broker.csv`, compte démo OANDA TMS) :

| Statistique du spread, en bp | Valeur |
|---|---:|
| Médiane, toutes heures | **22,1 bp** |
| Médiane, 15:00–18:00 UTC (fenêtre du signal) | **22,4 bp** |
| 90ᵉ centile | 60,0 bp |
| Maximum | 85,3 bp |

Un aller-retour coûte donc ≈ **22 bp au minimum** dans la fenêtre utile, et bien plus quand le marché s'agite — précisément quand une révision météo ferait bouger le prix. À titre de comparaison, l'EUR/USD chez le même courtier est à ≈ 2 bp. Pour être exploitable, une révision de prévision devrait déplacer le gaz de **plus de 22 bp nets après qu'on puisse agir**, de façon reproductible. Le premier tick admissible arrive ~5 minutes après la publication du bulletin : c'est exactement le moment où le mouvement, s'il a lieu, est déjà largement fait.

## Pourquoi l'idée est peu crédible, indépendamment des coûts

- **Foule.** Les traders gaz regardent les sorties GEFS et ECMWF en direct, à la seconde. Un compte de détail agissant cinq minutes après la diffusion est le pire point de vue concurrentiel possible.
- **Mauvais instrument.** Le prix fait référence sur le Henry Hub (NYMEX), inaccessible ici ; le CFD du courtier n'est qu'un dérivé de détail à large fourchette.
- **Surprise difficile à isoler.** Une révision d'un modèle n'est pas nécessairement une surprise : d'autres modèles et les fichiers progressivement publiés peuvent déjà l'impliquer. Le contradicteur a identifié cette faille avant tout score.

## Ce qui a été validé et reste acquis

Le travail préparatoire est réutilisable et n'est pas perdu :

- **Pipeline météo** : décodage de la température 2 m du GEFS par lecture d'octets ciblée (~240 Ko par champ) et **horodatage de publication** via `Last-Modified` S3 — la partie techniquement risquée fonctionne, et **l'extraction est allée au bout** : **174 cycles utilisables sur 180** pour les deux hivers pilotes (2020-21 et 2022-23), 1 339 800 lignes. Publication réelle **+4 h 52 à +8 h 32 après 12Z, moyenne +5 h 03** (typiquement ~17 h 00 UTC ; une fois 19 h 58). **6 cycles écartés** pour réécriture, tous dans 2020-21 (`Last-Modified` au 2021-04-06) ; aucun dans le pilote 2022-23. Débit ≈ 507 champs/min. [Détails](weather/RESULTS.md).
- **Fenêtre de séance réellement cotable** : `NATGAS.pro` a des ticks depuis **2018-06-19** ; la 15 h 45 UTC est bien dans la séance. Vendredis : arrêt vers 21:00 UTC ; réouverture dimanche 23:00 UTC ; palier de règlement ~19:00 UTC. Les week-ends et jours fériés sont de vrais trous, jamais substitués. [Cotations](quotes/README.md).
- **Pondérations régionales** figées : EIA gaz résidentiel+commerce, 275 points, somme = 1. [Pondérations](weights/SOURCES.md).

## Ce qui n'a pas été fait

Aucun calcul d'entrées/sorties, aucun P&L, aucune mesure de dérive avant publication — même si **les trois jeux de données sont désormais complets** (météo 174 cycles, cotations 180 dates, pondérations). Le protocole complet reste valable sur le papier mais **la barrière de coût rend le verdict quasi certain** : le dérouler ne ferait que confirmer un échec attendu. Si l'on veut un enregistrement chiffré, la mesure la moins chère est la seule **dérive avant publication** (le mouvement est-il déjà payé ?) ; elle ne demande pas de P&L et tranche la question.

## Condition de réouverture

Ne rouvrir cette question qu'avec **un instrument à fourchette étroite** (futures sur le gaz plutôt qu'un CFD large) **et** une mesure datée de la surprise véritable — la part de la révision non déjà contenue dans les modèles publics antérieurs. Sans ces deux éléments, la piste reste fermée. Le squelette de calcul ([`score.py`](score.py), 13 tests) reste en place pour ce cas.
