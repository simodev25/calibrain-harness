# E148 — réduire le lot B sans modifier le flux

Suite du [contraste de cotation](E147_B_QUOTE.md). Testeur dédié `MT5-sg`, même flux M1 que le contrôle froid E147, mêmes entrées effectives sauf `InpBalanceRefScrapB` : **1000** (témoin), **1250**, **1650**. Fenêtre du 8 juin au 11 juillet 2026, fin exclue. Les deux candidats du 16 juin à 13 h sont l'achat B **4 365,16** et la vente B **4 308,41**. Sur le contrôle, il faut au plus **0,064 lot** pour financer l'achat avant le retrait C et **0,084 lot** pour financer les deux après. Recalculer sur les états effectivement observés.

- [x] Vérifier les preuves E147 puis reproduire le contrôle à 520 événements étendus.
- [x] Comparer les variantes avant 13 h en ordre strict, hors volumes et montants qui changent par construction, avec identité des ordres et moteurs. À la décision, comparer carnet, positions, solde, retrait C et ordre des poses.
- [x] Si le chemin diverge avant 13 h, ne pas interpréter le résultat comme isolant la marge. Chiffrer le premier écart et chercher une intervention qui garde le préfixe. Si le carnet reste comparable et l'achat est finançable avant et après le retrait C, l'absence de pose réfute l'explication par le seul budget testé.
- [x] Sceller les preuves, restaurer le preset dédié et vérifier les empreintes des éléments protégés.

Trois passages sont prévus ; aucun ordre connecté, aucune modification du moteur ni utilisation de SG-V1.

## Résultat E148

Le témoin est exact **520/520** avec **135 436 ticks**, **2 268 M15** et **12 220,95 USD**. Dans les deux variantes, les mêmes données et 94 entrées inchangées sont attestées, mais le préfixe de marché diverge avant la cible :

| Taille B | Premier écart de marché | À 13 h le 16/06 |
|---|---|---|
| 1000 | Référence | retrait C puis vente B **4 308,41** |
| 1250 | **10/06 10 h**, vente B **4 174,88**, après 37 événements de marché identiques hors volumes | retrait C puis repose C ; la vente B cible avait déjà été posée à **04 h** |
| 1650 | **08/06 07 h**, vente B **4 302,33** à la place du refus `10019`, après quatre événements de marché | retrait C puis vente B ; l'achat B **4 365,16** est déjà en attente depuis **01 h 15** (`0,063` lot) |

Le prix de l'achat attendu par Python est donc observable chez MT5 à 01 h 15 sous un autre chemin de carnet. Son besoin estimé passe de **11 076,72 USD** pour **10 301,62 USD** disponibles dans le témoin à **10 310,67 USD** pour **10 443,65 USD** avec 1650. Cela ne tranche ni la présence du signal ni l'ordre des évaluations à 13 h sur le preset de référence. Aucun changement de règle.

Preuves E148 : **27 fichiers vérifiés** dans `sg-e148.OLIbjP/native-evidence`. Le nettoyage n'a pas terminé normalement ; le symbole était absent du catalogue et de l'historique dédié, les fichiers de labo restants ont été isolés après vérification de leur provenance, et le preset et les empreintes protégées ont été vérifiés. Pas d'intervention sur le terminal principal.

## E149 — contraste de taille resserré

Les limites calculées à carnet et solde du contrôle indiquent une mince plage : **1215** (achats/ventes à 0,084 lot à 13 h) et **1230** (0,083 lot). Les deux candidats coûteraient **10 293,14** ou **10 249,78 USD** après l'expiration C, sous le solde de **10 301,62**. La vente parasite du 10/06 à 10 h coûterait encore **10 138,55** ou **10 095,88 USD**, au-dessus du solde **10 095,50** ; la marge de 38,55 c pour 1230 peut disparaître avec la taille et le P&L effectifs. Les prédictions sont enregistrées avant passage. Recalculer dans chaque état réellement observé ; garder uniquement un bras sans divergence de marché avant 13 h et avec les deux candidats finançables après retrait C. Utiliser uniquement `GOLD.pro` dans le testeur dédié et reproduire le contrôle complet avant de comparer.

**Résultat E149.** Nouveau témoin **520/520**. Les deux tailles resserrées dépassent le premier écart du 10/06, mais, après **43 événements** comparables (hors volumes et refus), MT5 ajoute dans les deux bras une **vente B à 4 026,24 le 11/06 à 05 h**. Elle n'existe pas dans le témoin. Le calcul sur les carnets observés donne **10 077,47 / 10 035,54 USD** pour cette entrée, sous les soldes effectifs **10 091,86 / 10 091,66 USD**, contre **10 790,23 USD** pour **10 095,50 USD** dans le témoin. Aucune action dans ces deux bras le 16/06 à 13 h : le chemin avait déjà changé.

**Décision.** Sur les carnets figés du contrôle, avec dimensionnement tronqué, le même facteur rend cette vente antérieure finançable dès **1202**, avant que les deux entrées cibles soient finançables ensemble (**1212**). Cette estimation ne démontre pas qu'aucun autre facteur natif ne fonctionnerait ; elle explique pourquoi continuer à resserrer un facteur global B est peu informatif. **Changer de protocole** : chercher un passage plus court reproduisant le retrait C et la vente B au tick cible, puis y tester une modification de la réserve portée par un autre moteur, plutôt qu'un allègement global de B qui agit aussi sur les signaux antérieurs. Si le contrôle court ne reproduit pas l'écart, tester le signal B isolément à cotation et pivots appariés, sans utiliser ce résultat comme parité du preset complet. Le cas du 16/06 reste irrésolu, aucune règle B n'est modifiée.

**Contrôle qualité.** Vérification indépendante des entrées effectives, des ticks et de la chauffe, rapprochement ordonné par identité d'ordre, deals et soldes au centime ; refus conservés à part. Les budgets sont des calculs indicatifs, pas une mesure de la marge interne de l'EA. Le preset dédié et les empreintes protégées ont été vérifiés après les passages. SG-V1 et Backtest restent inchangés.
