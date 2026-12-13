# E168 — fenêtre fraîche 2024.03.04→2024.06.04

## Scellement

Fenêtre **neuve** (hors SG-REF-1/2 2026, SG-REF-3 2025.12→2026.06, SG-REF-4
2025→2026, janvier 2025 et SG-V1 2024.09→2024.12), preset complet, `MT5-sg`,
`GOLD.pro` M15, 1 minute OHLC. Deux passages identiques :

| Run | Événements (extracteur canonique) | Solde | Barres |
|---|---:|---:|---:|
| sgv2a | 2 591 | 10 522,23 USD | 5 930 |
| sgv2b | 2 591 | 10 522,23 USD | 5 930 |

Traces **strictement identiques** (`native_stable = true`). Empreintes et
rapports conservés dans le bundle scellé.

## Comparaison au moteur

Référence native (extracteur `multi_witness`) : 1 440 événements, solde
**10 522,23 USD**. Le rejeu autonome diverge d'abord à l'événement **388**.

### Écart 249 → clôture de session B à 22:15

Une position **B** (ref 47, achat rempli le 03.07 20:49) est fermée par le natif
à **22:15** ; le moteur ne la fermait qu'à **00:05** le lendemain. `engine.py`
n'implémentait que la branche 00:05 de la clôture B décrite par E69. Ajouter
**22:15** (sans condition de jour ; 00:05 garde la condition de jour) laisse les
huit bras exacts et porte le préfixe de la fenêtre fraîche de **249 à 313**.

### Écart 313 → bloc de décision sauté le week-end

Le marché rouvre le dimanche 03.10 à **23:05**. Le moteur annulait l'échéance
C/D à **23:15** (premier créneau coté ≥ pose + 15 h) ; le natif attend **00:05**
le lundi. Sauter **tout le bloc de décision** quand `is_weekend(t)` — et non plus
seulement les poses — laisse les huit bras exacts et porte le préfixe de **313 à
388**.

### Écart 388 → placement B non résolu

Le natif place **B vente** (ref 86, pivot 215263) le 03.12 à **18:15** ; le
moteur ne le place qu'à **19:00**. Le pivot a un âge de **2** à 18:15 et de 3 à
19:00 ; le moteur exige un âge **≥ 3** pour la vente B.

Deux variantes ont été testées et **réfutées** :

- borne basse B vente = 2 : casse `sg_ref2` (380), `june_warm` (380),
  `e150_day15` (236), `e150_day16` (344), `jan_abcd` (5), `sgv1` (30) ;
- âge calculé sur l'heure courante (`t` au lieu de `t − 3600`) : `min()` vide,
  aucune ancre admissible.

L'écart reste **non expliqué**.

**Suite : [expériences E169–E175](E169_B_CONFIRMATION.md).** Le moteur utilise
maintenant une cassure de creux M15 en clôture pour l'armement anticipé de B
vente ; le préfixe marché passe de 388 à **413/1 440**. Le saut du week-end
décrit ci-dessus concerne les actions abouties : avec les demandes d'annulation
refusées, le préfixe est **869/2 591**. Le premier écart concerne l'échéance D.

## Conséquence de méthode

Cette fenêtre a servi à **identifier** deux règles (clôture B 22:15, saut du
bloc week-end). Elle ne peut donc plus tenir le rôle de période de validation
vierge : elle devient une **régression**. Une **nouvelle** fenêtre indépendante
reste nécessaire avant toute revendication de parité, et le catalogue Backtest
reste bloqué.

**Contrôle qualité — OpenCode, 12/12/2026.** Deux passages natifs scellés et
identiques ; comparaison en événements ordonnés et soldes ; huit bras de
régression revérifiés après chaque changement. Aucun ajustement retenu sur la
seule fenêtre réservée.
