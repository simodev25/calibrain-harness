# Mission EX5 → Python — Scraper Gold (EdgeLab v3.9)

Registre de mission (skill `mt5-ex5-to-python`). Reprise prioritaire après
interruption : lire d'abord l'« État de reprise » en bas.

## Contrat gelé avant développement

- **Autorisation et périmètre** : `Scraper Gold.ex5` (EdgeLab Scraper Gold MT5
  v3.9), SHA-256 `9d1155858d7bd57ef4284f9408461bb5bd1b2200d5d257636e543940e99372e4`,
  213 162 octets. Symbole `GOLD.pro`, période M15, testeur MT5 uniquement, compte
  **démo** (62644067). Preset complet = `Scraper Gold.set` (SHA
  `8441a1f0…`), identique au bloc d'entrées effectif du run de référence.
  Hors périmètre : compte réel, autres symboles, autres EAs, décompilation.
- **Testeur dédié / exports existants** : les rapports HTML des relances
  historiques et les extraits des journaux sont disponibles (ci-dessous).
  E80 a produit des passages dans un répertoire de données dédié, mais le
  preset entier n'y est pas encore reproductible sur toute la fenêtre.
  L'ancien script partagé ne doit pas être utilisé.
- **Environnement** : build MetaTester **6380** (5 déc. 2026), Wine 11.7,
  OANDATMS-MT5, `Model=1` (**1 minute OHLC**), dépôt 10 000 USD, levier 1:100,
  `ExecutionMode=100` (délai 100 ms), hedging. Période effective
  **2026.06.01 → 2026.12.01**, 11 990 barres, 716 184 ticks.
- **Données** : `GOLD.pro` M15 générées en 1-minute OHLC à partir de l'historique
  OANDATMS-MT5 (qualité analysée 100 %). Bid/Ask/Last présents au moment de chaque
  pose dans la trace.
- **Fenêtres/scénarios** : découverte = run 2026-06-01→12-01 (SG-REF-1/2).
  Régression = archives déjà ouvertes, dont SG-REF-3. Une nouvelle période
  réservée reste nécessaire pour le verdict de parité.
- **Contrat de trace** : événements canoniques (voir `native_trace.py`) :
  `place_stop`, `place_failed`, `cancel`, `cancel_eot`, `trigger`, `deal`,
  `modify`, `sl_trigger`, `tp_trigger`, `market_close`, `ea`. Clés de comparaison
  stables entre runs (les n° de ticket/deal ne sont **pas** comparés). Champs
  obligatoires par type : voir `compare_trace.KEYS`. Couverture minimale du
  scénario = les 2 796 événements de la référence partielle. Le moteur A–D
  est observable via le rapport HTML, le solde réalisé via les deals joints.
  Couverture incomplète : demandes non journalisées, marge, cotations exactes
  hors des points observés et identifiants `magic`.
- **Budget** : une session de travail (recherche + port). Échéance non imposée.

## Passages scellés

| Run ID | Rôle | EX5/preset/config effectifs | Agent + bornes du log | Artefacts + SHA-256 | Contrôle de cohérence |
|---|---|---|---|---|---|
| SG-REF-1 | référence native (initial) | Scraper Gold.ex5 v3.9 + preset complet ; GOLD.pro M15 1-min OHLC ; 2026.06.01→12.01 | `Tester/logs/20261208.log`, lignes 121355–125410 | `reference/native_events.jsonl` `c6a6502c…` | « Test passed », balance finale **22 262,74 USD** |
| SG-REF-2 | **stabilité** (relancé en headless) | idem, config `tester_scraper_gold_6m.ini` (Visual=0) | `Tester/logs/20261208.log`, lignes 125459–129487 | `reference/native_events2.jsonl` `c6a6502c…` (identique) ; rapport `SG_stabA.htm` `116f86c8…` | « Test passed », balance **22 262,74 USD** ; **compare_trace exit 0** |
| SG-REF-3 | **validation réservée** (hors échantillon) | idem, fenêtre **2025.12.01→2026.06.01**, `tester_scraper_gold_6m_b.ini` | `Tester/logs/20261208.log`, lignes 129499–131448 | `reference/holdout_events.jsonl` ; rapport `SG_holdout.htm` | « Test passed », balance **14 493,70 USD**, 11 560 barres |
| SG-REF-4 | **corpus élargi** (cycle de vie) | idem, fenêtre **2025.01.02→2026.12.01**, `tester_scraper_gold_2y.ini` | `Tester/logs/20261208.log`, lignes 131460–141824 | `reference/native_2y_events.jsonl` ; rapport `SG_2y.htm` | « Test passed », balance **32 986,71 USD**, 45 011 barres, **1 955 poses** |
| SG-V2 | **fenêtre fraîche** (E168, régression depuis) | idem, fenêtre **2024.03.04→2024.06.04**, `native-sgv2a/b.ini` | `MT5-sg/Tester/logs` (bundle E168) | bundle scellé `sgv2a/sgv2b.htm` + traces | « Test passed », balance **10 522,23 USD**, 5 930 barres, 2 passages **identiques** |

> **SG-REF-3.** Huit familles de brackets observées. L'ancien score de sélection
> (264/357) utilisait un témoin non causal ; voir le rectificatif E24.

> **Stabilité des champs extraits.** SG-REF-2 (relance headless) produit une
> trace canonique **strictement identique** à SG-REF-1 : 2 796 événements,
> `missing=0`, `extra=0`, premier écart `null`. Ce n'est pas une preuve pour les
> champs qui manquent à l'extracteur.

## Résultats historiques avant rectificatif E24–E34

| Règle | Évidence | Statut |
|---|---|---|
| **Brackets** : 8 familles (SL,TP) en dollars, propres au sens : achat (−9,50/25) (−9/25) (−8/11) (−3/11) ; vente (−9/13) (−5,25/13) (−8,25/20) (−9/12) | 825 poses, exactes | **portée, testée** (`test_scraper_gold.py`) |
| **Lot = solde / 100 000** (0,01 lot / 1 000 USD, pas 0,001) ; 0,100 à 10 000 → 0,222 à 22 262,74 | séquence des lots sur 6 mois | **portée** ; arrondi exact (troncature vs arrondi) **non confirmé** |
| **Cadence** : poses à `:00/:05/:15/:30/:45`, annulations à `:00/:15` | comptages par minute | **portée** ; déclencheur exact **inconnu** |
| **Annulation = remplacement** : 79 % des annulations suivies d'une pose à la même seconde ; balayage de fin de jour à 22 h ; durée mode 15 h | 551 annulations | **porté** ; cas restants dispersés |
| **Suivi du stop** : suivi au tick `:40` (≈ chaque minute), stop initial ≈ breakeven, distance achat (TP=25) = **1,34 USD** derrière l'extrême M1 | 329 `modify` (32/48 sur achat 25) | **partiel** ; ventes + horloge intra-minute non tranchées |
| **Niveau d'entrée** = un **extremum swing non cassé** du carnet, décalé vers l'intérieur d'un offset **par famille** (−3,90 −4,50 −2,70 −2,70 achat ; −2,50 −2,30 −2,40 −1,50 vente) ; sélecteur = **le plus proche du cours** pour **6 engines/8** | 825 poses, E1–E5 : ∈ carnet **98,9 %** ; **rappel 74,1 %** in-sample / **73,9 % hors échantillon** (SG-REF-3) | **porté, testé, validé hors échantillon** ; **2 engines** (achat 8/11, vente 9/12) hors modèle |

## Écarts / inconnues bloquant la parité

**Tableau d'E23, obsolète.** Les cinq premiers points sont **couverts** par le
moteur `engine.py`, qui reproduit exactement dix références scellées (voir
`E169_B_CONFIRMATION.md`) : les deux engines de niveau et leur ordonnanceur, le
suivi du stop et ses seuils par (engine, sens), les annulations résiduelles
(remplacement, échéance, horloge du dimanche soir, balayages férié/vendredi/fin
d'année) et `InpAdaptiveOffset` sont modélisés. Le refus `10019` est désormais
émis (`engine.margin_refusal`).

Ce qui **reste** ouvert au 12/12/2026 :

- **Admission des achats B.** Le 10/04/2025 à 07:45, le natif admet un achat B
  d'âge **1 H1** là où le moteur pose un achat C (E183, 1 549/1 847). C'est le
  sous-problème déjà ouvert (E153/E155 : « une seule borne d'âge ne départage pas
  ces observations », piste « continuité du candidat » **non prouvée**).
- **E84, deux ans** : non reproductible (dépendance au temps réel) ; aucune
  parité revendiquée.

**Résolu depuis** :
- l'**armement du stop virtuel** — un déplacement de stop n'est envoyé que si le
  nouveau stop est à au moins le spread courant du prix exécutable
  (`engine.trail_modify_allowed`) ; plus près, le stop reste virtuel et la
  position ferme au marché quand il est franchi (E183 07/04/2025, 0
  contre-exemple sur 891 modifications natives) ;
- le **réessai des annulations du dimanche soir** — le premier tick d'une barre
  fermée réémet `due[:min(2, 6 - n)]` (budget de six requêtes par tick), vérifié
  sur six observations natives (E168 03.10/03.17/03.24, E183 03.09/03.16/03.23).

## Expériences

| ID | Premier écart + témoin | Hypothèses opposées | Facteur modifié | Prédiction avant run | Run/commande | Établi/réfuté | Prochain essai |
|---|---|---|---|---|---|---|---|
| E1 | Les niveaux ne sont pas un offset fixe du cours | (a) extrême des N dernières M15 ± offset ; (b) pivot H1/H4 | N ∈ {12,24,48,96} | (a) si un N et un offset commun expliquent ≥90 % des poses | `…analyze_levels` | **partiel** : ~50 % des poses se placent à 2,5–4,5 USD à l'intérieur d'un extrême M15 récent, offset **propre à la famille** | E2 |
| E2 | Trouver le sélecteur : fenêtre exacte et ancrage | (a) fenêtre glissante 24 h M15 ; (b) barre D1 ; (c) ancrage gelé à une frontière H1/H4 | fenêtre / frontière | (a) si l'offset par famille est stable et la couverture >90 % | `…analyze_levels3` + balayage N et frontières | **offsets par famille confirmés** (−3,90 −4,50 −2,70 −2,70 achat ; −2,50 −2,30 −2,40 −1,50 vente) ; fenêtre 24 h M15 (N≈86–96) ; couverture **plafonnée à ~51 %** (D1 = 4 %) → **nécessaire, non suffisant** | E3 |
| E3 | Le niveau est-il un S/R persistant posé une fois puis conservé ? | (a) niveau recalculé à chaque pose ; (b) niveau posé à sa **première** apparition puis conservé | moment de calcul | (b) si la couverture à la première apparition passe à ~100 % | balayage fenêtre, 1ʳᵉ occurrence | **partiel** : à la 1ʳᵉ apparition, la couverture monte à **65,5 %** (N=96) / **66,1 %** (N=48) ; ex. achat (−9/25) = **90 %**. Les niveaux sont bien **collants** (4471,99 réutilisé 06.05/06.08/06.09) mais ~34 % proviennent d'extrêmes plus anciens → **carnet de niveaux** | E4 |
| E4 | Le niveau appartient-il à un **carnet** d'extrêmes non cassés, et lequel ? | (a) carnet d'extrêmes « swing » non cassés ; (b) fenêtre glissante unique | définition du carnet + sélecteur | (a) si ~100 % des niveaux ∈ carnet et le sélecteur est net | `analyze_levels4/5` (Book M15 ±6 ; H1 ±5..8) | **le niveau ∈ carnet d'extrêmes swing non cassés : 98,9 %** (M15 ±6 ; 99 % sont un extremum local, 99 % non cassés). **Sélecteur = le plus proche du cours** : sur **H1 ±7, 73,8 %** des poses | E5 |
| E5 | Le sélecteur « plus proche » vaut-il pour les 8 engines ? | (a) oui pour tous ; (b) non, certains prennent un niveau plus lointain | par famille | (b) si les rangs se séparent nettement par famille | H1 ±7, rang par famille | **6/8 engines = le plus proche** (r0 : achat 9,5/25 **82 %**, vente 9/13 **81 %**, achat 9/25 73 %, vente 5,25/13 76 %, achat 3/11 70 %, vente 8,25/20 74 %) ; **2 engines hors modèle** (achat 8/11 39 %, vente 9/12 23 % ; ni plus proche, ni récent, ni plus loin à toute largeur) | E6 |
| E6 | Règle de suivi du stop (329 `modify`) | (a) stop = extrême favorable M1 − distance fixe par famille ; (b) mise à jour au tick par paliers | distance / horloge | (a) si la distance est constante par famille | `analyze_trailing` (M1 `.hcc`) | **partiel, affiné** : poses à la seconde `:00`, suivi au tick synthétique **`:40`** (≈ chaque minute), stop initial ≈ **breakeven**. Distance achat (TP=25) = **1,34 USD** derrière l'extrême M1 (**32/48**, minute du modify exclue) ; ventes dispersées (≈1,2) → **horloge intra-minute à trancher** | E7 |
| E7 | Cadence des annulations / remplacements | (a) annulation = fin de vie ; (b) annulation = remplacement immédiat | lien cancel→place | (b) si la plupart des annulations sont suivies d'une pose | horodatages | **79 % des 551 annulations sont suivies d'une pose à la même seconde** (remplacement) ; pics d'annulation à **22 h** (219, balayage de fin de jour) et pose→annulation mode **900 min (15 h)** ; reste dispersé | E8 |
| E8 | Générateur de poses : rappel et précision contre le natif | (a) la règle d'entrée suffit ; (b) il manque l'**ordonnanceur** des engines | génération autonome | rappel ~74 % si la règle seule compte ; précision faible sinon | `model_run.py` (carnet H1 ±7, 8 engines, minutes {00,05,15,30,45}) | **rappel 74,1 %** (610/823 poses natives reproduites à la minute et au prix) ; **précision 0,4 %** (152 422 propositions) → l'**ordonnanceur** (« quelle branche pose à quel tick ») est le maillon manquant | E9 |
| E9 | L'ordonnanceur = le niveau armé globalement le plus proche ? | (a) oui (une pose = le plus proche toutes branches) ; (b) non, condition propre à chaque branche | sélection multi-branches | (a) si ~100 % des instants natifs contiennent le plus proche global | atelier natif (675 instants, 97 multi-ordres) | **réfuté** : le niveau natif est le plus proche global sur **17 %** seulement → la condition est **propre à chaque branche** | E10 |
| E10 | L'ordonnanceur est-il piloté par le cycle de vie (annulation) ? | (a) annulation quand le niveau disparaît ; (b) annulation **planifiée** (session/expiration) | cause de l'annulation | (b) si les niveaux annulés sont encore dans le carnet | appariement cancel↔place | **548/551 annulations à niveau encore armé** → l'annulation n'est **pas** causée par la disparition du niveau : elle est **planifiée**. Les heures de pose/annulation se concentrent à **0 h, 13 h, 15 h, 21–22 h** (sessions) | E11 |
| E11 | Grille horaire fixe (sessions) ? | (a) petit ensemble d'heures ; (b) pas de grille unique | heures de pose | (a) si ≤10 HH:MM couvrent l'essentiel | horodatages | **pas de petite grille** : le top-10 des HH:MM ne couvre que **49 %**. Deux points denses : **00:05 (133, ouverture de journée)** et **22:15 (102, fermeture)**. Le reste est dispersé → ordonnanceur = **frontières de session + cycle de vie par branche** | E12 |
| E12 | Cycle de vie : durée de vie et cause d'annulation | (a) durée fixe ; (b) sweep de session + changement de niveau | schéma d'annulation | (a) si les écarts pose→annulation sont une constante | corpus élargi SG-REF-4 (**1 955 poses**, 1 249 paires) | **partiel** : **77 %** des écarts pose→annulation sont **alignés M15** ; durée **mode 15 h** (900 min, 245/1249), puis 9 h, 7 h, 21 h, 2 h 45… ; **40 %** des annulations tombent au **balayage de fin de journée 22:00–22:15**. Pas de durée unique → l'annulation combine **sweep de session** et **expiration par branche** | E13 |
| E13 | Modèle de cycle de vie complet (sweep + expiration + réarmement) | (a) suffit à retrouver les poses ; (b) non, il manque le déclencheur temporel exact | modèle de cycle de vie | (a) si rappel/précision élevés | `model_lifecycle.py` (expiry 900/540/420/1260/∞ × sweep on/off) | **insuffisant** : meilleur cas **rappel 12,9 % / précision 2,8 %** (expiry 15 h + sweep) → le **déclencheur temporel par branche** n'est pas capté ; l'ordonnanceur reste le maillon manquant | E14 |
| E14 | Inférer le déclencheur/annulation par branche (corpus 2 ans) | (a) cause = changement de niveau ; (b) cause = règle temporelle (place+N h → frontière) ; (c) schedule par branche distinct | cause et horaire d'annulation | (a)/(b) si une règle couvre >90 % | 1 955 poses, 1 249 paires, SG-REF-4 | **non identifié** : (a) **réfuté** (1/172 annulations à une frontière de changement de niveau) ; (b) **réfuté** (+15 h→frontière : 22 %) ; (c) **scission nette** : **6 engines** annulent surtout à **22 h** (sweep), **2 engines** principaux (achat 9,5/25, vente 9/13) annulent à des heures étalées, minute `:00`, intervalle mode 15 h mais **variable** | E15 |
| E15 | Automate d'états par branche / coïncidence pose↔changement de niveau | (a) la pose suit un changement de niveau ; (b) machine à états à reconstruire | trigger de pose | (a) si ~100 % des poses sur une frontière de changement | test direct (frontières de changement vs 448 poses) | **réfuté** : **10 % (achat 9,5/25)** et **5 % (vente 9/13)** des poses coïncident avec un changement de niveau | E16 |
| E16 | Apprentissage d'automate (RPNI, AALpy) du déclencheur | (a) l'action est fonction de (distance, heure, état pending) ; (b) il manque une variable | alphabet d'entrée | (a) si RPNI converge (données déterministes) | AALpy hors venv utilisateur (`aalpy_branch.py`) | **réfuté** : RPNI renvoie **None** (« data not deterministic »). Sur 21 961 pas/branche, **100 %** des entrées `(bucket distance, heure, pending)` sont **ambiguës** (mêmes entrées → {H, P, C, CP}) → le déclencheur dépend d'une **variable non observée** (niveau précis, compteur, horloge fine). Enrichir l'alphabet d'un **drapeau « nouveau niveau »** (E17) **ne suffit pas** : toujours **non déterministe** → **limite actée** |
| E18 | **Le rapport HTML porte le nom de l'engine** (`Comment`) | (a) le log est la seule source ; (b) le rapport étiquette chaque ordre | source de vérité | (b) si la colonne `Comment` nomme l'engine | `report_orders.py` sur `SG_stabA.htm` / `SG_2y.htm` | **découverte majeure** : chaque ordre porte `Scrap A/B/C/D`. **A = achat −3/11 + vente −8,25/20 ; B = achat −9/25 + vente −5,25/13 ; C = achat −9,5/25 + vente −9/13 ; D = achat −8/11 + vente −9/12**. Chaque engine a sa **durée de vie** propre : **A ≈ 4,9 j, B 7–21 h, C ≈ 15 h, D ≈ 2,3 j** | E19 |
| E19 | Ordonnanceur **par engine** (étiquettes E18) | (a) réouverture immédiate après clôture ; (b) délai par engine | délai clôture→ouverture | (a) si gap=0 domine | `orders_2y.csv` (1 955 ordres étiquetés) | **partiel** : **C** (247/595 achat, 205/454 vente) et **D** (36/101, 31/73) **réouvrent immédiatement** (gap 0) ; **B** après des heures (mode 15 h) ; **A** après **~2 j** (mode 3 005 min). C et D suivent donc « 1 ordre/sens, réouverture immédiate au niveau le plus proche » | E20 |
| E20 | Simuler C+D (réouverture immédiate au niveau le plus proche) | (a) suffit ; (b) il reste une composante retardée | règle de réouverture | (a) si ~100 % des ouvertures reproduites | `orders_6m.csv`, carnet H1 ±7 | **insuffisant** : la réouverture immédiate n'explique que **125/255 (C achat)**, 73/191 (C vente), 22/55 (D achat), 8/25 (D vente) ; niveau exact **105** (C achat). L'autre moitié des ouvertures est **retardée** → l'ordonnanceur a une **seconde composante** non captée | E21 |
| E21 | Séparer « réouverture après clôture » et « nouvelle ouverture » par engine | (a) deux régimes ; (b) un seul | nature de l'ouverture | classification sur 1 947 ouvertures | `orders_2y.csv`, carnet H1 ±7 | **deux régimes confirmés** : **immédiate 582** / **retardée 1 365**. Parmi les retardées, **562** ont le niveau « plus proche » exact, **803** non. Par engine : **C** 452 imm/596 ret ; **D** 66/106 ; **A** 64/152 ; **B** **0 imm**/511 ret. → chaque engine a un **mélange propre** immédiat/retardé | E22 |
| E22 | Instant de calcul du niveau des ouvertures retardées | (a) au close précédent ; (b) à l'ouverture précédente ; (c) autre | instant de référence | (a)/(b) si >90 % | `orders_2y.csv` | **réfuté** : le niveau n'est le « plus proche » ni au close ni à l'ouverture précédente (**298/1365**). 41 % des retardées sont « plus proche à l'ouverture », 59 % un **autre niveau du carnet** → référence des ouvertures retardées **non identifiée** | E23 |
| E23 | Couverture et **rang** du niveau par engine | (a) uniforme ; (b) par engine | couverture + rang | — | `native_events.jsonl` (825), carnet H1 ±7 | **par engine** : **C** 82/81 %, **B** 73/76 %, **A** 70/74 %, **D** 39/23 %. Rang du niveau natif dans le carnet : **rang 0 = 609 (74 %), rang 1 = 132 (16 %), rang 2 = 23, rang 3 = 17**, hors carnet 36. → le résidu prend souvent le **2ᵉ plus proche** ; **Scrap D** est étalé (rang 0–3) | E24 : condition du choix « rang ≥1 » (niveau « frais », distance minimale, côté) |

**E23 — détail.** Scrap D : rang 0 = 28/56, 1 = 24, 2 = 12, 3 = 11 → sélecteur de D **non** « plus proche ». Les autres engines : résidu concentré au rang 1.

### 2026-12-09 — E24 à E35 : audit causal, cycle de vie C, comptabilité

Le protocole, les hypothèses et les critères sont dans [E24_PROTOCOLE.md](E24_PROTOCOLE.md). **Rectificatif des conclusions E4–E23 :** `H1Book` pouvait déterminer un pivot avec des barres futures. Les anciens scores sont des diagnostics non causaux, pas une règle validée hors échantillon. Les rapprochements E21/E22 utilisaient aussi un cache M1 2026 pour des ordres 2025 : les comptes de correspondance en prix `562/1365` et `298/1365` ne permettent pas d'inférer la référence. Un intervalle négatif n'est pas une réouverture immédiate. E16/E17 ne démontrent pas une impossibilité d'identifier le déclencheur en boîte noire. L'identité des traces natives SG-REF-1/2 porte sur le sous-ensemble extrait ; elle ne démontre pas à elle seule la couverture du preset complet.

```sh
.venv/bin/python -B -m research.ea_analysis.scraper_gold.rank_audit --run 6m
.venv/bin/python -B -m research.ea_analysis.scraper_gold.rank_audit --run 2y
.venv/bin/python -B -m pytest tests/test_scraper_gold.py tests/test_scraper_gold_e24.py -q
```

**Preuves.** Signatures de pose uniques et identiques journal/HTML pour les 825 et 1 955 poses, fins réconciliées par ticket, côté, niveau, état et seconde. Les Bid natifs coïncident avec l'ouverture M1 pour 825/825 et 1 953/1 955 poses (ce contrôle n'identifie pas tout le flux du testeur). Cache en lecture seule ; SHA-256 du flux `t,O,H,L,C` en centimes : SG-REF-2 `1913fbca3294731804ab7721c20c43b492ee901a7ee0c350c48fd8d41579ad25` (671 971 lignes, 2025–2026) ; SG-REF-4 `39ab0f64d8321fe04d61eb37278d928c5a03c3b5859dc9330efbddfe198de23a` (1 023 429, 2024–2026). Comparaison des prix en centimes **exacts**, aux heures et Bid/Ask natifs. 2025 et 2026 du même passage ne constituent pas deux références indépendantes.

| Étape | Expérience exécutée | Résultat et conséquence |
|---|---|---|
| E24a | H1 7/7 avec/sans fermeture des 7 barres à droite. Puis une variante à la fois (deuxième niveau, distance 10 $, invalidation à la touche du niveau projeté) | SG-REF-2 : ancien témoin 610/825 exacts (écart d'une unité avec E23 dû à la nouvelle grille), causal 467/825 ; 260 niveaux absents, seulement 66 au rang 1. Seuil 10 $ : 439 ; touche : 454. Pas de choix systématique du deuxième. Test de préfixe synthétique reproduit la fuite de l'ancien calcul. |
| E24b | Largeurs gauche/droite recherchées sur 2025 (`gauche ∈ {1,3,5,7,10,12,15,20,24,30,36}`, `droite ∈ {0,1,2,3,4,5,7}`), égalités départagées vers les plus petites fenêtres. D vente : `(24,7)` retenu parmi les égalités 2025, sans prétendre que c'est le meilleur 2026. | Fenêtres H1 : A 10/7 ; B achat 15/0 et vente 10/0 ; C 7/5 ; D achat 30/7 et vente 24/7. 812/826 en 2025 ; 1 082/1 129 en 2026 ; 791/825 sur SG-REF-2. Pas de décision de pose inférée de ces compteurs. |
| E25 | Exclure le dernier prix exécuté du même moteur/sens à partir des deals joints par `DEAL_ORDER`, contrôle avec réinitialisation quotidienne. | C sur SG-REF-4 : exclusions sans limite, +1/−42 en 2025 et +14/−20 en 2026 ; même jour +1/−39 et +14/−15. Réfuté : C achat ticket 29 du 07/01/2025 replace 2 645,58 à 07:45, après son fill à 06:39:40. À l'inverse, sur SG-REF-2 le ticket 21 est bien reproduit en excluant le dernier prix exécuté 4 429,08. |
| E26 | Invalider une ancre H1 de C si les M1 **déjà closes** dans l'heure en cours la franchissent ; aucun fill natif en entrée. | C **448/448 (2025) + 602/602 (2026)** dans SG-REF-4 et **448/448** dans SG-REF-2, sans perdre de concordance. A reste à 218/218. B perd 16 accords sur deux ans : ne pas lui appliquer ce filtre. D gagne un accord en 2026 sur deux ans. |
| E27 | Conditionné à une pose de C : prochaine M15 cotée après 15 h civiles contre 60 barres existantes. | SG-REF-4 : échéance exacte pour 310/682 annulations contre 79/682. Quand les deux prédictions diffèrent : 239 annulations en faveur de 15 h, 8 pour 60 barres. Le civil est un meilleur témoin, pas la règle complète. |
| E28 | Ventes C : même échéance civile, plus annulation si le niveau change à la première minute cotée d'une H1 et que le nouvel ordre de vente se rapproche. | 159/159 annulations exactes en 2025, 158/167 en 2026. Au total 317/326, contre 154/326 en E27 ; aucun des 128 fills n'est précédé d'une annulation prédite par ce bras. La variante « changement dans les deux sens » donne le même résultat sur ce corpus et n'est pas départagée. |
| E29 | Reporter cette révision au premier quart d'heure coté de la même H1 ; contrôler les neuf exceptions contre les messages du journal. | 311/326 : récupère le ticket 1775 mais perd sept révisions correctes à 00:05, donc **règle globale rejetée**. Neuf exceptions E28 : cinq annulations groupées le vendredi à 22 h (à ne pas confondre avec le message de 22:29), deux nettoyages `US holiday early close` à 18 h, une annulation de fin de test, une révision précoce à 00:05. |
| E30 | Vente C : témoin « poser si un niveau existe quand aucun ordre ni position n'est ouvert », conditionné à l'occupation native avec les identifiants du journal. | Diagnostic exploratoire SG-REF-2 : 191 poses sur la grille et **5 695 occasions avec niveau mais sans pose** ; une pose hors grille. Le statut libre ne suffit pas. Le 01/06, le niveau de vente 4 368,79 reste disponible de 15:15 à 21:45 sans pose ; le niveau sélectionné devient 4 450,36 à 22 h, mais le natif attend 22:15. Ne pas assimiler ces silences à une absence de demande interne. |
| E31 | Reconstituer les réservations observées du 01/06 jusqu'à 22:15, sans position ouverte ni deal ; comparer budget en volume total et maximum des volumes directionnels. | À 01:15, B achat est **explicitement refusé** (`10019`) ; son ajout hypothétique à 0,1 donnerait 0,2 achat / 0,3 vente. À 22 h, C vente ramènerait la même combinaison (2 achats / 2 ventes déjà présents). À 22:15, le retrait du ticket B #6 libère 0,1 lot ; C vente #8 est accepté et rétablit 0,1 achat / 0,3 vente. Compatible avec un budget cumulatif qui accepte 0,4 et refuse 0,5 dans cet état ; un plafond constant de 0,3 selon le seul sens ne l'explique pas. Besoins en devise, décision à 22 h et priorité restent non observés. |
| E32a | Comparer lot natif et lot calculé après réconciliation de tous les deals par identifiant, ordre, timestamp, symbole, sens, prix et volume. | Troncature au pas 0,001 de `(dépôt + Σ profit/commission/swap) / 100 000` : **825/825** sur SG-REF-2, **1 955/1 955** sur SG-REF-4 ; arrondi au plus proche : 383 et 946 seulement. La valeur `Balance` de la dernière ligne HTML jointe donne 3 faux écarts sur SG-REF-4. Soldes finaux reconstruits : 22 262,74 et 32 986,71 USD. Ce diagnostic n'utilise ni l'equity ni la marge libre, et ne prouve pas les bornes min/max hors corpus. |
| E33 | B achat : passer de 15 à 14 H1 à gauche, garder zéro à droite. Réduire 12 et 14 à de simples témoins, pas de portage. | 14 : +3/−0 en 2025, +2/−0 en 2026 (SG-REF-4) ; 12 : +4/−5, puis +8/−8. Le ticket #38 SG-REF-2 reste manquant à 14 : son ancre du vendredi 05/06 à 14 h est dominée par un haut de la même séance. Les tickets 534 et 1251 SG-REF-4 ont une obstruction en 14ᵉ barre alors que le niveau natif est déjà retenu : prochain contraste utile, **fenêtre civile vs barres cotées** autour d'une coupure. |
| E34 | B achat, largeur 14 : remplacer la fenêtre en barres par des heures civiles, frontière incluse/exclue. | SG-REF-4 : le témoin 14 barres donne 107/109 en 2025 et 173/179 en 2026 ; 14 h civiles donnent 99 et 140/141, selon la borne. L'inclusion civile gagne 1 et perd 34 en 2026, l'exclusion gagne 5 et perd 37. Pas de substitution globale. |
| E35 | B achat, largeur 14 : laisser participer le haut de la H1 en formation reconstruite avec les M1 closes et le Bid observé. | 0 gain ; 5 accords perdus sur SG-REF-4 en 2026 et aucun gain en 2025. SG-REF-2 : 117/124 au lieu de 121/124. Le premier écart, ticket 38, reste inchangé. Réfuté pour ce bras. |

**Premier écart résolu, C.** SG-REF-2, vente ticket 21, 04/06 à 00:30 : Bid 4 434,30 ; candidat H1 seul 4 429,08 ; prix natif 4 368,79. La M1 de 00:16 atteint 4 424,00, sous l'ancre 4 426,58 : supprimer le candidat devenu invalide reproduit le prix natif sans blacklist de fill. **Premier écart de prix du modèle asymétrique corrigé pour C, tous moteurs confondus sur SG-REF-2 :** B achat le 08/06/2026 à 01:15, ticket 38, 4 471,39 natif contre 4 511,02 prédit, Ask 4 331,30. Premier écart d'annulation de vente C sur SG-REF-4 : ticket 1775, pose le 08/07/2026 à 10:30, prédiction le 09/07 à 00:05, annulation native à 00:15. Ne pas imputer ce décalage à la session sans contrôle des autres cas.

**Témoin combiné (hypothèse, pas un portage).** A et B en H1 seule, C et D avec préfixe M1 : 807/825 (97,8 %) sur SG-REF-2, 1 919/1 955 (98,2 %) sur SG-REF-4. Choix effectué après observation des deux corpus. Ne compte que le prix des poses déjà connues ; ni l'horloge d'armement, ni les faux positifs, ni les rejets ne sont mesurés. Les deux jeux ont été consommés par le diagnostic.

**Comptabilité.** `python -B -m research.ea_analysis.scraper_gold.ledger_audit <MT5>/SG_stabA.htm research/ea_analysis/scraper_gold/reference/native_events2.jsonl` ; utiliser `SG_2y.htm` et `native_2y_events.jsonl` pour l'autre passage. SHA-256 du second HTML `033b3d7ba05895d91acf3b81392ee1aa37b69e2597e36d837b6d8b639ababe50`. Le comparateur historique omettait l'horodatage (rangé au premier niveau du JSON) et pouvait retourner 0 après permutation. Régression ajoutée ; le comparateur réparé ne couvre toujours que son schéma partiel.

**E32b, approximation externe au binaire.** Le témoin Gold Beaver utilise, pour le même symbole et courtier, un besoin `prix USD × lots × 5` à ce levier (`../beaver/short_margin.py`). Transposé à titre d'hypothèse à Scraper : cumul de 11 184,50 USD avec la vente C hypothétique de 22 h (maximum directionnel 6 593,42), puis 8 889,11 USD après retrait de B à 22:15 (maximum inchangé). À 01:15, le cumul franchirait 10 000 USD dès un prix d'achat de 2 303,35 pour 0,1 lot ; **le prix demandé n'est pas journalisé**. Ces classements appuient le test cumulatif de E31, sans établir que la spécification et la méthode de marge étaient identiques ni qu'une demande C eut lieu à 22 h. Aucun accès compte pour compléter ce point.

**Contrôle indépendant dans SG-REF-4, lignes 221–226 de `native_2y_trace.txt`.** Refus explicite A achat le 06/01/2025 à 20 h, marge libre 10 029,80 USD. Sept pendings à 0,1 lot représentent 9 225,94 USD au témoin cumulatif (5 315,97 achat / 3 909,97 vente) ; un achat 0,1 au-dessus de 1 607,72 suffirait à le dépasser. Deux pendings B sont retirés à 22:15, puis A achat 0,1 est accepté à 00:05 : 6 592,97 USD de réservations hypothétiques avant sa pose, et 7 916,36 après, hors tout changement de marge lié à l'exécution. Ce contrôle utilise les mêmes hypothèses de pondération, pas une mesure du besoin réel de la requête refusée. Les deux cas `10019` sont absents du JSONL sous `place_failed` ; ne pas traiter ce type comme une couverture des refus de marge.

**Revue des dénominateurs et de l'ordre.** E27 inclut historiquement deux fins de test dans « 682 annulations » ; E28/E29 une dans « 326 ». Elles sont maintenant séparées dans la sortie JSON : **317/325** ventes C annulées avant fin de test pour E28, **311/325** pour E29 (une fin forcée de plus). En E27, trois fills sont à la seconde de l'échéance civile prédite : cela n'identifie pas la priorité intraseconde. Les deux Bid non recoupés à l'ouverture M1 sont des événements à `00:05:30`/`00:05:01` : pas des différences de prix à la même ouverture. En E30, la clôture marché de la position C vente #1053, à confirmer par le deal #520, est dans le journal brut mais absente du JSONL sous `market_close`. Le chiffre 5 695 est un témoin conservateur qui ne crédite pas un créneau libéré à la même seconde sans pose ; une convention après clôture crédite 5 747. **52 créneaux sensibles** à cette convention, aucun des nombres n'atteste des refus. Le comparateur et le diagnostic comptable rejettent désormais les inversions de timestamp ou de `seq` lorsqu'elle est renseignée ; le ledger rapproche également les poses HTML. Un JSONL privé de son ordre causal reste une preuve incomplète.

**Capture étendue, sans réécrire les archives.** `native_trace --extended` ajoute séparément les demandes de clôture marché avec volume, et les refus `10019` observés avec moteur / retcode / marge libre, sans inventer prix ni ticket de la demande. SG-REF-1 et SG-REF-2 passent de 2 796 à **2 800** événements, et le comparateur les trouve identiques dans son schéma ; SG-REF-4, de 6 912 à **6 920**. L'opération de clôture n'est confirmée que par son deal. Les rapports complets restent nécessaires pour les autres champs.

**E22 — détail.** Pour les 1 365 ouvertures retardées, correspondance du prix : « plus proche à l'ouverture » 562 (41 %), « au close/ouverture précédente » 298, reste 803 « autre niveau du carnet ».

**E21 — détail.** Le « niveau plus proche » exact ne couvre que **562** des 1 365 ouvertures retardées → la référence des ouvertures retardées n'est pas le plus proche à l'instant d'ouverture (calcul décalé, à trancher).

**E20 — détail.** Ouvertures immédiates (open = close précédente, même engine/sens) et niveau exact parmi celles-ci : C achat 125/105, C vente 73/65, D achat 22/13, D vente 8/3.

**E19 — détail.** Gap clôture→ouverture (min), modes par (engine, sens) : C achat `0:247`, C vente `0:205`, D achat `0:36`, D vente `0:31` ; B achat `900:18/540:9/240:7`, B vente `180:12/900:9` ; A achat `3005:10`, A vente `3005:8`.

**E18 — détail.** Sur 6 mois : Scrap C 448 (dont 94 durées à 15 h), B 207 (7/9/15/21 h), A 88 (mode 7 075 min ≈ 4,9 j), D 82 (mode 3 300 min ≈ 2,3 j). États : 556 annulés / 269 exécutés. `SG_stabA.htm` → `reference/orders_6m.csv` ; `SG_2y.htm` → `reference/orders_2y.csv`. Test `test_engine_mapping_from_report`.

**E16 — note.** AALpy installé dans un venv **séparé** (`/…/T/opencode/aalpy-venv`), **pas** dans le venv utilisateur. Aucune dépendance ajoutée au projet.

**E14 — détail.** Heures d'annulation par engine : `buy 9/25` → 22 h (173/207) ; `sell 5.25/13` → 22 h (140/175) ; `buy 8/11` → 22 h (21/71) ; `sell 8.25/20` → 22 h (19/32) ; `buy 3/11` → 22 h (15/23) ; `sell 9/12` → 0 h/7 h/22 h (13/9/6) ; **`buy 9.5/25` et `sell 9/13`** → heures étalées (13 h, 0 h, 15 h, 6 h…).

**E14 — détail.** Heures d'annulation par engine : `buy 9/25` → 22 h (173/207) ; `sell 5.25/13` → 22 h (140/175) ; `buy 8/11` → 22 h (21/71) ; `sell 8.25/20` → 22 h (19/32) ; `buy 3/11` → 22 h (15/23) ; `sell 9/12` → 0 h/7 h/22 h (13/9/6) ; **`buy 9.5/25` et `sell 9/13`** → heures étalées (13 h, 0 h, 15 h, 6 h…).

**E10 — distances et cycle de vie.** Distance niveau↔prix exécutable à la pose : médiane **46 USD** (q75 86, max 384) → **pas** de bande de proximité. Comptes : **825 poses ≈ 551 annulations + 269 fills** ; l'ordre d'une branche finit en annulation ou fill, et **79 %** des annulations sont un remplacement immédiat.

**E1 — détail (offsets en USD, « niveau au-delà de l'extrême », N = 48 M15 closes) :**
achat (−9,5/25) mode −3,90 (130/256) ; achat (−9/25) −4,50 (43/124) ;
vente (−9/13) −2,50 (105/192) ; vente (−5,25/13) −2,30 (46/83) ;
achat (−3/11) −2,70 (13/46) ; vente (−8,25/20) −2,40 (17/42).
Les modes récurrents (même extrême réutilisé) indiquent que la référence est
**locale à un swing**, pas une statistique de session — cohérent avec Gold Beaver.

## 2026-12-09 — E36 et E37 à E77a : prix de pose, admission, suivi et exécution

Conditions et contrôles fixés dans [E37_PROTOCOLE.md](E37_PROTOCOLE.md). Commandes, depuis `calibrain-harness` :

```sh
.venv/bin/python -B -m research.ea_analysis.scraper_gold.rank_audit --run 6m
.venv/bin/python -B -m research.ea_analysis.scraper_gold.rank_audit --run 2y
.venv/bin/python -B -m research.ea_analysis.scraper_gold.admission_audit --run 6m
.venv/bin/python -B -m research.ea_analysis.scraper_gold.admission_audit --run 2y
.venv/bin/python -B -m research.ea_analysis.scraper_gold.admission_audit --run twins
.venv/bin/python -B -m research.ea_analysis.scraper_gold.tick_audit --run 2y
.venv/bin/python -B -m research.ea_analysis.scraper_gold.position_replay --run 6m
.venv/bin/python -B -m research.ea_analysis.scraper_gold.position_replay --run 2y
```

#### Prix de pose : plus d'écart sur les archives consultées

| Moteur | Fenêtre H1 passée / confirmation | 6 mois | 2 ans |
|---|---|---:|---:|
| A | 10 / 7, les deux sens | 88/88 | 218/218 |
| B | achat 13 / 0 ; vente 10 / 0 | 207/207 | 513/513 |
| C | 7 / 5 et invalidation de l'ancre sur M1 closes de l'heure en cours | 448/448 | 1 050/1 050 |
| D | 26 / 20 et même invalidation M1 | 82/82 | 174/174 |
| **Total** | `archival_exact` | **825/825** | **1 955/1 955** |

- **E36** : fenêtre B achat 13 au lieu de 14 à gauche : +2/−0 sur 2025, +6/−0 sur 2026 du passage long ; le ticket #38 du 08/06/2026 est récupéré (4 471,39). Le témoin « couper au début de séance d'origine » régresse : 67/109 en 2025 et 70/179 en 2026. Pas de mémoire du lundi déduite.
- **E47** : pour chacun des 23 écarts D de l'ancien témoin, l'ancre exacte est présente et non cassée dans les H1 disponibles. Des achats de D exigent une fenêtre gauche ≤ 27 ; 20 barres à droite excluent les concurrents trop jeunes. D vente #1429, au 08/05 à 21 h, exige une fenêtre gauche ≤ 26 : le 27ᵉ creux, 4 679,15 le 06/05 à 19 h, bloque l'ancre 4 682,05 à tort. Résultat 26/20 sans liste de dates. B/C/D ont été ajustés ou étudiés sur ces archives ; **aucune validation finale indépendante** de ce choix.

#### Admission : les réservations réduisent les silences, mais n'identifient pas l'horloge

`admission_audit.py` relie HTML et journaux, conserve l'état avant chaque événement, et ne libère la position que sur un deal confirmé. Les clôtures au marché sont associées au deal immédiatement journalisé et réconcilié avec le HTML ; si le bloc n'a pas cette forme ou que le volume est partiel, le diagnostic s'arrête plutôt que deviner. SG-REF-2 et SG-REF-4 aboutissent aux soldes de référence. Le facteur 5 reste l'hypothèse externe d'E32b, pas une caractéristique de contrat acquise ; les cas avec positions sont hors du score d'admission.

| Étape | Résultat et conséquence |
|---|---|
| E37 / E43 | Au **prix demandé**, somme et maximum directionnel acceptent les **820/820** et **1 917/1 917** poses sans position. En employant le Bid/Ask courant pour la nouvelle demande, cumul : 8 et 33 faux refus ; maximum : 1 et 8. Sur le passage long, le coefficient maximal compatible avec tous les succès du bras cumulatif au prix demandé est **5,00013968**, contre **4,97841587** à la cotation. Les refus explicites cadrent avec un cumul pour un prix plausible, mais prix et lot de la vraie requête ne sont pas observés. Le taux exact et la politique de marge ne sont donc pas identifiés. |
| E38 | C vente, moteur libre et aucune position : 5 225 silences bloqués par le cumul, 183 admis (6 mois) ; 27 361 bloqués, 1 304 admis (2 ans). Les **189** et **438** poses comparables restent autorisées et leur prix exact. Respectivement 517 et 1 286 silences écartés parce que l'état change à la même seconde, toutes catégories d'occupation confondues ; ces nombres ne sont pas comparables directement au témoin E30. |
| E39–E40 | Calendrier : pause annuelle écarte 1 074 silences compatibles sur 2 ans ; vendredi à 22 h (hypothèse sans exception datée) en écarte 72 de plus, et 66 sur six mois. Il reste **158** et **117** silences compatibles. L'union « niveau changé, annulation C, sortie C depuis la revue précédente » retrouve seulement 247/438 poses sur deux ans et s'allume 15 fois sans pose. |
| E41 | Sur deux ans : premier créneau admissible après un créneau classé non admissible, **376 poses / 6 silences** ; continuité, 10 poses / 127 silences ; précédent inconnu, 52 / 25. Sur six mois, front 168 / 2 ; continuité 5 / 100 ; inconnu 16 / 15. Premier front sans pose long : 24/06/2025 08:45, besoin 10 018,18 USD contre 10 072,90. Ni nécessaire ni suffisant. |
| E42 / E45 | Premier créneau M15 après une clôture C : 29 poses / 5 silences compatibles sur deux ans ; première revue H1 : 6 / 4. Non interchangeables : sortie C #106 13/01/2025 à 14:36:40, aucune pose à 14:45 malgré 7 844,46 USD de besoin pour 9 861,07 de solde ; pose à 15 h, prix désormais 2 665,29 au lieu du candidat 2 658,15 à 14:45. Pourtant le 06/01/2025 à 05:30, pose M15 après sortie à 05:15:40. Un achat C en attente ne départage pas : présent sur 26/29 poses et 5/5 silences du bras M15. |
| E44 | Fenêtre commune des deux passages natifs : **183 poses C vente communes** avec même seconde, même Bid/Ask et même prix. **18 non communes** : l'autre passage est occupé dans 7 cas, hors budget cumulatif dans 5, ambigu intraseconde dans 6 ; aucun cas libre et admissible des deux côtés parmi ces 18. C'est une comparaison des états, pas une preuve d'identité des flux non observés ni du déclencheur. |
| E46 | Aucune des 158 occasions actives silencieuses ne se trouve à moins de 1 USD du Bid ; deux poses comparables y sont pourtant. Minimum des silences 4,01 USD, minimum des poses 0,54 USD (deux ans). Un seuil de distance minimal ne résout pas le résidu. 158 silences répartis sur 31 jours, dont 27 le 25/11/2026 et 19 le 02/04/2026 ; le second comporte un nettoyage de jour férié à 18 h. |

#### Ticks synthétiques et stop suiveur

- **E48/E49** : le substitut OHLC utilise 0/20/40/59 s et le spread du cache. Aux points vérifiables de SG-REF-4, **1 953/1 953** Bid/Ask de pose et **7/7** demandes de clôture marché coïncident (deux poses hors grille). SG-REF-2 : 825/825 et 3/3. Les deux SL initialement discordants sont sur `Open == Close` : haut à :20 puis bas à :40 retrouve leur SL et rend compatible la sortie observée, sans changer une date. Empreintes du flux `M1 OHLC + spread + volume` consignées par `tick_audit.py`. Cela ne certifie pas l'ordre ou les millisecondes des ticks non observés.
- **Distance du stop proposé** : `Bid − distance` à l'achat ; `Ask + distance` à la vente. En USD (achat / vente) : **A 1,50/1,50 ; B 1,50/1,10 ; C 1,34/1,20 ; D 1,30/0,70**. Correspondance au centime sur **893/893** modifications longues et **329/329** courtes, aux instants natifs. Ce score ne teste ni le déclenchement ni l'exécution d'une fermeture virtuelle.
- **E50–E52** : le modèle « gain ≥ seuil et amélioration ≥ pas » conditionné aux états natifs force **13 modifications C achat et 10 C vente** absentes sur deux ans. Un plafond d'**une modification par seconde** est compatible (aucune modification double dans les deux archives) et retranche la majorité des extras ; après l'écart de TP déjà franchi dans le substitut, il en reste **deux côté vente**. Les rendre impossibles par une attente globale de 20 secondes supprimerait aussi **15 vraies modifications C** (9 achat, 6 vente). Ne pas implémenter ce délai universel. Témoin : C vente #1472, 18/05/2026 02:33:59, SL proposé 4 502,04, TP 4 500,67, aucun autre stop modifié à cette seconde ; A #1412 a été modifié à 02:33:40 et C attend 02:34:20. Aucun retcode pour le silence.
- **E53a** : les deux résidus sont #1472 à 02:33:59 et 02:34:00, âge 19 s/20 s ; le témoin « délai ≤ 20 s à l'ouverture si un autre SL a été modifié sur ce tick » les élimine mais retire **5 modifications réelles** (3 achats, 2 ventes). Contre-exemple C #1296, 07/04/2026, qui est modifié à 16:06:59, 19 s après un autre SL au moment de son ouverture. Une attente même conditionnée n'est pas la règle.
- **E54** : `native_trace --extended` capture maintenant les tentatives `cancel_failed` sans libérer le ticket. SG-REF-4 comporte **448** refus `Market closed` autrefois absents : 224 sur #355 le 09/03/2025, 224 sur #370 le 16/03/2025, chacun entre 23:05 et 23:59:59 avec succès à 00:05. Le nombre étendu du passage long est désormais **7 368**, celui du passage court reste 2 800. Ne pas imputer les heures de session observées à une règle DST mondiale sans spécifications indépendantes.
- **E55** : aux deux ticks silencieux de #1472, l'autre position #1412 ne peut pas améliorer son stop (pas négatif −31 puis −15 c). À 02:34:20 son pas est encore négatif (−72 c), mais C est modifié. Aucune autre modification ou exécution n'entre en concurrence aux deux premières secondes ; le mécanisme « autre stop amélioré » n'explique pas le report.
- **E56** : Bid touche exactement le TP 4 500,67 de #1472 aux deux secondes (Ask 4 500,84 et 4 500,68). Garde inclusif du **côté opposé** du TP côté stratégie + hypothèse d'une modification par tick : les deux extras sont écartés, sans écarter de vraie modification sur C dans les deux passages. Le dépassement strict, sans égalité, laisse les deux extras. N'en déduire ni la priorité de fermeture MT5 ni le comportement sur un autre régime de ticks.
- **E57** : parmi les couples `(activation, pas)` entiers du modèle conditionné, sur SG-REF-4 **un seul** est compatible pour C achat **(45 c, 70 c)** ; pour C vente il en reste **38** (activation 80–81 c, pas 122–140 c). Sur SG-REF-2 il en reste 21 et 816, régions contenant les couples du passage long. L'audit conditionne les décisions à l'état SL et aux entrées natives et censure les ticks déjà attribués à un autre ticket ; il ne fixe pas la priorité des tickets et ne prédit pas à lui seul les sorties.
- **E58** : même mécanisme compatible sur A (8 couples achat / 26 vente), B (35 / 17) et D (130 / 174 812) sur SG-REF-4 ; pas de vraie modification filtrée par la garde TP. Toutes les distances sont exactes, mais les minima ne sont pas des paramètres uniques. Commande : `tick_audit --run 2y --other-engines`.
- **E59** : dans **80/80** concurrences certaines sur SG-REF-4, le SL effectivement modifié appartient au **plus grand ticket** (plus petit 0 ; ordre A→D 19 ; D→A 59). SG-REF-2 : 47/47. Les autres sont certains sous tous les seuils compatibles E57/E58, avec la garde TP et un SL non déjà franchi. Ce n'est pas une preuve d'une restriction non journalisée ni de l'ordre des callbacks.
- **E60–E62** : sur M1 synthétique, premier `Ask >= stop` / `Bid <= stop` après la pose. Le seul écart SG-REF-4 de la règle « tout doji haut en premier » était #7, 06/01/2025 à 04:47:20 : le plus bas est alors nécessaire, contrairement aux deux dojis E49. La [documentation MetaQuotes](https://www.metatrader5.com/en/terminal/help/algotrading/tick_generation) prévoit le sens opposé à la bougie précédente ; les trois témoins ont des précédentes respectivement baissière, haussière et haussière. Avec cette règle et **sans dépendre des sorties natives pour construire la bande**, on retrouve **701/701** secondes d'exécution et **701/701** prix au stop demandé, sans franchissement supplémentaire avant les **1 254** annulations (hors priorité dans la même seconde). SG-REF-2 : **269/269**, aucun extra avant ses 556 annulations. Les SL modifiés et les cotations observées restent inchangés. Le générateur est encore un substitut : pas de preuve de couverture des bougies à faible nombre de ticks, des millisecondes ou de l'exécution hors OHLC 1 minute.
- **E63** : SL/TP natifs injectés comme état témoin, premier contrôle **après** le tick d'entrée et **avant** une édition de la seconde. **681/681 sorties SL et 13/13 TP** prédites à la seconde, au prix du deal et avec le bon type sur SG-REF-4 ; **260/260 et 6/6** sur SG-REF-2. Aucun franchissement anticipé jusqu'à chacune des 7/3 clôtures marché, qui ne sont pas prédites par ce bras.
- **E64** : le HTML distingue **4 clôtures `Scrap B session end`** sur deux ans et **3 `virtual trailing stop`** (aussi présentes sur SG-REF-2). Les trois dernières suivent de **19 s** leur entrée, exactement au retour après un premier tick dont le prix exécutable dépassait leur TP. Elles n'ont aucun SL modifié observé ; un simple maximum favorable conditionné à l'activation (avec/sans pas), et excluant le tick au-delà du TP, ne les reproduit pas ; il crée respectivement 87/33 extras sur des positions qui sortent ensuite par SL. Ne pas appliquer un SL virtuel générique. Le contraste à tester est le **dépassement du TP au tick de fill** et retour de l'autre côté, versus clôture virtuelle après édition concurrente. Pour B : #1320 entre et sort à 00:05 ; ne pas déduire un délai de clôture de ces quatre points seuls.
- **E65** : parmi **13 entrées** où le tick est déjà au-delà ou au TP, le verrou « dès le fill, mémoriser le prix exécutable moins la distance suiveuse » retrouve heure et prix des **3 sorties virtuelles**, mais en crée **2 de trop** (#1481 B et #2608 D). Fermer dès le retour sous le TP retrouve aussi les 3, mais en crée **4 de trop**. Les deux bras sont rejetés comme règles universelles. #2608 et #2615 entrent à la même seconde et satisfont tous deux le témoin ; le natif ferme #2615 au marché à :59, modifie ensuite #2608 à :59, puis #2608 sort sur SL à :00.
- **E66** : retenir le plus grand ticket lorsque deux stops virtuels franchissent dans la même seconde conserve 3/3 sorties virtuelles avec **0 extra sur SG-REF-2** et **1 extra sur SG-REF-4** (#1481 B). Exclure B retire ce seul extra dans ces traces, mais la distinction repose sur un seul contrôle discriminant ; on ne la pose pas en règle validée. Avec le simple retour sous le TP, deux extras non-B restent même après cette exclusion.
- **E67, premier rejeu du stop sans observations natives après le fill** : avec deals d'entrée initiaux fournis, les seuils hypothétiques aux coins hauts E57/E58 et la priorité au plus grand ticket de modification donnent **40 événements SL/TP/édition identiques en séquence**. Premier écart le **08/01/2025 à 15:06:40** : mêmes quatre SL, mêmes prix, même seconde, mais **ordre natif #49, #50, #52, #53** contre ordre Python d'entrée #50, #52, #49, #53. Le bras avec ou sans injection des clôtures de session B donne le même désaccord (aucune session B n'est atteinte avant cet instant). Le résidu est un **ordre d'exécution du testeur**, distinct de la priorité d'édition du produit. Cette expérience exploratoire n'est pas une CLI de portage complète.
- **E68** : traiter les SL/TP simultanés dans l'ordre causal de **pose** (ordinal local, pas ticket natif injecté). Cet ordre est compatible avec **24/24** paquets SG-REF-4, **16/16** SG-REF-2 ; il prédit le premier paquet E67 sans réordonner le résultat à la comparaison. Avec les entrées et quatre sorties de session B fournies, les **1 594/1 594** SL, modifications et sorties du passage long sont reproduits en séquence, ainsi que **598/598** du court où l'oracle de session est vide.
- **E69** : remplacer les quatre événements B fournis par une règle candidate : clôture B à **22:15 ou 00:05**, côté exécutable. **1 594/1 594** et **598/598** sans injection de sortie ; la variante « 00:05 seulement pour un ordre posé une journée antérieure » donne exactement le même résultat, donc les archives ne tranchent pas. Sans aucune règle de session, premier écart #93 au 13/01/2025 à 00:05, position laissée ouverte jusqu'au SL. Le calendrier de courtier et les jours spéciaux restent à vérifier indépendamment.
- **E70** : `position_replay`, bras `placement/intents_only`, reçoit **uniquement** les poses réussies (moteur, sens, prix, bracket initial, heure) et les fins d'ordres annulés. Il calcule ses propres fills, modifications et sorties sur le substitut OHLC, **2 295/2 295** événements dans l'ordre sur SG-REF-4, **867/867** sur SG-REF-2, sans extra et sans omission sur ce schéma. Champs comparés : seconde, type, référence d'ordre d'origine, prix. Volumes, coût/compte, poses et annulations natives n'entrent pas dans ce verdict exact conditionné ; retcodes, marge et décisions de pose manquent. Les deux corpus ont servi à sélectionner des règles et ne sont pas indépendants (recouvrement temporel). **Pas de verdict de parité autonome.**
- **E71** : `position_replay --predict-c-short-cancels`. Remplacer les annulations normales C vente par la revue/échéance E28 sans connaître leur échéance native, puis ajouter uniquement vendredi 22 h. **322/325** annulations à la seconde sur SG-REF-4 contre 317/325 sans vendredi, **123/125** sur SG-REF-2 contre 119/125 ; **128/128** et **66/66** fills C vente non empêchés. Mais sur deux ans la séquence diverge d'abord le **13/01/2025 à 00:05**, préfixe 114 : le natif ferme B #93 avant d'annuler C #94 ; le témoin procède en sens inverse. Sur six mois, préfixe 192, annulation C #221 réellement à 00:15, proposée à 00:05. Pas de tri après comparaison. `cancel_eot` reste fourni à l'oracle, hors de ce sous-contrat.
- **E72** : une seule coexistence `B session end` + annulation C est observée. Le bras qui **émet** l'événement d'annulation après la clôture B (sans modifier l'évaluation d'un fill du même tick) étend le préfixe long de 114 à **1 770**. Premier écart restant : **03/07/2026 à 18:00**, annulation C #1741 dans le natif suivie du message `US holiday early close`, prédite le 06/07 à 00:05 par le calendrier simple. Sur six mois, le premier écart reste #221 à 00:05/00:15. Ne pas réutiliser un message de maintien de fermeture anticipée comme entrée de validation ; il sert à identifier le contre-exemple. Le bras n'établit pas que MT5 libère les réservations au même point de la phase.
- **E73** : sources indépendantes consultées : [OANDA, Holiday trading hours](https://www.oanda.com/uk-en/trading/holiday-trading-hours/) (heures ET distinctes : juillet 12:59, novembre 14:44), [OANDA TMS, septembre 2026](https://www.tmsbrokers.com/news/market-holidays-and-trading-hours-september-2026) (GOLD.pro clôture anticipée le 07/09, aucun message `US holiday early close` correspondant dans l'archive). Un calendrier de marché ne reproduit donc pas directement la décision de l'EA à 18 h. Aucune date exceptionnelle injectée.
- **E74–E75** : au premier 00:05 actif, **8 candidats possibles, 4 poses** dans chaque passage. SG-REF-2 : A vente, C achat, C vente, D vente ; SG-REF-4 : A achat, C achat, C vente, D vente. La différence A malgré même type de fenêtre horaire réfute un ordre fixe de l'amorçage par sens. B est absent du démarrage et ne pose **jamais à 00:05 ni à 22:15** dans les 513 poses du passage long (ni dans les 207 du court) ; premières minutes possibles observées **01:15**, dernière **22:00**. Le journal a un refus B à 01:15 au premier jour du court. Les limites horaires B sont un témoin plus parcimonieux que « un ordre immédiat par moteur », mais n'établissent ni la requête refusée hors journal ni le choix A/D.
- **E76** : le bras « A et D au côté le plus proche, les deux côtés de C, B absent, budget cumulatif » retrouve **les deux premières** séquences à compte vide. Il échoue toutefois sur **21/25** (court) et **25/30** (long) redémarrages observés à 00:05, filtrés sur carnet et positions vides avant la première pose (les 00:05 sans aucune pose ne sont pas comptés, donc ce n'est pas une précision). Avec un seul côté pour C, **0/25 et 0/30**. Premier cas court : le 08/06/2026 à 00:05, A natif achète à 4 473,19 alors que sa vente 4 308,79 est plus proche du prix ; C ne pose que l'achat. Premier cas long : le 30/05/2025 à 00:05, D pose les **deux** sens. La vraie décision exige un autre état ou un autre ordre d'évaluation ; ce témoin n'est pas branché dans le portage.
- **E77a** : mémoriser le côté de la dernière pose réussie A ne retrouve que **7/11** choix uniques avec historique dans SG-REF-2, **8/13** SG-REF-4. Dernière annulation : 6/11 et 8/13. L'opposé systématique ne fait pas mieux ; exemple 15/06/2026, A vend après un dernier achat du 10/06 annulé le 12. L'absence de côté unique A sur 13 et 16 créneaux montre aussi qu'il ne faut pas supposer A obligatoire à 00:05. Le test ne réfute pas une mémoire plus riche de la chauffe, dont il faudrait contrôler le préfixe indépendamment.

#### E78 — grille principale de décision « poser/annuler »

`schedule_audit.py` + `tests/test_scraper_gold_schedule.py`. Lecture seule des archives, aucun processus MT5. Le prédicat E78 accepte toute la minute 00:05 ; le contrôle strict ci-dessous vérifie la seconde exacte.

| Fait établi | Mesure (SG-REF-4, 2 ans) |
|---|---|
| **Grille principale** : frontières M15 et `00:05:00` | poses **1 953/1 955**, annulations **1 236/1 249** (hors fins de test). Exceptions : `2025.05.12 00:05:30` (pose et annulation), `2025.06.02 00:05:01` (pose), `2025.05.29 22:45:20` (7 annulations) et `2025.11.06 18:07:59` (5 annulations). E80/E83 réexaminent le lot de mai. |
| Les `modify` ne sont **pas** sur cette grille (horloge tick `:40` par minute) | 880/893 hors grille |
| **Coupure marché** : `22:58 → 00:05` chaque jour ; coupure hebdo `ven 22:58 → lun 00:05` | trous M1 |
| **00:05 = réouverture**, effet de semaine visible mais non exclusif | 190/275 poses de la minute 00:05 un **lundi** ; 95/157 annulations de cette minute un lundi |
| **22:15 = événement de séance quotidien** : B annulé (fin de séance B), C posé, D posé | B 284 annulations à 22:15 (Mon–Thu), C 220 poses, D 32 poses ; A annule à 22:00 (38) |
| **Échéance C** : annulation à niveau inchangé = première grille ≥ pose + **15 h** | C vente 149/157, C achat 152/164 |
| **Échéance D** ≈ **55 h** | D vente 32/40, D achat 25/37 |
| Les annulations se scindent : niveau déplacé *plus proche* (renewal) vs niveau inchangé (échéance) | A vente 26 closer / 7 same ; C vente 169 closer / 157 same |

**Portillon de pose encore ouvert.** Sur les créneaux libres hors séance, aucune règle simple ne sépare pose et silence. Mesure via `schedule_audit --run 2y --engine C --side sell` (248 poses libres, ~29 500 silences) :

| Règle candidate | Rappel | Précision |
|---|---:|---:|
| niveau présent | 1,000 | 0,008 |
| niveau changé depuis la grille précédente | 0,169 | 0,045 |
| niveau devenu plus proche | 0,028 | 0,015 |
| moteur devenu libre | 0,117 | 0,120 |
| plus proche **ou** devenu libre | 0,145 | 0,050 |
| changé **ou** devenu libre | 0,206 | 0,047 |

Les renouvellements C vente se concentrent aux frontières H1 et à 00:05, sans s'y limiter. Les poses à branche libre avant la seconde se concentrent à **22:15 (98)** et **00:05 (34)**. Hors de ces heures et après filtrage du calendrier, l'approximation « marge sur les positions seules » n'exclut aucun créneau sur les ~28 000 classés libres avant la seconde (116 poses). Elle ne permet **pas** de conclure que le budget est sans effet dans le testeur ; voir E80/E82. Distance au niveau, âge du pivot, nombre de pendings, état du côté opposé et « devenu libre » ne séparent pas à eux seuls pose et silence. La **pause annuelle du 18 déc. au 4 jan.** explique la plupart des silences initialement relevés à carnet vide.

#### E79 — sonde de marge sur le compte démo (mesure directe)

Mesure via le MCP `metatrader` sur le compte **démo** OANDA TMS (levier 100, devise EUR), en posant puis annulant des ordres test ; compte laissé sans ordre ni position.

| Test | Mesure |
|---|---|
| 2 pendings (buy stop 0,1 + sell stop 0,1) | marge utilisée **0** — `free_margin` = equity |
| position marché 0,1 lot GOLD.pro à 3 812,66 | marge **1 769,91 EUR** (= 49 533,38 − 47 763,47), compatible avec `prix × lots × 5` = 1 906,33 USD si conversion au taux implicite |

**Rectificatif après E80.** E79 mesure la marge libre du compte démo connecté sur **ces deux** pendings et la marge affichée pour **une** position en EUR. Sans taux de conversion ni spécification indépendante, il n'identifie pas exactement le facteur 5 ; il ne réfute ni une règle d'admission qui tient compte des ordres en attente, ni un budget interne de l'EA, ni une différence du testeur USD. Le refus `10019` du 06/01/2025 à 20:00 est reproduit dans les deux passages complets E80 : **sept ordres en attente, aucune position**, marge libre et solde de 10 029,80 USD. Ne pas assimiler un refus observé à tous les silences.

#### E80–E83 — testeur dédié, concurrence entre moteurs et temps réel

`MT5-sg` est un répertoire de données portable dédié, dans le même préfixe Wine que le terminal partagé. Le premier essai avec `Bases` lié échouait sur des lectures `GOLD.pro` (erreur 32) : le rapport vide n'était pas un succès. Les passages ci-dessous utilisent une **copie locale** de l'historique `GOLD.pro` et des spécifications, sans lien vers `Bases`. Terminal et agent build 6380, même SHA-256 de l'EX5 que SG-REF-4. Agent local `127.0.0.1:3001`, cloud désactivé, `GOLD.pro,M15`, OHLC 1 min, 100 ms, 10 000 USD, levier 1:100, 02/01/2025→01/12/2026, 45 011 barres et 2 687 703 ticks. Les 95 entrées effectives des deux passages complets concordent ; dans le bras C seul, seuls `InpEnableScrapA/B/D` changent. Ils changent en bloc : le contraste ne détermine pas l'effet individuel de chaque moteur. Aucun nouvel ordre n'a été envoyé au compte durant l'analyse E80–E83.

| Passage | Bloc du journal terminal `Tester/logs/20261209.log` | Poses | Événements étendus | Rapport |
|---|---:|---:|---:|---|
| Tous 1 | 62–10729 | 2 008 | 7 567 | Rapport écrasé avant la saisie ; trace seulement |
| Tous 2 | 10738–21109 | 1 952 | 7 363 | `SG_iso_all.htm`, 1 406 deals de marché joints |
| C seul | 21118–38275 | 2 952 | 11 692 | `SG_iso_conly.htm`, 2 634 deals de marché joints |

**E80 — témoin de stabilité.** Les deux passages complets et SG-REF-4 concordent sur les **1 711 premiers événements** du comparateur étendu. Au suivant, annulation des **mêmes sept pendings A** dans le même ordre, mais le 26/05/2025 à 15:06:59, le 28/05 à 17:33:40 et le 29/05 à 22:45:20 respectivement ; aucun autre événement de trading n'est enregistré entre la pose du 12/05 à 00:05:30 et le premier de ces retraits, malgré 14 520 M1 dans cet intervalle. Juste avant le nettoyage : solde 10 049,42 USD, pas de position, besoin cumulatif témoin 9 643,93150 USD pour les pendings seuls. Pas de message de motif pour ce lot. **Le passage de deux ans n'est pas une nouvelle référence stable** ; l'analyse des interventions s'arrête strictement avant le 26/05 à 15:06:59.

**E80 — premier contraste sur C.** Le 08/01 à 03:00, même annulation C vente au même prix (2 617,27). C seul repose immédiatement ; tous moteurs pose B vente d'abord et ne repose pas C. Le témoin cumulatif, si C demandait le même niveau, passerait de 9 181,25 à 10 476,70 USD avec l'ajout de B, contre 9 906,92 USD de solde ; le maximum par sens resterait 5 268,98 USD. Le 14/01 à 06:15, même contraste sur C **achat** (2 694,02 ; même lot nouveau, 0,098 dans les deux bras) : 9 165,72 → 10 468,71 USD pour un solde 9 802,45 USD ; maximum après B 6 507,33 USD. Ces résultats appuient un effet de budget cumulé / priorité de B avant C sur ces renouvellements, sans identifier la marge MT5 ni prouver une tentative C au même tick.

**E81 — silence sans concurrence.** Le 13/01 à 14:36:40, C vente sort au même SL (2 666,87 sur une entrée à 2 666,58) dans les deux bras. À 14:45, Bid 2 665,20 et candidat causal 2 658,15 : ni ordre vente C ni position ouverte ; C seul est silencieux même sans A/B/D. Les deux bras posent à 15:00 au nouveau candidat 2 665,29. Après une sortie C vente, la variante « attendre hors H1 si le Bid n'est pas revenu au-dessus de l'entrée et que le nouveau candidat est plus bas » écarte les deux silences classables du preset complet mais retire 3/7 poses. Ajouter une condition de sortie à prix défavorable conserve ses 7/7 poses ; sur le bras C seul, cette variante bloque seulement 5/12 silences, rate 7/12 silences et supprime 5/83 poses. Premier contrôle qui la contredit : 27/02 à 08:45, entrée précédente à 2 890,72, sortie à 2 890,85, Bid 2 890,39, pose à 2 879,52. Aucune règle n'est portée.

**E82 — couverture du contraste.** Dans le préfixe commun, 175 poses de C avec tous les moteurs, contre 631 avec C seul ; **122** ont la même heure, le même sens et le même prix. Les 53 poses non communes du preset complet trouvent C déjà occupé dans le bras C seul. Sur les 509 poses non communes de C seul : 396 dépasseraient le budget cumulatif du preset complet mais pas son maximum par sens aux deux bornes de la seconde ; 27 dépasseraient les deux ; 25 trouvent C occupé ; 54 sont sensibles à l'ordre intraseconde ; 7 ont des positions ouvertes et ne sont pas scorées. Cela explique un contraste de carnet sous hypothèses, **pas** tous les silences du preset ni ceux du bras C seul.

**E83 — horloge du lot de mai.** Les journaux bruts des agents donnent, depuis `started with inputs` jusqu'au premier retrait, des durées réelles de **1,152 s / 1,148 s / 1,145 s** pour Tous 1 / Tous 2 / SG-REF-4. Depuis `H1: history begins` : 0,976 / 0,974 / 0,972 s. Sources : `Tester/Agent-127.0.0.1-3001/logs/20261209.log` (85→2476 et 10757→13148) dans `MT5-sg`, et `Tester/Agent-127.0.0.1-3001/logs/20261208.log` (133522→135913) dans le terminal de référence. L'hypothèse d'une dépendance au temps réel ou à une tâche asynchrone mérite un contrôle de vitesse ; trois mesures proches ne prouvent ni l'API interne ni une durée programmée.

**Preuves locales.** Bundles scellés et vérifiés par `evidence.py verify`, sous `/private/var/folders/jr/d08_yqr53x3297nzbj5c_ccw0000gn/T/opencode/sg-e80.aTvjsu/` : `evidence/` (8 fichiers : blocs terminal, rapports, INI et empreintes des sources) ; `wall-evidence/` (4 fichiers : les trois préfixes du journal agent et empreintes des journaux sources). `native_trace.parse(..., extended=True)` après retrait des trois premiers champs tabulés, `rank_audit.reconcile` et `admission_audit.replay_book` lient les poses et deals ; `compare_trace.compare` donne le premier écart, sans réordonner. Le contenu M1 normalisé jusqu'au 01/12 (1 023 429 lignes, hash `39ab0f64…`) coïncide entre les copies, même si les conteneurs `.hcc` de 2026 diffèrent. Ce contrôle ne certifie pas à lui seul chaque tick livré.

#### E86–E91 — classification conditionnée et phases de renouvellement C vente

Voir [E86_ANALYSE.md](E86_ANALYSE.md) pour les critères, les résultats, les contre-exemples et la commande de reproduction. L'arbre équilibré égale le budget + calendrier sur la portion de mars à mai (**3 poses, un faux positif, aucune omission dans cette cohorte étroite**), mais avait seulement **21/73** poses au total dans son périmètre de poses libres. Le bras C seul ne confirme pas son transfert. En classant à part les renouvellements, **16 des 17** silences sensibles au budget ont une pose B comme première transition qui dépasse le budget cumulatif hypothétique. Les deux bras contiennent le contre-exemple du **20/01 à 00:05**, à prix inchangé, retrait sans repose malgré budget compatible, puis nouvelle pose à **00:45**. L'échéance de week-end et la présence d'un achat C ne suffisent pas à séparer reposes et silences. Aucun nouvel ordonnanceur porté, aucun compte consulté ni MT5 relancé.

## État de reprise

- **Livraison demandée (11/12)** : ajouter **Scraper Gold** comme modèle
  sélectionnable et exécutable dans **Calibrain Harness → Backtest → Backtest model**,
  après validation du preset complet contre MT5 sur une période indépendante.
  L'exécuter via un simulateur Python local, pas comme un fournisseur de prévisions
  Jev/Laya. Réutiliser l'interface et le journal Backtest sans exposer de capacité
  de trading. Vérifier la sélection, le lancement et la consultation du résultat
  sur `GOLD.pro` M15 ; ne pas publier le prototype C vente comme modèle complet.

- **11/12 — E116–E126** : [interventions, swap et C achat](E116_E117.md).
  Seuil C vente avant offset discriminé nativement à **40/41 c** sur deux
  pivots ; spread 79 c permet la pose témoin, 81 c la retarde. E117/E118/E120
  isolent le financement du short au dernier Ask, réalisé à la sortie.
  E107 sur les cotations d'origine : **146/146 événements ordonnés**, solde
  **9 895,02 USD** exact, comparateur code 0. Diagnostic C vente seulement.
  C achat : limite **199 H1 cotées incluses** discriminée avec E125/E126
  à date fixe. Rejeu E124 **268/268** (50 poses, solde exact **9 811,52 USD**).
  **E127 : C à deux sens** avec carnet, séquence et solde communs :
  **414/414**, solde exact **9 708,76 USD**. Séparer l'expiration globale
  du renouvellement par côté élimine les inversions de même seconde.
  SG-V1 réservé ; pas d'intégration Backtest.

- **11/12 — E128/E129** : [B seul et B+C scellés](E128_B.md) (131 et 547 événements).
  Les 33 prix de pose B seul correspondent au sélecteur brut, mais le premier
  silence à 02:00 persiste malgré un stop valide ; première vente à 03:00.
  Ni le spread 18→7 c à 02:00, ni le Bid 2 639,24→2 639,50 à 01:15 ne
  l'avance sur flux apparié. Suite : contraste à 02:00 avec une ancre H1
  plus récente. A/B/C/D et validation SG-V1 restent nécessaires avant
  le catalogue Backtest.

- **11/12 — E130 à E133** : [horloge et mémoire de B](E128_B.md).
  Test apparié : déplacer le pivot H1 déplace la première vente
  **03:00 → 04:00 → 05:00**, compatible avec trois H1 derrière le pivot
  dans ces cas, mais pas universel (contre-exemple en novembre). En achat,
  une ancre rajeunie fait poser à **07:45**, pas à 08:00 comme le témoin.
  Empêcher le fill du vendredi conduit à la repose du même prix lundi,
  distinction causale entre ordre seulement posé/annulé et exécuté/clôturé.
  Témoin B autonome (hors `scheduler.py`) : **131/131** sur E128 et sur
  E130/E131, mais **62/124** sur E132 et **84/124** sur E133 ; pas de règle
  générale portée. Prochaine expérience : confirmer le rôle de la H1 en
  formation à 07:45 à Bid/Ask inchangés, puis revisiter la mémoire B.

- **11/12 — E134/E135** : [contrastes sur la H1](E128_B.md#e134--le-sommet-de-la-h1-en-formation-ne-bloque-pas-la-pose).
  Haut de 07:44 au-dessus du pivot, Bid/Ask inchangés à 07:45 : MT5 garde
  la même pose. Le nouvel extrême n'affecte un ordre qu'au lundi à 01:15.
  Déplacer le sommet de 05:59 à 05:29 à H1 identique reproduit 124/124
  événements, pose à 07:45 comprise. B reste expérimental : prochaine
  comparaison des cotations de décision 07:30/07:45 à même état.

- **11/12 — E136–E138** : [B à cotation identique](E128_B.md) reste à
  07:45 même lorsque 07:30 a le même Bid/Ask ; 124/124 événements inchangés.
  [Références et témoins A/D](E137_AD.md) : A seul 124/124 projetés hors
  `10019`, D seul 67/67 projetés, soldes exacts ; A+D natif 175 événements,
  son rejeu partagé reste à faire. Les hypothèses de seuil/âge des témoins
  ne sont pas branchées dans le moteur Backtest. E138 : D accepte
  2 723,54 à 73 H1 mais reste silencieux à 300 H1, même prix/cotation.
  Borne simple compatible 231–299 H1 ; prochains bras 240/250/251.

- **11/12 — E139–E142** : [âge D, refus A et carnet A+D](E137_AD.md).
  D accepte 231 mais rejette 235/239/240/250/251 H1 : borne simple
  compatible 231–234, à confronter à l'horloge civile. Libérer un
  pending A et revenir à plat
  après le refus de 15h permet de reposer **2 711,23 à 16h** (E140).
  A+D autonome reproduit **174/174** événements de marché projetés en
  ordre, **9 788,22 USD**, si l'expiration D suit la pose A et le budget
  déduit la position ouverte. Le refus `10019` reste hors projection et
  prix d'entrée / prix courant restent indiscernables. Le calcul indicatif
  est testé séparément (`portfolio_budget.py`), pas une règle de Backtest.

- **11/12 — E143–E144** : [âge D et rejeu commun du preset](E143_E144.md).
  D achat accepte **234 H1**, pas 235 ; cinq heures de chauffe ajoutées
  à temps civil fixe suffisent à rejeter un niveau auparavant accepté.
  Témoin expérimental A/B/C/D **502/502** projetés avec placements détaillés,
  **491/491** sans B, soldes exacts sur les régressions de janvier. Seul
  `10019` hors projection dans chaque bras. Transfert SG-REF-2 (juin–novembre),
  premier écart d'ordre au balayage du vendredi, état repris sans changer
  SG-V1. Le témoin n'est pas intégré au moteur ni à Backtest.

- **11/12 — E145–E146** : [ordre des phases et refus](E145_JUNE.md),
  [bornes de vente C/D](E146_SELL_AGE.md). L'échéance D avant B résout
  l'écart du 10/06 (marge libérée), janvier reste 502/502 et 491/491
  projetés ; SG-REF-2 atteint **183/2 786** avant la concurrence B achat/vente
  du 16/06. E84 ralenti atteste un deuxième `10019` avec agrégation du
  journal ; l'extracteur garde la ligne et le compteur. Contrastes vente :
  C **199 oui / 200 non**, y compris à âge civil constant ; D **234 oui /
  235 non**. La limite C vente est portée dans le rejeu C ; D n'est pas
  publié et SG-V1 reste réservée.

- **11/12 — E147** : [contraste de cotation B](E147_B_QUOTE.md). À 13 h le
  16/06, le Bid de décision coïncide avec le dernier haut H1. Changer
  uniquement le Bid d'ouverture M1 de **−1 / +1 c** laisse la même vente B
  et le même carnet ; 519/520 événements exacts, seul le relevé des cotations
  de cette pose change. Cela réfute la recherche au Bid courant comme
  explication unique, malgré un témoin rétrospectif à 462 événements.
  **Reprise :** tester la concurrence B achat/vente à marge appariée. La
  parité du preset reste incomplète ; pas d'ouverture de SG-V1 ni de Backtest.

- **11/12 — E148–E149** : [contrastes de taille B](E148_B_MARGIN.md). Les
  quatre lots allégés changent tous des entrées avant le 16/06 à 13 h ;
  même les deux tailles resserrées ajoutent une vente B le 11/06 à 05 h.
  Dans le bras le plus léger, l'achat B à **4 365,16** est déjà actif à
  13 h, après une pose à 01 h 15. Ne pas conclure de ce test à un achat
  absent à marge égale. La réserve calculée du carnet témoin suggère que
  le changement de taille globale déclenche un ordre antérieur avant de
  libérer assez de marge au tick ciblé. Reprise : contrôle court apparié
  ou contraste isolant le signal de B ; aucun changement du moteur.

- **11/12 — E150–E152** : [rejeu réduit et réserve D](E150_SHORT_REPLAY.md).
  À froid le 15/06, le rejeu reproduit 43 événements de marché jusqu'au
  retrait C du 16/06 à 13 h, puis MT5 pose B vente au lieu de B achat.
  D achat seul conserve 44 événements jusqu'à la pose native incluse.
  Réduire uniquement la taille D déclenche une vente B supplémentaire
  dès le **15/06 à 01 h 15**, avec carnet et solde comparables à ce premier
  écart. Cela confirme une concurrence de budget entre moteurs, mais ne
  départage pas l'arbitrage à 13 h le lendemain. Reprendre par le signal ou
  par la phase de décision plutôt que balayer un autre lot global.

- **11/12 — E153** : [B achat/vente isolés par direction](E153_B_SIGNAL.md).
  Sans B vente, après une trajectoire légèrement différente la veille,
  le même carnet à plat, les mêmes volumes et le même solde reviennent
  avant l'expiration C. MT5 renouvelle C et ne pose pas l'achat B que le
  budget permettrait après retrait. Le veto reste à distinguer d'une
  absence de réévaluation de B. E154 sonde le décalage d'échéance par la
  seule cotation de spread la veille — ni SG-V1, ni Backtest.

- **11/12 — E154** : [expiration C déplacée](E153_B_SIGNAL.md). Le
  renouvellement de C la veille, retardé de 15 ou 30 minutes par le spread,
  déplace son expiration à 13:15/13:30 au même prix, volume et carnet.
  Sans B vente, C reprend la place dans les trois bras (13:00 inclus).
  L'Ask est différent sur ces créneaux ; comparer ensuite à cotations
  appariées avant de conclure sur l'horloge ou le signal B.

- **11/12 — E155** : [contraste pivot B et socle](E155_B_PIVOT_PROBE.md).
  À 17 h le 18/06, B prend la place libérée avant le renouvellement D,
  bien que le candidat C calculé soit aussi valide et finançable seul.
  Remplacer un seul haut M1 le 16/06 conserve les 42 premiers événements
  jusqu'au retrait C. À même cotation et même carnet à plat, MT5 place
  B achat **4 355,50** dans la variante achat seul et renouvelle C dans
  le contrôle. Transférer au preset complet, puis dissocier âge, niveau
  et persistance ; aucun changement de règle.

- **12/12 — [E156–E157](E156_E157_REPRISE.md)** : E156 transfère le
  contraste au preset complet. Même carnet, date et cotation, âges 2 et 3
  donnent B achat 4 355,50 dès 13h ; âge 1 garde B vente à 13h. La clôture
  Bid de la dernière M1 avant H1 est un témoin causal qui survit aussi à
  E147, sans être une règle portée. E157 repère une ouverture M1 à +0,22 USD où les
  budgets à l'entrée et à la cotation donnent des verdicts opposés sur
  une vente A avec une position C ouverte. Les deux contrôles E157
  divergent dès le lot d'annulations de mai, et convergent en juillet
  sur un autre carnet où les deux budgets refusent ; ne pas lancer
  la variation avant d'obtenir un carnet discriminant stable.

- **12/12 — [E158](E158_HOLIDAY.md)** : le nettoyage férié est une table
  de dates de l'EA, pas un calendrier (les équivalents 2025 ne déclenchent
  pas). Modélisé comme entrée explicite à 18:00, ordre (moteur, réf
  décroissante). Les seuils de spread C/D sont **≤79** (pose C à 79 dans
  E84, report à 80 le 14/09). SG-REF-2 **462 → 1 987/2 786** ; `june-warm`
  **599/599** ; E150 `day12/15/16` **480/455/399 sur 480/455/399** ;
  janvier 502/502 et 491/491. Nouveau front : 2026.10.12 11:45, B achat
  natif contre D achat témoin au même tick (spread 4 c).

- **12/12 — [E159](E159_DEFERRAL.md)** : trois corrections cumulatives —
  occupation B/D **par sens** (B achat admis avec une B vente ouverte),
  revue C/D qui ne consomme l'heure qu'**en cas d'action**, et seuils
  C/D ≤79 déjà posés. SG-REF-2 **1 987 → 2 151/2 786**, sans régression
  sur les cinq bras à parité. Nouveau front : 2026.10.26 00:05, poses C/D
  reportées au premier créneau du jour après la réouverture hebdomadaire.

- **12/12 — [E160](E160_FULL_PARITY.md)** : deux règles — aucune pose le
  week-end, grille sans 00:00 (créneau de minuit = 00:05). Le **rejeu de
  recherche reproduit SG-REF-2 en entier : 2 786/2 786 événements de
  marché et solde final exact 22 262,74 USD**, plus `june-warm`, les trois
  contrôles courts de juin et les deux bras de janvier à parité. Témoin de
  recherche, pas encore le moteur de production ; SG-V1 reste à valider.

- **11/12 — E115, exécution autonome C vente** : [contrat, résultat et
  reprise](E115_REPLAY.md). Sur les 146 événements E107, préfixe ordonné de
  **115** ; une pose le 17/01 à **08:45** au lieu de **09:00** côté Python,
  même stop et même lot. Écart comptable **0,68 USD** (swap non modélisé).
  Le contre-factuel local départage touche et cassure du pivot **dans le
  modèle** ; test de sensibilité natif restant. Ce bras est hors du périmètre
  de validation finale et n'est pas ajouté à la liste Backtest.

- **11/12 — E114, premier ordonnanceur C vente autonome** :
  [module et tests](E103_QUESTIONS.md#e114--premier-ordonnanceur-c-vente-autonome-audit-local-11122026).
  `scheduler.py` porte les micro-règles E111/E106/E28/E78/E69 et ne lit que la
  cotation et le carnet causal. Onze tests synthétiques ajoutés (suite **84**).
  La trace modèle coïncide avec la native jusqu'au premier renouvellement :
  préfixe **2** sur six mois (premier écart 01/06/2026 **22:00 vs 22:15**, même
  prix 4 450,36) et **3** sur deux ans (premier écart après le renouvellement du
  06/01/2025 à 05:00). Le décalage de six mois est compatible avec le portillon de
  budget cumulatif (E31 : 0,4 lot avant, retrait B libère 0,1 à 22:15), pas par
  le calcul du niveau ; ce budget seul ne sépare toutefois pas les 151 poses
  « modèle seul » des 133 « natif seul » (distributions recouvrantes). Le second
  écart tient à l'absence de simulation des **remplissages** (2 639,47 exécuté à
  05:12:40). Suite : coupler `plan` au rejeu d'exécution.

- **11/12 — E103–E113** : [treize rapports MT5 et audits](E103_QUESTIONS.md).
  Les contrôles sur symboles de labo reproduisent 600/600 événements de juillet
  et 503/503 de janvier. Une seule variation de spread démontre, pour le 09/07,
  une frontière entre 80 et 81 c et un report aux quarts d'heure ; elle explique
  aussi le silence du 20/01 (la repose revient à 00:05). Le 13/01, déplacer
  seulement le Bid d'ouverture rend la vente du pivot proche possible à 14:45 ;
  la sélection du pivot brut avant l'offset reste compatible avec les 454 prix
  de vente C du passage long. L'heure de l'annonce de marge B à froid réagit
  bien à une baisse de son lot, mais le silence à chaud et la formule avec
  positions ne sont pas expliqués. Les trois occurrences fériées de 2026 ne
  sont pas répliquées aux mêmes fêtes de 2025 à marché coté. Le rejeu conditionné
  atteint 323/325 annulations C vente (deux résidus fériés) ; pas de modèle
  autonome, ni de validation indépendante. [Rapports](backtests/e103-2026-12-11/README.md).

- **11/12 — neuf passages E92–E96/E84 exécutés** : [protocole, résultats et
  limites](E92_EXPERIENCES.md). Un achat C renouvelle immédiatement le 14/01
  derrière la même pose B à volume allégé (moins d'un dollar de réserve dans
  le témoin cumulatif) ; pas de mesure directe de la marge. Au 08/06 00:05,
  même séquence de pose avec et sans la semaine antérieure du test. Le filtre
  férié explique cinq annulations à 18:00 le 03/07 sur le passage court ; il ne
  fixe pas le calendrier général. M5 ne change pas le renouvellement du 09/07.
  Six annulations A de mai dépendent de la vitesse de l'agent ; leur heure de
  marché n'est pas reproductible à partir du calendrier seul. E84 comme piste
  est confirmé sur ce lot, mais le mécanisme autonome et la validation sur
  une période indépendante restent ouverts.
- **11/12 — E99–E102 (cinq passages supplémentaires)** : deux carnets de test
  acceptent huit stops sans réserver de marge, y compris le bras où le cumul
  calculé comme des positions dépasserait le dépôt. `OrderCalcMargin` confirme
  le facteur 5 pour les positions dans ce testeur USD et zéro pour les stops.
  Le cumul semble être un contrôle supplémentaire de l'EA, pas la marge MT5
  réservée sur ces états ; sa formule exacte et le cas avec positions sont à
  vérifier. Après un redémarrage froid au 08/06 avec 10 194 USD, les 263 poses
  et annulations coïncident avec le témoin chaud à 10 193,32 USD, mais un refus
  B `10019` n'est journalisé que côté froid à 07:00. Ne pas assimiler ce résultat
  à une parité de tous les événements. [Rapports](backtests/e92-2026-12-11/README.md).

- **Modèle courant** : `rank_audit.py` expose le sélecteur causal de prix des
  quatre moteurs (`archival_exact`), `admission_audit.py` sépare carnet, marge
  et horloge, et `position_replay.py` simule le cycle d'exécution et de gestion
  à partir d'intentions de pose et d'annulation fournies. Aucun n'est à lui
  seul le modèle autonome du preset.
- **Premiers écarts non résolus** : le déclenchement de C vente le 13/01 à
  14:45 malgré niveau et budget disponibles ; l'annulation de C du 09/07
  (E28). Prix B du 08/06 résolu en E36, suivi/TP/SL et exécutions ne divergent
plus sur le schéma E70 si l'horloge native des intentions est fournie.
- **Reprise (E84)** : avant toute validation de deux ans, contrôler la piste
  E83 dans un testeur réservé au projet : deux bras à même EX5, preset, compte
  simulé, historique, mode de ticks et délai 100 ms, en variant seulement la
  vitesse de calcul (quota CPU du labo). Capturer l'heure de l'agent et celle
  du marché au nettoyage des sept A, contrôler le préfixe et l'état juste
  avant. Le dossier `MT5-sg` partage encore Wine avec l'installation commune
  et un terminal `MT5-sg` non attribué tourne sans `/config` au dernier
  contrôle : ne pas le réutiliser ou l'arrêter par supposition. Monter un
  environnement de test sans cette ambiguïté ou reprendre après sa fermeture
  normale. Ne jamais lancer `run_scraper.sh` ni fermer le terminal partagé.
- **Reprise (E85)** : sur une fenêtre réduite au début de janvier (avant le
  nettoyage instable), comparer deux passages identiques du preset complet,
  puis changer seulement `InpEnableScrapB`. Témoins : renouvellements C du
  08/01 à 03:00 et du 14/01 à 06:15. Si le carnet C ou les cotations divergent
  plus tôt, ne pas attribuer le contraste local à la seule réservation B.
  Mesurer à part dans le testeur `OrderCalcMargin`, `OrderCheck`, marge et marge
  libre, sur des conditions de volume, prix et côté contrôlées (E32b reste
  ouvert). E79 reste une mesure limitée du compte démo connecté.
  **09/12 :** copie Wine dédiée `C:\E85` refusée avant le premier passage par
  `invalid license (538)` ; aucun rapport. Le `MT5-sg` déjà ouvert et le MT5
  principal sont restés intacts. Le repli E85a retrouve **10/16** cas appariés
  à même état C observable et même Bid/Ask dans le bras C seul ; il n'isole
  pas B. Contrat, journaux et reprise avec licence officielle dans
  [E85_TEST.md](E85_TEST.md).
  **11/12 : E85 exécuté dans `MT5-sg`**, via l'activation reconnue par le
  terminal. Pour la fenêtre du 02/01 au 22/01/2025, les deux témoins natifs
  sont identiques sur **503 événements** ; le troisième ne change que B.
  C renouvelle sans B aux trois créneaux ciblés (8, 14 et 17 janvier),
  mais pas au contrôle du 20/01 à 00:05 et reste silencieux le 13 à 14:45.
  L'effet de B est établi sur la trajectoire, pas le mécanisme exact de
  marge ni le déclencheur général. Rapports et cas dans
  [E85_TEST.md](E85_TEST.md#11122026--e85-exécuté-dans-mt5).
- **Reprise après E91** : ne pas réentraîner sur les trois seules poses de
  la portion ultérieure E86. Séparer le contraste E85 sur B du silence à
  budget stable du 20/01 (témoin C seul), et des poses libres après sortie
  comme le 13/01 à 14:45. Les scores et leurs dénominateurs sont dans
  [E86_ANALYSE.md](E86_ANALYSE.md).
- **Reprise (E77b)** : premier contre-exemple du 08/06/2026 à 00:05 (A achat,
  C achat seul, D achat) contre une variante qui retient les deux sens de C
  seulement si leur signal est armé. L'expérience minimale est une reprise à
  état vide **identique**, avec niveau de la veille représenté ou non pendant
  la chauffe ; les deux mémoires simples (dernière pose/annulation) sont
  rejetées par E77a. Comparer à 00:05 sur les 25/30 créneaux et les créneaux
  vides sans pose ; distinguer compte vide d'état d'EA vide.
  Pour un test causal par intervention, garder une période vierge et établir
  la stabilité du testeur. Pas de réglage de date ni de compte partagé.
- **Validation réservée** : SG-REF-3 est consommé comme ancien diagnostic
  conditionné, pas une validation exacte. **SG-V1 réservé avant E116 :**
  `GOLD.pro` M15, preset complet, **02/09/2024–02/12/2024** (fin exclue),
  neuf hors des fenêtres de décisions répertoriées. Seule la disponibilité
  du flux a été vérifiée : **88 180 M1** dans la fenêtre, données de chauffe
  disponibles dans les caches 2023 et 2024 du testeur dédié. Pas de run ni de
  résultat natif consulté ; une partie des cotations a déjà servi de chauffe
  aux runs 2025, pas de cible. Figer les entrées et l’historique effectivement
  chargés, puis lancer les deux témoins uniquement après gel du modèle.

## Verdict

**INCOMPLET_REPRENABLE.** Les prix des quatre moteurs et les prix des stops
modifiés sont retrouvés sur les archives avec les entrées observées ; ce n'est
**pas** un rejeu autonome. Les conditions de pose et de modification, le cycle
de vie complet, la limite de marge en présence de positions, la priorité,
les retcodes manquants et une validation indépendante restent ouverts. Pas de
preuve de parité contre le preset entier à ce stade.
