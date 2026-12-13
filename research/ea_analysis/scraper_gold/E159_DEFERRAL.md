# E159 — admission par sens, revue conditionnelle et nouveau front

Reprise de [E158](E158_HOLIDAY.md). Quatre corrections sur le témoin de recherche, chacune testée contre les archives natives scellées, sans régression sur les bras déjà exacts.

## 1. Occupation B/D par sens, pas par moteur

Au **12/10/2026 11:45**, MT5 pose **B achat 4 212,90** alors qu'une **B vente** est ouverte (ref 589, 4 170,89). Le témoin bloquait B dès qu'une position B existait, toutes directions confondues. Le diagnostic instrumenté montre l'arrêt sur `live_engine` : `any(engine=='B')`. La règle correcte est **par sens** : une position B vente n'empêche pas un B achat, comme pour A (E144). Corrigé en n'appliquant le blocage moteur qu'à A avec `a_occupancy='engine'`.

## 2. La revue C/D ne consomme l'heure qu'en cas d'action

Au **19/10/2026 08:15**, MT5 annule **C achat 4 195,18** et pose **4 183,81** ; le témoin ne renouvelle jamais. À 08:00 le candidat valait déjà 4 183,81 mais était **sous l'Ask** (4 184,85) : renouvellement impossible. Le témoin marquait pourtant l'heure comme revue à 08:00, bloquant la revue à 08:15 où l'Ask était descendu sous le candidat. MT5 ne consomme l'heure qu'**en cas d'action effective** : le marquage `reviewed[engine]=t//3600` est déplacé après une pose réussie.

## 3. Résultats

| Bras | E158 | E159 |
|---|---:|---:|
| SG-REF-2 | 1 987/2 786 | **2 151/2 786** |
| E92 `june-warm` | 599/599 | 599/599 |
| E150 `day12/15/16` | 480/455/399 | 480/455/399 |
| Janvier A/B/C/D | 502/502 | 502/502 |
| Janvier A/C/D | 491/491 | 491/491 |
| E84 `long-normal` | 517/7 051 | 517/7 051 |

Les quatre corrections (férié, seuil C/D ≤79, occupation par sens, revue conditionnelle) sont **cumulatives et sans régression** sur les cinq bras déjà à parité complète.

## 4. Nouveau premier écart SG-REF-2 : 2026.10.26 00:05

MT5 place **A achat/vente** et **C achat/vente** à **00:05**. Le témoin place **C achat 4 030,16, C vente 3 978,17 et D achat 4 139,50 dès 23:15** la veille, puis **A achat à 00:00**. Mêmes prix pour C ; seule l'horloge diffère. 2026.10.25 est un dimanche : 23:15 suit de peu la réouverture hebdomadaire. Le natif **reporte les poses C/D à 00:05**, alors que le témoin les accepte dès 23:15. Piste : un report des poses C/D au premier créneau du jour après la réouverture (ou un délai lié à la session), à distinguer d'un simple seuil horaire par un contraste sur une autre réouverture dominicale.

**Contrôle qualité — OpenCode, 12/12/2026.** Archives E84/E85/E92/E150 vérifiées par empreinte. Comparaison en événements ordonnés, refus observables tenus à part. Suite Python : **1 190 réussis, deux ignorés**. Aucun code de production modifié ; SG‑V1 et Backtest inchangés.
