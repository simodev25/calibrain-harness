# A1 — Dépassement coté du stop USD/CAD : la session fait aussi bien

**Décision : garder le quantile de session comme témoin simple.** Sur **41 premiers franchissements hors échantillon**, ajouter le spread, le délai entre les deux dernières cotations et la dispersion des dix derniers changements du milieu **augmente** la perte quantile de **0,99 %**, au lieu de la réduire de 10 %. Les deux méthodes couvrent **37/41 cas (90,2 %)**. Seules **4 observations** dépassent le Q90 annoncé par le témoin. La porte de **200 franchissements disjoints dont 20 en queue** n’est pas atteinte : résultat descriptif, **indéterminé pour un usage en production**. Ce constat concerne le prix de la première cotation qui franchit le stop, pas le prix d’un deal.

## Ce qui a été compté

Trois panels 2026 de premières cassures quotidiennes, un seul symbole `USDCAD.pro`, une seule trajectoire par date : **tenir le bracket original**. L’entrée est à l’Ask pour un long et au Bid pour un short, avec 2 pb de glissement simulé à l’entrée comme dans l’archive. Le stop est ancré sur cette entrée. Le dépassement est mesuré entre **le niveau du stop et la première cote de liquidation** (Bid long, Ask short), **avant** les 5 pb de glissement de sortie conventionnels du replay. Les sorties réflexes ne créent aucune observation.

| Panel UTC | Entrées uniques | Stop observé | Objectif | Échéance | Issue inconnue | Fenêtres complètes, dont stops |
|---|---:|---:|---:|---:|---:|---:|
| A · 20 avril–12 juillet, chauffe | 60 | 21 | 5 | 25 | 9 | 51, dont 21 |
| B · 13 juillet–4 octobre | 60 | 22 | 3 | 30 | 5 | 54, dont 21 |
| C · 5 octobre–6 décembre | 45 | 19 | 6 | 16 | 4 | 39, dont 17 |
| **Total** | **165** | **62** | **14** | **71** | **18** | **144, dont 59** |

Les 60 clés et tous les paramètres de B sont identiques dans son manifeste original et dans le réexport « récompense ». La mesure conserve seulement le flux réexporté, dont les demandes couvrent les secondes aux frontières des segments d’export. Les 22 instants et dépassements des stops de B concordent entre les deux archives. Les 165 identifiants **et dates** sont distincts, sans chevauchement entre fenêtres. Les ticks avant un même franchissement ne gonflent pas l’effectif.

Le contrôle s’arrête au premier stop, objectif, terme ou trou de données. On récupère ainsi **3 stops constatés avant une lacune ultérieure** : 21 septembre, 8 octobre, 2 décembre. Le filtre exigeant quatre heures complètes les aurait exclus. Sur les 18 inconnues, 14 entrées ne sont pas encadrées selon la tolérance de 2 s, 3 échéances ne sont pas observables, 1 chemin présente un trou/une anomalie d’horloge avant la sortie. Aucun de ces 18 cas ne reçoit un dépassement nul. Même si **tous** cachaient un stop, le total du corpus ne dépasserait pas **80**. Les 62 stops observés ont tous un historique de quotes suffisant pour les trois variables.

## Évaluation des deux prévisions, sur les mêmes touches

Protocole [figé avant extraction](PROTOCOL.md). Au dernier tick **strictement antérieur** au franchissement, le témoin annonce le Q90 empirique de la même session UTC passée (repli sur l’ensemble du train si la session a <5 stops). A1 estime ce même quantile en donnant davantage de poids aux franchissements passés de spread, intervalle et dispersion comparables. La durée jusqu’au **prochain** tick n’est jamais utilisée. En juillet, seul A est disponible ; en octobre, seuls A+B le sont. Aucun paramètre ni seuil n’est choisi sur les résultats des plis. La perte « pinball » à 0,90 pénalise neuf fois plus une sous-estimation qu’une surestimation de même amplitude ; plus petite = meilleure.

| Test (train → test) | Stops train / test | Perte session (pb) | Perte A1 (pb) | Baisse relative A1 | Couverture session / A1 | Cas de queue¹ | P90 / P99 observés (pb) |
|---|---:|---:|---:|---:|---:|---:|---:|
| B (A → B) | 21 / 22 | 0,012919 | 0,012919 | 0,00 % | 21/22 / 21/22 | 1 | 0,125 / 0,187 |
| C (A+B → C) | 43 / 19 | 0,010638 | 0,010891 | −2,37 % | 16/19 / 16/19 | 3 | 0,140 / 0,198 |
| **B+C appariés** | **41 test** | **0,011862** | **0,011979** | **−0,99 %** | **37/41 / 37/41** | **4** | **0,134 / 0,207** |

¹ Dépassement strict du Q90 du témoin **appris avant le pli** : on ne définit pas les quatre pires résultats après coup. P90/P99 observés sont, eux, des statistiques descriptives interpolées. Les 41 observations couvrent 21 semaines calendaires, toutes déjà utilisées dans d’autres études ; ce ne sont pas 21 semaines prospectives inédites.

**Pourquoi si peu de différence ?** Sur les 41 prévisions, **40 sont identiques**. La pondération ne déplace généralement pas le rang du Q90 dans une si petite référence : en B, 17 ou 21 observations de référence ; en C, 37 ou 43. Le 8 octobre est l’unique écart : témoin 0,13972 pb, A1 0,13439 pb, réalisé coté 0,13978 pb. Les deux sous-estiment, A1 davantage. En gardant les prévisions gelées mais seulement les 38 franchissements OOS dont le chemin est complet jusqu’à l’échéance, les pertes redeviennent identiques (0,012467 pb), couverture 36/38. Le rééchantillonnage descriptif par blocs contigus de deux semaines donne **[−3,54 % ; 0,00 %]** pour le gain relatif. Il recycle la seule divergence ; il n’exclut pas un effet sur de nouveaux marchés. La concentration horaire limite aussi le transfert : **36/41** avant-touches se situent entre 08:00 et 13:00 UTC, 4 avant 08:00 et 1 entre 13:00 et 17:00 ; 5 prévisions utilisent le repli global.

## Taille du risque coté, sans supposer de fill

Sur les **62** stops (32 longs, 30 shorts), le dépassement médian vaut **0,057 pb**, la moyenne **0,068 pb**, le **P90 0,139 pb**, le **P99 0,267 pb**, le maximum **0,355 pb**. Sur 62 observations, le P99 dépend essentiellement des deux plus grandes : ce n’est pas une estimation fiable d’un événement centennal ni de la queue en période d’annonce.

| Supplément au-delà du stop théorique | Moyenne par stop | P90 | P99 |
|---|---:|---:|---:|
| En fraction du risque initial de chaque bracket | 0,0066 R | 0,0139 R | 0,0267 R |
| En CAD, pour 100 000 USD de nominal illustratif | 0,95 CAD | 1,91 CAD | 3,73 CAD |

Cela représente **58,86 CAD** de dépassement coté cumulé sur les 62 stops, à ce nominal constant. Ce n’est ni le résultat total des positions ni une économie procurée par A1. Les 5 pb supplémentaires du replay historique sont une **hypothèse de glissement cote→fill** ; ils n’ont pas été mesurés ici. Ni ces 5 pb ni un second spread ne doivent être ajoutés au label coté pour le comparer au témoin.

**Sensibilité au délai, mêmes 58 stops sur 62.** Quatre n’ont pas de cote observée dans la tolérance prédéfinie après +1 s. Sur les 58 appariés, le P90/P99 passe de **0,136/0,273 pb** à la première touche à **0,303/0,636 pb** à la première cote recevable après +1 s ; avec 1 pb adverse supplémentaire appliqué à celle-ci, **1,303/1,636 pb**. Le choix de l’instant et du coût de liquidation change davantage cet ordre de grandeur que les deux prévisions. Ce stress décrit une sensibilité de prix ; aucun deal natif n’est apparié à ces entrées historiques hypothétiques. Le résultat ne justifie pas de réduire un budget de glissement courtier.

## Reproduire

Depuis la racine, sur Python ≥3.11, bibliothèque standard seulement :

```sh
python3 -B research/global_audit/stop_tail/study.py
python3 -B research/global_audit/stop_tail/verify.py
```

Le [programme](study.py) vérifie les six SHA-256 des manifestes/archives de quotes, régénère [les métriques](metrics.json) et [une ligne par date](paths.csv), avec les champs de prévision laissés vides en chauffe ou sans stop. Le [contrôle](verify.py) rapproche les sorties complètes A/B du bras `baseline` d’origine, puis les dates admissibles et les R des stops de C des labels « récompense ». Les données d’entrée sont les fichiers `panel.json`/`quotes.jsonl.gz` des dossiers [`trois-signaux`](../../../data/analyses/2026-12-06-forex-flytrader-trois-signaux/), [`multipaires`](../../../data/analyses/2026-12-06-forex-reflexe-simple-multipaires/) et [`récompense`](../../../data/analyses/2026-12-06-forex-flytrader-recompense/). Aucun accès réseau, appel au modèle ou au terminal.
