# Contrôles avant jointure finale et lecture des performances

Le contradicteur a revu le code et les cotations **avant le premier score**, sans examiner les rendements d'une stratégie. Les corrections suivantes renforcent les contrôles du protocole gelé sans changer sa règle.

- **Disponibilité du prix** : au lieu d'accepter deux nombres bid/ask, l'analyse exige maintenant le symbole exact, la validité du statut, le fuseau, l'instant UTC, l'âge et la tolérance de 10 secondes pour les quatre frontières. Vérifié sur un exemple au passage d'heure d'été américain avant celui de l'Europe. Les 1 496 dates du courtier correspondent au calendrier XNYS indépendant. L'horaire de fin du broker ne doit pas être rapproché après observation d'un gain.
- **Censure** : une [sortie manquante](quotes/README.md) après une entrée cotée n'est pas une abstention. Les comptes et seuils de bascule sont fournis face au cash et sur les seuls jours où les politiques diffèrent. `stress_only` signifie que le scénario de base était cotable mais que la comparaison exigeait aussi le stress. Rien ne borne a priori le P&L des lignes inconnues.
- **Signal SPY** : [les données horodatées et leur validation](volume/RESULTS.md) séparent l'activité *réalisée* de fin de journée de sa prévision médiane glissante. Le jour courant est systématiquement exclu. Les minutes reconstruites sont des observations historiques par intervalle ; elles n'attestent pas que les dernières corrections du fournisseur arrivaient dans la seconde après 15:45. Les vérifications de `prev_date` incluent les demi-séances. Les six jours avec RV manquante sont identifiés avant le score et ne sont pas remplacés.
- **Actifs** : sélectionner sur la première date publique documentée, jamais uniquement sur la date comptable ; la publication le jour même est reportée au lendemain. Refus d'un panier incomplet ou périmé. Aucun actif ou volume CFD actuel utilisé pour combler un trou. Chaque séance a ses millésimes dans le journal.
- **Contrôles et appariements** : les contrastes contre momentum et momentum/volume portent sur la même grille quotidienne. Les appariements à fréquence égale sont un diagnostic rétrospectif, conditionnel aux cas comparables et aux mêmes paramètres d'apprentissage. Montrer aussi les jours où une seule règle trade ; le choix de date n'isole pas expérimentalement une cause. Les indices de semaines rééchantillonnent conjointement les deux jambes d'un contraste ; les appariements ne sont pas re-sélectionnés dans chaque tirage.

La règle de décision, les dates et l'heure n'ont pas été modifiées pour remédier aux lacunes de cotation déjà visibles dans l'audit de disponibilité.

## Quelle affirmation met-on à l'épreuve ?

1. **Prévision** : la taille des fonds, disponible avec retard, sélectionne-t-elle des jours où la fin de séance continue dans le sens du mouvement déjà réalisé ? On peut échouer même avec un rééquilibrage réel, si les autres investisseurs anticipent ou absorbent le flux.
2. **Décision économique** : cette sélection bat-elle une position nulle **et** une règle qui utilise les mêmes prix et volumes sans actifs nets ? On peut réussir la première description sans obtenir un rendement net suffisant après le spread.

| Hypothèse de mesure | Appui / confiance avant score | Si elle est fausse : contrôle ou limite |
|---|---|---|
| Les fonds gardent leur cible quotidienne et le prix SPY approche l'indice | Objectifs documentés des produits ; élevée pour le levier, imparfaite pour SPY | Contrôler les séries des fonds et documenter détachement de dividende et base CFD. |
| Les encours publiés représentent assez bien les moyens actuels des fonds | Faible à moyenne : dépôts ponctuels, croissance et rachats possibles | Publier âge et nombre de millésimes, tester incrément sur momentum/volume. Une série économique non publiée n'est pas un remède. |
| Les souscriptions/rachats ne neutralisent pas le flux déduit | Faible ; travaux d'Ivanov et Lenkey défavorables | La demande est théorique : aucun résultat de ce test n'identifie la quantité effectivement achetée en fin de séance. |
| Le volume normal de SPY mesure une partie de la capacité d'absorption | Moyenne sur SPY ; faible pour enchère, futures et swaps | Exclure le jour courant et nommer le proxy ; le bras sans encours est indispensable. |
| Le coût proposé est supportable aux prix disponibles après décision | Non établi ; cotations du courtier datées mais pas des fills | Donner bid/ask seul, base, stress et coût de rupture ; ne pas confondre cotation et capacité d'exécution. |
| Les jours chiffrés ne masquent pas un effet propre aux vendredis | Visiblement douteux : 86 vendredis manquants sur le test pour les quatre frontières communes | Garder les sorties censurées visibles et calculer le mouvement qui ferait basculer le verdict. |

Le [registre initial de vingt mécanismes](../../OUT_OF_THE_BOX_HYPOTHESES.md) couvre les alternatives retenues ou différées par l'audit. Cette réplication est l'évaluation d'**une** proposition déjà sélectionnée. Le contresens après clôture, le signal sur S&P futures et une nouvelle minute d'entrée ne sont pas des solutions de rattrapage autorisées sur ce test terminal.
