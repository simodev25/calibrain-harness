# Entrées Jev de la semaine du 28 novembre au 4 décembre 2026 (UTC)

Audit du compte OANDA TMS **démo**, en EUR, le 5 décembre à 14:19 UTC. Période de décision et d'entrée du 28 novembre 00:00 inclus au 5 décembre 00:00 exclu. Sources : journal de l'application en lecture seule, deals et positions du même compte vérifié, étiquettes disponibles à l'heure du relevé. Aucun replay ni ordre simulé n'est mélangé aux résultats. Aucun nouvel appel Jev.

## Exhaustivité

- 5 484 décisions primaires Jev 1.14 sur 43 instruments, dont quatre analyses manuelles sans ordre. 5 484 appels miroir appariés et 274 répétitions sont des sondes, pas des entrées supplémentaires. Les sept questions et les données effectivement envoyées sont conservées dans l'export.
- 5 364 décisions `flat`, 62 signaux long, 58 short. Aucune direction retenue du 28 novembre au 2 décembre inclus. Le 3 : 75 signaux, 31 exécutions ; le 4 : 45 signaux, 15 exécutions.
- 74 signaux non exécutés : 37 maximum de positions, 18 plafond dans le même sens, 18 observation seule, 1 risque ouvert devenu inconnu pendant le dimensionnement. Chaque motif est rapproché d'un événement unique du même instrument et du même sens dans les 120 secondes suivant la décision. Ces plafonds font partie du système ; l'issue théorique n'est pas un gain ou une perte réalisés.
- 46 positions sur 22 instruments, toutes clôturées dans la semaine, rapprochées par identifiant courtier : sens, volumes, prix moyens d'entrée et de sortie, commission, frais, swap et P&L. Aucune autre entrée du robot identifiée par le magic number et le préfixe `cb:` ne reste sans rattachement.

## Argent et sélection

46 entrées Explore ; le mode strict était `flat` dans les 46 cas, aucune validation positive à l'entrée. 15 gains (+270,61 €) et 31 pertes (−439,14 €) : **−168,53 €**, soit −6,04 R si l'on somme les multiples du budget de risque individuel ; profit factor 0,62. Commissions, frais explicites et swaps des deals : 0,00 € ; le spread est incorporé aux prix d'exécution.

| Sortie réelle | Positions | Net |
|---|---:|---:|
| Stop natif | 17 | −358,64 € |
| Objectif natif | 4 | +130,77 € |
| Fin de l'horizon | 25 | +59,34 € |

| Découpage (non additif entre axes) | Nombre | Net |
|---|---:|---:|
| 3 décembre | 31 | −119,41 € |
| 4 décembre | 15 | −49,12 € |
| Indices | 21 | −128,46 € |
| Matières premières | 10 | −36,67 € |
| Forex | 15 | −3,40 € |
| M5 | 11 | +27,05 € |
| M15 | 35 | −195,58 € |
| Achats | 23 | −14,35 € |
| Ventes | 23 | −154,18 € |

Dans **44/46** positions, même le meilleur des deux sens avait une EV estimée négative après coûts (−186,35 € réalisés). Les deux autres ont fait ensemble +17,82 €. Sur **38/46**, et sur **35/35 en M15**, le poids de Jev sur les probabilités TP/SL du sens choisi était zéro. Les autres questions pouvaient encore influer sur les filtres. Ce résultat ne justifie pas de monter le poids : celui-ci varie aussi avec la cadence et les conditions. Les deux EV positives (+0,142 R et +0,0035 R) sont sous le seuil strict de ces décisions. Sur les 120 signaux, 113 avaient une EV négative du côté choisi. Les 74 non exécutés comportent 7 objectifs théoriques, 22 stops théoriques, 36 sans touche, 9 issues inconnues ; ni taille ni fill contre-factuels.

## Ce que Jev voyait, et la précision des réponses

Les 46 dossiers exécutés avaient une session, un régime, une prévision de volatilité, un événement technique et les fréquences historiques de base. Six incluaient aussi des fréquences conditionnées aux mêmes événements. Aucun n'avait de titres d'actualité, de variation 24 h renseignée, de flux taker, de carnet central ou de dérivés disponibles. Le calendrier était marqué disponible dans les 46 dossiers initiaux ; ceci ne vérifie pas l'exhaustivité de son contenu. L'indice Fear & Greed était renseigné dans les 5 484 dossiers, y compris les 170 dossiers EURUSD M15 : la présence d'un champ ne prouve pas son utilité ni qu'il a causé un trade. Pas d'accès à une archive économique externe pour cet audit.

Sur les 46 entrées, **45** ont les deux résultats TP/SL théoriques vérifiables dans le journal. Sur le côté exécuté, la politique attribuait au total l'équivalent de **7,30 stops**, Jev après miroir avant mélange **11,40**, contre **15 stops théoriques** observés. Pour les TP : **5,15**, **5,46** et **5** respectivement. En réel, 17 stops natifs et 4 TP sur **46**. Les deux mesures ne sont pas interchangeables : sur CADCHF #26 le TP théorique correspond à une sortie à l'échéance, sur WTI #29 « aucun niveau » à un stop courtier, et EU50 #33 a un stop effectivement réalisé mais pas d'issue théorique connue.

**Méthode de score.** 3 476 décisions ont une issue des deux côtés ; 1 193 sont explicitement non étiquetables, 815 sans étiquette au relevé. Pour les comparaisons, retirer les quatre manuelles ; comparer uniquement les distributions complètes et les mêmes issues. Prendre une décision dans l'ordre chronologique, puis attendre la fin de son horizon avant de pouvoir en prendre une autre sur le même instrument ; ce choix précède l'inspection des labels et un trou n'est pas remplacé. Pour EURUSD M15, conserver uniquement M15 avant la sélection. Ce sont des horizons disjoints **par instrument** ; plusieurs instruments exposés au même marché peuvent encore être corrélés. La distribution de la politique est reconstruite à partir des probabilités enregistrées (arrondies). Un Brier plus bas est meilleur. Une semaine ne permet pas une incertitude par blocs hebdomadaires.

| Prévision | Périmètre et N notés après sélection | Historique | Jev brut | Jev après miroir |
|---|---|---:|---:|---:|
| TP/SL, moyenne long et short | Tous, 278 sur 441 candidats | **0,5410** | 0,6009 | 0,5965 |
| TP/SL, moyenne long et short | EURUSD M15, 11 sur 15 candidats | **0,5913** | 0,7154 | 0,6979 |
| Mouvement d'au moins un stop, deux sens | Tous, 278 | 0,2556 | 0,2509 | **0,2507** |
| Mouvement d'au moins un stop, deux sens | EURUSD M15, 11 | 0,3015 | 0,2753 | **0,2742** |
| Direction à échéance | Tous, 278 | 0,2645 | **0,2616** | 0,2617 |
| Direction à échéance | EURUSD M15, 11 | **0,2318** | 0,2384 | 0,2370 |
| Distribution du rendement, 7 classes | Tous, 278 | **0,7930** | 0,8915 | 0,8869 |
| Distribution du rendement, 7 classes | EURUSD M15, 11 | **0,8159** | 0,9306 | 0,9192 |

Le score TP/SL de la politique mêlée est 0,5399 sur l'ensemble et 0,5913 sur EURUSD M15. Sur EURUSD M15, **avec chevauchement**, le miroir paraissait légèrement meilleur : Brier de 0,6568 vs 0,6694 pour l'historique sur 137 décisions automatiques mesurables ; l'ordre s'inverse sur les 11 fenêtres disjointes mesurables. Sans fréquence de référence enregistrée pour le retour vers l'EMA, pas de revendication d'avantage pour cette question. La note `setup_quality` n'est pas une probabilité TP/SL, ni une réussite objectivement étiquetée ; 32 entrées étaient sous le seuil de qualité noté dans les motifs stricts. Un gain sur `big_move` ne prouve ni une meilleure latéralité, ni une rentabilité.

## EURUSD : les six signaux, dont deux exécutions

170 décisions M15 dont 4 manuelles et 27 décisions M5 ; six signaux, tous vendeurs. Heures UTC, titres « issues » théoriques pour les décisions refusées.

| Signal | Date et heure | Cadence | EV short (R) | Poids Jev TP/SL | Résultat |
|---|---|---|---:|---:|---|
| 9849 | 03/12 10:00 | M5 | −0,1524 | 50 % | Vendu 1,08334 ; clôture à l'échéance 1,08205, +13,11 € |
| 11076 | 03/12 14:45 | M15 | −0,1204 | 0 % | Maximum de positions ; stop théorique |
| 11192 | 03/12 15:15 | M15 | −0,1012 | 0 % | Maximum de positions ; stop théorique ; chevauche la fenêtre précédente |
| 12061 | 04/12 10:45 | M15 | −0,1049 | 0 % | Vendu 1,07937 ; stop exécuté 1,08208, −27,56 € |
| 13742 | 04/12 18:00 | M15 | −0,1212 | 0 % | Observation seule ; issue inconnue |
| 13967 | 04/12 19:00 | M15 | −0,1143 | 0 % | Observation seule ; issue inconnue |

Pour #12061 le dossier décrivait un franchissement à la baisse (`range_break_down`), en régime de range à forte volatilité (95e percentile récent). L'EV long était encore pire (−0,3331 R). La politique donnait 8,18 % au stop short, Jev miroir avant mélange 12 %. Côté exécution, le stop short était 1,08126. À 13:30:01.122 UTC l'ask était 1,08062 ; **157 ms plus tard**, la cotation suivante était à 1,08205, au-dessus du stop. Fill à 13:30:01.415 : 1,08208, **8,2 pips** au-dessus du niveau de stop. Source : `quote_history` du même courtier, intervalle couvert 13:29:55–13:30:07, 128 cotations. Cela établit un saut de prix, pas sa cause macro. Les positions supervisées ont pu faire l'objet de propositions d'ajustement ; une proposition acceptée ne prouve pas que le courtier l'a appliquée.

## Décision de recherche

1. Sur EURUSD, tester en replay la sélection Explore actuelle contre des entrées dont l'EV du côté choisi est positive, sur les mêmes signaux, avec un journal de positions distinct pour chaque règle. Les gains qu'aurait faits ce filtre ne se lisent pas dans le sous-total de deux positions ; un refus libère une place pour une autre entrée. Le replay Explore antérieur n'a pas établi qu'un filtre d'EV positive seul améliore le P&L.
2. Tester séparément `big_move` comme prévision d'amplitude, contre sa fréquence historique, avec des semaines non utilisées et des fenêtres disjointes. Geler les questions et les poids avant le score ; comparer ensuite seulement les résultats exécutables bid/ask et les dérapages de stop. Ne pas déduire un poids de cette seule semaine.

### Exports exhaustifs

- [46 entrées rapprochées avec MT5](../../data/analyses/2026-12-05-jev-semaine/entrees-verifiees.csv) ; [120 signaux directionnels et motifs](../../data/analyses/2026-12-05-jev-semaine/signaux-directionnels.csv) ; [5 484 décisions, y compris les abstentions](../../data/analyses/2026-12-05-jev-semaine/decisions.csv).
- [Dossiers réellement fournis au modèle, questions et réponses primaire/miroir](../../data/analyses/2026-12-05-jev-semaine/dossiers-primaires.jsonl.gz) ; [chiffres détaillés](../../data/analyses/2026-12-05-jev-semaine/chiffres.json) ; [questions secondaires](../../data/analyses/2026-12-05-jev-semaine/questions-secondaires.json).
