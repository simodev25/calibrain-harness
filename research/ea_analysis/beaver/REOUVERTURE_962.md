# Branche 962 : le premier signal de la séance est-il ignoré ou simplement retardé ?

Cas discriminant : le 26 octobre 2026, Titan n’achète pas à `00:00:40`, bien que l’ask soit à **0,78 $** du haut bid du dimanche. Le bid, lui, est à **1,01 $** de cet extrême. La zone d’achat n’a pas disparu : les cotations y reviennent notamment à `00:02:40`, `00:39:40` et ensuite après `04:01`. Titan vend en revanche à `00:45:40`. L’archive Combo en « every tick generating » contient également un refus de vente correspondant près de `00:45:39`, sans achat marché explicite ce jour-là ; ce n’est pas un passage en ticks réels.

## Hypothèses incompatibles sur ces mêmes cotations

Périmètre historique : **7 septembre–4 décembre 2026**, cache M1 épinglé, prix plus anciens utilisés pour la chauffe. Vérité de comparaison : **57 demandes visibles** du corpus de [l’audit marché](BRANCHES_MARCHE_TRANSFERT.md), recoupées avec les 22 entrées 962 de Titan. Le veto NFP/FOMC exploratoire reste identique entre les bras. Les refus tarifés de l’archive sont classés par signature, pas par magic lu. Un silence demeure une absence de trace, pas une preuve sur le code interne.

| Variante | Demandes retrouvées / produites | Achat du 26 octobre |
|---|---:|---|
| Témoin ask achat / bid vente | 57/58 | `00:00:40` en trop |
| Bid pour l’achat, seuil inchangé | 56/58 | Décalé à `00:02:40` ; perd aussi le vrai achat du 6 octobre à `13:33:40` |
| Attendre 60 s après la première cotation du jour avant d’armer | 57/58 | Décalé à `00:02:40` |
| Attendre 15 min de la même manière | 56/58 | Décalé à `00:39:40` ; décale aussi la vraie vente du 12 novembre |
| **Consommer la première rencontre par sens, mais ne pas émettre si elle tombe dans les 60 premières secondes** | **57/57** | **Aucun achat**, vente exacte conservée |

La dernière ligne n’instaure pas un simple retard. Si la condition devient vraie dans la première minute cotée, **le sens est déjà consommé pour la séance**. L’autre sens reste disponible. En rejouant les deux passages Titan avec ce filtre et les paramètres de protection figés, le seul ordre hypothétique éliminé est l’achat en trop du 26 octobre : **22/22 traces complètes**, dont **11/11 modifications de SL**, aucune proposition surnuméraire ni manquante sur ces passages.

**Ce que le test ne prouve pas :** le filtre a été formulé après observation du 26 octobre. Il n’y a qu’**un** premier rapprochement dans la première minute sur le corpus classé après veto ; la première vraie demande survient 580 s après la première cotation de son jour. La durée exacte, la généralisation à d’autres réouvertures et l’état interne qui consommerait le sens ne sont pas identifiés. D’autres mécanismes peuvent produire la même trace. La combinaison n’est donc **pas intégrée** à `replay_962.py` ni validée comme règle générale. Le témoin figé reste à 22 traces exactes sur 23 produites avec le calendrier.

## Contrôle supplémentaire sans nouveau backtest

Le candidat du 26 octobre est le **seul** premier rapprochement OHLC dans les 60 premières secondes de son jour, **même sans veto calendrier**. Le silence du côté achat est aussi observé dans les archives annuelles Combo OHLC et « every tick generating » du même jour, avec la vente visible ou tarifée à `00:45:40` / `00:45:39`. Sur la fenêtre courte, ces deux archives contiennent respectivement **32** et **40** demandes à protections compatibles 4/51 ; aucune à moins de 60 secondes de la première cotation M1 reconstituée du jour. Empreintes des deux blocs dans [l’audit des réessais](REESSAIS_963_AB.md). Pour un refus sans cotation, une largeur de 55 $ est une signature compatible, pas une identification certaine du magic.

Ces répétitions sur la même date sont des contrôles de robustesse du silence, pas un second cas de réouverture discriminant. Sur une bande de ticks non exportée intégralement, l’absence de demande ne permet pas même de vérifier si un premier rapprochement éligible a eu lieu. **Bilan inchangé : règle non identifiée ; témoin 962 gelé.**
