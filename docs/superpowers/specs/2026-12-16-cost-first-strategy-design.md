# Conception — un modèle à nous : « coût d'abord »

**16 décembre 2026.** Conception seule. Aucun ordre, aucun déploiement, aucune
modification de production. Ce document remplace `docs/plans-strategy-search.md`,
qui était une liste d'axes ; celui-ci tranche les instruments et le mécanisme.

---

## 1. Le problème, et deux autres façons de le poser

**Formulation héritée (celle du projet) :** *transférer la géométrie du moteur
Gold sur un autre instrument.* C'est ce qui a été fait sur US500 — et le signal
était plat (IC signé [−0,011 ; +0,002]). La géométrie n'est pas l'edge.

**Formulation retenue :** *chercher un mécanisme dont l'avantage dépasse le coût
réel, puis choisir les instruments où ce mécanisme est disponible.* Inversion :
le mécanisme d'abord, l'instrument ensuite — pas l'inverse.

**Formulation structurelle (explorée, section 5) :** *l'edge n'est pas dans la
prédiction mais dans un paiement structurel* (portage/swap). C'est la seule
famille où l'avantage dépasse le coût de deux ordres de grandeur.

## 2. Registre des hypothèses

| # | hypothèse | statut | conséquence si fausse | test |
|---|---|---|---|---|
| H1 | La géométrie du moteur Gold est l'edge | **réfutée** (US500 plat) | cloner ailleurs est vain | déjà fait |
| H2 | Un stop coûte 2,50 bp de glissement | **réfutée** (§3) | le signe de tout change | 53 fills réels |
| H3 | L'archive de ticks porte le spread payé | **réfutée** (crypto 20 bp vs 290) | toute conclusion crypto est nulle | déjà fait |
| H4 | L'archive M1 (`.hcc`) porte le spread | **réfutée** : US500 0,10 bp archivé vs 1,01 live | ne jamais coter depuis l'archive | mesuré |
| H5 | US100 n'est pas mesurable | **réfutée** (§4) | le meilleur instrument était écarté à tort | 335 786 barres M1 |
| H6 | Il faut plus de données | **vraie mais pas suffisante** : le problème est le coût, pas la taille d'échantillon | — | §5 |
| H7 | Un edge intraday peut exister | **réfutée** (§5, loi du horizon) | réoriente tout le projet | 25 cellules mesurées |

## 3. Correction préalable : le modèle de coût sur-facture

Le moteur facture `stop_bp = référence + 2,50` sur **tous** les symboles. Or le
système ferme des positions depuis un mois, et chaque sortie porte le niveau du
bracket dans son commentaire (`[sl 3704.80]`). L'écart entre ce niveau et le fill
réel **est** le glissement, sur la population exacte que le modèle prétend décrire.

`research/fill_slippage.py` → `research/fill_slippage.json`

| | valeur |
|---|---|
| sorties mesurées | **53**, 24 symboles, depuis le 2026-11-17 |
| glissement médian | **0,070 bp** |
| glissement moyen | 1,605 bp (tiré par les crypto : ETH 7,9 ; SOL 11,4) |
| part favorable | **47 %** |
| GOLD.pro (n=4) | médiane 0,423 bp |
| US100.pro (n=4) | médiane 0,092 bp |

**Le modèle facture 2,50 bp là où le fill se pose sur le niveau à 0,07 bp près.**
Sur EURUSD (R ≈ 17 bp), l'erreur vaut **0,14 R par décision** — soit exactement
l'écart entre l'edge brut de Jev (+0,068 R) et son résultat en bracket (−0,124 R).

*Réserve honnête :* n = 53, un mois, dominé par Gold et les indices ; **une seule**
observation EURUSD (7,58 bp, valeur extrême). C'est un ordre de grandeur
(« ≈ 0,1 bp, pas 2,5 »), pas une constante précise. À re-mesurer chaque mois.

## 4. Inventaire des données — ce qui est réellement testable

L'histoire M1 du terminal (`…/bases/OANDATMS-MT5/history`), mesurée par
`research/coverage_recon.py` :

| instrument | M1 dense | période | barres |
|---|---|---:|---:|
| **GOLD.pro** | **9,9 ans** | 2017-01 → 2026-12 | 3 183 447 |
| EURUSD *(sans suffixe)* | 4,6 ans | 2022-04 → 2026-12 | 1 717 187 |
| **OILWTI.pro** | **3,4 ans** | 2023-07 → 2026-12 | 1 203 043 |
| SILVER.pro | 1,5 an | 2025-06 → 2026-12 | 519 521 |
| **US100.pro** | **344 j** | 2026-01 → 2026-12 | 335 786 |
| US500.pro | 344 j | 2026-01 → 2026-12 | 335 861 |
| les 20 paires FX `.pro` | 346 j | 2026-01 → 2026-12 | ≈ 352 000 |

Trois découvertes qui changent le plan :

1. **US100 est testable.** La recherche était bloquée parce que
   `data/tick-cache/US100.pro/` contient 202 fichiers de 5 octets. Mais
   l'historique M1 du courtier a **344 jours complets**. Le blocage venait du
   pipeline de collecte, pas de la donnée.
2. **`EURUSD` sans suffixe a 4,6 ans — mais n'est pas traitable**
   (`trade_mode 0` = désactivé) et cote 1,0643 contre 1,0763 pour `.pro` :
   série de prix différente. Son historique est inutilisable.
3. **Le champ spread de l'archive M1 est faux** (US500 : 0,10 bp archivé contre
   1,01 bp live, 10× sous-évalué). Seul le cache de ticks était fiable pour les
   indices. Ne jamais coter depuis le `.hcc`.

## 5. La loi du horizon — pourquoi tout échouait

Pour toute stratégie directionnelle, l'avantage capturable est
`|AC(1)| × σ(h)` ; le coût, lui, est **fixe** (≈ 2 × spread). Mesure sur 2026 :

| instrument | 1 min | 15 min | 1 h | 4 h | 1 j |
|---|---:|---:|---:|---:|---:|
| **US100.pro** (coût 1,08) | 0,00 | 0,07 | 0,12 | **1,28** | **6,06** |
| **US500.pro** (coût 2,02) | 0,00 | 0,22 | 0,33 | 0,67 | **10,90** |
| GOLD.pro (coût 2,68) | 0,01 | 0,12 | 0,54 | 1,88 | — |
| OILWTI.pro (coût 10,60) | 0,01 | 0,09 | 2,10 | 0,47 | — |
| EURUSD.pro (coût 1,48) | 0,01 | 0,08 | 0,10 | 0,04 | **2,78** |

*(avantage attendu en bp ; en gras : dépasse le coût)*

**Lecture.** À 1 min, l'avantage est de **0,00 à 0,07 bp** contre un coût de
1 à 10 bp : mort sur **tous** les instruments. Ça explique d'un coup le clone
US500, les clones crypto, Jev intraday, et le bracket : ce n'étaient pas des
échecs de modèle, c'était de l'arithmétique. À 4 h et 1 j, σ(h) a crû en √h
alors que le coût n'a pas bougé — et l'avantage dépasse enfin le coût.

**Le signe est négatif** : l'autocorrélation au horizon long est une
**réversion**, pas une tendance.

### Ce qui réfute la version naïve

Test de contrôle sur les instruments à historique long :

| instrument | n jours | AC(1) | t |
|---|---:|---:|---:|
| **GOLD 2017-2026** | **1 871** | **+0,0099** | **+0,43** |
| OILWTI | 713 | −0,0739 | −1,97 |
| SILVER | 308 | −0,0865 | −1,52 |
| US500 | 200 | −0,1107 | −1,57 |
| EURUSD | 246 | −0,0768 | −1,20 |
| US100 | 200 | −0,0400 | −0,57 |

**L'or, avec 1 871 jours — la seule puissance statistique réelle du lot — donne
exactement zéro.** Cinq instruments sur six sont négatifs, mais aucun n'est
significatif. La réversion quotidienne est donc une **hypothèse faible, pas un
résultat** : présente partout sauf là où on peut la mesurer.

### Un candidat tué proprement : dispersion US100/US500

Corrélation M1 **0,919** ; le résidu (β = 1,466) a une autocorrélation de
**−0,0518** à 1 min sur 335 529 observations — **30 écarts-types**. Le signal est
massif. Mais l'avantage vaut 0,078 bp pour un coût d'aller-retour de **3,10 bp** :
**20× sous le coût**. Rejeté, et c'est un résultat propre.

## 6. Recherche extérieure au domaine

La seule famille où l'avantage dépasse le coût de deux ordres de grandeur est
**structurelle, pas prédictive** : le portage (swap). Table mesurée
(`research/carry_screen.json`, `swap_mode 5` = % par an) :

| paire | long %/an | short %/an | spread bp |
|---|---:|---:|---:|
| AUDCHF.pro | **+3,54** | −5,77 | 2,15 |
| USDCHF.pro | **+2,88** | −5,14 | 1,96 |
| GBPCHF.pro | **+2,73** | −4,99 | 2,33 |
| AUDJPY.pro | **+2,32** | −4,57 | 1,25 |
| USDJPY.pro | **+1,66** | −3,94 | 0,74 |
| CADCHF.pro | +1,55 | −3,86 | 3,82 |
| EURUSD.pro | −2,86 | **+0,49** | 0,74 |

**2,32 %/an = 0,64 bp/jour**, pour un coût payé **une fois** (1,25 bp). Sur une
détention de 30 jours : 19 bp d'avantage contre 1,25 bp de coût. Rapport ≈ 15×,
là où l'intraday était à 0,07×.

**Mais le courtier prélève lourdement** : AUDJPY long +2,32 / short −4,57 → le
mid implicite est ≈ −1,1 %/an. Un portage neutre au dollar paie donc ~1,1 %/an
par jambe en marge, ce qui mange l'essentiel du différentiel brut. Et le risque
n'est plus le coût mais la **direction** (l'AUDJPY fait ~60 bp/jour pour
0,64 bp/jour de portage). C'est une prime de risque, pas un arbitrage — avec ses
krachs connus (2008, CHF 2015).

## 7. Revue adverse

- **Le résultat central (§5) est-il un artefact ?** Le coût utilisé est le spread
  *live* mesuré, pas l'archivé (H4 réfutée) — donc conservateur. Les 25 cellules
  du tableau ont été regardées : avec 25 tests, on attend ~1 faux positif à 2σ.
  Mais la *structure* (zéro en intraday, négatif au jour) est cohérente sur 4
  instruments sur 5. C'est un argument de forme, pas une preuve.
- **La réversion quotidienne est-elle du data mining ?** Non, l'effet est
  documenté en finance (short-term reversal). Mais l'or à 10 ans dit zéro : le
  mécanisme n'est donc **pas** universel et ne se présume pas.
- **Le portage est-il déployable ?** Le prélèvement du courtier (~1,1 %/an par
  jambe) peut annuler le différentiel. Non mesuré à ce stade.
- **Le coût de 0,07 bp est-il trop beau ?** n = 53, un mois. Le vrai chiffre est
  « ≪ 2,50 », pas « 0,07 ».
- **Un baselin plus simple suffit-il ?** Oui, et c'est le point : le baseline
  honnête n'est pas « un modèle plus malin », c'est « le même signal sur
  l'instrument le moins cher, à l'horizon où le coût disparaît ».

## 8. Décision : instruments et modèle

### Instruments retenus (par rapport avantage/coût mesuré)

| rang | instrument | pourquoi |
|---|---|---|
| **1** | **US100.pro** | le moins cher de tous : 0,54 bp, **0,5 % de R** ; 344 j de M1 ; l'avantage dépasse le coût dès 4 h |
| **2** | **US500.pro** | 1,01 bp, 1,7 % de R ; 344 j M1 **+ 215 j de ticks réels** |
| **3** | **GOLD.pro** | pas une cible mais la **puissance de contrôle** : 9,9 ans, le seul historique capable de trancher |
| **4** | **OILWTI.pro** | 3,4 ans, le seul non-Gold avec > 1 an ; contrôle secondaire |
| 5 | les 20 paires FX | 1 an seulement ; utiles pour le portage, pas pour la réversion |

**Écartés :** tout le crypto (spread 20–292 bp) ; `EURUSD` sans suffixe (non
traitable, série différente) ; la dispersion US100/US500 (§5).

### Le modèle : « coût d'abord », basse fréquence

Trois mécanismes, gelés, testés dans cet ordre. Aucun ne se déploie avant qu'un
IC95 hors échantillon exclue zéro.

- **P1 — Réversion quotidienne sur US100.** *La seule cellule où l'arithmétique
  ferme* (6,06 bp contre 1,08 bp). Signal faible (t −0,57) et l'or à 10 ans
  réfute la version universelle → doit être testé **sur US100 spécifiquement**,
  avec un holdout jamais ouvert.
- **P2 — Portage (structurel).** *Le seul mécanisme dont l'avantage dépasse le
  coût de 15×.* Le risque est directionnel, pas de coût. Première mesure à faire :
  le **prélèvement réel du courtier**, sur les swaps effectivement crédités dans
  l'historique, avant toute hypothèse.
- **P3 — Porte de régime de volatilité.** On ne prédit pas la direction mais la
  **volatilité**, qui est réellement prévisible (clustering). Elle décide quand
  le moteur s'allume. À appliquer **d'abord à Gold**, où l'edge est déjà prouvé —
  c'est le seul endroit où une amélioration est directement monétisable.

### Rejeté, avec preuve

| piste | raison |
|---|---|
| Tout intraday, tout instrument | avantage 0,00–0,07 bp contre 1–10 bp de coût (§5) |
| Clone Gold → US500 | signal plat (IC signé contient zéro) |
| Clones crypto | spread 8× au-dessus du budget |
| Dispersion US100/US500 | signal 30σ mais 20× sous le coût |
| Sortie « sans stop » de Jev | positive mais non bornée |

### Le préalable, avant tout le reste

**Recaler le coût sur 0,07 bp mesuré** au lieu de 2,50 bp. Cela ne coûte rien,
s'applique aussi à Gold, et **change le verdict de Jev** : son edge brut (+0,068 R,
IC [0,015 ; 0,123]) n'était tué que par cette hypothèse.

## 8 bis. Résultat — US500.pro, réversion quotidienne : REJETÉ

Test pré-enregistré, `research/us500_daily.py` → `research/us500_daily.json`.
245 jours quotidiens (2026-01-05 → 2026-12-11). Coût **1,89 bp** aller-retour,
mesuré sur **31,5 millions de ticks réels** (spread médian 0,945 bp, cohérent
avec le live 1,01 bp). Découpage gelé : 147 j entraînement / 36 j validation /
62 j holdout **resté fermé**.

| choix sur l'entraînement seul | validation |
|---|---|
| momentum, k=5 → +5,28 bp (réussite 51,4 %) | **−12,65 bp, réussite 29,0 %, IC95 [−19,79 ; −8,14]** |

**Le meilleur candidat de l'entraînement s'inverse hors échantillon et devient
significativement négatif.** Les 8 cellules d'entraînement sont dispersées avec
des IC énormes (−24 à +20 bp) : c'est la signature du bruit, pas d'un signal.
Le holdout n'a pas été ouvert — la validation rejette déjà, l'ouvrir ne servirait
qu'à le brûler.

Décomposition secondaire (gelée) : gap de nuit −2,33 bp en entraînement / +1,61
en validation ; séance +8,18 / +1,86. Les deux positifs en séance, mais
**incohérents entre les deux segments** et il s'agit de la dérive haussière du
marché (du bêta), pas d'un signal : on ne peut pas la revendiquer comme un modèle.

> **US500.pro est rejeté comme instrument directionnel quotidien.** Loi du
> horizon : son seul horizon arithmétiquement viable était 1 jour ; ce jour-là
> est maintenant mesuré et négatif.

### US100.pro — même test : non concluant, mais positif

Mêmes seuils gelés, coût **1,08 bp** (2 × la cotation live ; pas de cache de
ticks pour cet instrument).

| | valeur |
|---|---|
| choix sur l'entraînement | contrarien, k=10 → +7,07 bp (51,1 %) |
| **validation** | **+5,50 bp, réussite 57,7 %, IC95 [−2,00 ; +11,92]**, n = 26 |

**L'intervalle contient zéro : rien n'est démontré.** Mais le signe est l'inverse
d'US500 et l'ordre de grandeur est celui attendu (6,06 bp prédits par la loi du
horizon contre 5,50 observés). C'est la seule cellule du projet où la prédiction
et la mesure se rejoignent — sur 26 jours. À surveiller, pas à déployer.

Contrôle secondaire : la dérive de séance est positive et **cohérente** sur les
deux segments (+9,17 en entraînement, +7,58 en validation). C'est la prime de
risque actions, pas un signal : la revendiquer comme modèle serait du bêta.

### Sonde de glissement EURUSD : abandonnée

`research/slippage_probe.py` a été relancée en session ouverte : **12 essais,
0 déclenchement** (l'EURUSD ne parcourt pas 5 bp en 180 s), aucun ordre laissé.
La sonde synthétique ne produit rien sur cet instrument. La mesure par les fills
réels du système (§3, médiane 0,07 bp sur 53 sorties) est la bonne méthode et
reste la référence. **La sonde est abandonnée, pas relancée.**

## 8 ter. Résultat — portage : PREMIER MÉCANISME À ESPÉRANCE POSITIVE

`research/carry_backtest.py` → `research/carry_backtest.json`. 296 jours communs,
2026-01-01 → 2026-12-13, M1 réel. Coût = demi-spread à l'entrée, payé une fois.

**Le barème du courtier est confirmé par les fills.** Sept sorties portent un swap
réel ; ils reproduisent le barème publié (`USDJPY` long +1,66 %/an → +4,06 USD sur
1 lot et 1 jour ; `EURUSD` long −2,86 %/an → −6,69 USD). La marge implicite du
courtier est **≈ 1,15 %/an par jambe**, constante sur toutes les paires.

Taux implicites déduits : **AUD 4,66 > USD 4,01 > GBP 3,86 > CAD 2,68 > EUR 2,39
> JPY 1,21 > CHF 0.**

| panier | total | dont FX | dont portage | coût | vol | Sharpe | DD |
|---|---:|---:|---:|---:|---:|---:|---:|
| toutes les paires à portage positif (14) | +3,49 % | +2,13 | +1,49 | −0,13 | 3,27 % | 0,91 | −1,88 % |
| **propre : AUD/USD/GBP contre CHF/JPY (6)** | **+6,16 %** | **+3,54** | **+2,61** | **−0,05** | **4,58 %** | **1,11** | **−2,13 %** |

**Le portage seul (+2,61 %) est structurel** — c'est un paiement, pas une
prédiction. Rapporté à la volatilité, il donne un **Sharpe attendu de 0,57**. Le
1,11 réalisé vient d'une année FX favorable : **il ne faut pas le retenir**.

Robustesse : **8 mois positifs sur 12**, pire mois −1,05 %, premier semestre
+4,41 % / second +1,46 %. Positif sur les deux moitiés, mais affaibli.

**Revue adverse.** Un an, un régime calme, **aucun krach de portage dans
l'échantillon** — or c'est le risque connu du mécanisme (2008, CHF 2015). Le
drawdown de −2,13 % ne dit rien de ce qui se passerait dans un débouclage. Le
Sharpe de 0,57 est modeste : Gold reste très supérieur par unité de risque.
Il faut du levier pour que ça compte, et le levier multiplie exactement le risque
de krach.

**Ce que ça vaut quand même :** c'est le **premier mécanisme du projet à espérance
positive, et il est décorrélé de Gold**. C'est un second moteur, pas un
remplacement.

## 8 quater. Porte de volatilité sur Gold : REJETÉE — et une découverte plus grave

`research/gold_vol_regime.py` + `research/gold_geometry_scale.py`.
Rejeu du moteur Scraper Gold sur **2018-2026**, un an à la fois, 7 909 trades.

### 1. La porte de volatilité ne prédit rien

À chaque entrée on associe le régime de volatilité observé **avant** l'entrée
(amplitude M15 médiane sur 24 h), rapporté à la référence du moteur (839 cents).

Première lecture, trompeuse : le décile de volatilité le plus haut affiche
**+2 693 cents/trade et 62,6 % de gagnants**, soit **96 % du profit total**. On
croirait la porte démontrée. **C'est faux** : ce décile est fait à 77 % de 2026.

Hors 2026, les quintiles de régime donnent, en R moyen :
**−0,10 · −0,05 · +0,31 · +0,12 · −0,03**. Aucune relation monotone. **Rejeté.**

### 2. Rendre la géométrie proportionnelle n'aide pas non plus

Constat de code : `engine.OFFSETS` sont des distances **absolues** (arrêt 300 à
950 cents selon le moteur et le sens), ni proportionnelles au prix ni à la
volatilité. L'or passant de 1 267 $ (2018) à 4 352 $ (2026), le rapport
`distance d'arrêt / amplitude M15` s'est resserré de **9,66 à 1,26**.

Test gelé : mêmes rejeux, seules les distances sont mises à l'échelle du niveau
de prix de l'année (ancrage 2026). Résultat sur 2018-2025, à risque égal :
**+13,81 $ en base contre −2,62 $ avec géométrie proportionnelle.** La variante
**dégrade**. **Rejeté aussi.**

### 3. Ce que le diagnostic a trouvé à la place

| année | trades | résultat | R moyen | gagnants | arrêt / M15 |
|---|---:|---:|---:|---:|---:|
| 2018 | 1 366 | −168 639 | −0,17 | 49,9 % | 9,66 |
| 2019 | 1 322 | −134 030 | −0,12 | 48,0 % | 9,09 |
| 2020 | 728 | −145 200 | −0,30 | 47,7 % | 4,27 |
| 2021 | 449 | +25 682 | +0,06 | 51,0 % | 4,88 |
| 2022 | 1 716 | +353 831 | +0,36 | 52,7 % | 5,11 |
| 2023 | 1 295 | −66 641 | +0,02 | 52,3 % | 5,26 |
| 2024 | 486 | +139 541 | +0,59 | 55,8 % | 4,44 |
| 2025 | 191 | −2 083 | +0,27 | 48,2 % | 2,86 |
| **2026** | **356** | **+2 206 860** | **+8,23** | **77,0 %** | **1,26** |

> **2018-2025 : +2 461 cents sur 7 553 trades — rien.** 2026 seule : +2 206 860,
> soit **96 % du résultat du rejeu sur neuf ans**. Le rejeu de neuf ans est un
> résultat d'**un an**.

Et le projet n'a jamais testé ces années : les fenêtres scellées de sa propre
validation (`SG-V1`, `E177`, la fenêtre 2024.03→06) sont **toutes en 2024**, la
fenêtre de développement en 2026.

**Ce que ce n'est pas.** Ce n'est pas « Gold est cassé » : Gold tourne en réel et
gagne. C'est « la preuve de neuf ans n'existe pas » — elle repose sur une année
exceptionnelle, et la période antérieure n'a jamais été confrontée au natif.

**Réserve.** La parité du rejeu n'a été démontrée que sur les fenêtres 2024 et
2026. Sur 2018-2023 le rejeu n'a pas été confronté au natif : l'imputation de ces
années est donc indicative. **C'est précisément pour ça que la période antérieure
doit être testée avant toute conclusion sur le moteur.**

## 9. Protocole (identique pour chaque mécanisme, non négociable)

1. **Geler** seuils, fenêtre et critères **avant** de regarder.
2. **Walk-forward** avec embargo ; aucun paramètre choisi sur la fenêtre d'évaluation.
3. **Coût réel mesuré** (spread live + 0,07 bp de glissement), jamais l'archivé.
4. **IC par blocs** (instrument × jour), 20 000 tirages.
5. **Un holdout final**, ouvert une seule fois ; s'il est contaminé, le dire.
6. **Critère de succès :** IC95 > 0 net de coût, sur chaque segment, **avant et
   après** exclusion du meilleur instrument.

## 10. Limites

- 1 an de M1 pour les indices : ~200 jours indépendants. Faible puissance.
- Le glissement mesuré repose sur 53 fills d'un mois.
- Le tableau §5 est un **majorant** : une vraie stratégie capte moins que |AC| × σ.
- Le portage n'a pas été mesuré en net ; seul le barème du courtier est connu.
- Aucun de ces mécanismes n'a été testé. Rien ici n'est un résultat de
  rentabilité — ce sont des hypothèses avec une arithmétique qui ferme.

## 11. Prochaine action

1. Recaler le modèle de coût (gratuit, débloque le verdict de Jev).
2. **P1** : réversion quotidienne US100, walk-forward, holdout gelé — hors ligne, gratuit.
3. **P2** : mesurer le portage net réellement crédité dans l'historique des deals.
4. **P3** : porte de volatilité appliquée à Gold, où l'edge est déjà prouvé.
