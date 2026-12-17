# Jev Forex — conversion `choice-margin-v1`

**17 décembre 2026. Règle de recherche figée, intégrée au banc fictif.** Suite du
[mini-pilote `choice`](2026-12-16-jev-forex-residual-shadow.md#mini-pilote-choice--17-décembre-2026).
Le pilote a vérifié le format et la latence, pas la valeur du signal.
Cette règle ne fixe ni le texte de la question sur données réelles ni
la date de départ, et n’autorise pas la collecte.

## Choix de la règle

L’objectif est de tester si Jev apporte une information **en plus** de
la référence, pas de transformer la confiance dans une catégorie en
probabilité de hausse. Un déplacement fixe sur la catégorie gagnante
donnerait le même poids à une victoire de justesse qu’à l’unanimité.
Utiliser seulement l’écart `relever − baisser` modifierait la référence
même lorsque `conserver` gagne. Un simple veto sur l’entrée est une autre
hypothèse : il ne mesure pas un gain de prévision. Il reste hors du lot.

On retient **la marge sur la deuxième catégorie**. Aucun paramètre n’a
été ajusté sur les trois états fictifs ni sur les résultats Forex passés.

## Contrat exact

Soit `b` la probabilité historique horodatée de finir plus haut à
240 minutes. `d`, `n` et `u` sont les poids de `revise_down`,
`keep_base` et `revise_up` **après validation et normalisation**.

```text
m = max(0, u − max(d, n)) − max(0, d − max(u, n))
s = min(0.10, b, 1 − b)
delta = s × m
p_B = b + delta
```

- `conserver` en tête, ou égalité en tête : **aucune correction**, même
  si l’API annonce arbitrairement l’un des gagnants. Un choix directionnel
  qui gagne de peu ne déplace que légèrement la référence.
- `0.10` signifie **10 points de probabilité** au maximum, pas 10 % de la
  valeur courante ni 10 points de base de coûts. Cette amplitude est
  une hypothèse conservatrice de recherche, pas une calibration ni une
  modification des protections. Elle diminue près de 0 ou 1. Pas
  d’écrêtage après calcul.
- Exiger `type="choice"`, exactement les trois poids, chacun réel fini
  dans `[0,1]`, sans booléen ni chaîne ; somme dans `[0.998, 1.002]`
  inclus. Si `choice` ne correspond à aucun poids maximal, la réponse
  est invalide. Diviser les poids par leur somme **uniquement** dans
  cette tolérance d’arrondi. Calcul en fractions exactes à partir de
  l’écriture décimale des valeurs reçues, avant conversion finale.
- Une réponse invalide, manquante ou tardive reste un **échec de B** ;
  ne pas l’imputer avec `b`. Comme dans le protocole, elle vaut zéro
  en R par opportunité seulement si le chemin de marché est prouvé,
  et ne constitue pas une prévision pour le Brier.
- Si le miroir est activé dans le futur manifeste : calculer chaque
  probabilité avec la référence propre à sa vue, puis appliquer la
  symétrisation prévue aux deux bras A et B. Un miroir manquant
  invalide le bras ; pas de repli sur la vue réelle. A et C restent
  inchangés. Une probabilité finale égale à `0.5` signifie abstention.

| `b` | `d / n / u` | `p_B` | Contrôle |
|---:|:---:|---:|---|
| 0,52 | 0,10 / 0,20 / 0,70 | 0,57 | marge de 0,50 |
| 0,52 | 0,70 / 0,20 / 0,10 | 0,47 | révision baissière |
| 0,52 | 0,10 / 0,60 / 0,30 | 0,52 | neutre gagnant |
| 0,52 | 0,10 / 0,45 / 0,45 | 0,52 | égalité en tête |
| 0,95 | 0 / 0 / 1 | 1 | amplitude réduite au bord |
| 0,40 | 0 / 0 / 1 | 0,50 | abstention, pas d’inversion |

## Hypothèses et décision

| Hypothèse | État actuel | Si fausse / contrôle prévu |
|---|---|---|
| Le format `choice` est exploitable | Oui sur trois états fictifs | Vérifier les réponses valides par bras et par chemin, sans imputation. |
| La marge apporte une information directionnelle | Inconnu | Comparer le Brier apparié à A et C et compter les vrais changements de sens. |
| Une correction d’au plus 10 points permet assez de désaccords utiles | Inconnu ; aucune inversion possible si `b ≤ 0.40` ou `b ≥ 0.60` | Publier la couverture de correction et les désaccords. Ne pas augmenter le plafond après lecture ; résultat insuffisant si le signal ne peut pas être départagé. |
| La transformation respecte l’inversion de vue | Propriété de la formule pour `b ↔ 1−b` et `d ↔ u` | Tester l’identité et les deux jambes ; le comportement de Jev lui-même peut ne pas être symétrique. |
| L’amélioration survit aux coûts et au manque de chemins complets | Inconnu | Garder les mêmes brackets, rendement net par opportunité, blocs UTC appariés et stress de +1 pb. |

Une seule conversion primaire, comparée au Jev directionnel (A) et à
la référence sans appel (C). L’essai prospectif reste à préenregistrer
à part : adapter le texte du pilote, vérifier le compte démo et les
données bid/ask, puis sceller les 20 séances, le routage, la couverture
minimale et le plafond d’appels. Ne pas choisir une autre conversion
sur cette réserve. Aucune conclusion de rentabilité à ce stade.

## Vérification hors ligne

Le bras B du banc accepte désormais le `choice` du pilote, pas un nombre
signé. Le journal `JFX2` ne rouvre ni ne migre les journaux antérieurs.
Le miroir de recherche n’importe les fonctions de l’application que
dans un processus non supervisé, sans `CTB_HOME` personnalisé.

Les tests vérifient la conversion, le rejet des réponses incorrectes,
les deux vues, le refus des journaux incompatibles et le calcul des
coûts par opportunité avec une réponse invalide. La question utilisée
ici mentionne explicitement des observations fictives : ne pas la
réutiliser telle quelle pour la collecte réelle.
