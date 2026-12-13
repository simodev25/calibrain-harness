# Jev 1.14 : classe-t-il les fenêtres Forex qui vont bouger ?

Diagnostic **hors ligne** sur les 102 fenêtres M15 déjà évaluées du 3 novembre au 21 décembre 2025 : 35 EUR/USD, 32 USD/CAD et 35 CAD/CHF. Aucun nouvel appel, aucune modification des prévisions et aucun recalibrage. L'issue reste le franchissement d'au moins une distance de stop, vers le haut ou vers le bas, avant l'échéance. Toutes les réponses sont sans miroir. Les 102 prix, issues et quatre probabilités appariées ont été rapprochés des archives et du journal existant par `verify_study.py`.

## Mesure

L'AUC de classement compare une fenêtre avec mouvement à une fenêtre sans mouvement sur **la même paire**. Elle compte 1 si la plus haute probabilité va à la fenêtre qui bouge, 0 si elle va à l'autre, et ½ en cas d'égalité. Un score de 0,50 ne classe pas mieux qu'un tirage au hasard sur le lot. Deux analyses : toute la période, puis seulement les comparaisons à l'intérieur d'une même semaine. La seconde teste que l'éventuel avantage n'est pas dû uniquement à la distinction de semaines plus ou moins actives. Les comparaisons réutilisent des fenêtres et ne sont pas autant d'observations réellement indépendantes.

Utilisation des mêmes fenêtres et des mêmes issues pour les quatre méthodes. Tolérance d'égalité numérique : arrondi commun à 12 décimales pour ne pas classer des affichages équivalents à cause d'un bit flottant. Calcul direct par paires vérifié indépendamment par rangs moyens de Mann–Whitney. Intervalles descriptifs à 90 % par 10 000 tirages de sept semaines UTC ; mêmes semaines tirées pour les deux méthodes et les trois paires, moyenne globale à poids égal par paire. Il s'agit d'un diagnostic a posteriori sur le lot déjà utilisé pour le Brier, et pas d'une validation indépendante.

| Paire | Fenêtres | AUC historique | AUC contexte sans Jev | AUC Jev standard | AUC Jev + niveaux/volatilité |
|---|---:|---:|---:|---:|---:|
| EUR/USD | 35 | 0,513 | 0,543 | 0,502 | 0,469 |
| USD/CAD | 32 | 0,482 | 0,477 | 0,398 | 0,541 |
| CAD/CHF | 35 | 0,469 | 0,558 | 0,510 | 0,437 |
| Moyenne, même poids par paire | 102 | 0,488 | 0,526 | 0,470 | 0,482 |

| Paire | Comparaisons dans une même semaine | AUC historique | AUC Jev enrichi |
|---|---:|---:|---:|
| EUR/USD | 38 | 0,342 | 0,342 |
| USD/CAD | 27 (six semaines informatives) | 0,519 | 0,593 |
| CAD/CHF | 34 | 0,471 | 0,279 |
| Moyenne, même poids par paire | 99 | 0,444 | 0,405 |

**USD/CAD est la seule piste de classement face à l'historique.** Jev enrichi gagne +0,059 d'AUC contre l'historique sur toute la période, mais l'intervalle va de −0,051 à +0,171. Dans une même semaine, le gain est de +0,074 [−0,143 ; +0,303]. Le gain par rapport à Jev standard vaut +0,143 [+0,003 ; +0,277] sur toute la période et +0,037 [−0,211 ; +0,257] dans la même semaine. Aucun gain de classement contre l'historique n'est démontré. L'EUR/USD était le plus proche de sa référence en Brier mais ne présente pas de meilleur classement. Sur CAD/CHF le classement par le dossier enrichi est moins bon, notamment à l'intérieur de la semaine.

## Pourquoi le score de probabilité a pu s'améliorer quand même

Pour chaque paire, le Brier est égal à la variance de l'erreur `p − issue` plus le carré de l'erreur moyenne. À poids égal par paire, le gain de Brier de 0,03603 du dossier enrichi sur le standard contient **0,03275 de réduction du carré de l'erreur moyenne (environ 91 %)** et 0,00327 de réduction de la variance. C'est une décomposition descriptive, pas une estimation du gain d'une correction à déployer. La composante de variance ne mesure pas directement le classement.

**Décision :** ne pas retoucher les poids d'amplitude ou appliquer une calibration à l'ensemble du Forex sur ce résultat. Si l'on poursuit, ne vérifier que USD/CAD M15 sur une période entièrement séparée, dossier enrichi figé contre historique et contexte, sans faire dépendre le seuil de ce lot. Garder Jev 1.14 comme modèle de recherche ; aucun changement live ou Auto-trade. Ne pas inférer un sens de trade, des probabilités de TP/SL ni une rentabilité.

[Résultats de classement et intervalles](../../data/analyses/2026-12-05-jev-amplitude-forex-comparatif/ranking-diagnostic.json) · [Protocole du backtest source](../superpowers/plans/2026-12-05-jev-amplitude-forex-comparatif.md).
