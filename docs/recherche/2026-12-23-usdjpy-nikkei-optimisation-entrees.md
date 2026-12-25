# USD/JPY confirmé Nikkei : le PF 1,30 apparaît, mais ne tient pas

**Décision : aucune des huit variantes d'entrée ne passe les critères
sur les deux blocs.** Deux réglages dépassent 1,30 dans un bloc seulement,
et ce ne sont pas les mêmes réglages.

| Variante | 2023–2024 : trades / net / PF | 2025–octobre 2026 : trades / net / PF |
|---|---:|---:|
| Témoin Nikkei | 250 / +102,6 pips / 1,14 | 247 / −16,7 pips / 0,98 |
| Spread bas | 143 / +69,0 / 1,18 | 154 / −137,8 / 0,74 |
| **Double impulsion** | 94 / −47,1 / **0,86** | 71 / +142,4 / **1,59** |
| Nikkei en avance | 62 / −21,3 / 0,89 | 62 / −90,0 / 0,54 |
| Achats seuls | 141 / +58,2 / 1,16 | 115 / −57,1 / 0,84 |
| Ventes seules | 109 / +44,4 / 1,12 | 132 / +40,4 / 1,09 |
| Persistance à 09:35 | 129 / −69,5 / 0,80 | 114 / +65,4 / 1,26 |
| **Repli à 09:35** | 110 / +101,4 / **1,43** | 128 / −83,1 / **0,74** |
| Régime récent positif | 137 / +49,6 / 1,12 | 94 / −53,5 / 0,81 |

Le **repli** est sélectionné sur 2023–2024 selon la règle prédéfinie
(net stressé moyen par jour, abstentions comprises), mais reste négatif
même sur ce bloc si on ajoute 1,7 pip par trade (−85,6 pips). Il se
dégrade sur le bloc contrôle (−300,7 pips stressés).

La **double impulsion** est la seule piste à net stressé positif sur le
bloc contrôle : **+21,7 pips**. Cela ne tient pas sur 2023–2024 (−206,9
pips stressés). Un seul trade du 3 août 2026 vaut **+124,2 pips**, soit 87 %
du résultat net de cette variante sur le contrôle. Les cotations voisines
confirment le niveau de sortie ; sans ce trade, le résultat de sensibilité
est **+18,2 pips, PF 1,08**, ou **−100,8 pips** sous le même stress sur
les 70 trades restants. Retirer le trade est un diagnostic après coup,
pas une modification du score publié.

La comparaison porte sur **827 jours communs** après 60 séances d'amorçage.
Le témoin reprend 497 des 534 entrées du test précédent. Prix bid/ask OANDA,
pas d'événement d'annonce, sortie temporelle d'origine, pas de stop ni de
TP dans cette expérience. Les 827 journées et les huit décisions par jour
ont été rapprochées par un second calcul ; cinq tests synthétiques sur les
données antérieures, les retards, le sens et les prix sont passés. Aucun
calcul de drawdown d'équité ni validation FTMO ; périodes déjà vues. Aucun
EA, ordre ou changement de `VigiePartage2`.

[Protocole avant résultats](../superpowers/specs/2026-12-23-usdjpy-nikkei-optimisation-entrees-design.md).
Preuves locales : `usdjpy-nikkei-entry-kpNywmee` (`comparison.csv`,
`daily-points.csv`, `metrics.json`, `inputs.sha256`, `protocol.md`).
