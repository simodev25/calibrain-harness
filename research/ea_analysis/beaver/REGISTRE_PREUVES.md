# Gold Beaver : carte des règles démontrées et des règles encore inconnues

> **Complément depuis cet audit :** [règles des branches au marché, contrôle septembre–octobre](BRANCHES_MARCHE_TRANSFERT.md). La première approche de l'extrême journalier et le premier passage d'un pivot projeté expliquent bien mieux 962 et 963 que les cassures M1 génériques. Le filtre calendaire et les paramètres de gestion restent exploratoires ; les scores du portefeuille stop ci-dessous sont inchangés.

**Périmètre :** Mode 38 (Combo Scalper), GOLD.pro M15, 3–30 novembre et 1er–4 décembre 2026. L'historique d'octobre initialise les indicateurs seulement. Pas de nouveau lancement MT5, aucun accès compte, aucun déploiement ni accès au binaire. Les deux périodes ont déjà été étudiées : décembre est un transfert chronologique, pas un test aveugle.

**Portée de la bande de cotations :** le rejeu reconstruit le mode `1 minute OHLC` du testeur. Le générateur synthétique utilise la clôture M1 pour choisir l'ordre de ses extrêmes. Les modèles de décision reçoivent ensuite les cotations dans cet ordre, sans lire leur futur ; cela ne fait pas de la reconstruction M1 un signal causal pour du trading réel. Par exemple inverser le chemin synthétique réduit à zéro les 12 puis 2 cassures locales retrouvées pour 962. La fidélité sur des cotations réelles horodatées n'a pas été testée.

**Rectificatif :** « 70 % compris », « 3 branches sur 12 à 100 % » et « un seul filtre manquant » ne sont pas défendables. Les 12 magics observés sont ceux des **positions ouvertes par stop** ; le Mode 38 ouvre aussi des positions au marché (magics `909`, `962`, `963`). Un rapprochement de niveau, une règle validée après un refus ou un rejeu à partir des vrais fills sont des preuves différentes. Ne pas les additionner en un taux de compréhension.

## Points mesurés

| Maillon | Observation établie sur le corpus | Non établi |
|---|---|---|
| Prix des pivots 945–953 | Coefficients propres à la signature dans cette fourchette de prix ; test de compatibilité, sous ancre identifiée a posteriori, 70/74 exacts en novembre et 8/9 en décembre ; à ±5 c, 74/74 et 9/9 | Formule unique et choix du pivot au moment de l'action |
| Création des demandes pivot | Bande et revue propres aux branches reproduisent les réessais tarifés après refus ; fenêtre affinée + filtre sur la bougie en cours retrouvent 69/74 poses de novembre | La même règle émet 687 propositions (618 sans pose correspondante), et en décembre 216 pour 8 accords : les conditions nécessaires ne suffisent pas |
| Suivi de 989 | Depuis le fill natif, modèle 3 USD à l'entrée puis 0,80 USD depuis l'extrême favorable, pas 0,30 USD, clôture au marché si le stop candidat est déjà dépassé : 37/37 sorties et 49/49 modifications exactes. 0,80 USD confirmé sur 21/21 modifications **post-fill** | L'étendue de mémoire (depuis le fill / deux derniers ticks / M1 courante) et l'exception autour de 00 h ne sont pas départagées ; la pose du premier ordre n'est pas reproduite |
| Suivi de 987/988 | Distance de suivi variable par séance : 0,56–1,60 USD en novembre. 1 % du range de la dernière séance cotée donne une bonne approximation, pas la formule. Avec seuil de 0,80 USD et distance connue a posteriori : 60/60 sorties et 90/90 modifications | Calcul causal exact de la distance. Le proxy, même avec activation 0,80 USD, ne fait que 28/47 puis 9/13 sorties exactes. Aucun cas ne distingue gel au fill et mise à jour quotidienne |
| Placement 3/10 | À l'heure native, extrême de 96 M15 terminées corrigé de 2 USD (`987`) ou de 1 USD (`988`, `989`) compatible avec 64/77 niveaux en novembre et 14/20 en décembre (échantillon de positions effectivement exécutées) | Âge exact de la fenêtre, sélection et état du carnet de chaque magic ; les poses à `01:02` et celles du 4 décembre à `16:00:20` contredisent un calendrier strict à l'ouverture M5 |
| Taille et marge | [Audit des réservations et retraits](LOGIQUE_DECISION.md) conditionné aux demandes et à l'état antérieur : lot calculé sur solde sous `11.6` ; admission au maximum des deux besoins directionnels ; retrait périodique au seuil compatible avec 95 % de marge libre | Ne pas confondre seuil de retrait et budget d'admission. Priorité entre plusieurs nouvelles requêtes simultanées pas encore validée en autonomie |
| Branche marché 962 | À toutes les 14 entrées exécutées, SL à 4 USD et TP à 51 USD du **bid pour l'achat / ask pour la vente**, et non du prix de fill. Cassure 24 M1 + saut de ≥1,50 USD retrouve tous les 17 + 4 horaires explicitement tarifés (union des deux contextes), mais sur 3 850 + 873 occasions ; ancien rejeu de sortie 12/12 puis 2/2 | Déclencheur exact, la cassure simple ne suffit pas |
| Branche marché 963 | 8 entrées, toutes à `:00`, aucun TP, SL variable ; toutes les 8 sorties au marché. Plusieurs stops sont ramenés à une distance de 15,05 USD. Grand corps M1 + range retrouve 4/7 puis 1/1 sur 29 puis 6 occasions | Règle d'ouverture, calcul du premier stop, déclencheur de sortie marché |
| Magic 909 | Un micro-lot marché observé au démarrage de chacun des deux runs | On ne lui attribue ni intention cachée ni stratégie générale |

## Pourquoi l'écart de quelques centimes compte

- **Pivot 945, 5 novembre à 01:19:40.** L'achat à 4 080,26 USD est compatible avec l'ancre H1 du **28 octobre à 21:00**, 4 082,82 USD. Elle a 116 H1 closes après sa barre au moment de la pose et la limite arbitraire de 96 l'écartait. La variante à 128 retrouve les deux poses locales de ce niveau ; 192 n'apporte rien de plus sur l'échantillon. Le test prouve que notre couverture à 96 était insuffisante, pas que l'EA utilise 128.
- **Deux ventes `1,80/16`.** En novembre, les niveaux jumeaux associés avec certitude à `950` et `953` une fois exécutés sont compatibles avec deux coefficients : environ 639 et 635 ppm. Les intervalles compatibles avec les positions confirmées sont séparés. Avec une seule signature et un coefficient unique, on écrase à tort plusieurs ordres distincts ; les ordres non exécutés restent non attribués.
- **987/988, 19 novembre à 16:29:59.** Natif : recul autorisé de 1,43 USD, modification au niveau 3 687,21. Le proxy D1 arrondit à 1,38 USD : il prédit à tort une sortie marché, puisque le prix est déjà repassé au-delà du stop plus serré. Cela ne se répare pas en ajustant le P&L.
- **Décembre, achat 2,00/15.** Le 3 à 10:57:40, ancre 3 704,49 et niveau natif 3 702,64 ; le coefficient affiné sur novembre donne 3 702,63. Les sources observables ne départagent pas tous les modes d'arrondi ou des sous-paramètres proches.

## Fenêtres 3/10 : retrouver une ancre n'explique pas sa sélection

À l'instant natif, sur les seuls ordres exécutés, l'extrême des **12 H1 closes** avec l'offset prévu colle à **73/77** niveaux en novembre et **15/20** en décembre. Comme plusieurs fenêtres partagent souvent le même extrême, ni ce score ni l'union 12/24/48 H1 (**76/77 et 19/20**) n'identifient la fenêtre native. Exemple : le 4 décembre à 16:00:20, les trois achats se réfèrent au sommet 3 778,05 USD de la veille, absent des fenêtres 12 et 24 H1 à cet instant mais compatible avec 48 H1. Le sélecteur n'a pas le droit de choisir sa fenêtre à partir de la pose observée.

Sans lui donner le prix ni l'heure native, le témoin `24/24/24 H1` avec carnet simplifié retrouve **39/222** poses à la seconde en novembre sur 534 propositions, puis 9/56 sur 85. `24/24/12 H1` retrouve **48/222 sur 588**, puis **11/56 sur 101** ; donner 12 H1 aux trois n'aide pas davantage. Autoriser un premier tick retardé de la M5 ne change pas les résultats testés : à 16:00:20, ce n'est pas simplement le premier tick synthétique de la minute. Proposer le bon extrême au mauvais moment ou ne pas disposer du bon état de carnet reste une erreur de comportement, pas une erreur d'arrondi.

## Arbitrages de recherche

Deux questions : reproduire une **transition** à partir d'un état donné ; produire la **suite d'états** uniquement depuis l'historique du marché. Hypothèses mises en défaut ou comparées : coefficient unique vs split par magic, arrondi de la distance vs prix final, fenêtre trop courte, dernier pivot vs plus proche du cours exécutable, pivot le plus distant admissible, actualisation seulement à la barre de revue, pivot déjà cassé dans la barre ouverte, blocage de réactivation après touche, mémoire d'un tick vs d'une minute vs de la vie de la position, déclenchement à seuil fixe vs seuil de suivi, distance basée sur la pose vs le fill, filtre nocturne au fill vs veille temporelle, SL serveur vs candidat virtuel. Les premiers refus volumétriques chiffrés servent d'instrument pour dissocier signal et disponibilité de marge ; ils ne deviennent pas des entrées de labels en production.

Priorité : intervalle de coefficient à partir de l'arrondi (faisable et réversible, corrige des centimes), élargissement et intégrité intrabar (explique des cas et garde les faux positifs visibles), gestion du stop par phases (isole une branche avec un critère strict). Le succès sur le seul échantillon ne prouve pas l'identité du code. Pour identifier les hypothèses encore équivalentes, il faut des cas qui les départagent : par exemple un stop qui évolue après minuit, ou une modification quand les deux derniers ticks et l'extrême global diffèrent. Les hypothèses contradictoires ne sont pas résolues par un pourcentage agrégé.

## Remettre les branches ensemble : effet des retraits de marge

L'ancien clone autonome stop n'incluait pas les retraits. On ajoute **seulement** ce contrôle et on conserve les critères précédents. Une correspondance des fills ne couvre ni le volume ni les sorties. Aucun ticket natif pendant le calcul.

| | Novembre sans / avec retrait | Décembre sans / avec retrait |
|---|---:|---:|
| Poses exactes (minute + bracket + prix + sens) | 48 / **112** sur 296 | 13 / **20** sur 65 |
| Nombre de poses prédites | 414 / 817 | 102 / 125 |
| Fills exacts (seconde + prix + sens) | 62 / **77** sur 116 | 18 / **19** sur 29 |
| Nombre de fills prédits | 132 / 156 | 39 / 39 |
| Retraits de marge exacts au même instant (signature + prix + sens) | 0 / **51** sur 131 | 0 / **7** sur 17 |
| Nombre de retraits prédits | 0 / 186 | 0 / 23 |

La règle de retrait modifie le comportement des autres branches, même quand le générateur reste inchangé. Le score de pose gagne en rappel mais émet encore plus de demandes surnuméraires. Le résultat à 77/116 vient du modèle stop (sans stratégie marché) ; ne pas l'appeler « 66 % de logique comprise ».

Reproduction locale (`.venv/bin/python -B -m research.ea_analysis.beaver.<module> --verify`) : [`pivot_coefficients`](results_pivot_coefficients_rounded.json), [`pivot_coverage`](results_pivot_coverage_rounded.json), [`follow_310`](results_follow_310_activation.json), [`anchor_310`](results_anchor_310.json), [`market_branches`](results_market_branches.json), [`sweep_assembly`](results_sweep_assembly_final.json). Protocoles : [coefficients](COEFFICIENTS_PROTOCOLE.md), [couverture](COUVERTURE_PIVOTS_PROTOCOLE.md), [suivi](SUIVI_3_10_PROTOCOLE.md), [activation](SUIVI_ACTIVATION_PROTOCOLE.md), [ancres 3/10](ANCRE_3_10_PROTOCOLE.md), [marché](MARCHE_PROTOCOLE.md), [assemblage](ASSEMBLAGE_MARGE_PROTOCOLE.md).
