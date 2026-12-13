# E155 — renforcer le rejeu par le socle, isoler le pivot de B

## Ce que les cas de juin départagent

Audit hors ligne des rapports scellés E148, E150 et E154. Les budgets ci-dessous utilisent la formule **indicative** du socle, appliquée au carnet à plat, juste avant le retrait de C puis à l'état entre ce retrait et la première repose. Le retrait D du 18 juin est **postérieur** à la pose B et n'intervient pas dans ces montants.

| Cas | Solde USD | B achat avant retrait C | B achat après | C achat après | B + C après | Première pose native après retrait |
|---|---:|---:|---:|---:|---:|---|
| 16/06 13:00, E150 complet | 10 151,18 | 10 950,28 | 8 745,57 | 8 745,88 | 10 950,28 | B vente 4 308,41 |
| 16/06 13:00, E154 B achat seul | 10 151,18 | 10 950,28 | 8 745,57 | 8 745,88 | 10 950,28 | C achat 4 365,76 |
| 18/06 17:00, E150 complet | 10 544,45 | 11 269,29 | 8 970,47 | 8 970,78 | 11 269,29 | B achat 4 378,12 |

- **Le budget rend l'arbitrage visible, il ne choisit pas le gagnant.** Le sélecteur C du socle retrouve un achat valide et finançable au même prix que l'ordre expiré dans les deux cas. Donner systématiquement à C le créneau libre contredirait donc le 18 juin sous cette hypothèse de budget/renouvellement. À l'inverse, donner systématiquement la place à B achat contredit le 16 juin, même sans vente B. La trace établit l'ordre des actions observées, pas la séquence de toutes les évaluations internes.
- **Un achat B au même prix est possible.** E148 l'admet à 01:15 à **4 365,16** (Ask **4 314,06**, ancre âgée de **7 H1 cotées**), en `0,063` lot et avec un autre historique de décisions. À 13:00 le pivot ancien a **19 H1**, celui admis le 18 juin en a **20**. Une seule borne d'âge ne départage pas ces trois observations. Et **74/288** achats B historiques ont un stop moins éloigné de l'Ask que les **15,88 USD** de l'achat hypothétique à 13:00 : pas de plancher universel de distance qui explique l'absence.
- **La piste à tester est la continuité du candidat.** Au contrôle, l'ancien pivot réapparaît à 13:00 après des candidats d'âge 0 à 11:00 et 12:00 dans le témoin. Une branche peut distinguer « pivot vient d'être sélectionné », « pivot présent mais déjà bloqué » et « pivot confirmé et encore sélectionné ». Ce sont des états à exposer, **pas** une règle de veto prouvée.

## Une intervention à cotation et portefeuille inchangés

Sur le contrôle personnalisé E154 **B achat seul** (467 événements étendus), modifier **uniquement le haut M1 à 09:59 le 16/06**, de **4 335,59 à 4 360,00**. Ne pas déplacer l'expiration C, ne changer ni les lots ni Bid/Ask de 13:00. Le précontrôle hors ligne sur les données avec chauffe établit :

- Le haut Ask simulé de **4 360,09** ne touche aucun achat en attente ; le plus proche est C à **4 365,76**. Le bas de la minute reste inchangé et l'état de référence est à plat.
- Le pivot ajouté devient le premier niveau B à l'Ask courant, à l'Ask de début H1 et au Bid inclusif **à tous les quarts d'heure de 10:00 à 13:00**. Il a trois H1 cotées closes derrière lui à 13:00. Le sélecteur C conserve **4 369,66** comme pivot brut et **4 365,76** comme stop à ces mêmes instants.
- Le nouveau stop B, **4 355,50**, est valide à 13:00 à **4 349,14 / 4 349,28** ; il exige **10 945,40 USD avant** et **8 740,69 USD après** le retrait C, sur le carnet de référence et pour **10 151,18 USD** disponibles. Sur les mêmes états de référence, il reste non finançable à tous les créneaux antérieurs de la variante.

**Verdict préenregistré.** Comparer le contrôle inchangé au bras modifié sur **MT5-sg** seulement. Exiger mêmes événements ordonnés avant le retrait (prix, volumes, exécutions), même carnet, solde, absence de position et même retrait de C à 13:00. Si B pose **4 355,50** après le retrait et avant C, le choix ou la persistance du pivot change l'admission au même créneau : tester ensuite ces deux dimensions séparément avant de porter une règle. Si C renouvelle seul dans les deux bras, ce changement de pivot est insuffisant ; cela ne prouve pas une priorité fixe. Si un événement antérieur change, notamment une pose B avant retrait, le contraste de 13:00 n'est pas apparié : consigner le premier écart et réexaminer l'hypothèse correspondante.

## Résultat natif : B prend la place libérée par C

- **Contrôle :** 467 événements étendus identiques à E154. Les deux bras E155 ont **107 956 ticks**, **1 808 M15**, les mêmes 95 entrées effectives et la même chauffe. Le contrôle intégral des **533 654 M1** persistées confirme un seul champ modifié.
- **État apparié :** les **42 premiers événements étendus** sont strictement identiques, y compris le retrait de C achat **4 365,76, 0,101 lot** à 13:00. Les deux carnets sont à plat, à **10 151,18 USD**, et gardent les mêmes A vente, C vente et D achat après retrait. Le Bid/Ask/Last observé reste **4 349,14 / 4 349,28 / 4 349,14**.
- **Première différence, événement 43 :** le contrôle repose **C achat 4 365,76**. La variante place **B achat 4 355,50**, `0,101` lot, SL **4 346,50**, TP **4 380,50** ; aucun C n'est reposé à cet instant. La variante totalise 446 événements, avec **12 165,82 USD** de solde final, contre **12 575,51 USD** au contrôle. Le verdict repose sur l'événement ordonné, pas sur ces soldes.

La modification de l'historique de prix change causalement l'admission au même créneau dans le bras **B achat seul**. Ni l'heure, ni la cotation instantanée, ni le carnet observé, ni la présence d'une vente B ne suffisent à expliquer le silence du contrôle. L'écart de coût du nouveau candidat est de **4,88 USD** ; avec le même budget indicatif, les deux candidats sont bloqués avant C et largement finançables après. Cela ne démontre ni l'implémentation exacte de la marge ni l'origine du veto : l'intervention change à la fois le niveau, l'âge et la persistance du pivot, et les sept références de prix testées désignent le même nouveau niveau.

**Reprise.** D'abord, transférer le même contraste au **preset complet** de départ 15/06 : contrôle sur symbole personnalisé exact à E150, puis exiger le même préfixe jusqu'au retrait C. Le précontrôle sur E150 confirme que le carnet est le même qu'en E155 et qu'aucun événement natif n'intervient entre 09:59 et le retrait. La variante doit montrer si B achat remplace effectivement B vente lorsqu'ils se disputent le créneau. Ensuite, garder le sommet à **4 360,00** et le Bid/Ask de 13 h, mais déplacer sa formation à **10:59** puis **11:59** dans des bras distincts. Vérifier préfixes, carnet et classement B/C avant de conclure ; si les bras se séparent, distinguer l'âge du pivot et le temps pendant lequel il est resté premier par un contraste supplémentaire. Ne pas porter une nouvelle règle sur le seul E155.

## Comment consolider le socle sans figer une conjecture

| Option | Décision |
|---|---|
| Ajouter une priorité ou un seuil B qui fait disparaître l'écart de juin | Écartée : les autres cas sont déjà des contre-exemples à plusieurs règles simples. |
| Rendre explicites signal, échéance, admission et journal dans le rejeu de recherche | Recommandée : permet d'avancer sur l'ordre des transitions sans présenter B comme validé. |
| Brancher maintenant le témoin de recherche sur Backtest | Écartée : le portefeuille complet et la validation indépendante restent incomplets. |

Réutiliser `PivotBook` pour produire les candidats depuis le flux, `Entry` et `Position` pour l'exécution, et le découpage de `scheduler.py` entre **retrait sur échéance** et **renouvellement inline**. Ajouter, dans un chantier séparé, un journal de diagnostic Python qui distingue **aucun candidat / candidat non validé / budget insuffisant / ordre placé**, avec le budget avant et après chaque retrait. Un blocage du simulateur ne devient pas un `10019` natif observé. Garder les instantanés natifs dans le comparateur uniquement.

Ordre de validation proposé : comportement C inchangé sur les trois bras de janvier ; cas de concurrence avec une première décision qui change la suivante ; reproductions courtes juin et contre-exemples B de janvier ; puis SG-REF-2 complet. Introduire A, B et D derrière le même contrat de cycle de vie, mais ne promouvoir chaque règle qu'avec un test de régression et un contraste probant. Maintenir SG-V1 fermée et ne pas modifier Backtest avant la parité complète.

**Contrôle qualité (11/12/2026, OpenCode) :** rapprochement des carnets intraseconde et des poses, budgets en unités entières, décisions contrôlées par `qa_runner.py` (0 échec). **40 fichiers scellés et vérifiés** dans `sg-e155.fkUIqb/native-evidence`. Suite Python : **1 175 réussis, deux ignorés**. Preset `MT5-sg` restauré ; les deux symboles de labo sont absents et les empreintes protégées vérifiées. Rapport approuvé comme diagnostic natif apparié, pas comme preuve de parité du modèle complet.
