# Plan — trouver une stratégie rentable

**15 décembre 2026.** Plan seul : aucune exécution, aucun ordre, aucun
déploiement. Il capitalise sur ce qui a été mesuré et disqualifié aujourd'hui.

## Ce que la journée a établi

| constat | conséquence pour le plan |
|---|---|
| Crypto : spread réel 20–292 bp contre 1–2 bp dans l'archive | **exclu définitivement** |
| US500 : signal plat (IC signé contient zéro), coût 1 bp — l'archive est fiable | écarté comme clone d'or, **pas comme instrument** |
| US100 : archive vide (202 fichiers de 5 octets) | **données à collecter**, coût le plus bas de tous (0,5 % de R) |
| Le moteur facture **2,50 bp de glissement par stop**, non validé | **hypothèse à trancher** : elle décide du signe de tout |
| **Jev a un edge directionnel brut significatif** (+0,068 R, IC [0,015 ; 0,123]) sur FX | **seule piste positive mesurée à ce jour** |
| Son bracket le détruit (sortie à l'horizon : +0,070 R vs bracket −0,033 R) | **le levier est la sortie, pas le signal** |
| Confiance de Jev inversée : EV > 1 R → −1,48 R | filtre à ajouter, à valider hors échantillon |

## Instruments retenus (criblage coût / risque déjà fait)

| instrument | spread live | R médian | coût / R |
|---|---:|---:|---:|
| **US100.pro** | 0,54 bp | 103 bp | **0,5 %** |
| **US500.pro** | 1,01 bp | 59 bp | 1,7 % |
| EURUSD · EURJPY · AUDCHF · USDCHF | 0,7–1,8 bp | 14–37 bp | 3–5 % |
| OILWTI · AUDCAD · USDCAD · USDJPY | 0,9–5,3 bp | 14–98 bp | 5–7 % |
| GOLD.pro | 1,34 bp | — | référence validée |

Hors périmètre : tout le crypto, et tout symbole dont le spread dépasse 10 % de R.

## Axes de recherche, par ordre de preuve

**A1 — Sortie sur la direction de Jev.** *La seule piste déjà positive.*
Le signal existe (+0,068 R brut, significatif) et meurt dans un bracket dont le
stop se déclenche 25× plus souvent que la cible. Chercher une sortie bornée qui
capture la dérive de 4 h : stop large + sortie temporisée, sortie par
traînée, sortie à l'horizon avec stop de secours. **Piste n° 1.**

**A2 — Trancher l'hypothèse de coût.** Sonde en cours (EURUSD, stops à 5 bp,
approche réelle). Si le glissement réel ≪ 2,50 bp, Jev se prive de ~0,18 R par
décision et le filtre d'EV doit être recalibré. **Prérequis à A1**, et ça touche
aussi Gold.

**A3 — US100.** Le meilleur rapport coût/risque de tout le tableau, mais
**aucune donnée**. Collecter les ticks (le collecteur existe), puis mesurer le
clone comme pour US500. **Piste n° 2, à coût nul en risque.**

**A4 — Filtre de confiance.** Exclure les décisions à écart d'EV > 1 R
(11,8 % de gagnants). Mesuré, pas encore validé hors échantillon.

## Protocole — identique pour chaque axe, non négociable

1. **Geler** les seuils, la fenêtre et les critères **avant** de regarder.
2. **Walk-forward** : entraînement glissant, embargo, aucun paramètre choisi sur
   la fenêtre d'évaluation.
3. **Coût réel mesuré** (spread live + glissement mesuré), jamais celui de l'archive.
4. **IC par blocs** (symbole × jour), pas i.i.d.
5. **Un holdout final**, ouvert une seule fois. S'il est contaminé, le dire.
6. **Critère de succès** : IC95 > 0 sur chaque segment d'évaluation, net de coût,
   avant ET après exclusion du meilleur symbole.

## Livrable attendu

Une spécification de stratégie, ou un **rejet explicite**. Les deux sont des
résultats. Aucun ordre ne découle du plan tant que le critère de succès n'est pas
atteint sur des données non vues.

## Ordre d'exécution proposé

1. A2 (sonde de coût — déjà lancée).
2. A1 sur les décisions déjà étiquetées (hors ligne, gratuit).
3. A3 (collecte US100 en tâche de fond).
4. A4, puis A1 complet sous protocole.
