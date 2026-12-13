# Annexe chiffrée — fixing, placebo, sens opposé

Moyennes en pb par journée **appariée observable** de la famille correspondante. Un jour X4 = un aller-retour ; le total à deux jambes = deux allers-retours. Base = bid/ask + 2 pb de glissement par exécution, délai 1 s. Stress = +1 pb par exécution et délai porté à 2 s. Stress+frais = encore 1 pb de commission par aller-retour. Milieu et coté sans glissement au délai de base. Nominal fixe : 100 000 GBP ou EUR ; P&L en USD. Le témoin à plat vaut exactement zéro dans chaque scénario. Les lignes ne sont pas des stratégies à cumuler.

## GBPUSD.pro — test 2023–2025

Jours ouvrés prévus : 758 ; semaines calendaires : 157. Jours exclus des comparaisons, motifs combinés une fois par jour : X4 `{'no_pre30': 2, 'no_quote_1000': 1}`, deux jambes `{'empty': 3, 'no_pre30': 1}`.

| Bras (heure de Londres) | Jours / semaines observés | Milieu | Coté | Net | Stress | Stress+frais | Net cumulé USD | Net moyen USD/semaine observée | Stress cumulé USD |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Achat fixing 16:05–17:05 | 755 / 157 | +0,355 | +0,107 | -3,893 | -5,906 | -6,906 | -37 749,40 | -240,44 | -57 208,08 |
| Achat placebo 14:35–15:35 | 755 / 157 | +0,514 | +0,259 | -3,741 | -5,707 | -6,707 | -36 315,13 | -231,31 | -55 321,18 |
| Vente 16:05–17:05 | 755 / 157 | -0,355 | -0,603 | -4,603 | -6,593 | -7,593 | -44 360,42 | -282,55 | -63 599,11 |
| Avant fixing, vente 15:30–16:00 | 754 / 157 | +0,360 | +0,134 | -3,866 | -5,863 | -6,863 | -37 448,44 | -238,53 | -56 737,55 |
| Après fixing, achat 16:00–16:30 | 754 / 157 | +0,590 | +0,368 | -3,633 | -5,595 | -6,595 | -35 155,90 | -223,92 | -54 106,34 |
| Deux jambes fixing | 754 / 157 | +0,951 | +0,502 | -7,498 | -11,459 | -13,459 | -72 604,33 | -462,45 | -110 843,88 |
| Avant placebo, vente 14:30–15:00 | 754 / 157 | -0,259 | -0,651 | -4,651 | -6,649 | -7,649 | -44 679,52 | -284,58 | -63 990,17 |
| Après placebo, achat 15:00–15:30 | 754 / 157 | +0,378 | -0,015 | -4,015 | -6,012 | -7,012 | -38 767,70 | -246,93 | -58 066,95 |
| Deux jambes placebo | 754 / 157 | +0,119 | -0,666 | -8,666 | -12,661 | -14,661 | -83 447,22 | -531,51 | -122 057,11 |

| Statistique sur dates appariées (pb/jour) | Moyenne | IC bilatéral 95 % | Borne inf. unilatérale 95 % | Borne sup. unilatérale 95 % | p unilatérale vs zéro |
|---|---:|---:|---:|---:|---:|
| Achat fixing au milieu | +0,355 | [-0,517 ; +1,179] | -0,370 | +1,049 | 0.20815 |
| Achat fixing bid/ask seul | +0,107 | [-0,764 ; +0,933] | -0,618 | +0,802 | 0.41720 |
| Achat fixing net | -3,893 | [-4,764 ; -3,067] | -4,618 | -3,199 | 1.00000 |
| Achat fixing stress | -5,906 | [-6,782 ; -5,077] | -6,633 | -5,210 | 1.00000 |
| Achat fixing stress et commission | -6,906 | [-7,782 ; -6,077] | -7,633 | -6,210 | 1.00000 |
| Fixing − placebo (net de base) | -0,152 | [-1,604 ; +1,326] | -1,362 | +1,093 | 0.58095 |
| Fixing − short (net de base) | +0,710 | [-1,033 ; +2,359] | -0,740 | +2,099 | 0.20815 |
| Deux jambes − deux jambes placebo (net) | +1,168 | [-0,347 ; +2,755] | -0,107 | +2,487 | 0.07340 |
| Placebo net | -3,741 | [-4,969 ; -2,512] | -4,788 | -2,712 | 1.00000 |
| Short même heure net | -4,603 | [-5,428 ; -3,731] | -5,297 | -3,879 | 1.00000 |
| Avant fixing, vente 15:30–16:00 net | -3,866 | [-4,594 ; -3,168] | -4,472 | -3,272 | 1.00000 |
| Après fixing, achat 16:00–16:30 net | -3,633 | [-4,255 ; -3,007] | -4,158 | -3,108 | 1.00000 |
| Deux jambes fixing net | -7,498 | [-8,516 ; -6,491] | -8,359 | -6,652 | 1.00000 |
| Avant placebo, vente 14:30–15:00 net | -4,651 | [-5,525 ; -3,822] | -5,371 | -3,953 | 1.00000 |
| Après placebo, achat 15:00–15:30 net | -4,015 | [-4,822 ; -3,200] | -4,695 | -3,332 | 1.00000 |
| Deux jambes placebo net | -8,666 | [-9,839 ; -7,574] | -9,640 | -7,736 | 1.00000 |

| Coût de rupture (pb **par exécution**) | Plafond total au-delà du spread | Marge restante au-delà de la base |
|---|---:|---:|
| Achat fixing 16:05–17:05 | +0,053 | -1,947 |
| Achat placebo 14:35–15:35 | +0,129 | -1,871 |
| Vente 16:05–17:05 | -0,301 | -2,301 |
| Avant fixing, vente 15:30–16:00 | +0,067 | -1,933 |
| Après fixing, achat 16:00–16:30 | +0,184 | -1,816 |
| Deux jambes fixing | +0,125 | -1,875 |
| Avant placebo, vente 14:30–15:00 | -0,325 | -2,325 |
| Après placebo, achat 15:00–15:30 | -0,008 | -2,008 |
| Deux jambes placebo | -0,166 | -2,166 |

Une marge négative signifie que même un coût additionnel nul ne sauve pas le scénario de référence. Le plafond total exclut le spread, déjà payé. Pour deux jambes, le même coût marginal s’applique aux quatre exécutions.

| Sous-groupe descriptif du seul achat X4 | Observés / prévus | Milieu | Net | Stress |
|---|---:|---:|---:|---:|
| 2023 | 250 / 251 | +1,112 | -3,168 | -5,188 |
| 2024 | 253 / 254 | -0,512 | -4,728 | -6,752 |
| 2025 | 252 / 253 | +0,474 | -3,775 | -5,769 |
| fin_mois | 36 / 36 | -3,115 | -7,356 | -9,317 |
| autres | 719 / 722 | +0,528 | -3,720 | -5,736 |

## GBPUSD.pro — développement 2021–2022

Jours ouvrés prévus : 503 ; semaines calendaires : 104. Jours exclus des comparaisons, motifs combinés une fois par jour : X4 `{}`, deux jambes `{'no_quote_1000': 1, 'no_pre30': 1}`.

| Bras (heure de Londres) | Jours / semaines observés | Milieu | Coté | Net | Stress | Stress+frais | Net cumulé USD | Net moyen USD/semaine observée | Stress cumulé USD |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Achat fixing 16:05–17:05 | 503 / 104 | +0,651 | +0,326 | -3,674 | -5,685 | -6,685 | -24 068,58 | -231,43 | -37 265,38 |
| Achat placebo 14:35–15:35 | 503 / 104 | -0,029 | -0,382 | -4,382 | -6,407 | -7,407 | -28 908,96 | -277,97 | -42 207,94 |
| Vente 16:05–17:05 | 503 / 104 | -0,651 | -0,975 | -4,976 | -6,986 | -7,986 | -32 726,58 | -314,68 | -45 943,41 |
| Avant fixing, vente 15:30–16:00 | 501 / 104 | -0,110 | -0,423 | -4,423 | -6,434 | -7,434 | -28 236,09 | -271,50 | -41 399,57 |
| Après fixing, achat 16:00–16:30 | 501 / 104 | +0,505 | +0,200 | -3,800 | -5,772 | -6,772 | -24 914,75 | -239,56 | -37 827,64 |
| Deux jambes fixing | 501 / 104 | +0,395 | -0,223 | -8,223 | -12,205 | -14,205 | -53 150,84 | -511,07 | -79 227,21 |
| Avant placebo, vente 14:30–15:00 | 501 / 104 | -0,654 | -1,078 | -5,078 | -7,038 | -8,038 | -33 011,88 | -317,42 | -45 862,83 |
| Après placebo, achat 15:00–15:30 | 501 / 104 | -0,553 | -0,979 | -4,979 | -6,981 | -7,981 | -32 610,96 | -313,57 | -45 731,87 |
| Deux jambes placebo | 501 / 104 | -1,207 | -2,057 | -10,057 | -14,019 | -16,019 | -65 622,85 | -630,99 | -91 594,70 |

| Statistique sur dates appariées (pb/jour) | Moyenne | IC bilatéral 95 % | Borne inf. unilatérale 95 % | Borne sup. unilatérale 95 % | p unilatérale vs zéro |
|---|---:|---:|---:|---:|---:|
| Achat fixing au milieu | +0,651 | [-0,396 ; +1,690] | -0,214 | +1,517 | 0.11180 |
| Achat fixing bid/ask seul | +0,326 | [-0,721 ; +1,364] | -0,537 | +1,189 | 0.26985 |
| Achat fixing net | -3,674 | [-4,721 ; -2,636] | -4,537 | -2,812 | 1.00000 |
| Achat fixing stress | -5,685 | [-6,727 ; -4,656] | -6,546 | -4,826 | 1.00000 |
| Achat fixing stress et commission | -6,685 | [-7,727 ; -5,656] | -7,546 | -5,826 | 1.00000 |
| Fixing − placebo (net de base) | +0,707 | [-1,115 ; +2,514] | -0,820 | +2,211 | 0.22465 |
| Fixing − short (net de base) | +1,301 | [-0,791 ; +3,379] | -0,429 | +3,034 | 0.11180 |
| Deux jambes − deux jambes placebo (net) | +1,833 | [-0,790 ; +4,492] | -0,373 | +4,073 | 0.08950 |
| Placebo net | -4,382 | [-5,826 ; -2,940] | -5,594 | -3,162 | 1.00000 |
| Short même heure net | -4,976 | [-6,021 ; -3,927] | -5,848 | -4,109 | 1.00000 |
| Avant fixing, vente 15:30–16:00 net | -4,423 | [-6,172 ; -2,823] | -5,875 | -3,046 | 1.00000 |
| Après fixing, achat 16:00–16:30 net | -3,800 | [-4,583 ; -2,997] | -4,456 | -3,134 | 1.00000 |
| Deux jambes fixing net | -8,223 | [-10,248 ; -6,255] | -9,925 | -6,571 | 1.00000 |
| Avant placebo, vente 14:30–15:00 net | -5,078 | [-6,095 ; -4,076] | -5,935 | -4,237 | 1.00000 |
| Après placebo, achat 15:00–15:30 net | -4,979 | [-6,258 ; -3,727] | -6,050 | -3,926 | 1.00000 |
| Deux jambes placebo net | -10,057 | [-11,862 ; -8,306] | -11,583 | -8,578 | 1.00000 |

| Coût de rupture (pb **par exécution**) | Plafond total au-delà du spread | Marge restante au-delà de la base |
|---|---:|---:|
| Achat fixing 16:05–17:05 | +0,163 | -1,837 |
| Achat placebo 14:35–15:35 | -0,191 | -2,191 |
| Vente 16:05–17:05 | -0,488 | -2,488 |
| Avant fixing, vente 15:30–16:00 | -0,211 | -2,211 |
| Après fixing, achat 16:00–16:30 | +0,100 | -1,900 |
| Deux jambes fixing | -0,056 | -2,056 |
| Avant placebo, vente 14:30–15:00 | -0,539 | -2,539 |
| Après placebo, achat 15:00–15:30 | -0,489 | -2,489 |
| Deux jambes placebo | -0,514 | -2,514 |

Une marge négative signifie que même un coût additionnel nul ne sauve pas le scénario de référence. Le plafond total exclut le spread, déjà payé. Pour deux jambes, le même coût marginal s’applique aux quatre exécutions.

| Sous-groupe descriptif du seul achat X4 | Observés / prévus | Milieu | Net | Stress |
|---|---:|---:|---:|---:|
| 2021 | 253 / 253 | +1,277 | -3,015 | -5,004 |
| 2022 | 250 / 250 | +0,016 | -4,342 | -6,373 |
| fin_mois | 24 / 24 | +2,083 | -2,262 | -4,144 |
| autres | 479 / 479 | +0,579 | -3,745 | -5,762 |

## EURUSD.pro — test 2023–2025

Jours ouvrés prévus : 758 ; semaines calendaires : 157. Jours exclus des comparaisons, motifs combinés une fois par jour : X4 `{'no_quote_1000': 1, 'no_pre30': 1}`, deux jambes `{'empty': 3}`.

| Bras (heure de Londres) | Jours / semaines observés | Milieu | Coté | Net | Stress | Stress+frais | Net cumulé USD | Net moyen USD/semaine observée | Stress cumulé USD |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Achat fixing 16:05–17:05 | 756 / 157 | -0,045 | -0,201 | -4,201 | -6,203 | -7,203 | -34 981,23 | -222,81 | -51 597,83 |
| Achat placebo 14:35–15:35 | 756 / 157 | +0,282 | +0,117 | -3,883 | -5,873 | -6,873 | -32 089,16 | -204,39 | -48 617,23 |
| Vente 16:05–17:05 | 756 / 157 | +0,045 | -0,111 | -4,111 | -6,113 | -7,113 | -34 006,24 | -216,60 | -50 618,83 |
| Avant fixing, vente 15:30–16:00 | 755 / 157 | +0,512 | +0,360 | -3,640 | -5,635 | -6,635 | -30 273,55 | -192,83 | -46 810,78 |
| Après fixing, achat 16:00–16:30 | 755 / 157 | +0,351 | +0,202 | -3,798 | -5,789 | -6,789 | -31 408,32 | -200,05 | -47 912,45 |
| Deux jambes fixing | 755 / 157 | +0,863 | +0,563 | -7,437 | -11,424 | -13,424 | -61 681,87 | -392,88 | -94 723,22 |
| Avant placebo, vente 14:30–15:00 | 755 / 157 | -0,166 | -0,411 | -4,411 | -6,422 | -7,422 | -36 620,68 | -233,25 | -53 307,03 |
| Après placebo, achat 15:00–15:30 | 755 / 157 | +0,166 | -0,078 | -4,078 | -6,094 | -7,094 | -33 765,25 | -215,07 | -50 484,88 |
| Deux jambes placebo | 755 / 157 | -0,000 | -0,489 | -8,489 | -12,516 | -14,516 | -70 385,92 | -448,32 | -103 791,91 |

| Statistique sur dates appariées (pb/jour) | Moyenne | IC bilatéral 95 % | Borne inf. unilatérale 95 % | Borne sup. unilatérale 95 % | p unilatérale vs zéro |
|---|---:|---:|---:|---:|---:|
| Achat fixing au milieu | -0,045 | [-0,883 ; +0,771] | -0,749 | +0,643 | 0.55125 |
| Achat fixing bid/ask seul | -0,201 | [-1,039 ; +0,613] | -0,901 | +0,486 | 0.68930 |
| Achat fixing net | -4,201 | [-5,038 ; -3,388] | -4,901 | -3,514 | 1.00000 |
| Achat fixing stress | -6,203 | [-7,039 ; -5,388] | -6,902 | -5,516 | 1.00000 |
| Achat fixing stress et commission | -7,203 | [-8,039 ; -6,388] | -7,902 | -6,516 | 1.00000 |
| Fixing − placebo (net de base) | -0,318 | [-1,795 ; +1,173] | -1,553 | +0,930 | 0.66290 |
| Fixing − short (net de base) | -0,090 | [-1,766 ; +1,543] | -1,497 | +1,286 | 0.55125 |
| Deux jambes − deux jambes placebo (net) | +1,052 | [-0,483 ; +2,534] | -0,224 | +2,313 | 0.08465 |
| Placebo net | -3,883 | [-5,025 ; -2,734] | -4,837 | -2,924 | 1.00000 |
| Short même heure net | -4,111 | [-4,931 ; -3,271] | -4,800 | -3,404 | 1.00000 |
| Avant fixing, vente 15:30–16:00 net | -3,640 | [-4,332 ; -2,953] | -4,219 | -3,055 | 1.00000 |
| Après fixing, achat 16:00–16:30 net | -3,798 | [-4,464 ; -3,110] | -4,360 | -3,217 | 1.00000 |
| Deux jambes fixing net | -7,437 | [-8,480 ; -6,385] | -8,312 | -6,549 | 1.00000 |
| Avant placebo, vente 14:30–15:00 net | -4,411 | [-5,206 ; -3,582] | -5,088 | -3,723 | 1.00000 |
| Après placebo, achat 15:00–15:30 net | -4,078 | [-4,814 ; -3,358] | -4,699 | -3,472 | 1.00000 |
| Deux jambes placebo net | -8,489 | [-9,495 ; -7,478] | -9,336 | -7,644 | 1.00000 |

| Coût de rupture (pb **par exécution**) | Plafond total au-delà du spread | Marge restante au-delà de la base |
|---|---:|---:|
| Achat fixing 16:05–17:05 | -0,101 | -2,101 |
| Achat placebo 14:35–15:35 | +0,059 | -1,941 |
| Vente 16:05–17:05 | -0,055 | -2,055 |
| Avant fixing, vente 15:30–16:00 | +0,180 | -1,820 |
| Après fixing, achat 16:00–16:30 | +0,101 | -1,899 |
| Deux jambes fixing | +0,141 | -1,859 |
| Avant placebo, vente 14:30–15:00 | -0,205 | -2,205 |
| Après placebo, achat 15:00–15:30 | -0,039 | -2,039 |
| Deux jambes placebo | -0,122 | -2,122 |

Une marge négative signifie que même un coût additionnel nul ne sauve pas le scénario de référence. Le plafond total exclut le spread, déjà payé. Pour deux jambes, le même coût marginal s’applique aux quatre exécutions.

| Sous-groupe descriptif du seul achat X4 | Observés / prévus | Milieu | Net | Stress |
|---|---:|---:|---:|---:|
| 2023 | 251 / 251 | +0,546 | -3,630 | -5,647 |
| 2024 | 253 / 254 | -0,162 | -4,304 | -6,318 |
| 2025 | 252 / 253 | -0,517 | -4,666 | -6,640 |
| fin_mois | 36 / 36 | -3,579 | -7,734 | -9,671 |
| autres | 720 / 722 | +0,132 | -4,024 | -6,029 |

## EURUSD.pro — développement 2021–2022

Jours ouvrés prévus : 503 ; semaines calendaires : 104. Jours exclus des comparaisons, motifs combinés une fois par jour : X4 `{'no_pre30': 1, 'no_quote_1000': 1}`, deux jambes `{'no_pre30': 2, 'no_quote_1000': 1}`.

| Bras (heure de Londres) | Jours / semaines observés | Milieu | Coté | Net | Stress | Stress+frais | Net cumulé USD | Net moyen USD/semaine observée | Stress cumulé USD |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Achat fixing 16:05–17:05 | 501 / 104 | -0,414 | -0,582 | -4,582 | -6,588 | -7,588 | -25 669,91 | -246,83 | -36 905,38 |
| Achat placebo 14:35–15:35 | 501 / 104 | -0,399 | -0,570 | -4,570 | -6,551 | -7,551 | -25 748,12 | -247,58 | -36 839,16 |
| Vente 16:05–17:05 | 501 / 104 | +0,414 | +0,246 | -3,754 | -5,747 | -6,747 | -21 011,92 | -202,04 | -32 174,41 |
| Avant fixing, vente 15:30–16:00 | 500 / 104 | -0,368 | -0,537 | -4,537 | -6,536 | -7,536 | -24 835,37 | -238,80 | -36 011,54 |
| Après fixing, achat 16:00–16:30 | 500 / 104 | +0,323 | +0,156 | -3,844 | -5,852 | -6,852 | -21 605,01 | -207,74 | -32 839,49 |
| Deux jambes fixing | 500 / 104 | -0,046 | -0,381 | -8,381 | -12,388 | -14,388 | -46 440,38 | -446,54 | -68 851,03 |
| Avant placebo, vente 14:30–15:00 | 500 / 104 | -0,278 | -0,511 | -4,511 | -6,480 | -7,480 | -25 148,32 | -241,81 | -36 184,06 |
| Après placebo, achat 15:00–15:30 | 500 / 104 | -0,633 | -0,867 | -4,867 | -6,877 | -7,877 | -27 379,88 | -263,27 | -38 628,32 |
| Deux jambes placebo | 500 / 104 | -0,912 | -1,377 | -9,377 | -13,357 | -15,357 | -52 528,20 | -505,08 | -74 812,38 |

| Statistique sur dates appariées (pb/jour) | Moyenne | IC bilatéral 95 % | Borne inf. unilatérale 95 % | Borne sup. unilatérale 95 % | p unilatérale vs zéro |
|---|---:|---:|---:|---:|---:|
| Achat fixing au milieu | -0,414 | [-1,377 ; +0,611] | -1,237 | +0,433 | 0.78935 |
| Achat fixing bid/ask seul | -0,582 | [-1,550 ; +0,443] | -1,405 | +0,265 | 0.87455 |
| Achat fixing net | -4,582 | [-5,550 ; -3,557] | -5,405 | -3,735 | 1.00000 |
| Achat fixing stress | -6,588 | [-7,559 ; -5,557] | -7,413 | -5,741 | 1.00000 |
| Achat fixing stress et commission | -7,588 | [-8,559 ; -6,557] | -8,413 | -6,741 | 1.00000 |
| Fixing − placebo (net de base) | -0,012 | [-1,654 ; +1,640] | -1,389 | +1,387 | 0.50300 |
| Fixing − short (net de base) | -0,828 | [-2,754 ; +1,222] | -2,473 | +0,867 | 0.78935 |
| Deux jambes − deux jambes placebo (net) | +0,997 | [-1,167 ; +3,253] | -0,834 | +2,869 | 0.18415 |
| Placebo net | -4,570 | [-6,152 ; -3,076] | -5,893 | -3,301 | 1.00000 |
| Short même heure net | -3,754 | [-4,782 ; -2,793] | -4,602 | -2,933 | 1.00000 |
| Avant fixing, vente 15:30–16:00 net | -4,537 | [-5,912 ; -3,208] | -5,678 | -3,413 | 1.00000 |
| Après fixing, achat 16:00–16:30 net | -3,844 | [-4,506 ; -3,159] | -4,406 | -3,270 | 1.00000 |
| Deux jambes fixing net | -8,381 | [-9,939 ; -6,735] | -9,685 | -7,014 | 1.00000 |
| Avant placebo, vente 14:30–15:00 net | -4,511 | [-5,402 ; -3,533] | -5,268 | -3,707 | 1.00000 |
| Après placebo, achat 15:00–15:30 net | -4,867 | [-6,064 ; -3,689] | -5,864 | -3,869 | 1.00000 |
| Deux jambes placebo net | -9,377 | [-10,902 ; -7,839] | -10,657 | -8,072 | 1.00000 |

| Coût de rupture (pb **par exécution**) | Plafond total au-delà du spread | Marge restante au-delà de la base |
|---|---:|---:|
| Achat fixing 16:05–17:05 | -0,291 | -2,291 |
| Achat placebo 14:35–15:35 | -0,285 | -2,285 |
| Vente 16:05–17:05 | +0,123 | -1,877 |
| Avant fixing, vente 15:30–16:00 | -0,268 | -2,268 |
| Après fixing, achat 16:00–16:30 | +0,078 | -1,922 |
| Deux jambes fixing | -0,095 | -2,095 |
| Avant placebo, vente 14:30–15:00 | -0,255 | -2,255 |
| Après placebo, achat 15:00–15:30 | -0,433 | -2,433 |
| Deux jambes placebo | -0,344 | -2,344 |

Une marge négative signifie que même un coût additionnel nul ne sauve pas le scénario de référence. Le plafond total exclut le spread, déjà payé. Pour deux jambes, le même coût marginal s’applique aux quatre exécutions.

| Sous-groupe descriptif du seul achat X4 | Observés / prévus | Milieu | Net | Stress |
|---|---:|---:|---:|---:|
| 2021 | 251 / 253 | -0,116 | -4,255 | -6,253 |
| 2022 | 250 / 250 | -0,713 | -4,910 | -6,924 |
| fin_mois | 24 / 24 | -1,824 | -5,993 | -8,036 |
| autres | 477 / 479 | -0,343 | -4,511 | -6,515 |

