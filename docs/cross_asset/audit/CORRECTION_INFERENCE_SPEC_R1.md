# XASSET correction R1 — protocole de simulation préenregistré

Cette version est fixée **avant** les résultats de R1. Les anciens diagnostics servent à construire les scénarios, pas à choisir une graine favorable. Les mesures simulent des pertes appariées avec modèles et seuil de gain prédéfinis ; elles ne constituent ni preuve MT5 ni contrat universel de taille.

| Paramètre | Valeur figée |
|---|---|
| Comparaison | Prospective-4 (bootstrap 32/64, stabilité par demi-fenêtre) vs. candidate : stabilité sur les quatre quarts, p défavorable entre bootstrap de référence et variance HAC unilatérale à bande choisie sur validation de développement, sans réduire les seuils existants. |
| Familles nulles | iid normal ; saisonnalité de moyenne avec origine aléatoire ; variance alternante ; Student t à 3 degrés ; pics symétriques rares ; effet AR(1) persistant par bloc ; données manquantes par séance indépendantes du signe. Contrat d'attrition informatif (biaisé) contrôlé séparément par un test déterministe. |
| Alternatives | Gain au-delà de la baseline d'ordre 5 % (utile minimal proposé) et 15 % (modéré) pour un bruit iid de 0,10 % ; perte carrée des deux prédicteurs ponctuels. Pas de sélection du signe après observation. |
| Cohortes | 128 blocs de 64 minutes en M1 ; 8 décisions non chevauchantes/bloc ; discontinuités selon famille ; 1 000 réplications par famille et par alternative. Les deux méthodes reçoivent exactement la même réplication et le même seed bootstrap. |
| Graine | 317021 pour l'implémentation, les petites fixtures et le temps machine ; 1904161 pour l'évaluation figée ; aucun changement à cette dernière après lecture. |
| Seuils | Alpha vie réelle nominal 5 %. Borne exacte unilatérale Clopper–Pearson à 95 %, simultanée par Bonferroni sur les sept familles nulles, ≤ 7,5 % pour chacune. Puissance ≥ 80 % au gain utile avec borne basse unilatérale exacte à 95 % ; abstentions comptées comme manqués. Présenter aussi le profil modéré et le N réellement scoré. |
| Décision | Si un des seuils échoue, pas de qualification statistique globale ; les preuves ne sont pas retouchées et aucun test futur de marché n'est scellé pour compenser. Réplication ultérieure indépendante si le périmètre ou la méthode change. |

La bande HAC résulte des autocorrélations des pertes de la tranche réservée **en développement** ; si les données de développement sont insuffisantes, utiliser la bande maximale préréglée à six blocs. Pas de recherche du meilleur résultat dans la cohorte finale. Une cohorte de stress au bruit iid peut confirmer la taille tout en laissant des régimes plus difficiles non qualifiés.

**Règle d'attrition figée avant exécution :** conserver le plafond historique de 20 % pour les diagnostics d'inputs/chemins, mais interdire toute promotion si une décision attendue ou un chemin déclenché est non observable : les pertes de ces fenêtres n'ont pas de borne ex ante permettant d'exclure un renversement du gain. La mesure exploratoire reste publiée avec ses effectifs. Les fermetures prévues et les observations strictement hors cohortes ne sont pas des trous. Une règle conditionnelle n'est pas censée déclencher sur tous les instants ; les non-déclenchements observés ne sont pas de l'attrition. Les périodes planifiées de chauffe causale requises (rendements, MAD) sont exclues avant le calcul de la grille.
