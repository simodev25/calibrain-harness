# USDJPYForward : Tokyo Nikkei v0.1 filtre dollar en EA de graphique

## Intention

Donner au robot **USDJPYForward**, déjà inscrit dans la liste du démo
(`magic 2026122401`, `USDJPY.pro`), un EA qui applique **exactement** la
recherche figée Tokyo Nikkei v0.1 + filtre dollar, sous le **garde partagé
v3** des 2 %.

## Ce qui existe déjà

- Règles figées et testées : `mql5/releases/TokyoNikkei-v0.1-filtre-dollar/`
  (`TokyoNikkeiResidualLab.mq5`, `TokyoResidual.mqh`, `ResidualGate.mqh`,
  `JapanHolidays.mqh`). Résultat de référence : **62 trades, +432,93 USD,
  PF 2,38, DD 1,30 %** sur 24/12/2025 → 22/12/2026.
- Garde v3 activé en démo : `SharedStopBudgetV3.mqh`, magic et symbole déjà
  dans la liste, journal et marqueur v3 en service.
- Modèle d'EA de graphique avec garde : les trois Forward.

## Règles reprises sans modification

- **Fenêtre** : 09:15 → 09:30 Tokyo (serveur = Varsovie, décalage 7 h l'été,
  8 h l'hiver), jours de semaine, hors 1–3 janvier, 31 décembre et jours
  fériés du Cabinet (`JapanHolidays.mqh`).
- **Signal** : hausse/baisse d'USD/JPY (milieu au départ, dernier milieu
  avant la borne) **et** 15 bougies `JP225.pro` M1 closes de la fenêtre,
  **même sens** exigé.
- **Filtre dollar** : dernier tick EUR/USD et GBP/USD strictement avant
  chaque borne, retard ≤ 5 s, écart EUR/GBP ≤ 2 s ; résidu
  `log(USDJPY₁/USDJPY₀) + (log(EURUSD₁/EURUSD₀) + log(GBPUSD₁/GBPUSD₀))/2`
  de même signe que le signal. Sinon abstention.
- **Entrée** : premier tick entre 09:30:01 et 09:30:05 Tokyo, un ordre au
  plus par jour bancaire japonais.
- **Sortie** : stop **20 pips**, **aucun TP**, sortie au premier tick
  **15 minutes** après l'exécution réelle.
- **Taille** : risque nominal demandé **0,50 %** de l'équité au stop, lots
  arrondis vers le bas, notionnel ≤ 10×. Le **garde v3 plafonne** ce
  montant à la part du robot ; l'EA ne dépasse jamais sa propre demande.

## Approches

- **Retenue : nouvel EA de graphique** `USDJPYForward.mq5` reprenant le
  fichier de règles du laboratoire, avec le garde v3 autour de l'envoi.
  Les fichiers de recherche publiés restent **intacts**.
- Écartée : transformer le binaire de laboratoire en EA de graphique. Il
  refuse l'exécution hors Testeur et n'a pas de garde ; le modifier ferait
  perdre la référence de parité publiée.

## Non-objectifs

- Aucun changement des règles, de l'heure, du stop, de la durée ni du filtre.
- Aucune annonce économique, aucune stratégie de sortie supplémentaire.
- **Pas de mise en service** dans ce chantier : la construction et la
  qualification sont livrées, l'attachement à un graphique du démo est une
  étape séparée, sur accord explicite. Tokyo n'est pas encore validé sur
  des séances nouvelles.

## Qualification exigée

- Tests C++ des règles partagées : `TRAligned`, `TRResidual`, `Signal`,
  ancres Tokyo (hiver/été, fériés, 1–3 janvier, 31 décembre).
- Compilation en laboratoire isolé : **0 erreur, 0 avertissement**.
- **Parité Testeur** : garde désactivé, fenêtre annuelle publiée, deals
  identiques à `TRYear_zh97i5x3_residu.htm` (**62 trades**).
- Testeur avec le garde **activé** et une allocation v3 à quatre robots :
  vérifier que le risque admis ne dépasse pas la part et que les stops et
  sorties fonctionnent sans le garde.
- Suite complète du dépôt.

## Laissé au constructeur

Découpage des fichiers, nom des tests, messages de journal.
