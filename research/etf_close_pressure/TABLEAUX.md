# X21 — tableaux sur la grille de séances communes

## Développement 2020–22

752 séances, 747 avec variables, 738 avec variables et les deux scénarios cotés.

| Politique | Trades | Achats / ventes | Milieu pb/trade | Bid/ask pb/trade | Net pb/trade | Net pb/séance | Stress pb/séance | Net USD¹ | PF net | DD USD¹ |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Pression ETF | 150 | 79 / 71 | 0,318 | −1,240 | −2,241 | −0,455 | −0,808 | −336,08 | 0,85 | 780,05 |
| Momentum | 150 | 80 / 70 | −1,809 | −3,470 | −4,470 | −0,909 | −1,264 | −670,48 | 0,77 | 1059,40 |
| Momentum / volume | 150 | 79 / 71 | −0,743 | −2,275 | −3,275 | −0,666 | −1,037 | −491,31 | 0,80 | 870,33 |
| Abstention | 0 | 0 / 0 | — | — | — | 0,000 | 0,000 | 0,00 | — | 0,00 |

¹ Cumul à 10 000 USD de nominal constant par entrée ; 1 pb par trade = 1 USD. DD entre clôtures de séances, pas intraday. Les P&L ne sont pas des sommes versées par le compte démo.

## Test 2023–25

744 séances, 743 avec variables, 644 avec variables et les deux scénarios cotés.

| Politique | Trades | Achats / ventes | Milieu pb/trade | Bid/ask pb/trade | Net pb/trade | Net pb/séance | Stress pb/séance | Net USD¹ | PF net | DD USD¹ |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Pression ETF | 63 | 31 / 32 | −9,195 | −10,632 | −11,632 | −1,138 | −1,325 | −732,84 | 0,29 | 797,46 |
| Momentum | 43 | 23 / 20 | −12,432 | −13,803 | −14,804 | −0,988 | −1,117 | −636,55 | 0,25 | 701,92 |
| Momentum / volume | 39 | 17 / 22 | −10,677 | −12,080 | −13,081 | −0,792 | −0,914 | −510,15 | 0,32 | 553,45 |
| Abstention | 0 | 0 / 0 | — | — | — | 0,000 | 0,000 | 0,00 | — | 0,00 |

¹ Cumul à 10 000 USD de nominal constant par entrée ; 1 pb par trade = 1 USD. DD entre clôtures de séances, pas intraday. Les P&L ne sont pas des sommes versées par le compte démo.

## Contrastes terminaux après coûts de base

| X21 moins… | Écart moyen (pb) | IC descriptif 95 % (pb) | Unité |
|---|---:|---:|---|
| Abstention | −1,138 | [−2,151 ; −0,384] | par séance |
| Momentum | −0,150 | [−0,402 ; 0,088] | par séance |
| Momentum / volume | −0,346 | [−0,728 ; −0,045] | par séance |
| Jours appariés | −4,279 | [−16,633 ; 8,585] | par paire de dates |

## Stabilité annuelle, en USD au même nominal

| Politique | 2023 | 2024 | 2025 |
|---|---:|---:|---:|
| Pression ETF | −161,09 | −196,65 | −375,10 |
| Momentum | −80,55 | −242,84 | −313,16 |
| Momentum / volume | −95,78 | −96,36 | −318,01 |
| Abstention | 0,00 | 0,00 | 0,00 |

## Jours où une seule règle intervient

| Témoin | X21 seulement : cotés / inconnus ; somme connue USD | Témoin seulement : cotés / inconnus ; somme connue USD | Écart signé nécessaire sur les différences inconnues pour annuler l’écart connu (pb/jour différentiel) |
|---|---:|---:|---:|
| Momentum | 23 / 3 ; −127,39 | 3 / 2 ; −31,11 | 19,257 |
| Momentum / volume | 24 / 4 ; −222,69 | 0 / 0 ; 0,00 | 55,672 |
