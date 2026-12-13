# Plan de test — Scraper Gold sur plusieurs combinaisons

**Question.** La stratégie Scraper Gold (calibrée sur l’or) tient-elle sur
d’autres métaux et d’autres périodes, et quels moteurs (A/B/C/D) portent le
résultat ?

## Portée

- **Symboles** : `GOLD.pro` (référence exacte), `SILVER.pro` (métal), `OILWTI.pro`
  (contraste énergie).
- **Période des données** : 2026-01-02 → 2026-11-30 (c’est tout ce que le
  testeur dédié contient pour l’argent et le pétrole ; l’or a plus).
- **Chauffe** : 45 jours, donc les fenêtres utiles commencent en **mars 2026**
  pour l’argent et le pétrole.
- **Fenêtres testées** :
  | Code | Début → fin (exclue) |
  |---|---|
  | M | 2026-06-01 → 2026-07-01 |
  | Q2 | 2026-04-01 → 2026-07-01 |
  | Q3 | 2026-07-01 → 2026-10-01 |
  | Long | 2026-04-01 → 2026-11-01 |
- **Jeux de moteurs** : `ABCD` (le livre complet, ce que fait le Backtest),
  puis `A`, `B`, `C`, `D` isolés sur une fenêtre (Q2) pour voir qui contribue.

## Méthode

- Rejeu **hors ligne** du moteur validé, **aucun ordre**, aucun accès MT5.
- **Or : exact.** Autres métaux : les distances calibrées pour l’or sont **mises
  à l’échelle au niveau de prix du symbole** (facteur = niveau or de référence /
  médiane du symbole). C’est une **approximation**, pas l’EA natif.
- Le **P&L** des non-or est **en équivalent or** (la taille de contrat diffère) :
  à lire comme un ordre de grandeur.

## Métriques par cellule

- **Poses** (ordres stop posés), **fills**, **sorties**.
- **Net** (équivalent or), **taux de réussite**, **baisse maximale du solde réalisé**.
- Pour l’or : rappel de la référence native quand elle existe.

## Lecture prévue

- Un métal « marche » si le net reste du même ordre que l’or sur la même
  fenêtre, avec un nombre de fills comparable.
- Un signe qui s’inverse entre fenêtres = instabilité, pas un edge.
- Aucun réglage n’est ajusté sur ces fenêtres ; ce sont des mesures, pas une
  optimisation. Une mesure positive ne prouve pas une rentabilité future.

## Livrable

Tableau CSV + synthèse par symbole et par fenêtre, et décomposition par moteur.

## Résultats (2026)

Net **en équivalent or** (USD). `dd` = baisse maximale du solde réalisé.

| Symbole | Fenêtre | Poses | Fills | Sorties | Net | Gagnants | dd |
|---|---|--:|--:|--:|--:|--:|--:|
| GOLD.pro | M | 126 | 35 | 35 | **+1 667** | 30 | 8 |
| GOLD.pro | Q2 | 330 | 105 | 105 | **+5 145** | 79 | 201 |
| GOLD.pro | Q3 | 418 | 135 | 135 | **+4 741** | 109 | 139 |
| GOLD.pro | Long | 886 | 290 | 290 | **+14 246** | 224 | 216 |
| SILVER.pro | M | 118 | 37 | 37 | **−229** | 13 | 528 |
| SILVER.pro | Q2 | 189 | 84 | 84 | **−997** | 23 | 1 094 |
| SILVER.pro | Q3 | 338 | 150 | 150 | **−2 924** | 43 | 3 229 |
| SILVER.pro | Long | 647 | 290 | 290 | **−4 012** | 87 | 4 025 |
| OILWTI.pro | M | 45 | 31 | 31 | **−726** | 3 | 726 |
| OILWTI.pro | Q2 | 82 | 58 | 58 | **−313** | 14 | 1 189 |
| OILWTI.pro | Q3 | 128 | 74 | 74 | **−339** | 22 | 616 |
| OILWTI.pro | Long | 263 | 165 | 165 | **−618** | 48 | 1 495 |

**Décomposition par moteur (Q2).**

| Symbole | A | B | C | D |
|---|--:|--:|--:|--:|
| GOLD.pro | +2 010 | +3 025 | +5 867 | +2 032 |
| SILVER.pro | −237 | −60 | −1 155 | −410 |
| OILWTI.pro | −313 | 0 | 0 | 0 |

## Conclusion

- **Sur l’or**, la stratégie est nettement positive sur **toutes** les fenêtres et
  **tous** les moteurs.
- **Sur l’argent et le pétrole**, elle est **négative sur toutes les fenêtres**,
  et la perte **s’aggrave** quand la fenêtre s’allonge. Les moteurs B/C/D ne
  posent rien sur le pétrole (leurs filtres de spread/pivot les bloquent) ; seul
  A agit, et perd.
- **Verdict : la stratégie ne se généralise pas** aux autres métaux telle quelle.
  Le résultat positif de l’or n’est pas un edge de marché large, mais quelque
  chose de propre à l’or. Ceci est une mesure hors ligne, pas une optimisation,
  et ne prouve pas une rentabilité future.

## Modèle pétrole — mise à l’échelle par volatilité

**Diagnostic.** L’argent et le pétrole sont **2 à 2,3× plus volatils** que l’or
(range M15 : 0,384 % et 0,434 % contre 0,186 %). La première version mettait les
distances à l’échelle du **prix** ; elles étaient donc ~2× trop serrées par
rapport au bruit du symbole, d’où les stops fauchés.

**Correction (principielle, non ajustée sur les rendements).** La géométrie est
mise à l’échelle de la **volatilité** : le facteur amène la range M15 médiane du
symbole à celle de l’or (`GOLD_REF_RANGE_CENTS`). C’est ce que fait désormais le
Backtest pour tout symbole non-or, et `OILWTI.pro` a été ajouté.

**Résultats (mise à l’échelle volatilité).**

| Symbole | mars *(tenu)* | M | Q2 | Q3 | Long |
|---|--:|--:|--:|--:|--:|
| GOLD.pro | +292 | +1 667 | +5 145 | +4 741 | +14 246 |
| SILVER.pro | −2 523 | −771 | −3 814 | −3 318 | −4 165 |
| **OILWTI.pro** | **+510** | −391 | **+780** | **+771** | **+1 871** |

**Verdict pétrole.** Avec la géométrie proportionnelle à la volatilité, le
pétrole est **positif sur 4 fenêtres sur 5, y compris la fenêtre tenue à l’écart
(mars, +510 $)**. Une seule fenêtre (le mois de juin) est négative. C’est une
piste **sérieuse mais pas encore du niveau de l’or** (qui est positif partout) :
le pétrole reste une **approximation** du moteur or, et une fenêtre négative
interdit de parler d’edge robuste. L’argent, lui, reste **négatif partout** — la
mise à l’échelle par volatilité ne le sauve pas.

**Prochaine étape honnête** : valider le pétrole sur d’autres fenêtres encore
non regardées, et vérifier la stabilité (pas d’optimisation sur ces fenêtres).


