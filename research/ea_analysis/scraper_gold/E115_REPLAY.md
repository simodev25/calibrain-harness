# E115 — premier rejeu autonome avec exécution (C vente seul)

**But.** Tester, après la première divergence E114, si le fill et la sortie
calculés sur les ticks OHLC suffisent à reproduire le réarmement de C. Ce bras
isole C vente ; il ne valide pas le preset complet et ne sera pas publié dans
Backtest. Le jalon d'intégration demandé est enregistré dans [MISSION.md](MISSION.md).

## Contrat fixé avant comparaison

- E107 scellé : EdgeLab v3.9, build 6380, `GOLD.pro` M15, OHLC 1 min, 100 ms,
  dépôt USD 10 000, levier 1:100, du 02/01/2025 au 22/01/2025 (fin exclue),
  A/B/D désactivés, direction C = 2. H1 de chauffe à partir du 02/01/2024.
- Intrants Python : M1 du cache du testeur dédié (lecture seule), plage et
  paramètres du bras. Le journal et le rapport natifs scellés ne servent qu'à
  comparer et à réconcilier les identités. E107 est un diagnostic déjà consulté.
- Comparaison exacte et ordonnée : pose, annulation normale et fin de test,
  déclenchement, deals d'entrée/sortie et modification/sortie SL/TP ; secondes,
  références locales, prix et volumes. Pose : inclure SL, TP, Bid et Ask.
- Hypothèses : une seule branche occupée (ordre ou position) ; après un fill,
  attendre la sortie puis le premier créneau valide. Exécution avant décision
  du moteur sur le même tick : à distinguer des annulations préprogrammées de
  l'audit E70. L'échéance à spread élevé annule quand même ; une révision H1
  diffère tant que le spread dépasse 80 c. Une repose au même prix est permise
  (contre-exemple contrôlé E109 à une exclusion permanente).
- Comptabilité diagnostique : facteur P&L de 100 unités/lot (premier deal de
  sortie E107 : 0,88 USD × 0,1 lot × 100 = 8,80 USD) ; lot tronqué au millième
  sur solde réalisé. Pas de swap modélisé ni de liquidation de position en fin
  de test. Le **+0,68 USD** de swap de référence reste un écart de couverture,
  même si les quantités coïncident plus loin. Pas de conclusion sur la marge.

## Checklist de reprise

- [x] Épingler en tests les transitions fill → sortie → nouvelle pose, l'ordre
  des événements, le report H1, et l'indépendance de l'échéance au spread.
- [x] Relier l'exécution simulée à l'ordonnanceur sans injecter de décisions natives.
- [x] Réconcilier E107 et localiser le premier écart dans le sélecteur Python ;
  la variante équivalente côté natif reste à établir.
- [x] Vérifier régressions et causalité (test synthétique au seuil du spread).
- [x] Consigner le résultat et la prochaine expérience.
- [ ] Réserver et exécuter une validation indépendante du preset complet avant
  son ajout dans Backtest.

## Résultat

**115 événements ordonnés identiques avant le premier écart**, sur 146 de chaque
côté. Le seul événement manquant est la pose du **17/01/2025 à 08:45** ; Python
en émet une en trop à **09:00**. Le prix et le lot sont identiques (**2 692,63 USD**,
**0,098 lot**), mais pas le timing ni les cotations de pose. Les 30 événements
suivants coïncident dans l'ordre, dont l'annulation de cet ordre à la même
seconde. Le rejeu ne dépend ni d'une pose, ni d'une annulation, ni d'un deal
natif. Les 146 lignes normalisées comprennent les 42 poses, 26 annulations,
1 annulation de fin, 15 déclenchements, 30 deals, 17 modifications et 15 SL.

**Avant la pose divergente.** Même fin de position à 08:16:40, branche libre
sans pending aux deux créneaux. À 08:30 et à 08:45, le spread (9 et 16 c)
est sous le plafond. Avec le cache d'origine :

| Heure de cotation | Bid | Plus bas M1 déjà clôturé depuis 08:00 | Ancre brute Python → stop |
|---|---:|---:|---|
| 08:30 | 2 712,08 | 2 711,48 | 2 710,02 → 2 712,52, refusé |
| 08:45 | 2 710,23 | 2 710,07 | 2 710,02 → 2 712,52, refusé |
| 09:00 | 2 710,61 | — | 2 690,13 → 2 692,63 |

Le premier M1 du cache qui casse strictement l'ancre est celui de 08:48
(bas 2 710,00). Le prix et le spread de pose à 08:45 recoupent le journal natif.
Un repli systématique vers un pivot valide après offset prévoirait déjà une
pose à 08:30 et ne convient donc pas. Un témoin **en mémoire uniquement**
déplace le seul bas M1 de 08:44 : à 2 710,02 (égalité), la divergence reste
identique ; à 2 710,01, les **146/146** lignes sont exactes contre E107, avec
le même écart de solde. Cela isole l'effet de l'invalidation du pivot **dans
Python**, pas une preuve que le flux connu de MT5 franchit le pivot plus tôt.
Aucune variation de prix ni exception de date n'est injectée dans le modèle.

**Comptabilité.** Solde simulé **9 894,34 USD**, natif **9 895,02 USD**.
Le profit brut de **−105,66 USD** coïncide ; l'écart de **+0,68 USD** est
le swap natif, non simulé. Cette égalité brute ne valide ni le swap ni la marge.

**Contrôles et limites.** 92 tests Scraper Gold ; suite Python complète :
1 156 réussis et 2 ignorés. Le rejeu conditionné d'origine conserve ses
867/867 et 2 295/2 295 événements de référence. Le M1 utilisé représente
351 458 lignes de chauffe et 18 905 lignes dans la période, SHA-256 du CSV
normalisé `t,open,high,low,close,spread,volume` :
`2bd908152191caebf1c5b6d867fc207d26cdc7b552349298663c9961c51ea99e`.
Le flux de ticks OHLC est un substitut : pas de preuve de correspondance
des millisecondes ou de l'exécution 100 ms. Il n'y a eu ni relance MT5 ni
accès au compte pour E115.

## Reproduction et expérience suivante

Depuis `calibrain-harness`, avec le dossier GOLD.pro du testeur dédié et le
dossier scellé `sg-e103.j2OAZ2/native-evidence` :

```sh
.venv/bin/python -B -m research.ea_analysis.scraper_gold.e107_replay \
  --history "$HISTORY_GOLD" --evidence "$E107_EVIDENCE"
.venv/bin/python -B -m pytest -q tests
```

Le comparateur sort avec le code 1 sur cet écart, volontairement. Il vérifie
les empreintes du journal, du rapport et de l'INI puis rapproche les ordres
et les deals ; le résultat Python est calculé avant de lire ces sorties natives.

**E116 proposé** : reproduire E107 sur un symbole de labo au même flux OHLC,
puis ne changer que le bas M1 à 08:44 : 2 710,25 vers le haut (loin de l'ancre,
ouverture et clôture inchangées), ou 2 710,01 vers le bas (franchissement strict). Exiger le
même préfixe jusqu'à 08:44 et vérifier le prix de pose à 08:45 dans chaque bras.
Si le bras haut conserve la pose, une règle fondée uniquement sur une marge
de cassure du bas M1 ne suffit pas ; vérifier alors une éventuelle exclusion
conditionnée par la cotation ou la sortie précédente. À part, mesurer les
règles de swap dans le testeur sur des positions portées d'un jour à l'autre.
