# Scraper ETHUSD : A/B rétrospectif pivot contre témoin

**Question.** Le niveau Scraper capte-t-il des cassures plus profitables
qu'un niveau fixé à 0,5 R, à créneau, sens, risque et coût identiques ?
L'étude porte sur des archives déjà explorées et ne remplace pas le
[test prospectif](scraper-eth-prospective-protocol.md).

## Protocole historique

- 440 séances ouvrées du 7 avril 2025 au 11 décembre 2026 ; 45 jours
  calendaires de chauffe. M1 reconstruit uniquement à partir des ticks du
  cache OANDA TMS ETHUSD, sans changer de source entre les deux moitiés.
- Rejeu du clone avec état continu **au sein de chaque semaine ISO** ;
  réinitialisation aux frontières hebdomadaires, les week-ends n'étant pas
  présents dans le cache. Échelle figée sur la chauffe précédant chaque
  semaine. Pas de réinitialisation quotidienne.
- Tous les placements du clone sont candidats, indépendamment de leur
  déclenchement dans le moteur. Le témoin utilise à la place une distance
  de 0,5 R depuis l'ask (achat) ou le bid (vente) à l'activation. Une
  intention sans cotation fraîche après la seconde de placement est
  comptée comme non mesurable. Ce test isole le **niveau de prix**, pas
  la valeur prédictive du choix du sens ou de l'heure du clone.
- Même comparateur que le test prospectif : attente de confirmation des
  deux côtés, spread ≤10 % de R, sortie au premier stop coté ou après
  15 minutes. Scénario principal : 500 ms et +1 pb du nominal
  aller-retour en plus du spread ; sensibilités figées à +2 pb et 3 s.
  Une position maximum à la fois par bras.
- Les données archivées ne certifient pas les sessions ouvertes ni
  l'ordre natif des cotations de même timestamp. Les fenêtres non
  mesurables sont comptées séparément. Les calculs de P&L ne sont pas
  des bordereaux d'exécution ou des rendements de compte.

Les 440 séances constituent 88 semaines de 5 jours, sans samedi ni
dimanche. Sur 63 360 créneaux UTC de dix minutes, 2 517 sont sans
tick (dont 1 529 le vendredi) ; on ne les classe pas automatiquement
en panne ou en fermeture. L'évaluation du critère prospectif de 99 %
des **heures ouvertes** exige des horaires et une couverture attestés,
que ce cache ne contient pas.

Le résultat est comparé en R par intention proposée (y compris les
non-déclenchements au dénominateur), pas seulement en R par trade
exécuté. Une comparaison appariée par semaine s'applique aux totaux ;
les cas non mesurés ne sont pas décrits comme des trades à zéro.

## Résultat historique

| 500 ms, spread + 1 pb | Pivot | Témoin 0,5 R |
|---|---:|---:|
| Opportunités communes, y compris 9 activations non mesurables | 4 809 | 4 809 |
| Trades clôturés | 236 | 1 356 |
| Net | **+33,83 R** | **−28,40 R** |
| Net mesuré / opportunité proposée | +0,0070 R | −0,0059 R |
| Exposition cumulée | 50,2 h | 285,2 h |
| Drawdown sur le cumul des clôtures journalières | 6,32 R | 34,93 R |
| Opportunités non mesurables | 306 (6,36 %) | 171 (3,56 %) |
| Gains strictement >2R | 17 (7,20 % des clôtures) | 63 (4,65 % des clôtures) |

L'écart mesuré est **+62,23 R**, avec un IC95 apparié par semaine
**[−8,21 ; +133,08] R** (20 000 rééchantillonnages, graine 20261214).
L'IC95 du pivot seul **[−8,24 ; +82,63] R** inclut également zéro.
Déplacer les blocs bootstrap de une à deux semaines donne un IC du
différentiel [−2,20 ; +127,28] R ; à quatre semaines, il devient
[+8,35 ; +114,51] R, ce qui montre la sensibilité de l'inférence au
choix de blocs sur cet échantillon. Le calcul à une semaine reste principal.

Chaque moitié donne le même signe : **+9,55 / +24,29 R** pour le pivot,
contre **−8,57 / −19,83 R** pour le témoin. En sensibilité, le pivot
donne +27,85 R contre −67,73 R à +2 pb, et +29,65 R contre −74,43 R
avec 3 s de délai et +1 pb. Sans sa meilleure semaine, le pivot garde
+18,00 R au scénario principal. Plafonner **uniquement les gains** à
+2R le fait retomber à −1,55 R : les grandes cassures comptent toujours.

## Ce que le pivot semble apporter

| Clôtures par intention au scénario principal | Pivot | Témoin |
|---|---:|---:|
| Les deux bras clôturent (116 intentions) | +41,62 R | +71,66 R |
| Seul ce bras clôture | −7,78 R (120) | −100,06 R (1 240) |

Le pivot **ne gagne pas plus sur les intentions où les deux bras
clôturent**. Son avantage global vient des nombreux trades du témoin qu'il
ne prend pas. Il donne moins de grosses cassures **en nombre absolu par
opportunité**, mais une plus forte proportion **par trade clôturé**.
Le témoin est aussi exposé 5,7 fois plus longtemps. On ne peut pas
attribuer l'écart de P&L uniquement à de meilleures entrées sur les
mêmes cassures.

Contrôle descriptif additionnel : on tire au hasard dans les trades déjà
clôturés du témoin, **le même nombre par semaine que pour le pivot**.
Sur 20 000 tirages à 236 trades, le témoin moyenne **−2,72 R**
(fourchette empirique 95 % **[−31,82 ; +28,70] R**). L'écart ne disparaît
donc pas en réduisant seulement le débit du témoin dans les archives,
mais ce contrôle ne remplace pas un rejeu à risque/exposition appariés :
il ne rejoue ni le carnet, ni l'occupation, ni les opportunités
non mesurables et il fixe les comptes de trades après observation.

## Limite de validation

Les deux bras dépassent le plafond prospectif de **2 % de non mesurés**.
En traitant les seules entrées sans sortie mesurable comme −2 R (sans
imputer les autres cas), le pivot reste à +31,83 R et le témoin à
−44,40 R. Cette sensibilité ne résout pas la couverture manquante ni
l'asymétrie des non-mesurés. Le seuil de qualité et les IC de la
comparaison principale interdisent de conclure à un avantage validé.

**Conclusion : l'historique soutient surtout un rôle de filtre.** Les
pivots pourraient éviter des déclenchements médiocres plutôt que mieux
négocier les mêmes cassures. La question reste ouverte sur données
indépendantes et à exposition comparable ; ne pas retoucher les réglages
ni activer le modèle d'après ce rejeu.

**Contrôle des résultats.** 88 semaines, 46 772 610 cotations,
4 800 intentions passées au comparateur, trois scénarios et deux bras :
28 800 lignes de résultats sans doublon. Les neuf activations trop anciennes
sont ajoutées au dénominateur commun, pas aux trades. La somme d'un bras
recoupe ses états et ses résultats par semaine. Aucun résultat prospectif
n'a été lu pour cette étude.
