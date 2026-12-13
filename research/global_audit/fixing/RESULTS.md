# Fixing de Londres : l’achat de GBP/USD après 16 h ne bat pas le placebo

**6 décembre 2026 — décision X4 : ne pas retenir la règle de trading.** Sur 755 journées appariées de 2023 à 2025, acheter GBP/USD de **16 h 05 à 17 h 05, heure de Londres**, rapporte **+0,355 pb/jour au milieu**, **+0,107 pb aux côtés bid/ask**, puis **−3,893 pb net** avec le glissement de base préinscrit. Le même achat 90 minutes plus tôt fait mieux de 0,152 pb en moyenne. Le test ne démontre pas d’effet spécifique au fixing ; il est assez précis pour constater une perte sous les hypothèses de coûts retenues, pas pour exclure un petit effet horaire brut.

## Test principal : un aller-retour, avec trois témoins

Développement chronologique 2021–2022, test 2023–2025. Une seule règle primaire (GBP/USD), aux heures et dans le sens exacts de la fiche X4. Cotations TMS au premier tick admissible après le délai, pas prix officiel du fixing. `pb` = 0,01 % du nominal d’entrée ; les lignes sont des alternatives. Net de base : délai 1 s, spread réellement coté et **2 pb de glissement simulé par exécution**. Stress : délai 2 s et **3 pb par exécution**. Commission de base 0 selon la configuration, sans preuve que ce tarif a prévalu chaque jour ; zéro swap intrajournalier.

| GBP/USD, test, 755 jours | Milieu, pb/j | Bid/ask seul, pb/j | Net de base, pb/j [IC 95 %] | Stress, pb/j | Net cumulé USD¹ |
|---|---:|---:|---:|---:|---:|
| Achat fixing, 16:05–17:05 | +0,355 | +0,107 | **−3,893 [−4,764 ; −3,067]** | −5,906 | −37 749,40 |
| Achat placebo, 14:35–15:35 | +0,514 | +0,259 | −3,741 [−4,969 ; −2,512] | −5,707 | −36 315,13 |
| Vente, 16:05–17:05 | −0,355 | −0,603 | −4,603 [−5,428 ; −3,731] | −6,593 | −44 360,42 |
| Abstention | 0 | 0 | **0** | 0 | 0 |

¹ 100 000 GBP de nominal par occasion, sans réinvestissement, résultat en USD, pas un rendement de compte. Pour l’achat fixing : **−50,00 USD/jour observé** et **−240,44 USD/semaine observée** ; stress **−57 208,08 USD** au total. Avec en outre **1 pb de commission aller-retour**, le stress atteint −6,906 pb/jour, soit −66 873,77 USD. Il s’agit de résultats simulés sur cotations, pas de fills ou de pertes réellement subies.

**Contrastes appariés et seuils X4.** Il fallait au moins +0,5 pb/jour contre **chacun** des témoins actifs et un net absolu positif sous stress. Contre le placebo : **−0,152 pb** [−1,604 ; +1,326] ; contre la vente même heure : **+0,710 pb** [−1,033 ; +2,359]. Les bornes inférieures unilatérales à 95 % sont −1,362 et −0,740 pb : aucune n’est positive. p unilatérales 0,581 et 0,208 ; p composite corrigée Holm sur 20 fiches = **1,000**. Le stress absolu est négatif, IC bilatéral **[−6,782 ; −5,077]**. L’échec financier n’est donc pas seulement une pénalité de tests multiples.

**Coût de rupture.** Le passage du milieu au bid/ask coûte déjà 0,248 pb sur l’aller-retour moyen. Il reste **0,0535 pb de glissement maximal par exécution** avant annulation de la moyenne : c’est le plafond *au-delà du spread*, pas 0,0535 pb de plus que les 2 pb du scénario de base. La marge restante relativement à cette base est **−1,9465 pb/exécution**. Le +0,107 pb sans glissement a lui-même un IC à 95 % de **[−0,764 ; +0,933]**, contre [−0,517 ; +1,179] au milieu. Même en mettant le glissement à zéro, on ne démontre pas une espérance positive.

## Résultats de chacune des jambes de 30 minutes

Diagnostic prédéclaré distinct de X4 : vente de la devise de base avant 16 h, achat après 16 h. Placebo identique centré à 15 h. Le retournement paie bien la fermeture et la réouverture. Les chiffres sont en **pb par jour apparié** de ce diagnostic ; son effectif n’est pas celui de X4.

| Paire, groupe | Avant : milieu → net | Après : milieu → net | Deux jambes : milieu → net [IC 95 % du net] | Deux jambes sous stress |
|---|---:|---:|---:|---:|
| GBP/USD, fixing, 754 jours | +0,360 → −3,866 | +0,590 → −3,633 | +0,951 → **−7,498 [−8,516 ; −6,491]** | −11,459 |
| GBP/USD, placebo, mêmes jours | −0,259 → −4,651 | +0,378 → −4,015 | +0,119 → −8,666 [−9,839 ; −7,574] | −12,661 |
| EUR/USD, fixing, 755 jours | +0,512 → −3,640 | +0,351 → −3,798 | +0,863 → **−7,437 [−8,480 ; −6,385]** | −11,424 |
| EUR/USD, placebo, mêmes jours | −0,166 → −4,411 | +0,166 → −4,078 | ≈0,000 → −8,489 [−9,495 ; −7,478] | −12,516 |

Le mouvement au milieu a en moyenne le signe décrit par l’étude internationale des fixings sur chacune des deux jambes et des deux paires. Mais l’amélioration **nette vs placebo** des deux jambes, GBP/USD **+1,168 pb** [−0,347 ; +2,755], EUR/USD **+1,052 pb** [−0,483 ; +2,534], est imprécise. Les deux sommes nettes restent largement négatives. Les détails par jambe, leurs IC, les USD, les plafonds de coût et les comparateurs figurent dans [les tableaux complets](TABLEAUX.md).

## Réplication secondaire, partition et limites

- **EUR/USD, même jambe X4** (756/758 jours, 157 semaines) : −0,045 pb au milieu, −0,201 pb sur les seuls côtés, **−4,201 pb net** [−5,038 ; −3,388], −6,203 pb sous stress. Placebo −3,883 pb ; écart apparié −0,318 [−1,795 ; +1,173]. Aucun coût supplémentaire positif n’est supportable en moyenne après le spread. Cette paire est secondaire et n’a pas été mutualisée avec GBP/USD.
- **Développement**, sans réglage du sens, des heures ou du coût : GBP/USD 503/503 jours, net −3,674 pb, avance sur placebo +0,707 pb ; sur le test indépendant de ce développement, cette avance devient −0,152. Le développement EUR/USD compte 501/503 jours. Sous l’hypothèse du calcul préinscrit, la puissance indicative pour détecter seulement +0,5 pb après correction est de 1,60 % contre placebo et 1,30 % contre sens opposé sur GBP/USD, sous la cible de 80 %. Les bornes supérieures unilatérales (+1,093 et +2,099 pb) ne permettent pas d’écarter un avantage relatif de 0,5 pb. **La rentabilité de la règle aux coûts fixés échoue ; l’absence d’un petit effet institutionnel n’est pas établie.**
- **Fins de mois**, diagnostic sans sélection : sur 36 fins de mois GBP/USD, −7,356 pb nets, contre −3,720 sur les 719 autres jours. Moyennes annuelles nettes 2023, 2024, 2025 : −3,168, −4,728 et −3,775 pb. Pas de nouvelle règle calée sur ces découpages.
- **Couverture** : 758 jours prévus au test, 157 semaines, hors jours fériés anglais/gallois ; 755 GBP/USD (99,60 %) et 756 EUR/USD (99,74 %) strictement appariés pour X4. Sur GBP/USD, deux jours n’ont pas le tick préalable requis et un n’a pas le premier tick à +1 s dans la tolérance. Les inconnus sont exclus des deux côtés de la comparaison, pas comptés à zéro. IC par bootstrap circulaire de blocs de quatre semaines consécutives, 19 999 tirages, moyennes pondérées par le nombre de journées connues. Unité temporelle d’inférence : semaine, pas tick ni jambe.
- **Portée** : une source bid/ask démo, calendrier `Europe/London`, horloge brute serveur corrigée selon la convention `Europe/Warsaw` du projet (offsets UTC observés dans la conversion : +1 h / +2 h). Deux produits ne forment pas deux sources indépendantes ; le délai et le glissement sont des hypothèses, pas une mesure des transactions de clients. Le protocole X4 de prix a bien été testé ; ni l’existence de demandes institutionnelles spécifiques ni l’inventaire des dealers ne sont identifiables ici. Aucun prolongement ni recherche du meilleur horaire.

## Traçabilité et vérification

Le [protocole figé](PROTOCOL.md), SHA‑256 `7f49a023ecee2925c44d898f77fb2fdf2e93c0492f5b075906d1980ceb2e57de`, a été écrit à **14:44:32 UTC**, avant le premier fichier de capture (**14:47:17**) et le manifeste final (**14:47:47**), d’après les horodatages locaux du 06/12/2026. Le [manifeste](capture.json) lie le code, le calendrier et les **60 fichiers mensuels de frontières** (964 668 octets compressés). SDK MT5 5.0.6231, terminal build 6308, `OANDATMS-MT5`, compte démo vérifié et identique en début et fin. Aucun ordre, lecture de position, modification de réglage ou appel modèle.

Le [vérificateur indépendant](verify.py) retrouve les cohortes et les cash-flows en base et sous stress pour **17 585 allers-retours** de toutes les branches sur cinq ans ; écart maximal < 0,000000001 USD ou pb par rapport à l’export arrondi. Ce nombre inclut les bras contrefactuels corrélés : ce n’est pas l’effectif d’inférence. [Procédure de reproduction hors ligne](REPRODUCTION.md) · [résultats numériques](summary.json) · [données quotidiennes](daily.csv.gz) · [captures brutes compactes](boundaries/).
