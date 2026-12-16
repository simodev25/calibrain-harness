# ETH V1 — test de réintégration après cassure

## Protocole avant rejeu

La cassure immédiate a été testée ; changer le stop ou optimiser les
heures exploiterait les mêmes résultats. Une autre hypothèse est qu’un
retour rapide sous/au-dessus de la borne révèle l’échec du mouvement.
Un filtre de tendance inter-marchés est une autre piste, mais requiert
des archives synchronisées. Ce lot ne teste qu’une règle de réintégration.

- **Départ** : les entrées simulées de la cassure range V1 (même risque
  ETH, spread et confirmation). Dans les 60 s suivant l’entrée, les deux
  côtés doivent repasser strictement du côté intérieur de la borne
  franchie, sans son tampon de 0,10 R. Spread ≤0,10 R. Première recotation après
  500 ms et au plus 2 s ; abandon si elle ne confirme plus.
- **Comparaison** : sur cette même recotation, entrée simulée en sens
  inverse et témoin dans le sens initial ; P&L sur bid/ask à 15 min
  (principal) et à 5 min (secondaire), même R, +1 et +2 pb aller-retour.
  Pas de stop dans cette mesure de trajectoire. Les observations peuvent
  se chevaucher ; aucun rendement de portefeuille n’est calculé.
- **Fenêtres UTC** : 16 février–13 mars, 1–28 septembre, 9–20 novembre,
  7–11 décembre 2026. Archives déjà consultées pour d’autres analyses :
  aucun résultat ne vaut validation prospective. Échantillonnage première
  cotation de chaque seconde et M1 bid reconstruit uniquement sur
  archives. Pas d’imputation quand un trou de plus de 30 s empêche une
  mesure ou si la cotation cible manque dans les 5 s.
- **Décision** : ne poursuivre que si au moins 100 paires sont mesurées à
  15 min, au moins trois fenêtres ont un résultat inverse positif à +1 pb,
  et le total inverse reste positif et supérieur au témoin à +2 pb.
  Ce sont des conditions d’exploration, pas de déploiement.

Scope : script de recherche et tests uniquement. Aucun changement de la
V1 en démo, de l’Auto-trade ou de l’étude prospective gelée.

## Résultats

55 séances, 4 020 737 cotations échantillonnées, 899 entrées range,
236 réintégrations confirmées ; 229 paires sont mesurables à 15 min.

| Fenêtre UTC | Paires 15 min | Sens inverse +1 pb | Sens initial +1 pb | Sens inverse +2 pb |
|---|---:|---:|---:|---:|
| 16 fév.–13 mars | 101 | +0,07 R | −15,51 R | −2,96 R |
| 1–28 sept. | 91 | −13,66 R | −3,73 R | −17,51 R |
| 9–20 nov. | 32 | +2,81 R | −8,27 R | +1,72 R |
| 7–11 déc. | 5 | +0,16 R | −1,05 R | +0,03 R |
| **Total** | **229** | **−10,64 R** | **−28,55 R** | **−18,71 R** |

À 5 min, sens inverse **−16,44 R** contre **−23,89 R** dans le sens
initial (+1 pb, 230 paires). À 15 min, le sens inverse donne **+8,96 R
au milieu bid/ask**, sans frais, mais ce prix n’est pas exécutable ;
le résultat est négatif sur bid/ask après frais. Sept paires à 15 min
restent non mesurées, pas comptées à zéro.

**Décision : ne pas poursuivre ce candidat dans la V1.** Les deux seuils
d’échantillon (>100 paires, 3 fenêtres positives à +1 pb) sont atteints,
mais le total n’est pas positif à +2 pb, ni même à +1 pb. Faire mieux
que le témoin ne suffit pas. Ces valeurs sont des mesures à horizon fixe
sur opportunités appariées, pas un backtest de portefeuille ni une
preuve que toute réintégration est inexploitable.

Reproduction : `.venv/bin/python -B -m research.ea_analysis.scraper_gold.eth_v1_failed_breakout`.
Contrôles : concordance des entrées range en novembre/décembre avec le
rejeu précédent, ventilation complète des réponses, même nombre de
paires par coût, sensibilité de coût monotone et critères vérifiés.
Suite complète : 1 533 réussis, 7 ignorés.
