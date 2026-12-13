# E158 — nettoyage férié, seuil C/D et nouveau front

## 1. Le déclencheur férié n'est pas un calendrier calculable

Dans E84 normal (2025.01.02 → 2026.12.01), les seuls nettoyages fériés sont **2026.04.02**, **2026.07.03** et **2026.11.27**. Aux équivalents 2025, le carnet portait des ordres en attente et **aucun** nettoyage n'a eu lieu :

| Date | Ordres en attente à 18 h | Nettoyage |
|---|---:|---|
| 2025.04.17 | 7 | non |
| 2025.07.03 | 6 | non |
| 2025.11.28 | 5 | non |
| 2026.04.02 | 4 | oui |
| 2026.07.03 | 5 | oui |
| 2026.11.27 | 5 | oui |

Le calendrier standard des fermetures anticipées américaines contiendrait aussi 2025.07.03 et 2025.11.28. Ce n'est donc **pas** un calendrier calculé : c'est une **table de dates propre à cette version de l'EA**. La pause de fin d'année (18/12 → 04/01) suit, elle, une règle de dates fixe déjà modélisée.

Le nettoyage est une **entrée de calendrier explicite** (`holiday-calendar.json`, provenance et limites incluses), jamais une date littérale dans la décision. Règle : à partir de **18:00 heure courtier** un jour listé, annuler tous les ordres en attente dans l'ordre **(moteur, référence décroissante)** — le même que le balayage du vendredi — puis interdire toute nouvelle pose jusqu'à la fin de la journée. Les positions ouvertes gardent SL/TP et suivi. L'ordre du lot du 03/07 est vérifié sur les cinq mêmes ordres (mêmes prix et volumes) ; seule la séquence interne différait avant la correction, ce qui a fixé la clé de tri.

## 2. Les seuils de spread C et D sont strictement sous 80

Le témoin bloquait C et D à `spread <= 80` (inclus). Le contre-exemple du **14/09/2026 00:05** montre le natif reportant C à **00:15** alors que le spread M1 enregistré vaut **80** ; le témoin posait à 00:05.

La borne est fixée par les poses natives elles-mêmes : le spread imprimé maximal est **79 pour C** et **76 pour D** sur E84 (deux ans), **74/74** sur juin, **64/64** en janvier. Aucune pose C ou D n'existe à 80, et une pose C existe à **79**. Le seuil est donc **≤79** (strictement inférieur à 80). Le seuil de B reste un point ouvert : E84 montre une pose B à spread imprimé **257**, incompatible avec un seuil à 80, mais aucune divergence mesurée n'en dépend encore.

## 3. Résultats après correction

Configuration : pivot B par la clôture Bid de la dernière M1 avant H1 (E155/E156), nettoyage férié ci-dessus, `c_spread=d_spread=79`. Comparaison en événements de marché ordonnés, refus observables tenus à part, chauffe propre à chaque bras.

| Bras | Avant E158 | Après E158 |
|---|---:|---:|
| SG-REF-2 (juin → déc. 2026) | 462/2 786 | **1 987/2 786** |
| E92 `june-warm` | 462/599 | **599/599** |
| E150 `day12` | 65/480 | **480/480** |
| E150 `day15` | 43/455 | **455/455** |
| E150 `day16` | 262/399 | **399/399** |
| Janvier E85 A/B/C/D | 502/502 | 502/502 |
| Janvier E85 A/C/D | 491/491 | 491/491 |
| E84 `long-normal` | 517/7 051 | 517/7 051 |

**Quatre bras atteignent la parité complète de leurs événements de marché** : `june-warm` et les trois contrôles courts de juin. Janvier reste exact. E84 (deux ans) reste à 517 : son premier écart est antérieur et lié à la dépendance au temps réel documentée en E84, pas au férié.

## 4. Nouveau premier écart SG-REF-2 : 2026.10.12 11:45

MT5 pose **B achat 4 212,90** ; le témoin pose **D achat 4 224,72**. Tous les autres événements coïncident, y compris les déclenchements, sorties et modifications voisins et les deux poses A de 12:00. Le spread à l'instant est **4 centimes** : ni le seuil C/D ni la cotation n'expliquent l'écart. C'est un écart de **sélection d'engine** à sens identique, entre B et D, au même tick — la piste B déjà ouverte (âge, validité ou priorité du candidat B achat) plutôt qu'une règle de portefeuille. Contraste de reprise : reconstituer les deux candidats B et D au tick, avec âge, mémoire et validité, puis chercher un bras où seule la sélection diffère.

**Contrôle qualité — OpenCode, 12/12/2026.** Archives E84/E85/E92/E147/E150/E155/E156 vérifiées par empreinte. `qa_runner.py` : 0 échec. Suite Python : **1 175 réussis, deux ignorés**. Aucun code de production modifié ; SG‑V1 et Backtest inchangés.
