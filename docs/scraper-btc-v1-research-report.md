# BTC V1 — rapport de recherche : un BTCUSD est-il rentable ?

**15 décembre 2026 · mesure hors ligne uniquement.** Aucun ordre, aucun déploiement,
aucune modification de production. Le clone BTC reste **non validé** et en observation.

> **Verdict : rejet au titre des critères gelés.** Le simulateur produit un P&L
> historique brut positif, mais **aucune preuve exploitable** que le pivot prédit
> BTC après coûts, et la valorisation réaliste est **négative**. Rejet sur les
> preuves actuelles — pas preuve d'absence d'edge universelle.

## 0. Découverte décisive (mesure sur compte démo, 15/12)

Les ticks archivés **ne portent pas le spread réellement payé**.

| mesure, même instrument, **même fenêtre de 9 minutes** | spread |
|---|---:|
| Historique de ticks (`copy_ticks_range`, source de l'archive) | **0,45 bp** |
| Tick courant (`symbol_info_tick`, ce qui s'exécute) | **20,11 bp** |
| Médiane sur 30 sondes à 1 s | **20,11 bp** (min 20,09) |

Quatre ordres réels sur démo (volume 0,001) le confirment : le courtier exécute
**très bien** — glissement 0 à 0,18 bp, stops remplis à 0,04–0,08 bp du niveau —
mais **au spread large**.

| | bp de prix |
|---|---:|
| Edge mesuré | **2,51** |
| **Spread payé à l'aller-retour** | **20,11** |
| **Résultat** | **−17,6** |

**La stratégie est 8× sous son coût de rupture.** Cela explique d'un coup : le
B1 négatif, la difficulté de la porte à confirmer, et l'inactivité du pilote ETH
(spread ETH mesuré à **34 bp** en direct, contre 0,5–3 bp archivés : sa porte, qui
exige un spread ≤ 10 % de R, refuse tout).

**Conséquence : toute la ligne « clones crypto » est invalide à ce courtier**, quel
que soit le signal. Ce n'est pas un problème de stratégie, c'est un problème de
coût d'accès au marché. Gold (1,46 bp) et EURUSD (0,84 bp) ne sont pas concernés.

Ce rapport a été **corrigé après revue adverse**
(`docs/superpowers/plans/2026-12-15-btc-v1-adversarial-review.md`). Les
corrections sont signalées **[corrigé]**.

## 1. Question

`scraper-btc` (clone de la géométrie or) montre +70,96 R en 2025 et +123,06 R en 2026
sur ticks exécutables. La question : **cet edge survit-il à la robustesse, aux coûts
et à une exécution réelle ?**

## 2. Méthode

Harnais `research/btc_v1/` au-dessus du replay de clone existant. Ticks archivés
`data/tick-cache/BTCUSD`, **475 jours, 2025-01-02 → 2026-12-11**. **[corrigé]**
La collecte se fait par **fenêtres de 10 minutes vérifiées** (~144/jour), pas
« 1 000 fenêtres par jour ». M1 du testeur en chauffe de 45 j pour les pivots.
Aucun paramètre choisi sur une fenêtre d'évaluation ; le clone est fixe et les
coupes sont descriptives.

## 3. Reproduction — **[corrigé] réexécution, pas réplication indépendante**

| fenêtre | trades | net R | edge signé IC95 |
|---|---:|---:|---|
| 2025-02-16 → 12-31 | 906 | **+70,958** | +0,0217 % [0,0114 ; 0,0322] |
| 2026-02-16 → 12-11 | 1 001 | **+123,056** | +0,0292 % [0,0192 ; 0,0388] |

Identiques aux verdicts publiés, **mais avec le même moteur, les mêmes archives et
le même bootstrap**. Cela contrôle l'agrégation et une dérive grossière, **ni les
fills ni le moteur**. `tests/test_btc_v1_research.py` verrouille 9 jours / 49 trades
déjà vus : test de non-régression utile, pas une validation.

**Contrôle de dépendance temporelle** (bootstrap par blocs mobiles de 5/10 jours,
zéros inclus, 20 000 tirages) : l'IC du signé B0 **survit** — 2025 [0,0101 ; 0,0367] %
et [0,0096 ; 0,0365] % ; 2026 [0,0168 ; 0,0417] % et [0,0171 ; 0,0404] %. L'IC iid
d'origine était donc optimiste mais le constat tient.

## 4. Robustesse — l'edge est large, pas concentré

415 jours avec trades, 2 080 trades, **+194,7 R** (B0).

| contrôle | résultat |
|---|---|
| Déciles de trades positifs | 9 / 10 (pire décile −3,59 R) |
| Mois positifs | 19 / 23 — **[corrigé] 16/23** après déduction d'un coût constant de 0,026 R |
| Moteurs positifs | 4 / 4 (A +70,3 · B +38,5 · C +56,5 · D +29,4) |
| Jours de semaine positifs | 5 / 5 |
| Concentration | 5 plus gros trades = 9,4 % du net ; +176,4 R sans eux |
| Plus gros gain | +3,67 R |
| Drawdown max | −12,1 R (ordre des entrées) — **[corrigé] −12,34 R** dans l'ordre des clôtures |
| Heures UTC | trades sur les 24 heures |

**[corrigé]** Les quatre « moteurs positifs » ne sont **pas quatre réplications** :
mêmes trades, mêmes cotations, même famille de pivots. Les quatre « semestres » sont
des sous-périodes descriptives, sans entraînement ni embargo — **pas un walk-forward**.

## 5. Régimes — descriptif seulement

| volatilité réalisée 60 min avant l'entrée | trades | net R | R/trade |
|---|---:|---:|---:|
| basse (< 0,599 %) | 691 | +29,7 | +0,043 |
| moyenne | 691 | +72,9 | +0,106 |
| haute (≥ 1,001 %) | 691 | +92,4 | +0,134 |

Sessions UTC : 00–08 +60,4 R (704) · 08–13 +25,3 R (446) · 13–21 +68,4 R (834) ·
21–24 +40,7 R (96).

**[corrigé]** Ces seuils sont appris **sur tout l'échantillon de fills** et la
fenêtre de 60 min est tronquée à minuit sans contrôle de trou. Les trois terciles
positifs sont descriptifs ; ils ne renseignent pas sur un filtre appliqué **au
placement**, après coûts. Le 21–24 UTC (96 trades) a un support suspect.

## 6. Exécution — le point qui décide **[corrigé]**

Le moteur comptabilise un stop déclenché **au prix de l'ordre** et une sortie
protectrice **au prix exact du SL/TP**. Une exécution réelle paie la cotation traversée.

**Politique B1** : mêmes placements, mêmes déclencheurs, seuls les prix changent —
entrée au côté exécutable du tick qui franchit, sortie SL au côté liquidable du tick
qui déclenche le **SL actif** (le trailing déplace le stop), TP au niveau sans
amélioration, sortie marché inchangée (le moteur cote déjà le côté liquidable).

Trois erreurs de mesure de la première version ont été corrigées : seuil de sortie
pris sur le **SL initial** au lieu du SL actif ; sortie marché revalorisée alors que
le moteur l'avait déjà fait ; jointure du tick déclencheur approximative. Après
correction, la jointure est exacte (`unmatched_trigger_ticks: 0`) et le résultat
est **plus sévère** que la version buguée (−83,2 R contre −29,2 R).

| valorisation, **même cohorte appariée** | trades | net R | R/trade | gagnants |
|---|---:|---:|---:|---:|
| B0 (moteur) | 2 080 | **+194,7** | +0,0936 | 57,5 % |
| B1 (cotations observables) | 2 080 | **−83,2** | **−0,040** | 42,6 % |
| B1 après 1 pb de commission | 2 080 | — | **−0,066** | — |

Delta apparié **−0,1336 R/trade**, qui se décompose exactement en glissement
d'entrée + sortie (contrôle d'identité : `entry_adv + exit_adv = R_B1 − R_B0`).

Glissement aller-retour : entrée **moyenne 0,087 R / médiane 0,033 R**,
sortie **moyenne 0,047 R / médiane 0,024 R**. **20,3 % des entrées** et **11,8 %
des sorties** ont un glissement adverse supérieur à 0,1 R.

Jours positifs : B0 **252/475**, B1 **169/475**.

### Ce que le test de résolution montre — et ne montre pas **[corrigé]**

En gardant 1 tick par 1/2/4/8 s, le glissement médian passe de 0,032 à 0,055 R et
B0 de +17,0 à +36,7 R. **Mais le sous-échantillonnage change aussi les placements,
les trades retenus et les sorties** (83 → 75 trades). Ce n'est donc **pas** une
dégradation sur des trades appariés, et **cela ne démontre pas que B1 surestime le
coût réel**. Cela montre seulement une **sensibilité à la résolution**.

**Conséquence honnête :** le prix réellement servi n'est pas observé. B1 corrigé est
le **meilleur témoin économique hors ligne**, **pas une borne** : le fill réel peut
tomber des deux côtés. C'est l'avertissement A1 du registre, confirmé.

Un cas documenté : le 2026-07-06, un achat stop à 63 886,83 (placé à 18:00, marché
63 547) voit son niveau franchi pendant un trou d'archive de **1 200,738 s**
(20:49:59.376 → 21:10:00.114), suivi de la plage 23h–00h locale que le moteur ne
trade pas ; le moteur traite le tick de 22:05:00.117, à 64 317.

## 7. La porte de confirmation V1 sur BTC

| fenêtre | jours | armements | entrées | clôtures | net R | gagnants |
|---|---:|---:|---:|---:|---:|---:|
| 2026-09-01 → 12-11 | 74 | 767 | 28 | 28 | **−16,4** | 25,0 % |
| 2025-06-01 → 09-30 | 87 | 1 286 | 45 | 42 | **+9,0** | 47,6 % |

**[corrigé]** Cela condamne **ces replays seulement**, et le signe n'est même pas
stable entre les deux. Ils utilisent la géométrie de sortie **ETH** (15 min, −1 R,
TP 10 R), pas les sorties BTC ; les armements ne sont pas les placements B0 ; il
n'y a **pas de témoin unilatéral apparié**, donc la perte (ou le gain) ne peut pas
être attribuée à la double confirmation. Le funnel est très étroit : ~3,6 % des
armements deviennent des entrées.

## 7bis. Sensibilité aux paramètres — aucun réglage ne sauve le résultat

Perturbations de groupe (±10 %, ±20 %) sur 57 jours d'entraînement et 37 jours
d'évaluation séparés par un jour d'embargo (baseline : +34,71 R / +34,11 R) :

| groupe perturbé | delta entraînement | delta évaluation |
|---|---:|---:|
| offsets | −6,8 à −14,9 | +1,0 à −9,4 |
| trailing | +1,2 à −4,1 | **−1,6 à −4,4** |
| spread gates | ≈ 0 | ≈ 0 |
| ages | −0,1 à −2,6 | +0,7 à −3,5 |

**Aucune perturbation n'améliore à la fois l'entraînement et l'évaluation.** Le
trailing dégrade systématiquement l'évaluation. Il n'y a donc **pas de réglage
facile** qui rendrait le clone rentable — et c'est une bonne nouvelle
méthodologique : le résultat négatif ne vient pas d'un paramétrage mal choisi.

**Ablation H05 (supprimer le trailing, garder SL/TP)** — candidat n° 1 du registre,
71 jours d'entraînement / 47 d'évaluation :

| | trades | net R | R/trade | gagnants |
|---|---:|---:|---:|---:|
| baseline, entraînement | 304 | +2,64 | +0,009 | 53,9 % |
| baseline, évaluation | 226 | +48,89 | +0,216 | 64,2 % |
| sans trailing, entraînement | 274 | **−0,79** | −0,003 | 29,2 % |
| sans trailing, évaluation | 195 | **+72,19** | +0,370 | 41,5 % |

Delta : **−3,43 R en entraînement, +23,29 R en évaluation**. Le candidat
n'améliore **que** la fenêtre d'évaluation — exactement le cas que les critères
gelés rejettent. Le taux de gagnants s'effondre (64 % → 42 %) pendant que le net
monte : le profil devient dépendant de quelques grosses extensions. **Rejeté.**

*Limite de cette ablation :* la métrique de queue (pire décile) vaut −1,0 R dans
les deux bras et ne discrimine rien ; l'ES90 du registre n'est pas correctement
implémenté ici.

## 8. Limites de données

1. **Week-end non mesuré.** 475 jours **tous lun–ven**, zéro week-end, et
   **32 jours ouvrés absents** entre les bornes. Le clone a `weekend_block=False` :
   il traderait le week-end. **~203 jours (29 % du calendrier) non mesurés.**
2. **Résolution de ticks** : médiane 748 ms, p95 1 603 ms, **18,3 % des intervalles
   dépassent 1 s** — sur **48 jours** seulement, et 0,00 % est un arrondi, pas une
   absence de trous. **[corrigé]** C'est une fraction d'**intervalles**, pas de
   sondages périmés : en cadence uniforme, il faut pondérer par Σmax(Δt−1 s,0)/ΣΔt.
3. **Trous d'archive** concentrés 20–23 h UTC.
4. **Resets quotidiens** : book et solde neufs chaque jour ; positions et ordres
   censurés à minuit ne sont pas comptés.
5. **Financement absent** du R publié (le moteur l'applique au solde, pas à
   l'indicateur par trade).
6. **Sélection sur 5 clones** (US100 non mesurable) : BTC est le survivant du
   criblage, et les deux fenêtres ont été vues. Un IC nominal ne corrige pas la
   sélection ni la multiplicité des coupes.

## 9. Verdict

> **Rejet au titre des critères gelés.** Ceux-ci exigeaient, pour retenir un
> candidat : R net après 1 pb > 0 sur **chaque** segment walk-forward, IC du R
> moyen et du signé positifs, indépendance vis-à-vis d'un seul moteur, aucun
> réglage sur évaluation. **Aucun n'est démontré :** B0 est descriptif, B1 est
> négatif, le replay de porte est négatif et hybride.

Ce qui est **établi** : le signal prédit le sens de BTC de façon stable dans le
simulateur (bootstrap par blocs, 4 sous-périodes, 9/10 déciles).
Ce qui **n'est pas établi** : que cet edge survive aux fills réels, ni qu'il
provienne du pivot plutôt que de la sélection.

« Non déployable » est juste ; **« prêt pour un test prospectif » serait trop
indulgent** : des données neuves sont nécessaires, mais un contrôle hors ligne
corrigé peut déjà suffire à écarter un candidat.

## 10. Recommandation

### L'arithmétique qui décide

| | bp de prix |
|---|---:|
| Edge mesuré (0,094 R × R médian 26,8 bp) | **2,51** |
| Coût incompressible : spread aller-retour | 0,48 |
| Commission estimée (1 pb ≈ 0,026 R) | ~0,70 |
| **Marge disponible pour le glissement et la latence** | **~1,3** |

**Le coût minimum possible (spread + commission) mange déjà ~47 % de l'edge.**
Tout délai ou glissement au-delà de ~1,3 bp annule le reste.

### Ce que coûte chaque mécanisme d'entrée

| mécanisme | coût d'entrée mesuré | verdict |
|---|---:|---|
| Stop du clone (B1) | 3,6 bp | **dépasse le budget** |
| **Double confirmation V1** (bid ET ask au-delà) | **1,14 bp médian / 1,61 moyen** | **à la limite** |
| Ordre au marché unilatéral | non mesuré proprement | **seule piste** |

Mesuré sur les **mêmes 315 placements** que le clone (24 jours) : 11 entrées
confirmées (**3,5 %** du débit), pénalité d'entrée **1,14 bp médiane, 1,61 bp en
moyenne, p90 3,05 bp** ; **36,4 % des entrées dépassent le coût de rupture** ;
délai médian après le fill du moteur **3,06 s** (p90 11,4 s).

**Conclusion : la double confirmation est à la limite de l'incompressible.**
Elle exige que le prix dépasse le niveau de plus que le spread, puis entre à
l'ask : elle paie le spread *et* le mouvement. Sa pénalité médiane (1,14 bp) tient
dans la marge (~1,3 bp) mais sa moyenne (1,61 bp) la dépasse, et un tiers des
entrées sont au-delà. Sur l'ETH (risque plus large) ça passait ; sur BTC l'edge
est trop mince **et le débit s'effondre à ~0,5 entrée/jour**.

### La seule piste qui garde une marge

Une **entrée au marché sur franchissement unilatéral**, sans attendre la
confirmation bilatérale. Coût théorique ≈ demi-spread + latence ≈ 0,5 bp, soit une
marge d'environ **2 bp par trade**. Mais cela dépend entièrement du **fill réel**,
que l'archive ne peut pas mesurer.

**Le test décisif tient en 20 à 30 ordres sur démo** : comparer le prix
d'exécution à la cotation au moment de l'envoi. C'est une observation, pas une
nouvelle archive.

1. **Ne rien activer.** `scraper-btc` reste non validé, en observation, 0 ordre.
2. **Ne pas empiler** H05 + H08 + H10 sur cette archive.
3. **[corrigé]** L'argument « un ordre au marché a un prix connu et borné » n'a
   **pas été testé** ici et ne doit pas fonder une architecture. Le test le moins
   coûteux qui le trancherait : mêmes intentions admissibles, **mêmes sorties BTC**,
   même spread, frais et délai, **double confirmation vs un seul côté**, plus
   +500 ms injecté après décision, net/jour avec les zéros.
4. **Si un jour on veut un BTCUSD** : d'abord l'oracle synthétique, puis un
   manifeste d'archives, puis un protocole prospectif 7 j/7 avec fills **réels** —
   seul moyen de mesurer le glissement et le week-end.

## 11. Ce qui changerait le verdict

- Un glissement réel d'entrée mesuré **< 0,05 R** sur fills réels ;
- une couverture week-end montrant un edge du même signe ;
- un test propre de H10 (porte V1 + **sorties BTC**) positif sur des données neuves ;
- une règle de sélection multiclone reconstructible, avec Holm sur les candidats.

## Annexe — artefacts

`research/btc_v1/` : `baseline.py`, `collect.py`, `analyze.py`, `regimes.py`,
`fill_realism.py`, `tick_density.py`, `gate_replay.py`, `sensitivity.py`,
`ablation.py`, `run_all.py`.
JSON : `baseline.json`, `stability.json`, `regimes.json`, `fill_realism_full.json`,
`tick_density.json`, `gate_replay.json`, `trades.json`.
Revue adverse : `docs/superpowers/plans/2026-12-15-btc-v1-adversarial-review.md`.
Registre d'hypothèses : `docs/superpowers/plans/2026-12-15-btc-v1-hypotheses.md`.
