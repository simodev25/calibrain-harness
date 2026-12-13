# Combo approximatif Gold Beaver — résultats et rapport d'écarts

**Date :** 2026-12-08
**Statut : prototype exécuté en testeur, non validé sur un graphique démo.** Ce
n'est pas un clone fidèle : la sélection de l'extrême UBS, le choix du pivot Hoggy
et l'ordre d'admission ne sont pas établis. Aucune exception codée en dur pour
coller aux journaux.

## Contrôle direct : prototype contre Gold Beaver Mode 38

Les deux rapports HTML du testeur couvrent `GOLD.pro` M15, du 1er juin au 1er
décembre 2026, dépôt de 10 000 USD, levier 1:100. Le rapport natif porte
`Mode=38` et `InpUseFixedLot=false` ; le prototype porte `InpUseNative=true`.
On compare les lignes `Deals` de type `in`, pas les demandes du journal de l'EA.

| Rapport testeur | Entrées exécutées |
|---|---:|
| `BeaverCombo.htm` — prototype | **2 913** |
| `GB_6m.htm` — Gold Beaver Mode 38 | **841** |

**190 entrées communes sur 841** à la seconde, au sens et au prix exacts, avec
multiplicité, **sans** exiger le même magic ni le même lot. C'est une borne haute,
pas un score de fidélité complète. Il reste 651 entrées propres au natif et 2 723
propres au prototype selon cette clé. Les chiffres sur les modes isolés plus
bas répondent à une autre question.

Le CSV du prototype contient **2 919 lignes `entry`**, contre **2 913 deals
d'entrée** dans son rapport. Sur la même clé, sept lignes sont propres au CSV et
un deal est propre au rapport : six entrées du CSV sans exécution correspondante
et, pour l'achat 909 du 1er juin à 00:05, **4 521,04** journalisé contre **4 521,62**
exécuté. Les six entrées sans deal correspondent aux six échecs d'ordre marché
du journal agent : un `Market closed` et cinq `Volume limit reached`. Le CSV
ne doit donc pas être traité comme un relevé de deals confirmés. Ce bloc est
dans `Tester/Agent-127.0.0.1-3001/logs/20261208.log`, lignes 68160–119346
(`run_digest` : `1b7d49755fcdf6425d998a3a64bfcec1901dcea7a3ba99056f1b8bf022a82aaf`).

SHA-256 des rapports : `BeaverCombo.htm`
`d2bf081a5b648c0729ff15cbbe21f9672fe82c80b8f6c7fd3ee04f80aed7a7b7` ; `GB_6m.htm`
`807387fe35265c0766393921b96df9b9d3bd6a78881aee5b51c0d90e28ef0e96`.

## Ce qui a été exécuté

- **Compilation** : `MetaEditor64.exe /compile:.../Beaver962963.mq5` sous Wine,
  chemin relatif. Résultat : **`Result: 0 errors, 0 warnings`**.
- **Testeur** : `terminal64.exe /config:research/ea_analysis/tester_beaver_combo.ini`
  — GOLD.pro, M15, **1 minute OHLC**, dépôt 10 000, levier 1:100, **démo**,
  `InpUseNative=true` (**lot natif `solde × 0,0000116` au centième**), du
  **2026.06.01 au 2026.12.01** (même fenêtre que les datasets natifs scellés).
- **Journal scellé** : `data/ea_runs/Beaver962963_Decisions_combo_6m.csv`
  (SHA-256 `8e5222b510da47ad4e2b654725ba54d081bf0ae7a16f98e737cbb586d457ac60`).
  Format `time;magic;event;side;price;sl;tp`. Les branches au marché gardent
  `entry/edit/exit_sl/exit_tp/exit_market` ; les branches à ordres stop ajoutent
  **`place`** (pose d'un pending), **`refused`** (refus de budget), **`reject`**
  (refus broker) et **`cancel`** (retrait/annulation suivie).
- **Comparateur** : `research/ea_analysis/beaver/combo_gap.py` (testé,
  `tests/test_beaver_combo_gap.py`, 4 verts) : appariement journal ↔ exports
  `Bober_*` par (magic, sens, Δtemps, Δprix).

## Entrées journalisées : 15 magics

Entrées par magic (journal, 6 mois) :

| Branche | Entrées EA | Natif de référence |
|---|---:|---:|
| 909 | 1 | 1 |
| Hoggy 945/946/947/948/949/950/951/952/953/959 | 187/184/196/164/166/101/67/50/11/7 | 42/19/24/23/13/28/27/92/11/17 |
| Titan 962/963 | 89/30 | (validés hors M35/M37) |
| UBS 987/988/989 | 573/547/546 | 173/171/262 |
| **Total** | **2919** | — |

Les **15 magics** apparaissent dans le journal du prototype ; voir le contrôle
des deals du testeur ci-dessus pour le total des exécutions.

## Écarts chiffrés par branche (taux de décisions reproduites)

Journal ↔ natif, appariement glouton. Deux lectures :
**niveau** = même magic + sens + prix à ±tolerance, quel que soit l'instant ;
**entrée approchée** = niveau **et** Δtemps dans la tolérance. Ce sont des
comparaisons à l'entrée (événement `entry` / `OpenTime`), pas à la pose de l'ordre.

| Branche | Natif | Niveau (±200 c, tout temps) | Entrée (±5 min, ±200 c) | Entrée (±1 min, ±50 c) |
|---|---:|---:|---:|---:|
| **UBS** (987/988/989) | 606 | **317 / 52,3 %** | **137 / 22,6 %** | **129 / 21,3 %** |
| **Hoggy** (945–953, 959) | 296 | **55 / 18,6 %** | **14 / 4,7 %** | **5 / 1,7 %** |
| **909** | 1 | 1 / 100 % | 1 / 100 % | 0 |
| **Titan** (962/963) | — | comparés à leurs rejeux gelés (hors M35/M37) | | |

Détail UBS (niveau, ±200 c) : 987 → 96/173 ; 988 → 92/171 ; 989 → 129/262.
Détail Hoggy (niveau, ±200 c) : 945 8/42 · 946 3/19 · 947 5/24 · 948 1/23 ·
949 1/13 · 950 8/28 · 951 7/27 · 952 21/92 · 953 1/11 · 959 0/17.

**Lecture.** 21,3 % des entrées natives UBS et 1,7 % des entrées natives Hoggy ont
une entrée journalisée correspondante dans la tolérance de ±1 min et ±50 c. Cette
mesure ne teste ni le niveau initial de l'ordre, ni sa seconde de pose, ni le
carnet. Voir le [rapprochement UBS par ticket](COMBO_RECHERCHE_ETAT.md#rectificatif-ubs--rapprochement-pose--exécution-par-ticket)
pour un contrôle distinct des prix demandés à la pose.

## Volume d'écarts (extras) et marge

- **Extras Hoggy** : 1 133 entrées EA pour 296 natives → **1078 surnuméraires**
  (le robot propose beaucoup de pivots que le natif n'arme pas).
- **Extras UBS** : 1 666 entrées EA pour 606 natives → **1529 surnuméraires**
  (surtout un **sur-trading** : ~3× la fréquence native, sans le recalage/retrait
  fin du natif).
- **Événements de marge et de carnet journalisés** sur tout le run —
  **`place` 6 797**, **`refused` 11 646** (budget `max(résa achat, résa vente + besoin)
  > marge libre`), **`cancel` 3 977** (retraits 95 %, plus haut prix demandé puis plus
  grand ticket), **`reject` 1 693** (refus renvoyés par le testeur et relevés
  par l'EA). Ces compteurs ne valident pas la parité du carnet ni de la marge
  avec le Mode 38.

## Profil de sorties (écart de gestion)

| Branche | Sorties EA (sl / tp / marché) | Sorties natives (sl / tp / marché) |
|---|---|---|
| UBS | 587 / 7 / 1 072 | 410 / 30 / 167 |
| Hoggy | 992 / 141 / 0 | 291 / 6 / 0 |
| Titan | 94 / 0 / 25 | (branche marché, validée à part) |

Ces compteurs sont descriptifs. La revue a trouvé une erreur de signe dans le
suivi vendeur UBS/Hoggy : le candidat construit dans l'espace des prix signés
est comparé au stop et à la cotation non signés. On ne peut donc pas attribuer
les écarts de sortie à la seule approximation ou au modèle OHLC. Ces compteurs
ne mesurent pas non plus la concordance des sorties trade par trade.

## Règles portées (confirmées) vs écarts (approximés)

| Règle | Statut porté | Écart documenté |
|---|---|---|
| Lot natif `solde × 0,0000116` au centième | **confirmé, porté** | — |
| Budget d'admission `max(résa achat, résa vente+besoin) ≤ marge libre` | **non validé en MQL5** | `Reserve()` ajoute aussi les positions, alors que leur marge est déjà imputée à la marge libre ; un échec de calcul peut donner un besoin nul |
| Retrait 95 % (plus haut prix, égalité plus grand ticket) | **non validé en MQL5** | La lecture du prix après `Reserve()` peut viser un autre ordre ; la cadence réelle est au tick |
| Priorité entre requêtes simultanées | **approx.** (ordre des appels aux familles) | Ni l'ordre natif ni le tri croissant annoncé ne sont démontrés dans l'EA |
| UBS niveau = extrême directionnel 96 M15, décalé vers l'intérieur de 200 c (987) / 100 c (988,989) | **approx.** | Fenêtre à revalider ; cadence `01:02`/16 h non modélisée (revue M5 uniforme) ; première pose figée (pas de recalage) |
| UBS sorties 989 (300 c puis 0,80 $) ; 987/988 (proxy 1 % range, activation 0,80 $) | **approx.** | déclencheur fin de 987/988 non identifié ; clôture marché sur-appliquée |
| Hoggy bracket par signature | **confirmé** (8 signatures ; 950/953 = `1,80/16`) | mapping `946/948/951/959` partiellement **déduit** des exports |
| Hoggy niveau = pivot confirmé le plus proche − SL, bande 6,75 $ | **approx.** | **sélection du pivot** non identifiée (mur de recherche) ; première pose |
| 909 micro-lot au démarrage | **porté tel quel** | SL 108 c (observé), pas de TP |
| Marge : 962/963 sous budget partagé | **porté** | un refus par sens/jour possible (le lot natif change le solde) |

## Preuves

- EA : `MQL5/Experts/OpenCode/Beaver962963/Beaver962963.mq5` (+ `Margin.mqh`,
  `Journal.mqh`) — compile **0 erreurs**.
- Modèle de référence + tests : `research/ea_analysis/beaver/combo_model.py`,
  `tests/test_beaver_combo_approximatif.py` (14 verts).
- Comparateur + tests : `research/ea_analysis/beaver/combo_gap.py`,
  `tests/test_beaver_combo_gap.py` (4 verts).
- Config : `research/ea_analysis/tester_beaver_combo.ini`.
- Journal scellé + JSON d'écarts : `data/ea_runs/Beaver962963_Decisions_combo_6m.csv`,
  `data/ea_runs/combo_gap_*.json`.
- **La config Gold Beaver de l'utilisateur (Mode 35, `.set`) n'a pas été touchée.**

## Verdict honnête

Le prototype exécute des ordres dans le testeur, mais sa fréquence d'entrée est
**3,46 fois** celle du Mode 38 natif sur ce passage. Les comparaisons par branche
aux modes isolés sont des diagnostics, pas une validation de la fidélité au
Combo. **Ne pas attacher cette version à un graphique, même en démo.** Le code
ne bloque pas l'exécution hors testeur ou sur compte réel, et le balayage
filtre par symbole sans vérifier que le ticket appartient à cette instance.
Ces points doivent être corrigés avant toute utilisation sur un compte. Aucun
déploiement sur compte démo ne découle de ce résultat.
