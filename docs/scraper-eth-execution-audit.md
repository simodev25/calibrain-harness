# Scraper ETHUSD : audit des déclenchements sur cotations historiques

**14 décembre 2026 — recherche hors ligne.** Objectif : déterminer si les
niveaux de `scraper-eth` sont exploitables une fois le prix d'entrée et le
spread pris en compte. Ne pas confondre « améliorer le clone » avec « trouver
une stratégie rentable ». Rien n'a été changé dans le moteur ni dans MT5.

## Données et méthode

- 440 journées ouvrées du 7 avril 2025 au 11 décembre 2026, 46,77 millions de
  cotations ETHUSD du cache OANDA TMS. Même rejeu journalier que l'étude
  précédente : 45 jours calendaires de chauffe, M1 reconstruit avec les ticks
  lorsqu'il n'y a pas de M1 testeur exploitable, 172 séances avec M1 testeur.
- Deux moitiés de 220 jours, coupure après le 6 février 2026, seconde moitié
  répartie en quatre blocs chronologiques de 55 séances. Ces dates **ont déjà
  servi aux recherches** : la seconde moitié n'est pas un holdout intact.
- Le flux a 2 517 fenêtres UTC de dix minutes sans aucune cotation (4 %,
  fermetures possibles), et 1 534 répétitions de timestamp. Le cache ne
  prouve ni la couverture ni la séquence native à timestamp égal. Ne rien
  imputer. Les essais courts signalent une position non mesurée si elle
  franchit une coupure de plus de 30 s, ou si le tick n'arrive pas dans les
  cinq secondes suivant le moment prévu. De zéro à sept cas non mesurés
  par bras et moitié. Les candidats démarrent sur les déclenchements
  virtuels du clone : ce n'est pas un moteur autonome.
- Extrait le numéro de tick des événements du moteur dans une copie locale
  de la fonction `replay` ; rapproche les prix originaux et leurs cotations
  exacte bid/ask. Les 2 226 clôtures reproduisent **+117,77 R / −2,53 R**.
  Ici 1R est la distance au stop initial du clone, et les R s'additionnent
  sans capitalisation. Ni rendement de compte ni conversion EUR.
- Test des entrées : égalité de politique entre bras, entrée à l'ask à
  l'achat ou au bid à la vente, première cotation après un retard de 500 ms
  ou 3 s, sortie côté liquidable à 15 minutes ou stop à −1R coté (le stop ne
  plafonne pas le risque de saut), une position à la fois. Sensibilités :
  spread inclus, puis +1 et +2 points de base du nominal aller-retour en
  plus. Ce sont des scénarios, pas des commissions courtier vérifiées.
  Bootstrap par semaine civile, non par trade ; correction simple pour les
  trois tests principaux uniquement. Pas de preuve d'exécution ou de marge.

## Le défaut le plus coûteux

Pour un achat, le stop d'entrée se déclenche sur **l'ask** ; le bid peut
encore rester sous le niveau. Pour une vente, symétriquement. De plus le
stop est décalé **avant** le pivot H1 : dans 2 176 des 2 229 déclenchements
(**97,6 %**), le côté liquidable n'avait pas franchi le pivot à l'instant du
déclenchement. La stratégie paie souvent le spread avant que son hypothèse
de cassure soit observable. Le spread médian au déclenchement monte de
0,07–0,11 R à 0,20–0,26 R selon les plages de six heures du courtier. La
durée médiane d'un trade du clone est de 38 s.

Sur la seconde moitié, conserver **les mêmes signaux et sorties** et
remplacer uniquement les remplissages théoriques par l'ask/bid au premier
franchissement et au stop ramène **−2,53 R à −287,37 R**, hors frais
additionnels. Sensibilité, pas nouveau backtest complet : l'état, les
modifications de stop et le dimensionnement ne sont pas recalculés. Trois
positions non soldées et 2 191 ordres en attente disparaissent aux resets
journaliers sur l'ensemble de la période.

Sur la première moitié, le recalcul est **−554,43 R**, dont −513,25 R
le 10 octobre 2025. Exemple à 19:29:57 UTC : bid 3 952,78, ask 4 690,
ask 3 956,48 environ 742 ms plus tard. Cotation atypique ou spread
effectivement praticable : le cache ne permet pas de trancher. Retirer cette
séance laisse **−41,18 R** avant frais supplémentaires ; le constat ne
dépend pas de ce seul jour.

## Tests des entrées

Résultats en R après spread **et** +1 pb aller-retour, à 500 ms.

| Règle | Première moitié | Seconde moitié | Trades en seconde moitié |
|---|---:|---:|---:|
| Au déclenchement, témoin | −14,34 | −128,18 | 573 |
| Côté liquidable au-delà du niveau après 60 s | −3,78 | −3,20 | 243 |
| Retour des deux cotations, jouer le sens inverse après 60 s | −74,86 | −45,88 | 342 |
| Attendre le vrai pivot H1, dans les 15 min | −61,79 | −96,29 | 364 |

La confirmation à 60 s réduit la perte du témoin (+124,98 R sur la
seconde moitié), mais réduit aussi le nombre de trades. C'est un bénéfice
de sélection et/ou d'exposition, pas une preuve d'avantage par trade.
Avant les frais additionnels : +4,42 R / +5,69 R. Après 1 pb : intervalle
hebdomadaire ajusté en seconde moitié **[−69,34 ; +75,88] R** ; après 2 pb :
**−12,09 R**. À 3 s de retard : **−15,27 R** après 1 pb.

### Piste exploratoire : confirmation des deux cotations et spread limité

À 15 minutes et sur les événements observables, le mouvement moyen
liquidable, sans stop ni délai, est de **+0,16/+0,33 R** quand les deux
cotations ont franchi le niveau dès le départ, contre **−0,37/−0,08 R**
quand seul le côté déclenchant l'a franchi. La médiane du groupe
« deux cotations » est néanmoins **−0,15/≈0 R**. Comparaison non appariée :
les spreads, la sélection et la queue des trades diffèrent.

Un essai déclenche dans les 60 s seulement si les deux cotations sont du
bon côté et si le spread est ≤ 10 % du stop initial, recontrôlé à la
cotation d'entrée. Après spread et 1 pb : **−8,58 / +23,25 R** à 500 ms,
**+5,95 / +43,01 R** à 3 s (298 et 184 clôtures). À 3 s sur la seconde
moitié, cela reste positif à +2 pb (**+37,45 R**) mais la fourchette
bootstrap hebdomadaire après 1 pb inclut zéro (**[−22,0 ; +116,1] R**,
indicative, sans correction globale pour la recherche de ce candidat).
À 500 ms, relever le seuil à 20 % ne donne plus que +0,43 R sur la
seconde moitié. La confirmation des deux cotations sans limite de
spread y vaut −57,16 R. **Piste à conserver pour un nouveau test, pas
réglage à déployer ni raison de choisir 3 s rétrospectivement.**

## Arbitrages

Pistes comparées ou à distinguer : (1) prix de remplissage corrigés,
(2) confirmation à 60 s, (3) réintégration à 60 s, (4) passage du pivot exact,
(5) confirmation des deux côtés, (6) budget spread/stop, (7) état continu
au lieu de resets, (8) pause sur cotation aberrante (détection d'anomalies),
(9) budget d'exécution plutôt que filtre de volatilité (contrôle du risque),
(10) réentrée passive sur retest — non testée, nécessite un modèle d'exécution
de limite et ne doit pas compter le simple toucher comme fill,
(11) confirmation avec un prix spot externe — non testée, exige flux
aligné point-in-time et ne prouve pas l'exécution CFD,
(12) contrôle sans pivot, apparié par heure, spread et volatilité — à faire
pour distinguer la règle de liquidité de la valeur du pivot. L'étude de
[Hansen et al.](https://arxiv.org/abs/2109.12142) motive le contrôle des
heures et de la liquidité sur ETH ; elle ne valide pas les règles OANDA.

**Ordre de travail recommandé** : (1) conserver le spread et le
franchissement bid/ask comme garde d'exécution de recherche ; (2) le
tester sans ordre en conservant l'état d'une séance à l'autre et avec
contrôle apparié sans pivot ; (3) tester ensuite un retest plutôt qu'une
réintégration à 60 s. Avec les poids impact/plausibilité/testabilité/
faisabilité/nouveauté/réversibilité (25/25/20/15/10/5), priorité indicative
89/100 au garde (5/4/5/5/2/5), 84/100 au contrôle (4/5/4/4/3/5),
73/100 au retest (4/3/4/3/4/5). Ce sont des priorités, pas des probabilités.

**Décision.** Conserver ETH en observation. Figer les règles avant de
collecter une période inédite incluant les week-ends, puis exiger une
espérance positive après coûts, une borne basse de l'intervalle par
blocs supérieure à zéro et un avantage par rapport au contrôle sans
pivot. Le test doit aussi préserver un drawdown acceptable et ne pas
dépendre d'une poignée de séances. Les +% d'Ethereum Beast et les R de
ce rejeu ne sont pas directement comparables sans capital, risque et
frais harmonisés. L'audit ne démontre ni que tous les signaux ETH sont
inefficaces ni que ce nouveau filtre est rentable.
