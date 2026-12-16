# ETH V1 — première lecture de la cassure de range

Le candidat est branché **dans le code de la V1**, derrière
`CTB_ETH_PILOT_SHADOW=1` (désactivé par défaut). Le miroir accepte le même
flux bid/ask que la V1 et écrit des événements `eth_v1_shadow` en SQLite.
Il n’envoie pas d’ordres, même si les deux côtés confirment. Aucun
déploiement ni réglage de la démo n’a été effectué.

## 7–11 décembre 2026 UTC, archives déjà consultées

367 812 cotations échantillonnées : première cotation archivée de chaque
seconde. Deux portefeuilles simulés indépendants, même logique de
confirmation et de sortie, même grille de coûts. La référence et le
candidat produisent leurs propres opportunités ; ce n’est pas un test
apparié intention par intention.

| Bras | Intentions armées | Clôtures | +1 pb | +2 pb |
|---|---:|---:|---:|---:|
| V1 pivots | 82 | 1 | −0,18 R | −0,21 R |
| V1 range ETH | 892 | 55 | −26,88 R | −28,41 R |

| Range ETH, session d’armement UTC | Clôtures | +1 pb |
|---|---:|---:|
| 00–08 | 19 | −3,56 R |
| 08–13 | 13 | −5,02 R |
| 13–21 | 21 | −16,16 R |
| 21–24 | 2 | −2,14 R |

Le candidat augmente le débit, mais ne montre pas d’avantage sur cette
semaine. Le témoin à une seule clôture n’est pas un étalon de rendement
fiable. Aucun seuil ni aucune session n’est sélectionné d’après ce
rejeu. Le réglage de risque est calculé à partir de la volatilité ETH
passée ; il ne s’agit pas d’un ajustement de paramètres sur le P&L.

Le harnais a utilisé des M1 bid reconstruites depuis les ticks archivés
en UTC pour les deux bras : son contrôle de fin de plage n’a pas retenu
le M1 du testeur, qui s’arrête le vendredi à 21:58 UTC. Les barres
encore ouvertes sont exclues. Le rejeu approximatif ne modélise ni la
file d’attente RPC, ni les fills MT5. Les signaux non mesurés et non
résolus à la fin sont comptés séparément. Le test prospectif figé n’a
pas été lu ou modifié.

```bash
.venv/bin/python -B -m research.ea_analysis.scraper_gold.eth_v1_shadow_replay \
  2026-12-07 2026-12-11
```

## Deuxième fenêtre : 9–20 novembre 2026 UTC

791 069 cotations échantillonnées sur 10 séances, mêmes règles, aucun
ajustement après le premier résultat.

| Bras | Clôtures | +1 pb | +2 pb |
|---|---:|---:|---:|
| V1 pivots | 3 | +0,10 R | +0,03 R |
| V1 range ETH | 143 | −23,62 R | −28,67 R |

Trois positions range entrées sans sortie mesurable sont exclues du P&L,
pas comptées à zéro. La session `13–21` passe de +0,31 R en novembre à
−16,16 R en décembre à +1 pb ; à +2 pb elle est déjà négative en novembre.
Le léger positif de `21–24` en novembre ne tient pas en décembre et ne
repose que sur neuf clôtures sur les deux fenêtres.

**Bilan exploratoire :** 198 clôtures range, **−50,50 R à +1 pb**
(−0,255 R/clôture), **−57,08 R à +2 pb**. Par différence entre les deux
scénarios de coûts, **−43,91 R avant frais additionnels**, spread bid/ask
inclus. Les pertes ne sont donc pas expliquées par le seul coût additionnel.
La référence pivots ne totalise que quatre clôtures : aucune conclusion
sur son avantage. Ce candidat ne remplace pas l’entrée V1.

## Diagnostic : entrée ou stop ?

Mêmes 201 entrées simulées du range et mêmes cotations échantillonnées.
En parallèle de la sortie V1, on valorise chaque entrée à 1, 5 et 15 min
**sans stop ni TP**, sans modifier les entrées suivantes. On prend le
premier bid (long) ou ask (short) à l’échéance, avec une tolérance de
5 s, en annulant les mesures restantes après un trou de plus de 30 s.
Spread bid/ask inclus, coût additionnel de 1 pb aller-retour ; le
milieu bid/ask sert de mesure directionnelle non exécutable.

| Horizon | Mesurées / 201 | Novembre, net | Décembre, net | Total net | Total au milieu bid/ask |
|---|---:|---:|---:|---:|---:|
| 1 min | 200 | −14,53 R | −5,08 R | −19,61 R | +1,44 R |
| 5 min | 198 | −16,46 R | −11,97 R | −28,43 R | −6,92 R |
| 15 min | 198 | −7,67 R | −11,83 R | −19,50 R | +0,98 R |

Sur les **mêmes 198 entrées** mesurées des deux côtés à 15 min : **−50,50 R
avec les sorties V1**, contre **−19,50 R à durée fixe**, soit +31,00 R
d’écart mais toujours une perte. Seulement **4 sur 81** sorties au stop
sont bénéficiaires à 15 min sans ce stop. Le pire mouvement adverse
exécutable médian sur 15 min est de 0,99 R en novembre et de 1,11 R en
décembre. Au milieu bid/ask, le signe à 15 min s’inverse entre les
fenêtres (+5,81 R puis −4,83 R).

**Conclusion :** la sortie au stop amplifie la perte dans ce rejeu, mais
élargir le stop ne résout pas l’absence d’avantage exploitable à ces
horizons. Priorité au signal d’entrée, sans choisir le meilleur horizon
ni sélectionner une session d’après ces archives. Le test fixe mesure
des trajectoires sur un ensemble d’entrées gelé ; ce n’est pas le backtest
d’une stratégie réellement exploitable sans stop.

Contrôle : armements, entrées et P&L de référence reproduits à l’identique
sur les deux fenêtres ; les horizons non mesurés sont exclus plutôt que
valorisés à zéro. Exécuter le rejeu avec `--entry-diagnostic` pour les
deux périodes. Suite complète : 1 528 tests réussis, 7 ignorés.
