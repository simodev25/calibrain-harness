# Budget partagé de 2 % piloté par la liste des robots

## Intention

Ajouter ou retirer un robot du portefeuille démo doit se faire en
modifiant **une seule liste**, `configs/portfolio-observer.demo.json`.
Les parts du plafond commun de **2 %** se recalculent alors
automatiquement, selon la même règle de performance qu'aujourd'hui,
sans changer de code ni recompiler les EA. Premier usage prévu : pouvoir
inscrire plus tard un USDJPYForward, que ce chantier ne crée pas.

## Ce qui existe

- `ctb/portfolio_observer/policy.py` est déjà générique : part neutre
  `2 % / n`, ajustement `min(10 % du plafond, 30 % de la part)`, score =
  moyenne en R des 20 dernières clôtures, revue le lundi 00:00 serveur.
- Figés pour trois robots : `execution_budget.py` (`MEMBERS`, plage
  466 666–866 666 millionièmes de point, part neutre 666 666), le fichier
  `SBG2` (exactement trois lignes), `SharedStopBudget.mqh` (`SBGSlot`,
  `SBGPacket` gold/eur/gbp, verrou par emplacement, journal à trois
  champs, règle des deux stops EUR/USD liée à l'emplacement 2),
  `SharedStopBudgetMath.mqh` (`SBG_NEUTRAL_UNITS`, plage), les fixtures de
  qualification et `scripts/verify-forward-shared-risk-native.py`.
- La Vigie lit déjà les robots de la liste et suit automatiquement.
- Le recensement de l'exposition compte **toutes** les positions et
  ordres du compte, quel que soit le robot : ce point ne change pas.

## Objectifs

- Une liste de **1 à 8 robots** ; chaque robot a un nom, un magic à
  10 chiffres et **un seul symbole** pour le budget d'exécution. Le couple
  (magic, symbole) est unique ; un même magic sur deux symboles reste
  permis (choix de construction, comme le registre actuel).
- Parts calculées pour `n` robots par la règle de `policy.py`, inchangée.
  Exemples : 3 robots 0,667 % (0,467–0,867), 4 robots 0,50 %
  (0,35–0,65), 5 robots 0,40 % (0,28–0,52).
- Les EA retrouvent leur ligne par magic et symbole et contrôlent la
  plage déduite de `n`. Un robot absent de la liste n'ouvre plus de
  nouvelle position ; stops, objectifs, annulations et sorties horaires
  continuent sans dépendre du garde.
- Comportement des trois Forward **identique** à aujourd'hui pour les
  mêmes trois robots : mêmes parts, mêmes lots, même règle des deux stops.
- **Coexistence (choix de construction) :** la chaîne SBG2 utilisée par le
  démo n'est pas modifiée. La version liste vit dans de nouveaux fichiers
  (`shared_budget.py`, `scripts/shared-risk-budget.py`,
  `SharedStopBudgetV3.mqh`, `SharedStopBudgetMathV3.mqh`, bancs V3) et
  écrit d'autres fichiers d'échange (`shared-stop-budget-v3.tsv`, journal
  et marqueur v3, verrous v3). Un redémarrage du publieur actuel publie donc
  toujours SBG2 ; le retour arrière reste possible.

## Non-objectifs et anti-objectifs

- Pas de nouvelle stratégie, pas d'USDJPYForward, pas de changement de la
  règle de performance, pas de pause automatique, aucun ajustement des
  positions ouvertes.
- **Pas d'activation en démo** pendant la construction : la migration du
  démo est une étape séparée, soumise à accord explicite. *Le 24/12/2026,
  l'accord explicite a été donné et la bascule exécutée ; voir
  `docs/shared-risk-budget-v3.md`.*
- Échec : une liste invalide, un fichier mal formé ou incohérent ne doit
  jamais augmenter le risque. Le publieur écrit `DISABLED`, les EA
  refusent les **nouvelles entrées**. Jamais de repli à 1 % par robot.
  Le total engagé ne dépasse jamais 2 % de l'équité aux stops.

## Approches

- **Retenue : chaîne pilotée par la liste.** Le publieur Python calcule
  `n` parts et écrit un fichier versionné ; le garde MQL5 lit un tableau
  de `n` lignes. Une seule source de vérité.
- Écartée : agrandir le tableau d'emplacements fixes de l'EA. Ajouter un
  robot exigerait toujours une recompilation.
- Écartée : faire calculer les parts par chaque EA depuis l'historique du
  compte. Duplication du calcul Python et dépendance à un historique non
  attesté côté terminal.

## Conception

**Fichier `SBG3`** (`shared-stop-budget-v3.tsv`, ≤ 1 024 octets, ASCII) :

```
SBG3 <login> <server> EUR <issued_ms> 2000000 <neutral|scored> <broker_ms> <n>
<magic> <symbol> <unités>      # n lignes, ordre de la liste
END
```

Champs séparés par tabulation ; unités en millionièmes de point de %
(1 à 7 chiffres). Neutre : toutes les lignes égales à `floor(2 000 000 / n)`.
Plage par ligne : `floor((2 000 000 − s) / n)` à `floor((2 000 000 + s) / n)`,
où `s = min(200 000 × n, 600 000)` — soit `neutre ± min(0,20 point, 30 % de
la part)`. Somme ≤ 2 000 000. Fraîcheur 90 s comme aujourd'hui.

**Python** : nouveau module `ctb/portfolio_observer/shared_budget.py`
(l'actuel `execution_budget.py` reste tel quel) ; il dérive les membres de
la liste (`registry.robots`), refuse un robot à plusieurs symboles, plus de
8 robots, un magic hors 10 chiffres ou un couple (magic, symbole) en double.
`build_budget`, `encode_budget` et `BudgetReader` traitent `n` lignes et les
mêmes bornes. Nouveau publieur `scripts/shared-risk-budget.py` : il publie
`SBG3` et initialise le journal v3.

**MQL5** : nouveaux `SharedStopBudgetV3.mqh` et `SharedStopBudgetMathV3.mqh`.
- `SBGParse` remplit un tableau de `n` lignes ; validation : `1 ≤ n ≤ 8`,
  lignes uniques, plage et neutralité déduites de `n`, somme ≤ plafond.
- `Begin` cherche la ligne `(magic, symbole)` ; absente → refus
  « robot absent du registre ».
- Verrou d'exécution `shared-stop-owner-v3-<magic>-<symbole>.lck`.
- Règle des deux stops : la moitié de la part par côté **dès qu'un robot
  arme des ordres stop** (`wants_pending`). Aujourd'hui seul EURUSDForward
  le fait : comportement identique, même signature de `Begin`.
- `SBGRoom` accepte toute part de 1 unité au plafond ; la plage de la
  politique est contrôlée à la lecture du fichier.
- Journal `shared-stop-journal-v3.bin` et nouveau sceau : il mémorise
  l'horodatage, le nombre de lignes et une empreinte 64 bits du tableau
  (magic, symbole, unités). Même horodatage + empreinte différente →
  refus, comme aujourd'hui pour les trois champs. Suivi des tickets
  inchangé.

**Changement de liste** : il s'applique aux nouvelles entrées dès le
fichier suivant. Les positions et ordres déjà présents restent comptés
dans l'exposition du compte. Un robot retiré garde ses stops et sorties.

**Migration** (procédure décrite, non exécutée) : sur compte **sans
position ni ordre**, nouvelle mise en service (marqueur et journal v3
neufs) ; dans chaque EA, la ligne d'include passe de `SharedStopBudget.mqh`
à `SharedStopBudgetV3.mqh`, puis recompilation ; arrêt du publieur SBG2 et
démarrage du publieur v3. Retour arrière : binaires SBG2 archivés et
publieur SBG2, fichiers SBG2 intacts.

## Qualification exigée avant toute proposition de mise en service

- Tests Python : `n` = 1, 3, 4, 8 ; parts, bornes, neutralité,
  arrondis ; liste invalide → refus ; fichier `SBG3` aller-retour et
  fichiers mal formés ; parité exacte avec les parts SBG2 pour les trois
  Forward.
- Tests natifs des fonctions de bornes (C++), puis fixtures MQL5 :
  lecture 3 et 4 robots, robot absent, empreinte et séquence du journal,
  règle des deux stops.
- Testeur MT5 : fixture du garde avec un quatrième robot simulé ; parité
  des trades des trois EA compilés avec le garde v3 (garde désactivé) avec
  les **binaires installés sur `VigiePartage2`**, archivés avant le chantier ;
  suite complète du dépôt.
- Revue indépendante. Aucune modification du démo en cours
  (`VigiePartage2`, SBG2) pendant ce chantier.

## Laissé au constructeur

Noms exacts des fonctions et fichiers de test, structure interne du
tableau MQL5, message des refus, organisation des fixtures.
