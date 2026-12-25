# Portefeuille Forward + Tokyo Nikkei au budget partagé de 2 %

**Décision : ne pas ajouter Tokyo au portefeuille pour l'instant.** Sur
l'année 24/12/2025 → 22/12/2026, l'ajout de Tokyo augmente le gain et
réduit nettement le drawdown. Mais il ne tient pas le critère fixé avant
résultats : avec les coûts de stress, le portefeuille à quatre robots
gagne moins que les trois Forward seuls, et son avance dépend du 3 août.

| Rejeu, même plafond de 2 % | Trades | Net | PF | DD d'équité | Pire journée |
|---|---:|---:|---:|---:|---:|
| **A. 3 Forward dynamiques** (réglage du démo) | 161 | +1 135,43 $ | 1,32 | 9,08 % | −1,56 % |
| **B. 3 Forward + Tokyo dynamiques** | 223 | **+1 303,08 $** | 1,44 | **3,87 %** | −1,25 % |
| C. 4 robots à 0,50 % fixe | 223 | +1 249,06 $ | 1,41 | 3,87 % | −1,25 % |
| B sans le meilleur trade Tokyo (3 août) | 222 | +940,55 $ | 1,32 | 5,82 % | −1,25 % |

| Avec stress : +0,10 R par trade, +1,7 pip pour Tokyo | Net | PF | DD d'équité |
|---|---:|---:|---:|
| A. 3 Forward | **+20,43 $** | 1,00 | 11,65 % |
| B. 4 robots dynamiques | −146,37 $ | 0,96 | 6,52 % |
| C. 4 robots fixes | −199,45 $ | 0,95 | 6,97 % |
| B sans le 3 août | −445,88 $ | 0,87 | 9,52 % |

**Contribution de Tokyo dans B : +471,70 $**, mais **−146,60 $ sous
stress**, et **+109,83 $** sans le 3 août. Le drawdown plus faible de B
vient en grande partie des parts plus petites des Forward (0,50 % au
lieu de 0,67 %) ; Tokyo ne trade presque jamais en même temps qu'eux.
Le risque engagé de B n'a jamais dépassé **1,50 %** et aucune entrée n'a
été refusée faute de budget.

## Règle 2 : parts proportionnelles à la performance

Testée ensuite, avec une formule fixée avant lecture : poids
`1 + 2 × score` (moyenne R des 20 dernières clôtures) borné entre 0,5 et 2,
part `2 % × poids / somme`, au plus 1 % par robot. **Elle fait moins bien
que la règle actuelle dans tous les cas.**

| Même année, plafond 2 % | Règle actuelle : net / DD / stress | Règle 2 : net / DD / stress |
|---|---:|---:|
| 3 Forward | +1 135,43 / 9,08 % / **+20,43** | +916,24 / 9,18 % / −171,78 |
| 3 Forward + Tokyo | **+1 303,08 / 3,87 %** / −146,37 | +1 113,65 / 4,19 % / −313,80 |
| + Tokyo sans le 3 août | +940,55 / 5,82 % / −445,88 | +779,15 / 6,11 % / −553,80 |

Elle a surtout augmenté GoldForward après ses bonnes séries (jusqu'à
1 % avec trois robots), juste avant ses pertes : Gold passe de −17 $ à
−144 $ avec trois robots. Les parts fixes à 0,50 % (+1 249,06 $) font aussi
mieux qu'elle. **Règle retenue pour un éventuel quatrième robot : la règle
actuelle du démo.** Une seule variante proportionnelle a été essayée,
pour ne pas choisir une formule après coup.

## Règle et données

Même allocateur que le démo : plafond commun de 2 % aux stops, revue
chaque lundi sur les 20 dernières clôtures en R, parts 2 %/nombre de
robots, ajustement `min(10 % du plafond, 30 % de la part)` — trois robots
0,667 % ± 0,20 point, quatre robots 0,50 % ± 0,15 point. Les Forward ont
leurs scores depuis 2022 ; Tokyo a eu un score à partir du **20 avril
2026** et ses parts ont varié de 0,35 % à 0,65 %. Chaque trade est mis à
l'échelle de sa part, sans dépasser la taille de son propre backtest pour
les Forward, ni le plafond de notionnel de l'EA Tokyo (10× l'équité).

- **Tokyo :** nouvelle passe MT5 instrumentée, **mêmes 62 trades** que le
  rapport annuel publié (deals identiques), 100 % de ticks réels.
- **Forward :** courbes MT5 archivées jusqu'au 01/11/2026 ; nouvelles
  passes novembre–décembre 2026 avec les mêmes sources et réglages,
  raccordées le dimanche 1er novembre sans position ouverte. GoldForward :
  8 trades et **98 %** de ticks réels sur ce segment (ticks réels à partir
  du lundi 2 novembre) ; EUR/USD et GBP/USD : 100 %.
- **Contrôles :** 43 semaines de parts identiques au rejeu 2 % archivé ;
  rejeu des trois Forward identique à l'ancien modèle ; plafond de 2 %
  respecté à chaque entrée. Le drawdown de A (9,08 %, 11,65 % sous stress)
  est le même que sur le rejeu 2022–2026 archivé : son pire épisode se
  situe au second semestre 2026.

Cette année est celle qui a servi à retenir le filtre de Tokyo : même le
résultat de base est optimiste pour Tokyo. Le stress est une hypothèse de
coûts, pas une mesure chez OANDA. Rejeu historique uniquement : aucun ordre,
aucune modification du démo ni de ses **2 % partagés**, pas de validation FTMO.

[Protocole avant résultats](../superpowers/specs/2026-12-24-portefeuille-forward-tokyo-design.md).
Preuves : `calibrain-harness/runs/qlib/2026-12-24-forward-tokyo-200/`
(`collect.py`, `rejeu.py`, `allocation.py` et ses tests, `evidence/`,
`comparison.csv`, `contributions.csv`, `halves.csv`, `schedule.csv`,
`entries.csv`, `qa.json`).
