# Scraper Gold — validation hors des périodes de mise au point

**Question.** Le moteur du Backtest reproduit-il le robot natif sur des données
non utilisées pour régler les règles ? Le gain éventuel résiste-t-il à un flux
plus réaliste que les bougies M1 ?

**Plan figé avant lecture des résultats.** Même EX5 v3.9, mêmes entrées que le
contrôle E183, GOLD.pro M15, dépôt 10 000 USD, levier 1:100 et délai 100 ms.
Deux fenêtres distinctes des périodes de décision documentées :

| Fenêtre MT5, fin exclue | Usage |
|---|---|
| 2024-02-05 → 2024-03-04 | Deux passages natifs en OHLC M1 ; comparaison stricte au Python gelé. |
| 2026-12-07 → 2026-12-12 | Deux passages natifs en OHLC M1 et deux passages sur ticks réels, si la couverture existe. Ne changer que le modèle de ticks. |

1. Vérifier la couverture, figer les empreintes du binaire, des entrées,
   du code et des prix. Produire les traces Python avant les runs natifs,
   avec la chauffe de 45 jours de l'application et sans injecter de résultats MT5.
2. Tester uniquement sur `MT5-sg`, avec profils vides, agent local et sans DLL.
   Confirmer le compte démo et les entrées effectives ; répéter chaque passage
   pour distinguer un écart du moteur d'une instabilité du testeur.
3. Réconcilier transactions, frais et solde. Confronter les événements dans
   l'ordre, puis présenter le gain/perte net réalisé, le nombre de clôtures et
   la baisse maximale du **solde réalisé** (elle ne mesure pas les pertes
   flottantes). Signaler toute liquidation de fin de test.

**Budget.** Une session ; environ 10–20 min si le testeur reconnaît les témoins.
Si le flux de ticks est incomplet, le stress n'est pas probant. Aucune règle
n'est ajustée sur ces fenêtres. Pas de déploiement, de modification du compte
ou de trading en direct. Une simulation positive ne démontre pas une
rentabilité future.

## Résultats — 12 décembre 2026

Six passages natifs terminés en build 6380. Les deux répétitions de chaque
scénario ont les mêmes événements ordonnés et le même solde. Les 95 paramètres
effectifs ont été rapprochés des `.ini` (valeur effective avant `||`, comparaison
numérique exacte quand applicable). Dépôt, délai, levier et compte de test démo
sont confirmés par les journaux.

| Période, fin exclue (horloge MT5) | Simulation | Net USD | Clôtures | Baisse max du solde USD | Baisse max avec positions ouvertes USD |
|---|---|---:|---:|---:|---:|
| 2024-02-05 → 2024-03-04 | Python, bougies M1 | +434,77 | 108 | 191,35 | Non mesurée |
| 2024-02-05 → 2024-03-04 | MT5, bougies M1 | +573,54 | 109 | 129,10 | 265,22 |
| 2026-12-07 → 2026-12-12 | Python, bougies M1 | +1 118,55 | 13 | 3,10 | Non mesurée |
| 2026-12-07 → 2026-12-12 | MT5, bougies M1 | +1 118,55 | 13 | 3,10 | 186,08 |
| 2026-12-07 → 2026-12-12 | MT5, ticks réels | **−61,65** | 12 | 280,08 | 331,18 |

Les coûts affichés figurent dans le net : commission native nulle sur ces
runs, swaps de −27,22 USD sur le témoin de février et nuls sur la semaine ;
cela ne suppose pas des coûts nuls sur un compte réel. Pour la semaine, le
rapport MT5 indique `100% real ticks`, le journal confirme le début de leur
couverture le 07/12 à 00:00 et 5 911 828 ticks pour 460 barres M15 (contre
27 432 ticks générés en OHLC M1). Le modèle de ticks est la seule différence
de réglage hors nom du rapport. Le résultat net du natif baisse de **1 180,20
USD**, et change de signe. Ce test mesure la sensibilité aux cotations et à
leur ordre, pas la rentabilité future ni l'exécution d'un compte live.

### Première divergence et verdict

- **Février :** 51 événements consécutifs identiques, 965 natifs et 953 Python.
  Le 05/02 à 14:27:40 le natif ramène le SL d'une vente C de 2 019,11 à
  2 017,80 (déplacement de 1,31). Le moteur demande un déplacement de 1,34
  et attend 14:28:20, à 2 017,71. Les entrées et les deux dernières modifications
  précèdent cet écart sans diverger. Pistes à départager sur un prochain
  scénario : pas réellement inférieur à 1,34, ou seuil dépendant de l'état.
- **Décembre, OHLC :** parité observable sur **128/128** événements et au centime
  sur cette fenêtre précise. Aucun écart d'ordre, de prix ou de lot dans les
  champs comparés. Le modèle Python n'exécute pas le scénario en ticks réels.
- **Verdict de validation générale : `INCOMPLET_REPRENABLE`.** Les deux fenêtres
  n'autorisent pas une parité générale. Le modèle est laissé figé conformément
  à la demande de test. En cas de correction du suivi, février devient une
  régression et une nouvelle fenêtre doit être réservée.

### Preuves et contrôle qualité

Stage local `sg-validate-20261212.aL65QWRl` : `inputs/` (11 fichiers avant
lecture du natif), `native-evidence/` (19 fichiers scellés), comparaisons JSON
et tableau CSV. Génération et lecture via `validate_fixed_windows.py`.
`evidence.py verify` confirme les empreintes ; les M1 normalisées des deux
fenêtres et de leur chauffe sont inchangées. Le cache 2026 a été rafraîchi
automatiquement par le testeur ; aucune édition de prix ni de terminal
principal. Le testeur a écrit son dernier preset automatiquement, puis son
preset d'origine a été restauré après fermeture normale de `MT5-sg` seulement.
Aucun ordre sur un compte, aucune modification de l'Auto-trade.

**QA (auto-relecture).** Vérifications de structure : 0 échec, 0 avertissement
QA sur le tableau ; journal et rapports réconciliés en cents. Résultats livrés
avec les réserves : pas d'inférence statistique sur deux périodes, et baisse
du solde réalisé distincte de celle incluant les positions ouvertes. Aucun
résultat négatif écarté.
