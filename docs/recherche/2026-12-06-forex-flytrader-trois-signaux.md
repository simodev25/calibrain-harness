# FlyTrader à trois signaux — résultats Forex

**Aucune paire ne valide un gain propre au circuit.** FlyTrader (sucre, amertume, danger) améliore le net simulé face à la règle à trois signaux sur les quatre paires, mais tous les intervalles appariés recouvrent zéro. Face à FlyTrader avec le danger seul, les trois signaux modifient seulement **12 sorties sur 215** et ne donnent aucun avantage clair. Tous les bras restent négatifs sur la règle d'entrée testée.

## Lot neuf, simulation de sorties seulement

Du 20 avril au 12 juillet 2026 UTC, quatre paires OANDA TMS démo, 60 entrées gelées par paire. Première cassure M15 Last du jour entre 07:00 et 15:00 UTC, horizon fixe de quatre heures. **215/240 chemins** Bid/Ask évalués sur les quatre bras : 9 chemins sans cotations encadrant la fenêtre, 12 sans fill d'entrée ou d'échéance dans les 2 s et 4 avec un trou supérieur à une minute. Les 25 fenêtres sont écartées en commun sans imputation.

Entrées, stop, objectif et échéance identiques dans les quatre bras. Prix côté exécutable et spread observé ; glissement modélisé de 2 bp à l'entrée, 5 bp au stop, 2 bp à la sortie anticipée/échéance, sans commission explicite. `R` est la distance au stop initial. [Protocole](../superpowers/specs/2026-12-06-forex-flytrader-trois-signaux-design.md).

## P&L net simulé en R

| Paire | Appariées | Sans réflexe | Danger seul | Règle à 3 signaux | FlyTrader à 3 signaux |
|---|---:|---:|---:|---:|---:|
| EUR/USD | 53/60 | −16,60 | −12,17 | −11,94 | **−11,66** |
| GBP/USD | 59/60 | −24,19 | **−15,70** | −19,06 | −16,78 |
| USD/JPY | 52/60 | −29,04 | **−25,72** | −28,21 | −25,85 |
| USD/CAD | 51/60 | −27,85 | −17,71 | −19,58 | **−17,55** |

| Paire | Gain FlyTrader − règle à 3 signaux, R/entrée [IC 95 %] | Même gain avec +1 bp | Gain FlyTrader − danger seul, R/entrée [IC 95 %] |
|---|---:|---:|---:|
| EUR/USD | +0,005 [−0,162 ; +0,129] | −0,010 | +0,010 [−0,018 ; +0,043] |
| GBP/USD | +0,039 [−0,077 ; +0,151] | +0,027 | −0,018 [−0,071 ; +0,016] |
| USD/JPY | +0,045 [−0,013 ; +0,114] | +0,017 | −0,003 [−0,008 ; +0,002] |
| USD/CAD | +0,040 [−0,068 ; +0,134] | +0,021 | +0,003 [0,000 ; +0,008] |

Les intervalles sont descriptifs, par rééchantillonnage de semaines UTC ; ils ne sont pas corrigés des comparaisons multiples. L'effet le plus net face à **l'absence de réflexe** est sur USD/CAD : **+0,202 R/entrée** [0,021 ; 0,340], **+0,126** avec stress. Cela ne démontre aucun avantage sur les autres sorties anticipées. FlyTrader réduit le nombre de stops de **90 à 8**, exactement comme le danger seul ; une réduction des stops n'est ni un gain de P&L ni une preuve de rentabilité.

## Ce que les circuits ajoutent effectivement

Le simulateur intégral épinglé (138 639 neurones) reproduit les 11 réponses du précédent montage danger seul. Sur les **275 triplets gelés**, la décision de sortie à trois signaux diffère de ce montage pour **6 triplets** : cinq rejets liés à l'amertume à danger nul et une alerte évitée à 10 Hz. Aucune règle de la famille à deux seuils spécifiée ne réplique exactement la grille. Ce n'est donc pas le même circuit réduit au même seuil, même si les deux comportements sont proches.

Sur le chemin du témoin sans réflexe, on voit **87 désaccords de signal sur 2 293 clôtures** (82 rejets à danger nul et 5 alertes évitées à 10 Hz). Ce relevé est en partie contrefactuel : seulement **12 désaccords quand les deux bras comparés ont encore une position ouverte**, 12 quand un seul est encore ouvert, et 63 après leurs deux sorties. Au total, **12 sorties simulées** changent par rapport au danger seul (3 EUR/USD, 4 GBP/USD, 3 USD/JPY, 2 USD/CAD). Parmi les 164 sorties anticipées effectivement remplies dans la simulation, 155 viennent de DNp01, 9 de l'amertume et aucune ne vient de MDN. Aucun signal sucre du lot évalué n'était indisponible. Le test ne porte ni sur l'apprentissage par dopamine ni sur la politique complète de FlyTrader.

## Reproductibilité

- [Grille et provenance](../../data/analyses/2026-12-06-forex-flytrader-trois-signaux/response.json), [manifeste](../../data/analyses/2026-12-06-forex-flytrader-trois-signaux/panel.json), [scores détaillés](../../data/analyses/2026-12-06-forex-flytrader-trois-signaux/scores.json) et [vérificateur](../../data/analyses/2026-12-06-forex-flytrader-trois-signaux/verify.py).
- Pour reproduire la vérification hors ligne depuis la racine : `.venv/bin/python data/analyses/2026-12-06-forex-flytrader-trois-signaux/verify.py`.
- La revue de l'export a détecté une troncature des fractions de seconde aux jonctions des blocs SDK. Le réexport des **mêmes 240 fenêtres**, avec requêtes encadrantes à la seconde et filtrage local à la milliseconde, a récupéré **3 351 ticks**, sans en perdre du premier export. Les raisons d'exclusion s'affinent, mais ni la liste des fenêtres exclues ni les 860 fills simulés ne changent.
- Vérification indépendante sur l'export corrigé : 240 entrées, 860 fills, 25 exclusions, signaux causaux, coût stressé et intervalles. Tous les fills du bras danger seul concordent aussi avec le replay précédent à seuil équivalent. Suite Python : 793 tests réussis.
- Même compte OANDA TMS démo, Jev 1.14 et Auto-trade activé avant et après lecture. Aucun ordre, appel Jev, déploiement ou changement de réglage.
