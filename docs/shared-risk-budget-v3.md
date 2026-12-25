# Budget partagé v3 : parts calculées depuis la liste des robots

**État : activé en démo le 24/12/2026 à 14:08 (Paris), sur accord explicite.**
Le démo `VigiePartage2` exécute la v3 : les trois EA journalisent
`registry=SBG3`. Le publieur SBG2 est arrêté ; ses fichiers d'échange sont
conservés intacts pour un retour arrière. Les binaires SBG2 d'avant la
bascule sont archivés dans
`mql5/releases/SharedStopBudget-SBG3-VigiePartage2/deploye-SBG2-avant-bascule/`.

## État de la liste en service (24/12/2026)

Quatre robots inscrits : les trois Forward et **USDJPYForward**
(`magic 2026122401`, `USDJPY.pro`). Parts recalculées à **0,50 %** chacun
(au lieu de 0,667 % à trois robots) ; les trois Forward sont donc
**dimensionnés plus petit** qu'avant la bascule.

**USDJPYForward est attaché depuis le 24/12/2026** (EA Tokyo Nikkei v0.1
filtre dollar, magic `2026122401`, graphique `USDJPY.pro` M15, risque
demandé 0,50 %, garde v3 obligatoire). Voir
`mql5/releases/USDJPYForward-v1.01-VigiePartage2/`. Aucune conversion
JPY→EUR n'est exportée par la Vigie aujourd'hui (`conversions` est vide dans
`native.json`) : le risque d'un robot en JPY s'afficherait « Inconnu » côté
Vigie, même si le garde, lui, calcule ses lots avec `OrderCalcProfit`.

## Ajouter ou retirer un robot

Modifier uniquement `configs/portfolio-observer.demo.json` : un nom, un
magic à 10 chiffres, **un seul symbole**, ses devises. De 1 à 8 robots ; le
couple (magic, symbole) est unique. Le publieur v3 **relit la liste à chaque
cycle** (30 s par défaut) et recalcule les parts ; la Vigie fait de même, donc
l'ajout d'un robot apparaît au cycle suivant dans les deux. Chaque EA
retrouve sa ligne par magic et symbole. Un robot absent de la liste n'ouvre
plus de position, mais ses stops, objectifs, annulations et sorties
continuent. Son exposition reste comptée dans le plafond, comme toute
position du compte.

| Robots | Part neutre | Plage selon les 20 derniers trades |
|---:|---:|---:|
| 1 | 2,000 % | 1,800–2,200 % (le plafond total reste 2 %) |
| 2 | 1,000 % | 0,800–1,200 % |
| 3 | 0,667 % | 0,467–0,867 % |
| 4 | 0,500 % | 0,350–0,650 % |
| 5 | 0,400 % | 0,280–0,520 % |
| 8 | 0,250 % | 0,175–0,325 % |

Règle inchangée (`policy.py`) : moins de −0,10 R → baisse ; plus de
+0,10 R → hausse financée par les baisses ; revue le lundi. Sans historique
attesté, toutes les parts restent neutres. Un robot qui arme des ordres
stop garde la moitié de sa part pour chaque côté.

## Fichiers

| Rôle | SBG2 (démo actuel) | v3 |
|---|---|---|
| Calcul Python | `execution_budget.py` | `shared_budget.py` |
| Publieur | `scripts/forward-risk-budget.py` | `scripts/shared-risk-budget.py` |
| Allocation | `shared-stop-budget.tsv` (3 lignes) | `shared-stop-budget-v3.tsv` (`SBG3`, n lignes) |
| Garde MQL5 | `SharedStopBudget.mqh` | `SharedStopBudgetV3.mqh` + `SharedStopBudgetMathV3.mqh` |
| Journal | `shared-stop-journal.bin` | `shared-stop-journal-v3.bin` (empreinte du tableau) |
| Marqueur | `dashboard-v1.shared-stop-62644067-commissioned.bin` | `dashboard-v1.shared-stop-v3-62644067-commissioned.bin` |

Une liste invalide, un fichier mal formé, périmé, d'un autre format ou un
tableau modifié sans nouvel horodatage ferment les **nouvelles entrées**.
Aucun repli à 1 % par robot.

## Qualification

- Tests Python et C++ : bornes identiques des deux côtés pour 1 à 8
  robots, parts des trois Forward identiques à SBG2, 7 robots sans erreur
  d'arrondi, refus des listes et fichiers invalides, publieur et mise en
  service v3 séparés de SBG2.
- `scripts/verify-shared-risk-v3-native.py` : compilation des trois EA
  (copie de laboratoire avec l'include v3) et des bancs ; bancs
  `SharedStopBudgetV3Qualification` et `SharedStopBudgetV3GateFixture`
  dans le Testeur (4 robots, robot absent refusé, exposition d'un robot
  retiré comptée) ; parité des trades, garde désactivé, avec les binaires
  installés archivés dans `mql5/releases/SharedStopBudget-SBG2-deploye/`.

Relevé du 24/12/2026, laboratoire isolé : les cinq compilations
**0 erreur, 0 avertissement** ; `SBG_SELF_TEST_PASS v3 registry table,
bounds, absent robot, fingerprint, journal v3, uncertain restart` ;
`SBG_GATE_PASS v3 4 robots: stops 0.05 and 0.05 lots; absent robot
refused; removed robot risk counted (room 20.88, 0.04 lots)` ; parité
**2024.09.02 → 2024.10.01**, garde désactivé, deals identiques aux
binaires du démo — GoldForward 4 entrées, EURUSDForward 2, GBPUSDForward 4.
Suite du dépôt : **2 259 réussis, 10 ignorés**.

## Migration — **exécutée le 24/12/2026 à 14:08 (Paris)**, sur accord explicite, compte à plat

Récupération après une mise en service partielle : si le marqueur v3 existe
sans le journal v3, la création est refusée (marqueur écrit en premier).
Vérifier le compte à plat, supprimer le marqueur orphelin **à la main**,
puis relancer `--initialize-journal`. Ne jamais supprimer un journal ou un
marqueur pour débloquer un résultat incertain.

1. Créneau hors fenêtre d'entrée (prochaine à 15:30 Paris) ; compte démo
   vérifié : démo EUR hedging, **zéro position, zéro ordre**, relevé frais.
2. Publieur SBG2 arrêté ; tous les fichiers SBG2 conservés.
3. `python3 -B scripts/shared-risk-budget.py --bridge-dir <dashboard-v1> --initialize-journal`
   → journal v3 (1 072 octets) et marqueur v3 créés.
4. Binaires v3 installés dans `MQL5/Experts/OpenCode/VigiePartage2/`
   (compilés en laboratoire isolé, 0 erreur, 0 avertissement), puis
   terminal rechargé. Les sources du dépôt n'ont pas été modifiées.
5. Publieur v3 démarré en `--follow` (cycle de 30 s).

**Preuves** : les trois EA journalisent
`SBG_MODE configured shared=2.00% registry=SBG3 … eligible=1 terminal=1 ea=1` ;
allocation `SBG3` à trois lignes `666666` (parts **identiques** à SBG2) ;
0 position, 0 ordre. Binaires SBG2 archivés dans
`mql5/releases/SharedStopBudget-SBG3-VigiePartage2/deploye-SBG2-avant-bascule/`.

Retour arrière : réinstaller ces binaires, recharger les EA, arrêter le
publieur v3 et relancer `scripts/forward-risk-budget.py --follow` ; journal
et marqueur SBG2 sont intacts.
