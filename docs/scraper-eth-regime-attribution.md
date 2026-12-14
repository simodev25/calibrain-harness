# Scraper ETHUSD — qu'est-ce qui fait basculer le résultat ?

**14 décembre 2026.** Analyse des archives déjà étudiées, sans utiliser
la collecte prospective ni modifier le modèle. Deux blocs de 220 séances,
07/04/2025–06/02/2026 et 09/02/2026–11/12/2026. Variante exploratoire :
double confirmation bid/ask, spread ≤10 % de la distance au stop, délai
500 ms, arrêt à −1R coté ou sortie après 15 minutes. Frais simulés : spread
et +1 point de base du nominal aller-retour. 1R vaut la distance au stop
initial de chaque opportunité ; les R ne sont pas un rendement de compte.

## Ce qui a changé

| Mesure | Avant | Après |
|---|---:|---:|
| Trades clôturés | 333 | 223 |
| Résultat net | −8,58 R | +23,25 R |
| Moyenne nette par trade | −0,026 R | +0,104 R |
| Médiane nette | −0,276 R | −0,284 R |
| Taux de gains | 38,7 % | 39,0 % |
| Gain moyen, gains seuls | +1,11 R | +1,53 R |
| Perte moyenne, pertes seules | −0,74 R | −0,81 R |
| Mouvement favorable moyen du milieu bid/ask | +0,036 R | +0,239 R |
| Demi-spreads d'entrée/sortie et frais moyens, total | −0,061 R | −0,135 R |

Identité contrôlée sur chaque trade : net = variation signée du milieu
bid/ask − deux demi-spreads − frais. Le mouvement des prix ajoute
**+41,58 R** au total entre les moitiés, malgré **−9,75 R** de friction
additionnelle. L'amélioration n'est donc pas une baisse des coûts. Une
décomposition symétrique volume × rendement moyen attribue +36,14 R à
l'écart de rendement par trade et −4,32 R à la baisse du nombre de trades.
Même en points de base du nominal, l'espérance passe de −0,31 à +3,86 pb
par trade : le résultat ne s'explique pas seulement par des stops plus
petits, même si leur taille médiane relative descend de 44,94 à 36,06 pb.
À répartition moteur × sens comparable, l'écart de poids ne contribue
qu'à −0,002 R/trade sur +0,130 R/trade.

**Le résultat bascule parce que quelques gagnants vont plus loin, surtout
sur les achats B et C.** Ils apportent ensemble +32,79 R sur la seconde
moitié ; le reste vaut −9,54 R. Ce n'est pas une recommandation pour
supprimer les ventes : ce regroupement est constaté après coup. Le
11 septembre et le 7 octobre 2026 expliquent 88 % du net à 500 ms. Sans
les trois meilleures séances, le net passe à −3,40 R. Plafonner
**uniquement les gains** à +2R, sans améliorer aucune perte, donne
−32,07 R puis −22,57 R. Ce plafond est un diagnostic de dépendance aux
grandes cassures, pas une alternative à proposer au bot.

## Les deux paramètres à ne pas confondre

1. **Réglage maîtrisable : spread / stop initial.** À 500 ms, la seconde
   moitié fait +23,25 R avec un plafond de 10 %, **+0,43 R** avec 20 % et
   **−57,16 R** sans plafond. Abaisser le coût d'entrée admissible change le
   résultat du rejeu, mais aussi les entrées retenues et les états de
   chevauchement. Le plafond de 10 % ne suffit pas à rendre rentable la
   première moitié. Ce n'est pas un seuil universel validé.
2. **Caractéristique du marché : amplitude du mouvement après entrée.**
   Elle explique le résultat observé, mais on ne la connaît pas quand on
   décide. Les découpages exploratoires par volatilité des 15 minutes
   closes, mouvement signé des 5 dernières minutes closes, spread au
   signal et distance de stop en pb (terciles figés sur la première moitié)
   ne fournissent pas de seuil monotone et positif dans les deux périodes.
   Pour les variables tirées de barres, 309/333 puis 187/223 trades ont
   assez de cotations fraîches et contiguës. On n'a pas trouvé le
   « bouton de régime » ex ante.

Le délai de 3 s n'est pas une amélioration démontrée : sur **les 117
mêmes opportunités** clôturées dans la seconde moitié à 500 ms et à 3 s,
le résultat **baisse de +27,04 à +25,44 R**. L'avantage agrégé de 3 s
repose sur des admissions différentes, pas sur un meilleur prix sur
les mêmes trades.

## Contre-épreuves et contre-analyse GPT‑6.3 Astra

- Astra a relu indépendamment les statistiques sur les **mêmes archives**.
  La coupure de février n'est pas une rupture nette ; le gros de
  l'amélioration est en septembre–octobre 2026. Sans ces deux mois, la
  seconde moitié tombe à −2,24 R à 500 ms. Son bootstrap par semaine
  donne un IC95 de **[−26,63 ; +92,93] R** pour le changement de total à
  500 ms. Le calcul principal sur blocs successifs de cinq séances donne
  **[−27,35 ; +94,41] R**. Les deux incluent zéro, avant même de tenir
  compte de la sélection rétrospective des règles.
- Astra a relevé un changement de source M1 : 0/220 puis 172/220 séances
  issues de l'archive testeur. Le contre-rejeu parent a reconstruit **toute
  la seconde moitié exclusivement à partir des ticks**, ce qui était
  déjà le cas de la première. Le net à 500 ms **reste positif** (+31,86 R,
  216 trades), mais l'IC95 hebdomadaire inclut zéro
  [−12,46 ; +78,91], et le plafond diagnostique de gain +2R le rend
  négatif (−8,01 R). À 3 s le net tombe à **+19,33 R** (213 trades),
  moins bon que 500 ms. Le changement de source ne suffit pas à expliquer
  la bascule ; il change le classement des délais.
- Les fichiers historiques restent des cotations d'un CFD. Couverture et
  séquence native aux timestamps identiques ne sont pas garanties, le
  mélange d'exposition et les resets des sessions du clone subsistent,
  et aucun résultat ne mesure des fills de courtier ou une marge réelle.

**Décision.** Garder le plafond spread/stop comme garde expérimentale,
pas comme signal de régime. Ne pas choisir 3 s, B/C seuls ou septembre
après avoir vu leurs gains. Le **test prospectif pivot contre témoin
sans pivot** reste inchangé. Il devra montrer que les grandes cassures
surviennent plus souvent ou vont plus loin avec les pivots qu'avec le
témoin, à spread, exposition et risque comparables, et que le résultat
ne tient pas à une poignée de séances.

**Contrôle.** 440 séances ; les nombres de trades et les résultats des
quatre branches (deux seuils × deux délais) reproduisent les totaux
journaliers antérieurs. 2 318 lignes d'attribution vérifiées, aucune
clé dupliquée ; le contre-rejeu exclusivement ticks n'utilise aucune
date prospective. Accepté pour diagnostic exploratoire, pas pour
validation de régime ou activation.
