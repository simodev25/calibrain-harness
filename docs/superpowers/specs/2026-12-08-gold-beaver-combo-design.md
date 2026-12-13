# Répliquer Gold Beaver (Combo, Mode 38) — conception

**Date :** 2026-12-08
**Statut :** conception à valider avant tout code.

## Intention et pourquoi

Reproduire **fidèlement** le robot Gold Beaver en **Mode 38 (Combo Scalper)** dans
le testeur MT5 : les décisions de **toutes** ses branches (15 magics), y compris
l'**interaction de marge partagée** entre elles. Le test du 6 mois a montré que le
portage actuel (962/963 seuls, en isolation) **ne fait pas la même chose** :
168 trades contre **841**, et surtout Gold Beaver **saute des ordres par manque de
marge** (2 332 refus, 1 331 retraits sur 6 mois) — une dimension absente du portage.

Le portage 962/963 reste valide **en isolation** (Mode 36). Mais l'objectif est le
**Combo entier**.

## Périmètre

**Dans le périmètre :** Mode 38 sur `GOLD.pro`, M15, hedging, testeur. Les 15
magics : `909` (init), `945–953` + `959` (Hoggy), `962` + `963` (Titan, déjà
portés), `987/988/989` (UBS). Lot natif (`solde réalisé × 0,0000116`), marge
partagée, retrait de pendings.

**Hors périmètre :** compte réel ; autres symboles/presets ; GOLD ALL ; autres EA ;
tout ce qui n'est pas Mode 38.

**Anti-objectifs (échec même si ça tourne) :** annoncer un pourcentage de
« logique comprise » ou une fidélité de P&L ; corriger un cas non résolu par une
exception codée en dur ; décompiler ; écrire sur MT5.

## Contraintes

- Démo uniquement ; aucun dépôt ; aucune écriture MT5.
- Source de cotation = **le testeur** ; bande synthétique **1 minute OHLC**.
- Vérité terrain = **exports automatiques `Bober_*`** (Trades/Equity/Stats) +
  logs des agents. Chaque run est scellé par empreinte (SHA-256) des CSV et du
  log, bornes de lignes enregistrées.
- **Nouveauté par rapport à la recherche antérieure :** on peut **générer des runs
  isolés frais** (Mode 35/36/37 séparés) sur autant d'historique qu'on veut
  (2018–2026 disponible), donc disposer de jeux d'entraînement plus grands **et**
  de fenêtres de validation tenues à l'écart. L'ancienne recherche était bridée
  par un passage scellé unique (novembre).

## État des connaissances (entrée de la recherche)

| Maillon | Prouvé | Encore inconnu |
|---|---|---|
| 962 / 963 (Titan) | portées et vérifiées en isolation (31/31 vs rejeu) | comportement **dans** le Combo (marge) |
| 989 (UBS) | sorties reproduites **si le fill est fourni** (37/37) | la pose du premier ordre |
| 987 / 988 (UBS) | distance de suivi variable par séance (0,56–1,60 $), sorties avec distance connue | **calcul causal** de la distance ; déclencheur de pose |
| Marge — **retrait** | règle complète : toutes les 15 s, si la réservation d'un côté dépasse **95 %** de la marge libre, retirer le ticket au **prix d'entrée demandé le plus haut** (égalité : plus grand ticket), répéter. **103/103 épisodes** nov, **7/7** déc | — |
| Marge — **admission** | budget = **maximum des deux besoins directionnels** ≤ marge libre | **priorité entre requêtes simultanées** non validée |
| 945–953 + 959 (Hoggy) | bracket par signature ; cadence au tick ; niveaux ≈ pivot H1/H4 local à ±0,5 $ | **règle de sélection du pivot et première pose** |
| 909 | micro-lot au démarrage | aucune intention attribuée |

## Approche retenue : recherche d'abord, port ensuite

Trois « trous » bloquent la réplication : **l'entrée de Hoggy**, **la pose/distance
d'UBS**, **la priorité d'admission de marge**. Le meilleur assemblage connu
**sur-émet** (≈817 poses prédites pour 296 natives) : ce n'est pas un défaut de
portage, ce sont des modèles non identifiés.

**Alternatives écartées :**
- *Assemblage au mieux connu* : livrerait un robot qui « ressemble » mais n'est
  pas fidèle — exactement le reproche fait au portage 962/963. Écarté.
- *Étapes validées seules* : bloqué tant que les règles manquantes ne sont pas
  trouvées ; ne permet pas de finir. Écarté comme voie principale (mais la
  discipline « valider chaque étape » est conservée).

## Le plan de recherche (quatre chantiers)

**Méthode commune :** pour chaque chantier, générer des **runs isolés frais**
(la branche seule, sans marge partagée), extraire les décisions natives
(`Bober_*`), poser des hypothèses concurrentes, et les **départager par des cas**
qui ne les distinguent pas par un score agrégé. Tenir une période
**hors échantillon** pour la validation finale.

1. **Hoggy (Mode 37 isolé).** Grand run isolé (ex. 2018–2026). Extraire toutes les
   poses `945–953/959` (seconde, sens, bracket, niveau) et les fills. Chercher la
   **référence de niveau** (quel pivot H1/H4, confirmé, non cassé) et la
   **première pose**. Critère : reproduire les poses au tick sur un jeu tenu à
   l'écart.

2. **UBS (Mode 35 isolé).** Grand run isolé. Extraire poses `987/988/989`, les
   modifications de stop, les sorties. Cracker le **calendrier de pose** (M5 vs H1
   vs franchissement, `01:02`, reprise de 16 h) et la **distance de suivi** de
   987/988. 989 sert de témoin (sorties connues). Critère : poses **et** sorties
   exactes.

3. **Marge — priorité d'admission (Mode 38).** Le retrait est acquis ; reste la
   **priorité** quand plusieurs demandes tombent à la même seconde et que le
   budget ne les porte pas toutes. Expériences : runs Combo sur plusieurs périodes,
   tester des ordres de priorité candidats (magic, branche, prix, ticket,
   direction). Critère : **toutes** les admissions/refus reproduits sur la fenêtre
   d'essai.

4. **Cycle de vie du carnet d'ordres en attente (Mode 38).** Reproduire
   `InpStaleSweep` (balayage des ordres périmés), l'annulation-puis-remplacement et
   `InpMaxAtPrice` : ce sont eux qui font vivre le carnet, donc la marge. Critère :
   carnets identiques sur la fenêtre d'essai (poses, annulations, remplacements),
   aucune annulation inexpliquée.

5. **Assemblage + validation.** Intégrer les branches identifiées, la marge **et**
   le carnet dans un clone unique ; lot natif. Valider **sur une fenêtre tenue à
   l'écart** (non utilisée en recherche). Critère d'acceptation ci-dessous.

## Précisions issues de la relecture (décisions intégrées)

- **Runs natifs autonomes.** On **peut** lancer l'EA du vendeur en testeur headless
  sur une période et un Mode arbitraires (démontré : `terminal64.exe /config:...` a
  exécuté Gold Beaver Mode 38 sur 6 mois, export `Bober_*` régénéré). Changer de
  Mode se fait via le profil `MQL5/Profiles/Tester/Gold Beaver.set` — un profil de
  testeur, **pas** une écriture sur le compte. La recherche est donc une **boucle
  autonome**, sans intervention utilisateur.
- **Chantier supplémentaire — cycle de vie du carnet d'ordres en attente.** Le
  preset Mode 38 active des mécanismes qui modifient le carnet, donc la marge :
  `InpStaleSweep` (balayage d'ordres périmés, ~1 675 annulations non journalisées),
  annulation-puis-remplacement, `InpMaxAtPrice`, plus les paramètres fixes
  (`InpSmoothing=6`, protection « Smooth », `InpPropCloseAll`). Ils entrent **dans
  le périmètre** : sans eux l'acceptation est hors d'atteinte.
- **Périmètre de l'acceptation = l'ensemble des décisions natives**, pas seulement
  entrée / modification / sortie : pose d'ordre en attente, annulation (y compris
  balayage périmé et remplacement), fill, modification de stop, **retrait pour
  marge**, sortie. Le comportement de marge est le motif du projet ; il doit être
  validé.
- **Arithmétique de marge.** En recherche, le modèle Python peut s'appuyer sur les
  valeurs de marge **journalisées** par l'EA (ex. « one 0.01 lot GOLD.pro needs
  227.07 USD ») ; l'arithmétique exacte de MT5 se vérifie en fin de parcours **dans
  le testeur**, pas en Python.
- **Fenêtre hors échantillon = run frais.** Le lot dépendant du solde réalisé, la
  fenêtre est un **run frais** (natif et clone démarrent au début de la fenêtre),
  pas une tranche d'un long run — sinon une seule divergence amont contamine tout
  et l'attribution devient impossible.
- **Magic 909..989 (81 slots).** Sur 6 mois de Mode 38, seuls **15** magics
  apparaissent : on modélise la marge pour eux seuls, en **vérifiant** sur chaque
  run frais qu'aucun autre magic n'apparaît.

## Critère d'acceptation

Sur une fenêtre **hors échantillon** (au moins un mois, non utilisée pendant la
recherche), le clone, lancé en testeur `1 minute OHLC`, reproduit **chaque décision
native** de Gold Beaver Mode 38 pour les 15 magics : pose d'ordre en attente
(seconde, sens, prix, bracket), annulation, fill (seconde, prix), chaque
modification de stop (seconde, prix), **retrait pour marge** (seconde, ticket),
sortie (seconde, prix, motif). Les écarts résiduels sont **listés et expliqués**
(ou laissés ouverts), pas compensés. Aucune exception codée en dur.

**Point à trancher (utilisateur) :** si une règle reste **non identifiable**, le
projet livre-t-il un clone **partiel documenté** (qui n'atteint pas l'acceptation
mais reste honnête), ou resserre/relâche-t-on le critère ? C'est la condition
d'arrêt du plan.

## Outils réutilisés

- Rejeux et modèles existants : `native_book`, `short_margin`, `passages`,
  `pivot_coefficients`, `short_phases`, `market_transfer`, `replay_962/963`.
- Exécution testeur headless : `research/ea_analysis/beaver/run_beaver962963.sh`
  (généralisable) ; compilation `compile_beaver962963.sh`.
- Ground truth : export `Bober_*` automatique + logs agents.

## Laissé au constructeur

Langage et découpage du clone (Python d'abord pour la recherche, puis MQL5 pour le
testeur), structure des fichiers, nommage, mode de persistance des états,
outillage de comparaison, et granularité des runs isolés.

## Risques

- Une règle (sélection de pivot, priorité de marge) peut rester **non
  identifiable** ; le plan prévoit alors de le **documenter** plutôt que de la
  deviner.
- Volume de runs et de données à extraire (des mois d'historique).
- La priorité d'admission peut dépendre d'un état interne non observable.
