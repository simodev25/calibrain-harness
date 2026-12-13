# E162–E164 — E84 non reproductible, régressions exactes, SG-V1 en écart

## E162 — la fenêtre de deux ans n'est pas reproductible

Deux passages natifs **à vitesse normale**, mêmes entrées et mêmes ticks, sur
`GOLD.pro` M15 du 02/01/2025 au 01/12/2026 :

| Passage | Événements étendus | Solde final |
|---|---:|---:|
| Archive E84 normal | 7 051 | 32 880,27 USD |
| Contrôle 1 | 7 588 | 32 222,22 USD |
| Contrôle 2 | 7 624 | 33 862,55 USD |

Les trois divergent au **même événement 1 711** (le lot d'annulations de mai
2025) et finissent sur des soldes différents. La dépendance au temps réel n'est
donc **pas propre à l'agent ralenti d'E84** : elle existe à vitesse normale.
Aucune parité exacte n'est revendicable sur cette fenêtre ; le nettoyage de mai
doit être reproduit ou isolé, pas codé par date.

## E164 — le moteur reproduit six bras de régression

`engine.py` sur les archives scellées, comparaison en événements ordonnés **et**
soldes :

| Bras | Événements | Solde | Exact |
|---|---|---:|---|
| E92 `june-warm` | 599/599 | 12 752,54 | oui |
| E150 `day12` | 480/480 | 12 104,09 | oui |
| E150 `day15` | 455/455 | 12 296,47 | oui |
| E150 `day16` | 399/399 | 11 689,58 | oui |
| Janvier E85 A/B/C/D | 502/502 | 9 603,17 | oui |
| Janvier E85 A/C/D | 491/491 | 9 648,76 | oui |
| E84 deux ans | 517/7 051 | — | non (E162) |

Deux règles implicites ont été fixées par le portage : le couple de suivi A
vente **(71, 40)**, et la clôture de position B au 00:05 **après** l'annulation
des ordres B en attente.

## E163 — SG-V1 : référence stable, modèle en écart

Période réservée **2024.09.02 → 2024.12.02** (fin exclue), deux passages natifs
scellés : **1 389 événements et 10 399,04 USD identiques** — la référence
indépendante est **stable**. Le rejeu autonome projette 1 164 événements natifs
et **diverge à l'événement 25** : `modify` de l'ordre 5 vers **2 493,37** côté
natif contre **2 491,89** côté moteur, à 60 s d'écart. C'est un écart de
**suivi (trailing)** sur la fenêtre indépendante.

**Diagnostic du 25e événement.** L'ordre 5 est une **vente D** entrée à
**2 495,18**. MT5 abaisse son stop à **2 493,37** à 04:29:40, soit `Ask + 70`
(Ask 2 492,67) — la distance D vente (70) et la référence Ask sont donc
correctes. Mais le couple retenu **(activation, pas) = (291, 1 121)** ne
franchit aucun des deux seuils : l'activation réelle vaut **251** et le pas est
**≤ 1 081**. Ces bornes viennent du coin haut des régions conditionnelles
observées ; SG-REF-2 ne les contredisait pas, SG-V1 les met en défaut. Le
témoin de recherche avait les mêmes valeurs et n'aurait donc pas fait mieux
ici : l'écart n'est pas propre au portage.

**Test discriminant à préparer (sans ajuster sur SG-V1) :** un contraste natif
qui isole le suivi D vente en faisant varier l'activation autour de 251, avec
prix, entrée et cotation appariés, puis vérifier que le couple obtenu laisse
SG-REF-2, `june-warm` et les trois bras E150 exacts. Utiliser SG-V1 pour cela la
convertirait en régression : réserver alors une nouvelle fenêtre avant toute
revendication.

**Conséquence :** la validation indépendante **n'est pas obtenue**. Le verdict
reste `INCOMPLET_REPRENABLE` ; SG-V1 devient une régression à corriger, et une
nouvelle période devra être réservée si on modifie le modèle pour l'expliquer.
La livraison Backtest reste bloquée.

**Intégrité.** Le preset automatique du testeur dédié est réécrit par MT5 à chaque passage ; il a été restauré à l'empreinte d'origine `730713804d172af6`. Le `Scraper Gold.set` du **terminal principal** a changé à 10:40, **avant** ces passages, par le terminal de l'utilisateur : il n'a pas été touché. Aucun symbole de laboratoire dans le catalogue.

**Contrôle qualité — OpenCode, 12/12/2026.** Archives E84/E92/E150 vérifiées par
empreinte ; E162 (12 pièces), E163 (12) et E164 (3) scellées et vérifiées. Suite
Python : **1 224 réussis, deux ignorés**. Aucun ordre connecté ; preset dédié
intact ; SG‑V1 et Backtest inchangés.
