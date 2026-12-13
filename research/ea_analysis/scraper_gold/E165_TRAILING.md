# E165 — les seuils de suivi ne sont pas identifiés

## Balayage du couple D vente

`engine.py` avec `trailing={('D','sell'): (activation, pas)}` sur les huit bras
scellés. Aucun couple de la grille ne rend **SG-V1** exact :

| Activation | Pas | Préfixe SG-V1 | SG-REF-2 exact |
|---:|---:|---:|---|
| 100 | 30–148 | 19 | non |
| 150 | 30–148 | 24 | non |
| 200 | 30 | 27 | — |
| 200 | 50–148 | **255** | oui |
| 250 | 50–148 | 255 | oui |

Les contraintes se contredisent : l'événement 25 exige `activation ≤ 251` et
`pas ≤ 1 081` ; l'événement 26 exige `pas ≤ 148` ; mais `pas ≤ 30` fait
diverger plus tôt (événement 27) et une activation basse casse SG-REF-2.

## Le blocage n'est pas propre à D vente

Même au meilleur réglage (**255/1 164**), l'écart suivant est **un autre
suivi** : à 07:30:20 le 06/09, MT5 modifie l'ordre **60** vers **2 519,87**
alors que le moteur modifie l'ordre **57** vers **2 520,03**. Le moteur
n'obtient pas de candidat pour l'ordre 60 là où MT5 en a un : le couple
(activation, pas) d'un **autre** moteur/sens est lui aussi trop haut.

## Conclusion

Les couples de suivi ont été fixés au **coin haut des régions conditionnelles
observées**. Ils ne sont pas identifiés : ils sous-déclenchent dès qu'un
scénario sort du lot d'apprentissage, et SG-V1 les met en défaut un par un.
Aucun réglage ne rend SG-V1 exact en l'état, donc la validation indépendante
n'est **pas** obtenue et Backtest reste bloqué.

## Identification par les edits natifs (E166)

Les minima relevés sur **tous** les edits natifs des neuf bras donnent, par
moteur/sens : **A achat 70, A vente 40, B achat 88, B vente 49, C achat 70,
C vente 138, D achat 172, D vente 148** — contre les valeurs retenues
**70, 40, 90, 49, 70, 140, 172, 1 121**. Sept couples concordent au centime
près ; **trois sont trop hauts** (B achat, C vente, D vente). Corriger ces trois pas porte SG-V1 de **255 à 358/1 164**. Les écarts
suivants précisent aussi les **activations** : A vente **70** (et non 71),
B achat **106** (et non 105). Un bug d'ordre dans le moteur masquait l'override
A vente ; corrigé. Progression cumulée de SG-V1 : **25 → 358 → 529 → 661/1 164**
avec (A vente 70/40, B vente 70/49, C vente 80/138, D vente 243/148,
B achat 106/88). Chaque correction déplace le front d'un suivi à l'autre. Les six corrections
sont désormais **les valeurs par défaut de `engine.py`** (table `TRAILING`) et
laissent **les sept bras de développement exacts** (SG-REF-2, `june-warm`,
E150×3, janvier×2) tout en portant SG-V1 à **684/1 164**. L'écart suivant est l'ordre **161, une C vente**, le 23/09 : le moteur pose un
stop au tick de son fill (activation exactement 80) que MT5 ne pose qu'à
09:34:40. Relever l'activation C vente au-delà de 80 casse des cas antérieurs
(81 → 563, 90 → 13) : le seuil n'est donc pas la cause. L'ordre 40 (A achat),
lui, **est** modifié au tick de son fill le 04/09. La distinction entre ces deux
cas reste à établir (peut-être un ordre de traitement par moteur dans le même
tick). La méthode est bonne et converge, l'identification n'est pas terminée.

## Reprise, dans l'ordre

1. **Identifier les couples par les archives**, pas par essai-erreur : pour
   chaque moteur/sens, relever tous les edits natifs et les ticks sans edit,
   puis encadrer (activation, pas) par les bornes hautes et basses
   observées. Vérifier que chaque encadrement reste non vide sur les huit bras.
2. Si un encadrement est vide, **contraste natif contrôlé** (symbole de labo,
   cotation et entrée appariées) pour trancher le seuil, un moteur/sens à la fois.
3. Rejouer les huit bras après chaque couple fixé ; exiger l'exactitude partout.
4. SG-V1 ayant servi au diagnostic devient une **régression** : réserver une
   **nouvelle** fenêtre indépendante, sceller deux passages natifs stables, et
   n'y revendiquer la parité qu'à zéro écart.

**Contrôle qualité — OpenCode, 12/12/2026.** Balayage 49 combinaisons, huit
bras, comparaison en événements ordonnés et soldes. Aucun ajustement retenu sur
SG-V1. SG‑V1 et Backtest inchangés.
