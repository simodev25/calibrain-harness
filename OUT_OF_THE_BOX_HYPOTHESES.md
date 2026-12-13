# Vingt hypothèses Forex : que peut-on encore apprendre après les échecs de Jev ?

**Priorité : mesurer d'abord ce que coûtent un stop franchi entre deux cotations (A1) et une fenêtre sans issue observable (A2).** Ces deux expériences peuvent invalider un résultat de replay avant qu'on dépense du temps à chercher un signal. Côté décision, **A4** pose la question la mieux étayée : sur USD/CAD, le réflexe reconnaît-il un danger ou suffit-il de sortir plus tôt ? **C1** est le premier essai proposé sur les prévisions : utiliser le désaccord pour refuser une décision, sans demander au modèle de choisir le sens.

Note de recherche du 6 décembre 2026. Les chiffres de la section suivante sont **observés** dans les rapports du dépôt ; tous les seuils des vingt fiches sont **proposés avant expérience**, pas des résultats ni des rendements attendus. Les articles cités justifient un mécanisme ou une méthode ; aucun ne valide son transfert chez ce courtier.

## Points de départ vérifiables

| Repère | Constat local | Ce qu'une nouvelle idée doit expliquer ou battre |
|---|---|---|
| [F1 — audit des entrées et des refus](docs/recherche/2026-12-05-audit-hebdomadaire-jev.md) | 46 entrées Explore toutes familles, dont 15 Forex ; −168,53 € au total, **−3,40 € sur le Forex**. Meilleure EV estimée négative dans 44/46 ; poids Jev TP/SL nul dans 38/46. Sur le stop EUR/USD nº 12061, saut d'Ask en 157 ms et exécution 8,2 pips au-delà du stop. | Séparer coût, signal et sélection des ordres. Un seul saut documenté ne décrit pas une loi de glissement. |
| [F2 — modèle local à 15 min](docs/recherche/2026-12-06-forex-local-15m.md) ; [ajout M1](docs/recherche/2026-12-06-forex-local-m1-direction.md) ; [ajout Jev](docs/recherche/2026-12-06-forex-local-jev-15m.md) | 1 300 cas notés sur 1 440 ; 899 avec deux sens non positifs. AUC mouvement 0,573 ; AUC du sens conditionnel 0,502. Zéro entrée au seuil gelé. Sur 38 directions du pilote hybride, Brier Jev 0,26070 contre 0,25316 par heure. | Une amélioration sur « aucun mouvement exploitable » ne désigne pas un côté. Une absence de cotation n'est pas la classe « aucun ». |
| [F3 — inter-marchés](docs/recherche/2026-12-05-jev-eurusd-intermarches.md) ; [confirmation USD/CAD](docs/recherche/2026-12-06-jev-usdcad-direction-confirmation.md) | Corrélation simultanée EUR/USD–USD/CHF −0,811, décalée d'une heure +0,024. Gain Brier de l'ajout USD/CAD sur Jev : +0,00605 au pilote (42), puis +0,00068 sur 120, IC [−0,00434 ; +0,00544]. | Ni un dollar commun ni une paire qui reconstitue algébriquement la cible ne constitue une avance temporelle. |
| [F4 — barrières et miroir](docs/recherche/2026-12-05-jev-eurusd-prediction.md) ; [erreurs par famille](docs/recherche/2026-12-05-erreurs-jev-par-famille.md) | 61,40 % de « ni TP ni SL » observés sur 114 scénarios corrélés, contre 48,04 % prédits par Jev. Projection de cohérence : Brier 0,606302 → 0,606167, historique 0,553109. Sur l'audit M15 multi-actifs, 251 issues notées sur 436 fenêtres disjointes par symbole. | Rendre deux probabilités cohérentes ne dit pas **quand** une barrière sera touchée. Les manquants comptent. |
| [F5 — réflexe USD/CAD et sélections de confiance](docs/recherche/2026-12-06-priorites-apres-tests-jev.md) ; [sorties à trois signaux](docs/recherche/2026-12-06-forex-flytrader-trois-signaux.md) | Gains du **seuil direct** de +0,0814 / +0,0983 / +0,0677 R par entrée sur trois blocs USD/CAD déjà consultés ; une seule borne basse positive et trois soldes négatifs. Sur quatre paires, le circuit à trois signaux change 12 sorties sur 215 face au circuit danger seul. Le quart des Jev les plus affirmés perd contre le témoin sur les mêmes cas dans quatre lots. | Comparer au raccourcissement mécanique de l'exposition. Une conviction forte, un comportement rare ou un stop évité ne vaut pas gain net. |
| [F6 — câblage](docs/recherche/2026-12-06-forex-flywire-v2.md) ; [récompense](docs/recherche/2026-12-06-forex-flytrader-recompense.md) ; [réplication Laya](docs/superpowers/plans/2026-12-05-laya-eurusd-replication.md) | FlyWire perd contre le graphe mélangé de 0,00017 Brier ; aucune des quatre paires ne valide la récompense. Laya entraîné bat l'historique sur seulement quatre fenêtres dans le lot M1 ancien, pas sur le lot M5 de 35. | Une analogie ou un entraînement plus sophistiqué doit battre une ablation de même capacité ; ne pas inverser après coup le classement d'une paire perdante. |
| [F7 — cassures à Londres](docs/recherche/2026-12-06-jev-londres-replay-exploratoire.md) ; [préflight v2](docs/recherche/2026-12-06-jev-eurusd-cassures-londres-v2.md) | +0,00138 Brier contre fréquence sur 72 cassures ; le seuil était +0,005. Un lot différent, à 34 cassures sur 36 requises, n'a pas permis de noter le modèle. | Distinguer résultat négatif et expérience trop petite. Ne pas entamer la [réservation v3 Londres](docs/superpowers/specs/2026-12-06-jev-eurusd-cassures-londres-v3-design.md), du 7 décembre 2026 au 6 juin 2027. |

## Comment lire les expériences

- **Trois décisions différentes.** Une meilleure probabilité se juge sur les mêmes issues (Brier, perte logarithmique ou perte quantile). Une protection se juge contre la même entrée et les mêmes contraintes, en incluant ses occasions manquées. Une stratégie doit aussi battre le **zéro de la non-participation**. Un net moins négatif reste une réduction de pertes.
- **Cohortes.** Les archives existantes servent à estimer une variance, éprouver une reconstruction ou faire une découverte, jamais à renommer une découverte « confirmation ». Avant de lire des issues externes : geler symbole, fuseau, première/dernière date, unités, code prévu, règle de décision, comparateurs et un seul critère primaire par fiche. Exclure les cohortes réservées par un autre protocole. Purger les labels qui mûrissent après une frontière ; estimer quantiles, saisonnalité et paramètres sur le seul passé. Aucune permutation aléatoire de lignes entre entraînement et test.
- **Incertitude et arrêt.** À défaut de précision contraire : ≥12 semaines inédites, fenêtres disjointes par instrument, dépendances entre paires conservées dans le même bloc de dates. Dimensionner sur les blocs de développement pour 80 % de puissance au gain minimal de la fiche ; les minima de cas ne garantissent pas cette puissance. Estimer des écarts appariés, avec rééchantillonnage de semaines contiguës (ou des années pour R3). Toute « validation » exige **tous** les seuils listés et une borne inférieure unilatérale à 95 % positive pour le gain primaire. Corriger par Holm à 5 % les revendications primaires de la campagne parmi les 20 ID préinscrits (ID non testé : p=1) ; si plusieurs témoins doivent tous être battus, utiliser le moins favorable. Les placebos et les critères secondaires peuvent opposer un veto, pas sauver un échec primaire. Si un seuil manque : ne pas retenir pour l'usage proposé ; si la borne supérieure est sous le gain utile : rejeter un effet utile de cette taille. Couverture ou puissance insuffisante : **indéterminé**, aucune prolongation opportuniste.
- **Exécution.** Univers de départ : EUR/USD pour les prévisions, USD/CAD pour les sorties, sauf mention. `pb` = point de base (0,01 %) ; `R` = distance au stop initial de l'entrée. Utiliser Last uniquement pour les signaux définis sur Last. Pour les soldes simulés : achat Ask→Bid, vente Bid→Ask, cotation suivante après le délai prévu, frais/commissions/swap documentés, spread déjà payé par le choix des côtés. Reprendre les [conventions de replay de la cohorte](docs/superpowers/plans/2026-12-06-forex-reflexe-simple-multipaires.md) : pour les sorties à barrières, 2 pb à l'entrée, 5 au stop, 2 à la sortie anticipée/échéance, objectif au niveau si atteint côté exécutable ; pour +15 min, 2 pb à chaque exécution. Tester en plus **+1 pb par exécution au marché** et une latence additionnelle de 1 s ; ne pas ajouter au glissement observé dans les deals une seconde hypothèse de glissement. Publier le coût additionnel qui annule le net. Comparer les bras par **occasion éligible** (refus voulu = 0), par opération et par semaine ; chemin inconnu ≠ abstention. Une stratégie qui exige un net positif doit le conserver sous stress, avec au moins 40 opérations distinctes. Une cotation n'est pas un fill garanti.
- **Données de départ.** Le [journal de la semaine](data/analyses/2026-12-05-jev-semaine/) contient décisions, dossiers, refus et deals ; le [lot local à 15 min](data/analyses/2026-12-06-forex-local-15m/) contient partitions et probabilités ; le [lot de sorties à quatre paires](data/analyses/2026-12-06-forex-flytrader-trois-signaux/) contient `panel.json`, `excluded.json`, `quotes.jsonl.gz` et `scored.json`. Ce sont des points de départ, pas une promesse de couverture au-delà des fenêtres exportées. Les apports externes indispensables sont signalés dans les fiches.

## I. Améliorations : fiabiliser la mesure et les décisions existantes

### A1 — Prévoir le dépassement du stop, pas seulement sa touche

**Principe et source.** Une même distance au stop n'expose pas au même coût si la prochaine cotation arrive loin du niveau. [Koenker & Bassett, *Regression Quantiles*](https://doi.org/10.2307/1913643) donne une façon de prévoir la queue de cette distribution. Le saut de [F1] motive la cible, pas sa fréquence.

**Données et algorithme.** Pour chaque premier franchissement USD/CAD d'un stop gelé, prendre en pb le dépassement adverse entre stop et première cotation de liquidation ; séparer ensuite cotation→deal si un deal existe. Émettre à chaque mise à jour une prévision conditionnelle : « si la prochaine cotation franchit le stop, quel sera le quantile 90 % du dépassement ? ». Entrées : spread, intervalle entre les deux dernières cotations et dispersion des dix derniers changements. Noter la prévision précédant le franchissement, sans accès à la durée du prochain silence. Témoin : quantile historique par session à même information temporelle.

**Potentiel, coût, risque.** Fort pour le budget de perte ; complexité moyenne. Le dépassement coté n'inclut pas le délai du courtier ; tester les deux erreurs séparément. **Test :** ≥200 franchissements disjoints, dont ≥20 dans le décile supérieur attendu. Valider une baisse ≥10 % de la perte quantile à 0,90 et une couverture de 85–95 %. Rejeter l'usage de ce modèle si la baisse est <10 % ou si la couverture sort de la bande ; sans deals appariés, aucune conclusion sur le coût des fills.

### A2 — Combien d'issues manquantes suffisent à renverser un classement ?

**Principe et source.** L'absence de cotation peut sélectionner les heures où deux modèles divergent le plus. [Manski, *Nonparametric Bounds on Treatment Effects*](https://ideas.repec.org/a/aea/aecrev/v80y1990i2p319-23.html) motive des bornes sans supposer que les trous sont aléatoires. [F2] et [F4] n'ont pas la même couverture.

**Données et algorithme.** À +15 min, comparer arbres gelés et fréquence horaire sur **tous les créneaux où les deux prévisions existaient à `t`**. Pour chaque issue manquante, calculer les trois écarts possibles de Brier sur **la même classe** (achat, vente, aucun). Insérer le minimum puis le maximum de cet écart dans la somme ; diviser par le nombre de créneaux prévus. Publier séparément les créneaux sans prévision et la fraction minimale d'inconnus défavorables qui annulerait le gain. Aucun prix imputé.

**[A2 exécuté sur les archives à 15 min](research/global_audit/missingness/RESULTS.md).** Les deux prévisions sont reconstructibles pour les 111 cas sans fill. Contre l'heure, leur pire écart moyen possible (−0,081240) n'atteint pas le point de bascule (−0,103396) : sur les 1 411 fenêtres prévisibles, le gain reste entre **+0,001743 et +0,013682**. Le signe tient sur ce lot, mais le plancher de +0,002 n'est pas garanti ; face à la fréquence globale, même le signe est indéterminé. Les 29 créneaux sans spread causal sont distincts. Diagnostic de robustesse d'un score, pas preuve de trading ni confirmation sur une nouvelle période.

**Potentiel, coût, risque.** Fort, peu coûteux ; peut empêcher une fausse promotion sans ajouter de signal. Ne borne pas le P&L non borné. **Test :** ≥500 créneaux prévus ; valider le classement robuste si même l'extrémité inférieure du gain est ≥0,002 Brier, avec incertitude par blocs sur cette extrémité. Si l'intervalle d'identification contient zéro, rejeter la revendication de robustesse sur tous les créneaux ; si son maximum est ≤0, rejeter la supériorité elle-même.

### A3 — La durée avant la touche comme prévision concurrente TP/SL

**Principe et source.** Une probabilité à l'échéance confond deux risques qui s'excluent au premier contact. Un stop peut dominer les premières minutes et l'objectif les dernières. [Putter, Fiocco & Geskus, *Competing risks and multi-state models*](https://doi.org/10.1002/sim.2712). [F4] ajustait la masse « aucun », pas la courbe des premières touches.

**Données et algorithme.** Entrées et barrières EUR/USD figées à 4 h ; dater les premiers contacts sur Bid/Ask, long et short appariés. Par tranche M15 et conditionnellement à la survie, régression multinomiale régularisée (TP, SL, rien) sur temps écoulé, distance initiale/volatilité et session connue au départ. Multiplier les probabilités de survie successives pour reconstruire les trois masses à 1, 2 et 4 h. Chemins interrompus : inconnus, bornes comme A2 ; ne pas les déclarer survivants.

**Potentiel, coût, risque.** Moyen : meilleures probabilités pour choisir une échéance ; complexité moyenne, contacts rares. **Test :** ≥300 entrées, ≥40 premiers TP et ≥40 premiers SL ; Brier moyen des trois horizons meilleur de ≥0,005 contre fréquence par horizon **et** contre le même modèle à risque constant dans le temps. Si le témoin constant égale le modèle au seuil utile, abandonner l'effet de durée. Pas de conclusion sur un prix d'exécution à partir de ce score.

### A4 — Le réflexe USD/CAD bat-il une minuterie aussi impatiente ?

**Principe et source.** Couper des positions d'une entrée globalement perdante peut aider sans détecter le danger. [Lu, *Propensity score matching with time-dependent covariates*](https://pubmed.ncbi.nlm.nih.gov/16135023/) motive le choix du témoin **parmi les positions encore ouvertes**. [F5] bat parfois « tenir », pas ce placebo.

**Données et algorithme.** Hors du lot de confirmation déjà proposé pour le seuil direct : entrées justifiées indépendamment du réflexe, même risque/barrières. Sur développement, mesurer le taux de sortie du seuil direct par âge M15 et session parmi les survivantes. Geler cette table ; sur le test, minuterie aléatoire tirée à ce taux sans lire le danger (moyenne de 100 graines préfixées, une position reste une observation). Trois journaux : tenir, minuterie, seuil direct inchangé. Mesurer aussi le gain perdu par les sorties suivies d'un TP dans le bras tenir.

**Potentiel, coût, risque.** Fort pour attribuer une protection ; complexité faible. Une différence de durée résiduelle peut encore expliquer l'écart. **Test :** ≥100 entrées appariées, ≥30 sorties directes, taux de sortie proches à ±5 points et durées moyennes proches à ±1 barre entre minuterie et réflexe. Valider seulement si le direct gagne ≥0,03 R/entrée contre la minuterie **et** contre tenir, avec gains restant positifs sous stress. Si les durées ne sont pas comparables : indéterminé ; si la minuterie fait aussi bien au seuil utile : abandonner l'hypothèse de détection spécifique.

### A5 — Donner un prix à la dernière place disponible

**Principe et source.** Une entrée médiocre occupe une place au moment où un autre signal pourrait arriver. [Talluri & van Ryzin, *Bid-Price Controls for Network Revenue Management*](https://doi.org/10.1287/mnsc.44.11.1577) formalise ce coût d'opportunité. Dans [F1], 37 refus relevaient du maximum de positions et 18 du plafond de même sens ; les additionner comme des trades dus serait erroné.

**Données et algorithme.** Reconstituer tous les signaux admissibles, refus et horaires de libération ; isoler les motifs de capacité, conserver les autres contraintes. Estimer sur le passé le gain net auquel on renonce lorsqu'une place est occupée, selon la session et la durée : comparer deux replays dont l'un dispose d'une place de plus **uniquement dans l'estimation**. En évaluation, plafonds identiques : exiger que l'EV nette du candidat dépasse ce prix de réservation non négatif. Témoins : arrivée chronologique et EV positive simple.

**Potentiel, coût, risque.** Fort si la capacité est réellement contraignante ; complexité élevée. Les 74 signaux non exécutés n'ont pas de deals : replays contrefactuels, mêmes délais, tailles et cotations pour tous. **Test :** ≥100 décisions avec une dernière place, ≥40 changements d'admission ; gain ≥0,02 R par occasion de capacité contre les deux témoins, sur portefeuilles séquentiels, positif sous stress. Si places presque toujours libres ou chemins des refus non reconstructibles, usage indéterminé ; si net total ≤0, conclure au mieux à une économie de pertes.

## II. Combinaisons : deux informations doivent battre chacune leur témoin

### C1 — S'abstenir quand les prévisions divergent au-delà du bruit de répétition

**Principe et source.** L'accord peut être plus instructif sur le **coût d'une erreur** que la confiance individuelle. [Chow, *On optimum recognition error and reject tradeoff*](https://doi.org/10.1109/TIT.1970.1054406). [F5] a déjà invalidé le raccourci « Jev très sûr = bon cas » ; [F3] documente la variabilité d'un même dossier.

**Données et algorithme.** Dossiers Forex archivés avec probabilité historique et probabilité primaire Jev pour **la même direction et la même échéance**, spread, répétitions disponibles en développement. Calculer `D = |p_Jev − p_hist| / max(bruit_typique, 0,01)` ; bruit médian estimé par version/cadence sur renvois à l'identique. Geler le seuil du quintile supérieur de D et la direction du témoin historique ; le désaccord ne peut que refuser. Tester contre veto spread seul et veto confiance historique seule, seuils calibrés au même taux de refus, plus témoin sans veto. Utiliser les logs existants ; pas de répétition supplémentaire pour remplir un quota.

**Potentiel, coût, risque.** Moyen, complexité faible ; risque que le désaccord mesure seulement le spread ou l'heure. **Test :** ≥200 occasions, ≥40 désaccords, couverture des deux témoins sélectifs à ±3 points de celle du veto D. Valider si gain ≥0,20 pb net par occasion contre chaque témoin, positif sous stress. Rejeter si le spread explique l'avantage ; en l'absence d'un net absolu positif, parler seulement de refus moins coûteux.

### C2 — Météorologie : remettre les scénarios de prix et de spread dans le bon ordre

**Principe et source.** Tirer séparément un mauvais rendement et un spread large peut manquer leur coïncidence. Le [*Schaake shuffle* de Clark et al.](https://journals.ametsoc.org/view/journals/hydr/5/1/1525-7541_2004_005_0243_tssamf_2_0_co_2.xml) restaure l'ordre des rangs entre variables et échéances. [F4] corrigeait les probabilités après calcul, sans simuler cette dépendance.

**Données et algorithme.** EUR/USD, incréments du milieu et spread chaque minute pendant 60 min ; marges conditionnelles estimées par minute, session et volatilité antérieure. Former 50 scénarios de ces marges, réordonner leurs rangs selon 50 trajectoires anciennes de même session, entièrement connues à `t`. Reconstruire Bid/Ask et la probabilité qu'à une **frontière de minute** une liquidation dépasse −1 R avant 60 min ; ne pas assimiler cette cible à un stop entre deux minutes. Témoins : mêmes marges à rangs indépendants et rééchantillonnage des trajectoires historiques brutes.

**Potentiel, coût, risque.** Moyen pour la dépendance coût/perte ; complexité moyenne, bibliothèque d'analogues trop pauvre dans les queues. **Test :** ≥500 départs, ≥50 dépassements ; gain Brier ≥0,004 contre les deux témoins ; si l'avantage persiste autant après permutation des rangs du spread entre jours, rejeter l'explication par la coïncidence spread/perte (gain dû à cette coïncidence exigé ≥0,002).

### C3 — Réseau de devises : mesurer le risque commun des positions ouvertes

**Principe et source.** Quatre paires actives peuvent être un seul pari sur le dollar. [Jiang et al., *Statistical ranking and combinatorial Hodge theory*](https://doi.org/10.1007/s10107-010-0419-x) sépare une composante commune aux nœuds d'un résidu sur les arêtes. [F3] utilisait une paire pour en prévoir une autre ; ici la cible est **la perte conjointe d'un portefeuille**.

**Données et algorithme.** Panel synchronisé ≥6 paires, ≥5 devises, avec au moins un cycle ; exposition signée d'un panier fixe préannoncé. Sur rendements M15 clos, ajuster `r_ij = f_i − f_j + e_ij` avec somme des facteurs nulle et poids décroissants avec le spread. Estimer sur passé roulant la covariance des facteurs et la variance résiduelle pour prévoir le quantile 95 % de perte nette du panier sur l'heure suivante. Comparer à covariance empirique régularisée des paires et facteur USD seul. Un graphe déconnecté ou des cours périmés ne valent pas facteur nul.

**Potentiel, coût, risque.** Fort pour éviter la fausse diversification ; complexité moyenne. Les identités triangulaires peuvent produire un ajustement parfait sans rien prévoir. **Test :** ≥500 heures disjointes, ≥30 exceptions au quantile historique ; perte quantile réduite ≥8 % contre les deux témoins, taux d'exceptions 3–7 %. Rejeter si seul l'ajustement contemporain s'améliore. Pas d'arbitrage ni de signal directionnel revendiqué.

### C4 — Épidémiologie statistique : des épisodes de spread large arrivent-ils par vagues ?

**Principe et source.** Un choc isolé et une succession de chocs n'ont pas le même coût pendant les cinq minutes suivantes. La forme de renouvellement de [Cori et al.](https://doi.org/10.1093/aje/kwt133) inspire un indicateur de persistance ; les seuls événements ici sont des **élargissements de spread**. [F1] documente un saut, pas la persistance de tels épisodes.

**Données et algorithme.** EUR/USD, séries par minute ; début d'épisode = franchissement du 95e percentile historique de spread par session, après deux minutes sous le seuil. Sur les 30 dernières minutes, rapport entre nombre de débuts et nombre attendu d'après les débuts passés pondérés par un noyau de 1–5 minutes figé sur développement ; lisser vers le taux de base. Prévoir un nouveau début dans les cinq minutes. Comparer à saisonnalité + spread courant + nombre de débuts sur 30 min, sans leur ordre.

**Potentiel, coût, risque.** Moyen pour différer une exécution ; complexité faible. Un calendrier commun ou la persistance d'un même épisode peut simuler une propagation. **Test :** ≥100 débuts indépendants au sens de la règle, évaluation sur fenêtres de 5 min disjointes ; gain Brier ≥0,003 et hausse ≥5 points de précision parmi les 10 % d'alertes aux seuils de développement. Rejeter si l'ordre mélangé dans la même session conserve le gain à 0,001 près. Ce succès qualifierait une alerte de coût, pas un sens de trade.

### C5 — Théorie de l'information : l'ordre des mises à jour apporte-t-il des bits ?

**Principe et source.** Deux minutes peuvent finir au même prix, avec la même volatilité et le même nombre de ticks, mais à l'issue de séquences différentes. [Schreiber, *Measuring Information Transfer*](https://doi.org/10.1103/PhysRevLett.85.461) motive un gain de log-vraisemblance **conditionnel**. [F2] n'a pas trouvé de sens dans quatre variables M1 ; cette fiche prédit un mouvement **net possible**, pas sa direction.

**Données et algorithme.** Marquer les 32 dernières mises à jour Bid/Ask avant clôture M15 (hausse/baisse du milieu, spread qui s'élargit/se resserre, inchangé ; priorité de codage gelée). Logistique A : heure, mouvement passé, comptes des marques, spread ; B : mêmes entrées + fréquences des transitions de marques. Cible : l'un des deux côtés net positif à +15 min. Gain en bits/cas = moyenne hors échantillon de `log2[p_B(issue)/p_A(issue)]` ; c'est un gain de codage mesuré, pas une preuve de causalité.

**Potentiel, coût, risque.** Moyen, complexité moyenne ; l'ordre des ticks peut être propre au fournisseur. **Test :** ≥1 000 fenêtres, gain ≥0,005 bit/cas contre A et contre B entraîné sur séquences permutées à comptes identiques ; gain Brier >0 contre les arbres gelés de [F2]. Rejeter l'utilité incrémentale si le modèle de comptes suffit. Aucun label dérivé d'un faux flux d'ordres : ce sont des cotations, pas des transactions agressives.

## III. Pistes radicales : changer la question posée au marché

### R1 — Jeu contre un coût d'exécution défavorable

**Principe et source.** Plutôt que de parier sur le coût moyen, choisir un délai qui reste acceptable si les conditions se détériorent. [Nilim & El Ghaoui, contrôle robuste de processus de décision](https://doi.org/10.1287/opre.1050.0216). [F1] et [F5] montrent pourquoi une EV moyenne et un stop théorique peuvent être trompeurs.

**Données et algorithme.** Cohorte d'entrées de sens fixé indépendamment ; actions simulées : maintenant, dans 30 s, ou abstention (gain nul). États : session, spread et activité passés. Deux joueurs : la règle choisit l'action ; « nature » choisit une distribution des coûts parmi les distributions par semaine du développement et leurs mélanges convexes. Choisir l'action au meilleur **pire gain moyen** ; échéance de liquidation commune, même si l'entrée attend. Témoins : maximiser la moyenne des mêmes scénarios, agir maintenant, rester à plat.

**Potentiel, coût, risque.** Fort en valeur de décision, preuves faibles ; complexité moyenne. Un adversaire trop large rend « jamais agir » optimal. **Test :** ≥300 occasions ; participation ≥15 % et ≥40 opérations. Exiger ≥0,25 pb net/occasion de plus que les deux politiques actives, net absolu positif sous stress, et perte moyenne des 10 % pires semaines non aggravée. Si le seul gagnant est l'abstention permanente, rejeter la politique active : le diagnostic « rien à faire » reste utile.

### R2 — Inverser une cassure uniquement après sa réintégration observable

**Principe et source.** Une poussée de prix peut épuiser les ordres déclenchés au seuil ; la réintégration pourrait alors distinguer continuation et reflux. [Osler, *Stop-loss orders and price cascades in currency markets*](https://doi.org/10.1016/j.jimonfin.2004.12.002) étaye la possibilité d'une cascade, **pas** son inversion rentable. [F7] jugeait le Last à +60 min ; [F6] n'autorise pas à retourner un mauvais score après coup.

**Données et algorithme.** GBP/USD, première cassure diurne des 16 clôtures M15 antérieures ; **uniquement** si la clôture M15 suivante revient dans l'ancien intervalle. Au premier Bid/Ask admissible après cette deuxième clôture, simuler séparément sens inversé, sens initial et abstention ; liquidation à +30 min, mêmes tailles et délais pour les deux sens. Les signaux sans réintégration restent dans le dénominateur d'incidence. Pas de future excursion dans la définition d'entrée.

**Potentiel, coût, risque.** Fort si le reflux couvre deux côtés du spread ; complexité faible mais événements rares. **Test :** ≥120 réintégrations sur ≥24 semaines ; inversion > continuation de ≥0,5 pb/occasion de réintégration **et** net absolu >0 sous stress. Comparer aussi à une inversion de même heure sur jours sans cassure ; exiger un écart >0. Si les deux sens perdent, rejeter l'entrée même si l'inversion « gagne » la comparaison.

### R3 — Expérience naturelle : que change l'heure d'ouverture américaine ?

**Principe et source.** Pendant les semaines où Europe et États-Unis n'ont pas encore changé d'heure ensemble, l'ouverture des marchés américains se déplace sur l'horloge londonienne. Ce déplacement offre un test plus crédible qu'une corrélation simultanée [F3]. [Callaway & Sant'Anna, *Difference-in-Differences with multiple time periods*](https://doi.org/10.1016/j.jeconom.2020.12.001) motive la comparaison temporelle avec témoins et pré-tendances.

**Données et algorithme.** Historique externe pluriannuel Bid/Ask d'une même source (puis réplication courtier), calendrier de bourse NY, jours fériés et annonces datées. EUR/USD : comparer le spread médian de 13:30–13:45 Londres à celui de 14:30–14:45, mêmes jours de semaine ; estimer la variation de ce contraste entre semaines désynchronisées (ouverture NY à 13:30 Londres) et adjacentes synchronisées. Placebo : même contraste décalé deux heures avant. Stratifier printemps/automne, exclure jours fériés/annonces chevauchant un créneau selon règle préalable.

**Potentiel, coût, risque.** Moyen : identifier un créneau d'exécution, pas une hausse de l'euro ; coût élevé en historique. Calendrier, fixing et nouvelles restent des facteurs de confusion. **Test :** ≥16 épisodes de décalage sur ≥8 années ; réduction relative du spread du créneau qui reçoit l'ouverture ≥10 %, signe commun printemps/automne ; pré-tendance et placebo dans une bande d'équivalence de ±3 % (IC inclus). Sinon rejeter l'interprétation causale ; même un succès ne serait qu'un effet local sous hypothèse de tendances parallèles.

### R4 — Détecter les anomalies du relevé sans écarter les vrais chocs

**Principe et source.** Une minute mal archivée peut inventer une opportunité ; retirer toute minute extrême supprime aussi de vraies pertes. [Chandola, Banerjee & Kumar, *Anomaly Detection: A Survey*](https://doi.org/10.1145/1541880.1541882). [F1] fournit un saut documenté ; [F5] renvoie à une troncature à la jonction des blocs, corrigée sans modifier les fills. But strictement statistique : qualifier l'intégrité des archives.

**Données et algorithme.** Sur copies de blocs, calculer un score robuste par session sur répétitions, intervalles entre lignes et discordance entre agrégat **Last** des ticks `ALL` et barre native Last. Médianes et écarts absolus médians appris sur blocs reconcordants. Vérité terrain séparée : recoupement de deux exports indépendants et des barres ; banc de contrôle avec suppressions, doublons et arrondis horodatés artificiels. Témoin : règle « trou >60 s » ; conserver les sauts réels reconcordants comme négatifs difficiles.

**Potentiel, coût, risque.** Fort pour éviter des conclusions fausses ; complexité moyenne. Deux exports peuvent partager la même erreur amont. **Test :** ≥100 blocs altérés et ≥500 blocs témoins avec ≥30 vrais chocs corroborés. À ≤1 % de faux positifs, rappel ≥80 % et ≥20 points au-dessus du témoin ; ≤1 vrai choc signalé sur 30. Répliquer sur ≥20 défauts archivés confirmés (rappel ≥70 %) avant de généraliser au-delà du banc synthétique ; tout défaut sans recoupement reste indéterminé.

### R5 — Biologie computationnelle, analogie abstraite : adapter un seuil puis l'oublier

**Principe et source.** Un contrôleur à rétroaction peut répondre à un changement transitoire sans répéter indéfiniment la même alerte. Le principe abstrait d'adaptation de [Yi et al., *Robust perfect adaptation … through integral feedback control*](https://doi.org/10.1073/pnas.97.9.4649) suffit ici : aucun organisme, câblage ou paramètre biologique n'entre dans le modèle. [F6] donne une raison de préférer cette ablation minimale à un circuit complexe.

**Données et algorithme.** Sur spreads EUR/USD par minute, alerte de dégradation du coût à +5 min. Score initial : écart au spread habituel de la session. Après chaque observation mûre, ajuster lentement le seuil à partir de l'écart entre taux d'alertes récent et budget de 10 %, avec excursion plafonnée à un écart-type appris ; pas de mise à jour sur une issue future. Comparer à un quantile fixe et à un quantile glissant de même mémoire. Événement-cible fixe : coût coté à +5 min au-dessus du 90e percentile **de développement** pour la session.

**Potentiel, coût, risque.** Moyen pour limiter les alertes redondantes ; faible complexité, risque de s'habituer à une crise qui dure. **Test :** ≥100 épisodes cibles, charge d'alertes des trois bras à ±2 points ; précision supérieure de ≥5 points aux deux témoins et rappel des événements dans le pire décile de volatilité non inférieur de plus de 2 points. Si le quantile glissant fait aussi bien, rejeter l'intérêt du contrôleur.

## IV. Expériences : tester une méthode de recherche ou une source indépendante

### X1 — Évolution de règles courtes avec prix explicite de la sélection

**Principe et source.** Une règle symbolique peut isoler un contexte de coût sans accumuler des indicateurs. [Deb et al., NSGA-II](https://doi.org/10.1109/4235.996017) propose la recherche évolutionnaire multiobjectif ; [White, *A Reality Check for Data Snooping*](https://doi.org/10.1111/1468-0262.00152) explique pourquoi le gagnant d'une recherche n'est pas une preuve. Les poids et circuits de [F4] et [F6] n'ont pas franchi leurs témoins.

**Données et algorithme.** Sur EUR/USD +15 min, règles de profondeur ≤2, uniquement spread, volatilité passée, heure et fréquence de ticks ; chaque feuille estime la probabilité « aucun côté net positif ». Mutation/croisement, 80 évaluations totales, graines comprises. Objectifs : erreur hors pli chronologique et nombre de prédicats ; règle de choix gelée : plus petite règle à moins d'une erreur-type du meilleur Brier. Témoins : souche à un prédicat, arbres locaux et 80 règles tirées uniformément de la même grammaire.

**Potentiel, coût, risque.** Moyen, complexité élevée ; le hasard sait aussi produire une belle règle. **Test :** purger les frontières ; rejouer **toute** la recherche sur ≥999 décalages nuls par blocs des labels à saisonnalité appariée. Soustraire au gain interne le 95e percentile des meilleurs gains nuls (plancher zéro) ; si gain pénalisé ≤0, arrêt avant confirmation. Sinon un seul finaliste, ≥1 000 occasions neuves, gain Brier ≥0,003 face à chacun des témoins sur la cible binaire. Échec si le hasard à budget égal suffit, même en présence d'un arbre séduisant.

### X2 — Optimisation bayésienne du délai d'une entrée déjà justifiée

**Principe et source.** Si l'écartement puis la normalisation du spread sont lents, la bonne décision peut être « attendre » plutôt que changer de sens. [Snoek, Larochelle & Adams, *Practical Bayesian Optimization*](https://arxiv.org/abs/1206.2944) motive une exploration limitée et coûteuse ; [Cawley & Talbot](https://www.jmlr.org/papers/v11/cawley10a.html) motivent une validation extérieure au choix. [F1] et [F2] rendent crucial le coût d'un mouvement manqué.

**Données et algorithme.** Entrées USD/CAD prédéterminées, échéance commune. Attendre au plus `d ∈ [0,60] s` que le spread redescende sous le quantile de session `q ∈ [0,1; 0,9]`, sinon s'abstenir. Fonction objectif : gain net moyen par **occasion initiale**, pas économie de spread par entrée remplie ; inclure le mouvement pendant l'attente. Processus gaussien + amélioration espérée, 24 essais en tout dont 8 initiaux ; témoins : immédiat, délai fixe 30 s, recherche aléatoire de 24 essais dans le même rectangle.

**Potentiel, coût, risque.** Fort si un délai préserve le mouvement ; complexité moyenne, surface discontinue et risque de sélection. **Test :** utiliser gains en plis temporels internes ; soustraire le 95e percentile du meilleur gain obtenu en répétant l'optimisation sur ≥999 jeux nuls (blocs futurs permutés entre jours de même session et état initial, reconstruction identique). Une recette gelée seulement si le gain corrigé reste >0. Sur ≥300 occasions neuves : participation ≥30 %, avantage ≥0,25 pb/occasion face aux trois témoins, net positif sous stress. Rejeter la valeur de l'optimiseur si le tirage aléatoire à budget égal fait aussi bien au seuil utile.

### X3 — Systèmes distribués : l'avantage survit-il à l'heure réelle de réception ?

**Principe et source.** L'horodatage d'une cotation n'est pas nécessairement l'heure où toutes les sources étaient visibles ensemble. [Akidau et al., *The Dataflow Model*](https://doi.org/10.14778/2824032.2824076) distingue temps d'événement, temps de traitement et retard. [F3] et les problèmes de jonction dans [F5] rendent ce contrôle plus utile qu'une nouvelle corrélation.

**Données et algorithme.** Test autonome de qualité : prédire si le spread EUR/USD à +1 min dépassera son 90e percentile historique de session depuis les dernières mises à jour GBP/USD et USD/CHF, avec modèle et témoin EUR/USD seul figés. Rejouer (i) la jointure par heure source, (ii) celle utilisant seulement les messages **déjà reçus** à la décision, (iii) la même sous retard additionnel fixé au 95e percentile passé par flux. Exiger doubles horodatages source/réception, horloge locale commune et incertitude de synchronisation mesurée. L'archive MT5 `time_msc` seule ne suffit pas ; les retards artificiels seuls ne prouvent pas une fuite réelle.

**Potentiel, coût, risque.** Fort pour éliminer un faux signal ; coût élevé si la réception n'est pas archivée. **Test :** ≥1 000 minutes synchronisées et ≥100 événements, couverture conjointe ≥95 %. Un gain Brier ≥0,003 en (i) qui perd ≥75 % en (ii), avec baisse appariée positive, valide le diagnostic de dépendance à l'horloge. Pour retenir le signal, exiger au contraire ≥0,003 contre le témoin en (ii) **et** (iii). Si (i) est déjà nul, aucun avantage initial à expliquer ; si les temps de réception manquent, indéterminé.

### X4 — Fixing de 16 h : isoler un flux institutionnel de l'effet « heure »

**Principe et source.** Un besoin de couverture à heure fixe pourrait déplacer temporairement un prix. [Krohn, Mueller & Whelan, *Foreign Exchange Fixings and Returns around the Clock*](https://doi.org/10.1111/jofi.13306) documentent des retournements intrajournaliers et le rôle décisif des coûts. Événement et hypothèse différents de la cassure matinale de [F7] ; pas de prix du fixing supposé exécutable.

**Données et algorithme.** GBP/USD, jours ouvrés, calendrier `Europe/London`, cotations 15:30–17:05. Prédéclarer une seule jambe : acheter GBP contre USD **après** le fixing, première cotation admissible à 16:05, liquidation à 17:05. Comparer à la même heure avec sens opposé, à la même règle avancée de 90 min et à l'abstention ; distinguer en diagnostic fins de mois et autres jours, sans choisir le meilleur sous-groupe.

**Potentiel, coût, risque.** Moyen après coûts malgré une preuve externe sur l'effet brut ; simplicité élevée, risque de réplication inter-courtier. **Test :** ≥200 jours et ≥36 semaines ; avantage ≥0,5 pb/jour face à l'heure placebo et au sens opposé, net absolu >0 après stress. Si le milieu gagne et que Bid/Ask + coûts annulent la marge, rejeter l'usage de trading et publier le coût de rupture.

### X5 — Le prix d'une assurance en options prévoit-il la queue des pertes au comptant ?

**Principe et source.** Un prix d'assurance peut informer sur la demande de protection sans prédire le rendement moyen. [Malz, *A Simple and Reliable Way to Compute Option-Based Risk-Neutral Distributions*, section devises](https://www.newyorkfed.org/medialibrary/media/research/staff_reports/sr677.pdf). À la différence des niveaux spot corrélés de [F3], l'information vient d'un autre marché. Une probabilité sous prix de marché n'est pas une fréquence réelle.

**Données et algorithme.** Archive externe indispensable : options EUR/USD à une semaine, volatilité à la monnaie et écart d'IV call–put 25 delta (*risk reversal*), sens de cotation, heure initiale de disponibilité et conventions constantes ; prix spot au même instant. Une observation par semaine sans chevauchement. Régression quantile à 10 % du rendement spot à une semaine contre volatilité réalisée récente, puis ajout de l'IV à la monnaie, puis ajout du seul écart call–put. Comparer ce dernier modèle aux deux précédents ; n'utiliser ni révisions ni prix d'option non datés.

**Potentiel, coût, risque.** Fort pour asymétrie du risque ; coût élevé, prime d'assurance, maturité et conventions changeantes. **Test :** ≥250 semaines inédites après développement, couverture des options ≥90 %, baisse ≥8 % de perte quantile contre les deux témoins, fréquence des dépassements 7–13 %. Si seule l'IV à la monnaie aide, rejeter l'apport de l'asymétrie ; si la série datée n'est pas accessible, différer plutôt que fabriquer un substitut. Aucun achat d'option ni P&L déduit d'une validation du quantile.

## Classement : preuve disponible ≠ potentiel si l'hypothèse tient

**E** mesure l'appui **avant** ces expériences : 3 = constat local directement pertinent sur données datées ; 2 = mécanisme mesuré dans la littérature FX ou indice local indirect ; 1 = transfert de méthode/analogie. Même E3 ne signifie pas que le nouvel effet a été observé. **P** mesure la conséquence pratique d'un succès : 3 = peut changer une décision de portefeuille, d'exécution ou de confiance dans le replay ; 2 = amélioration ciblée de mesure/prévision ; 1 = diagnostic de portée étroite. Le rang de travail tient aussi compte des coûts et des données. Ordre dans chaque ligne = ordre de test proposé.

| Rang de travail | ID — E/P | Pourquoi dans cet ordre ? |
|---|---|---|
| 1–4 : à instruire en premier | **A1 3/3**, **A2 3/3**, **A4 3/3**, **C1 2/2** | A1 et A2 peuvent invalider les mesures utilisées ensuite. A4 possède déjà un effet candidat et un témoin décisif peu coûteux. C1 réemploie des probabilités existantes et risque peu de confondre abstention et direction si le spread reste le témoin. |
| 5–9 : replays ciblés | **A5 3/3**, **R4 3/3**, **A3 3/2**, **X4 2/2**, **C4 2/2** | A5 exige les chemins des refus ; R4 une vérité terrain sur défauts réels ; A3 suffisamment de premières touches. X4 dispose d'un mécanisme FX publié ; C4 d'un contrôle simple par désordre temporel. |
| 10–15 : étude conditionnelle | **C3 2/3**, **C2 1/2**, **R2 2/3**, **C5 1/2**, **X3 2/3**, **R3 1/2** | Préférer une cible de risque observable avant toute tentative de sens. X3 monte en priorité dès que les doubles horloges sont disponibles ; R3 attend plusieurs cycles de changement d'heure. |
| 16–20 : réserve | **R1 1/3**, **X5 2/3**, **R5 1/2**, **X2 1/3**, **X1 1/2** | Le jeu et le marché d'options pourraient changer la gestion du risque mais demandent des scénarios ou des données crédibles. Les optimisations arrivent en dernier : elles multiplient les manières de gagner par hasard. |

**Décision pratique.** Si le quantile A1 n'est pas mieux prévu que par la session, garder le coût simple. Si A2 ne permet pas de signer l'écart malgré le Brier favorable sur cas complets, publier la borne plutôt qu'un gagnant. Si la minuterie A4 reproduit le gain du réflexe, attribuer le résultat à la réduction d'exposition. Ces trois résultats négatifs éventuels auraient plus de valeur qu'un nouveau meilleur score obtenu sur une semaine déjà consultée.

[F1]: docs/recherche/2026-12-05-audit-hebdomadaire-jev.md
[F2]: docs/recherche/2026-12-06-forex-local-15m.md
[F3]: docs/recherche/2026-12-06-jev-usdcad-direction-confirmation.md
[F4]: docs/recherche/2026-12-05-jev-eurusd-prediction.md
[F5]: docs/recherche/2026-12-06-priorites-apres-tests-jev.md
[F6]: docs/recherche/2026-12-06-forex-flytrader-recompense.md
[F7]: docs/recherche/2026-12-06-jev-londres-replay-exploratoire.md
