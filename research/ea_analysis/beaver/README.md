# Gold Beaver — le modèle Python à deux stops échoue au test de fidélité

**Branches au marché :** [962, 963, contrôle septembre–octobre et réessais après refus](BRANCHES_MARCHE_TRANSFERT.md). Les demandes observables, les volumes et les sorties sont testés séparément.

**Rejeux de bout en bout dans Titan :** [962, comparaison et silence résiduel](REJEU_962.md) ; [963, premières demandes exactes et réessais Combo manqués](REJEU_963.md).

**État actuel :** [registre des preuves et corrections — pivots, suivi 3/10, branches marché](REGISTRE_PREUVES.md). Une transition qui colle sur un sous-échantillon ne valide pas la stratégie autonome.

**Analyse des placements :** [plan](PLAN_ANALYSE_PLACEMENTS.md), [excès 3/10 et plafond du flux](AUDIT_PLACEMENTS_LOT1.md), [réarmement après retrait, annulation ou exécution](AUDIT_REARMEMENT_310.md), [fenêtre de prix et horloge 3/10](AUDIT_ANCRE_HORLOGE_310.md).

**Recalages 3/10 :** [comparaison aux ordres conservés et reprise de 16 h](AUDIT_RECALAGE_310.md).

**Logique de décision — novembre et début décembre :** [première pose, réessai d'un pivot après refus et retrait pour marge](LOGIQUE_DECISION.md). Les règles de réessai et de retrait sont conditionnelles ; la première sélection autonome reste incomplète.

**Douze branches :** [Combo Scalper n'est pas une stratégie mais douze magics, dont trois 3/10 et neuf pivots](BRANCHES.md).

**Quel scalper pour quel magic :** [décomposition par preset, tests isolés Titan, Hoggy et UBS Scalp C Plus](DECOMPOSITION_SCALPERS.md).

**Suite de l'enquête :** [niveaux d'entrée identifiés, captures GOLD ALL et attribution du PF](NIVEAUX.md).

**Test sans les heures natives :** [précision et faux signaux de l'armement automatique d'une branche](ARMEMENT_RESULTATS.md).

**Vérification du carnet :** [cycle de vie des 3 907 tickets Combo Scalper, doublons, remplacements et test autonome](CARNET.md).

**Interfaces et paramètres :** [ce que le journal, le preset et le menu Protection révèlent](INTERFACES.md).

**Gestion de sortie :** [le stop ne fait que se resserrer — le vrai moteur du résultat](SORTIE.md).

**Sortie isolée (V5) :** [reproduction exacte du trailing d'extrême insuffisante (16 %)](SORTIE_ISOLEE.md).

**Structure de la sortie (V6) :** [en réalité un trailing constant ≈ 0,80 $ sur l'extrême M1](SORTIE_STRUCTURE.md).

**Conclusion :** [pourquoi Gold Beaver y arrive et nous non](CONCLUSION.md).

**Calendrier d'armement (V7) :** [un seul lot d'ordres par sens — précision ×10, rappel encore faible](CALENDRIER.md).

**Annulation (V8) :** [recalage sur l'ancre + balayage programmé (vendredi 14:40, lundi 01:02)](SWEEP.md).

**Une semaine (12/2026) :** [le pattern des niveaux, ticket par ticket](WEEK.md).

**Identifiabilité de la sortie (V9) :** [la sortie n'est pas mesurable depuis les M1 (PF 1,8 → 2,5)](EXITS_TICK.md).

**Audit novembre–début décembre :** [taille, marge, remplissages et sorties par ticket ; comparaison du modèle autonome](AUDIT_COURT.md). Le [témoin mensuel à 0,9 %](MONTH.md) comptait des ordres annulés comme des trades.

Le modèle est une **réimplémentation par hypothèse** du Mode 38 sur `GOLD.pro M15`. Il se sert du journal pour estimer **une distance**, puis génère ses propres ordres à partir des prix. Il ne rejoue pas les tickets de Gold Beaver pour obtenir ses gains. Rien n'a été lancé dans le terminal.

## Ce que fait l'original dans le rapport

Le rapport `GB_2018_2025.htm` enregistre **10 472 trades**, un PF de **1,78** et un drawdown relatif d'équité de **32,89 %**. Le rapprochement entre chaque ordre et son deal d'entrée donne **8 217 entrées sur stop** et **2 255 entrées au marché**. Sur 11 279 secondes distinctes de placement de stops, seules 169 contiennent des placements des deux côtés. Cela n'exclut pas que des ordres opposés placés à des moments différents aient coexisté. Le nombre de placements n'est pas le nombre de trades. Parmi 9 089 sorties annotées `sl`, **6 194** étaient gagnantes après coûts : un stop déclenché ne signifie pas nécessairement une perte.

**Exemple qui explique pourquoi l'écart constant est une mauvaise description.** Le 4 janvier 2018 à 10:49:40 puis à 20:00:00 (heure courtier), le journal montre le même buy-stop à **1 320,62**, avec SL **1 318,72** et TP **1 335,62**. L'écart au prix vendeur du moment est passé de **6,27** à **1,37**. En regroupant les placements 2018–2021 par (jour, sens, entrée, SL, TP), **938 groupes** répètent les mêmes niveaux à plusieurs secondes différentes avec au moins 1 dollar de variation de l'écart. Réutiliser un niveau de prix est observable ; ce qui a fait choisir ce niveau ne l'est pas encore. Sur cette même période, les 11 704 placements admissibles donnent un écart médian de **6,11**, entre quartiles **3,80** et **6,67**.

## Test indépendant du signal, à taille comparable

Le [protocole](PROTOCOLE.md) fixe les ordres opposés à ±6,11 USD/oz du côté exécutable à chaque quart d'heure disponible, annule l'autre ordre au premier fill, et utilise un stop de 2,10 et une cible de 14,00 USD/oz. Le trailing, l'expiration, la liquidation de fin de session et le bras à lot variable sont des choix de modélisation, pas des paramètres identifiés du produit. Le bras principal utilise 0,01 lot fixe. Pour comparer, le résultat de chaque sortie native (profit + swap + commission) est ramené à 0,01 lot : cela conserve les exécutions réellement **simulées** par MT5 mais n'est pas un nouveau test natif à lot fixe.

| Période | Trades MT5 | PF MT5 à ses lots | PF MT5 normalisé à 0,01 | Trades Python | PF Python base¹ | Net Python base¹ |
|---|---:|---:|---:|---:|---:|---:|
| 2018–2021 (calibration) | 6 381 | 1,63 | 1,51 | 1 750 | 0,38 | −1 718,57 USD |
| **2022–2025 (comparaison)** | **4 091** | **1,79** | **1,83** | **6 305** | **0,58** | **−3 671,21 USD** |
| Ensemble | 10 472 | 1,78 | 1,63 | 8 055 | 0,53 | −5 389,78 USD |

¹ Parcours ouverture → bas → haut → clôture, avant retraits/impôts, coûts et spread selon scénario. Capital initial 10 000 USD pour chacun des deux segments ; la somme des nets à 0,01 lot ne représente pas une courbe capitalisée. Les résultats à lots variables sont deux illustrations séparées. Cash sans position : 0 USD.

**Sur 2022–2025 : 215 entrées communes** à la même minute courtier et dans le même sens (3,41 % des entrées Python ; 5,26 % des entrées MT5). Les deux seuils préalables étaient de 50 %. Même une correspondance n'assure pas le même type d'ordre, prix ou sous-stratégie. En inversant l'ordre haut/bas des bougies M1, le PF passe à 0,61 ; sous coûts majorés il descend à 0,41–0,43. Le verdict ne repose donc pas sur une seule convention intrabougie. Le PF ne permet pas de départager à lui seul une erreur d'entrée, de sortie ou d'exécution ; le faible recouvrement situe déjà une différence dans les décisions et/ou leur calendrier.

## Reproduire

Depuis `calibrain-harness`, avec Python 3.11+ (stdlib uniquement) :

```sh
python3 -B -m research.ea_analysis.beaver.run --verify
```

Le programme lit le rapport HTML local, le segment achevé du journal de l'agent, les huit caches `Bases/OANDATMS-MT5/history/GOLD.pro/YYYY.hcc` et l'export `research/ea_analysis/gold_H1.json`. `--mt5`, `--agent-log`, `--sdk-h1` permettent de pointer vers une copie locale ; `--out` vers un dossier de résultats neuf. Les paramètres et empreintes sont dans [summary.json](results_v1_1/summary.json), les entrées et sorties simulées dans [trades.csv.gz](results_v1_1/trades.csv.gz). Les rapprochements utilisent uniquement l'heure brute du courtier.

Le contrôle des entrées M1 vérifie l'ordre temporel, les prix, la structure des blocs et, pour **35 258 bougies H1 en 2020–2025**, la correspondance exacte des quatre prix avec l'export SDK existant. Pour 2018–2019 ce deuxième export n'est pas disponible. Les barres sans volume de ticks n'alimentent pas le simulateur. Le bid et l'ask sont approximés à partir de la barre et de son spread ; le spread de la minute n'est pas un spread de première cotation vérifié, et les extrêmes ne renseignent pas la chronologie réelle. Le modèle relève les positions exposées aux lacunes et les reports de date sans leur inventer un swap. Le drawdown Python est mesuré aux points visités par le simulateur et n'est pas un drawdown intratick garanti.

**Note de revue :** la première exécution reste archivée sous `results/`. La version `results_v1_1` résout une ambiguïté : si une seule cotation peut déclencher les deux stops simultanément, la paire est exclue et comptée au lieu de choisir arbitrairement un achat. L'occupation est échantillonnée avant la première cotation du quart d'heure : une position fermée sur celle-ci ne se réarme pas sur la même cotation. Les empreintes du code et des lignes du journal de calibration sont incluses. Aucun réglage stratégique n'a été modifié après lecture des résultats.

**Décision :** conserver ce simulateur comme témoin simple, pas comme copie de Gold Beaver. La piste suivante est de prédire les **niveaux des ordres en attente** à partir de prix déjà connus, séparément des entrées au marché, et de comparer ces niveaux aux ordres natifs avant d'évaluer le P&L sur une nouvelle période.
