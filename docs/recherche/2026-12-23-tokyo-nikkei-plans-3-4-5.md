# Tokyo Nikkei : facteur dollar, taille adaptative et données CME

**Décision : garder la v0.1.** Le facteur dollar est la piste à observer
sur de nouvelles dates ; sa marge après frais dépend encore du 3 août.
Le dimensionnement adaptatif n'est pas retenu. Le test du future yen
est différé faute de données synchronisées.

## Plan 3 — Corriger le facteur dollar

Sélection du journal de la v0.1 sans nouvelle entrée, sans réinvestir les
gains et sans calculer de drawdown d'équité sur la sélection. Cotations
strictement antérieures aux bornes, au plus cinq secondes de retard ; les
deux paires de contrôle sont appariées à deux secondes au plus.

| Sur les mêmes 80 dates exploitables | Trades | Net USD | PF | Stress +1,7 pip/trade |
|---|---:|---:|---:|---:|
| Témoin apparié | 80 | +285,96 | 1,59 | −51,66 |
| **Résidu USD/JPY confirmé** | **63** | **+425,70** | **2,35** | **+159,87** |

Sur les 129 signaux natifs, **31** manquent d'une cotation de contrôle
et **18** échouent à la synchronisation ; 17 des 80 restants sont rejetés
par le filtre. Les lots sont ceux de la v0.1, pas ceux d'un nouveau
portefeuille. Avant juillet : 33 opérations, +19,22 USD et −118,54 USD
sous stress ; après : 30 opérations, +406,48 USD et +278,41 USD sous stress.
Le filtre garde le 3 août (+321,95 USD). Sans lui : **+103,75 USD,
PF 1,33, mais −157,70 USD sous stress**. L'avantage brut existe aussi
sans ce jour, mais pas la marge cherchée après coûts.

## Plan 4 — Réduire les lots quand la volatilité augmente

Les deux passes natives conservent les **129 mêmes dates, sens, prix
d'entrée, stops et prix de sortie** que la v0.1. Aucun signal supprimé.
Le témoin fixe à environ 0,436 % nominal est obtenu avec le facteur moyen
0,872332 ; les risques au stop effectivement agrégés valent **55,39**
contre **55,53** points d'équité cumulés, soit un ratio de **99,74 %**.
Ce cumul de risques unitaires n'est pas un risque simultané du portefeuille.

| Testeur MT5 | Net USD | PF | DD d'équité | Stress +1,7 pip/trade |
|---|---:|---:|---:|---:|
| v0.1, 0,50 % nominal | +262,65 | 1,34 | 2,08 % | −282,32 |
| Taille fixe comparable | +229,66 | 1,34 | 1,82 % | −245,45 |
| **Taille adaptative** | **+40,78** | **1,06** | **1,65 %** | **−429,09** |

L'adaptatif réduit les lots sur 59 signaux. Par rapport à la taille fixe
comparable, il diminue le drawdown de **0,17 point**, mais coûte **188,88
USD** de net avant surcharge. Le gain du 3 août passe de 281,70 USD en
taille fixe comparable à 104,63 USD en adaptatif. Le contrôle date, sens,
remplissage et solde est apparié ; les deux passes annoncent 100 % de ticks
réels et 108 215 939 ticks du 24/12/2025 au 22/12/2026.

## Plan 5 — Non testé

Aucune série de futures CME yen 6J identifiée dans les sources locales
examinées, avec contrats, roulements et cotations horodatées pour la même
fenêtre. Aucun substitut CFD, aucune souscription ni achat de données.

[Protocole avant résultats](../superpowers/specs/2026-12-23-tokyo-nikkei-plans-3-4-design.md).
Le plan 3 est une sélection du journal apparié, le plan 4 un test natif
de dimensionnement. Période déjà vue. Aucun ordre hors Testeur, aucune
annonce, aucun changement de la v0.1, du démo ou des **2 % partagés**.
Preuves locales : `tokyo-nikkei-plans-3-4-I5Kdqdp4/plan3-vdxkraby` et
`tokyo-nikkei-plans-3-4-I5Kdqdp4/result-6comcd2d` (cotations et décisions
du plan 3 ; rapports, trades, métriques et empreintes du plan 4).
