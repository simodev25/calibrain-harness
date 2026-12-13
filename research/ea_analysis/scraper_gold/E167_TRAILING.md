# E167 — seuils de suivi et règles A identifiés ; SG-V1 exact

## 1. Les couples de suivi se lisent dans les edits natifs

Pour chaque moteur/sens, on relève sur **tous** les `modify` natifs des neuf
bras le couple réellement appliqué, en inversant `stop = exécutable ± distance`
(`tick_audit.DISTANCE`). Le pas est le changement du niveau de stop ; l'activation
est la distance entrée↔exécutable au moment de l'édition.

| Moteur/sens | Retenu (avant) | Identifié (E167) |
|---|---|---|
| A achat | (71, 70) | **(71, 70)** |
| A vente | (71, 40) | **(70, 40)** |
| B achat | (105, 90) | **(106, 88)** |
| B vente | (70, 49) | **(70, 49)** |
| C achat | (45, 70) | **(45, 70)** |
| C vente | (81, 140) | **(80, 138)** |
| D achat | (140, 172) | **(140, 172)** |
| D vente | (291, 1121) | **(243, 148)** |

Sept couples sont confirmés au centime près ; trois pas étaient trop hauts et
deux activations légèrement fausses. Les corrections sont **les valeurs par
défaut de `engine.py`** (table `TRAILING`) et laissent **les sept bras de
développement exacts**.

## 2. Le tick de fill ne déclenche pas un suivi au seuil exact

Un ordre neuf est suivi sur **son propre tick de fill** seulement si
l'activation est **strictement supérieure** au seuil. Contraste :

- ordre **40** (A achat), rempli le 04/09 16:00:40, act = 121 > 71 → édition au
  tick du fill, comme le natif ;
- ordre **161** (C vente), rempli le 23/09 09:20:40, act = **80 = seuil** → le
  natif **n'édite pas** ; il attend 09:34:40 (act 151). Le même act 80 déclenche
  bien hors tick de fill (ordre 129, 17/09 05:58:40).

D'où `trailing_candidate(..., strict=True)` et `Position.next_stop(strict=...)`,
appelés avec `strict` uniquement pour les ordres remplis au tick courant. Les
sept bras restent exacts.

## 3. Bornes A

- **Âge du pivot A = 49 h** (et non 47). Le natif réutilise le pivot 267436
  (âge 46 le 10.01 16:00, **49** le 10.01 19:00) ; à 47 le moteur le rejette.
  Bornage net : **50 casse** `jan_acd`, **49** laisse les sept bras exacts.
- **Au plus 6 ordres A en attente par sens.** Au 10.16 04:00, six A vente sont
  déjà en attente ; le natif place alors **B vente** (même pivot, offset 230) et
  pas un septième A vente (offset 240). Bornage net : plafond **5 casse** SG-V1 à
  l'événement 709, plafond **7 casse** à 907, **6** est exact.

## 4. Résultat

| Bras | Résultat |
|---|---|
| SG-REF-2 | 2 786/2 786, 22 262,74 USD |
| E92 `june-warm` | 599/599 |
| E150 day12/15/16 | 480 / 455 / 399 |
| Janvier A/B/C/D et A/C/D | 502/502 et 491/491 |
| **SG-V1** | **1 164/1 164, 10 399,04 USD** |

Les huit bras sont exacts en événements ordonnés **et** en solde. Un test de
parité native SG-REF-2 reste dans `tests/test_scraper_gold_engine.py`.

**SG-V1 a servi au diagnostic : elle devient une régression.** Une période
indépendante neuve reste nécessaire (voir E168).

**Contrôle qualité — OpenCode, 12/12/2026.** Balayages bornés (activation A,
âge A, plafond A, ordre des moteurs, base de marge), huit bras, comparaison en
événements ordonnés et soldes. Aucun ajustement retenu sur la fenêtre réservée.
