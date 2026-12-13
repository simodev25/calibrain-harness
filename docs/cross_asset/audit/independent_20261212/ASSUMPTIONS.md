# Hypothèses d'audit et transfert

**Le choix n'est pas seulement « quelle paire anticipe quelle paire ? ».** Deux objectifs légitimes sont (A) mesurer un supplément de prévision de rendement sur les occasions réellement disponibles et (B) anticiper un risque de choc ou constater une rupture sans émettre de signal. La corrélation, inverse ou simultanée, ne conclut ni A ni B. L'abstention fait partie de la performance.

| Hypothèse à challenger | Confiance actuelle | Conséquence si fausse et test |
|---|---|---|
| L'heure MT5 normalisée est l'heure d'information | Faible | Faux leader observé à +600 s. Confronter horloge brute, calendrier MT5 et réception externe ; ne pas requalifier à partir d'un DST seul. |
| Clôture +5 s suffit pour construire une archive descriptive | Haute dans ce périmètre, nulle pour le live | Si l'horaire change le classement, séparer configurations modélisée/réception observée sur la même fenêtre et publier l'attrition. |
| Les fenêtres GOLD de l'étude représentent d'autres actifs/saisons | Faible | Effet instable entre semaines et séances ; répéter sur événements appariés et régimes indépendants, sans sélectionner après coup. |
| Les données manquent au hasard | Non retenue | Favoriser les périodes ou modèles faciles à noter biaise le gain. Rapporter ECE, scores et couverture sur un calendrier gelé avec abstentions. |
| Le proxy économique absorbe les causes communes | Faible | Le gain du facteur caché disparaît seulement quand le vrai facteur devient observé. Contrôles déclarés + placebos de facteur/horloge. |
| Les blocs actuels couvrent toute la dépendance | Faible | Cohorte conditionnée à un seul régime et résultats trop favorables sous certains nuls. Préenregistrer scénarios et dimensionner indépendamment. |
| Les coûts sont négligeables | Non retenue | Label log-close entre deux dates n'est pas un prix exécuté. Aucun EV net, aucune conclusion de rentabilité. |
| Les identités et attestations du coffre sont distinctes en exploitation | Non vérifiée, critique | Vérifier les permissions réelles avec le propriétaire et séparer deux processus avant validation. |

## Priorisation des expériences non exécutées

Complément de [alternatives.md](alternatives.md). Notes de 0 à 5 : impact, plausibilité, testabilité, faisabilité, nouveauté, réversibilité ; poids **25/25/20/15/10/5**. Ce sont des jugements d'ingénierie et non des probabilités de gain. Les propositions moins bien classées ne contournent pas le verrou de marché.

| Famille | Mécanisme | Notes | /100 | Témoin ou réfutation la moins chère |
|---|---|---|---:|---|
| Conventionnel | Horloge attestée + contrôle économique, P0.1 | 5/5/5/4/2/5 | 91 | Agent sur la même période avec +1/+2 pas d'erreur, vraie heure et vraie réception ; faux leader = échec. |
| Conventionnel | Criblage quadratique dédié, P0.2 | 4/5/5/5/2/5 | 89 | Même budget et mêmes graines neuves contre Pearson et hasard, modèle linéaire à support identique. |
| Inversion | Différence explicite des deux sens + échelles, P0.3 | 4/4/5/4/3/5 | 83 | Tester la différence appariée des gains, pas significatif dans un sens et non significatif dans l'autre. |
| Soustraction | Supprimer le contexte lorsque en conflit ou absent, sur tout le calendrier | 4/4/5/4/3/5 | 83 | Baseline cible seule partout vs règle avec repli, mêmes opportunités et pas de sélection du sous-ensemble favorable. |
| Recombinaison | Chocs de source et annonce horodatée, P1.1 | 4/4/4/3/4/4 | 77 | Pseudo-événement apparié par heure/vol ; sans première publication macro, non testable. |
| Transfert contrôle industriel | BOCPD dérivé des erreurs, P1.2 | 4/4/4/4/3/5 | 79 | Fixer un budget de fausses alertes et comparer le retard sur ruptures injectées. |
| Transfert science causale | Parents PCMCI/VAR régularisé, P1.3 | 3/4/4/3/4/4 | 72 | Chaîne injectée et facteur caché ; refuser l'amélioration si le modèle simple fait aussi bien. |
| Transfert traitement du signal | TE/CMI avec perturbations locales, P2.1 | 3/3/4/3/4/4 | 67 | Sous gaussien reproduire le témoin linéaire, valider la nullité autocorrélée. |
| Recombinaison | Régime filtré, puis réseau bayésien, P2.2 | 3/3/3/3/4/4 | 63 | HMM filtré contre rang de vol et interactions fixes ; éliminer gains venant du lissage futur. |
| Transfert risque systémique | Contagion de variance sur deux sauts, P2.3 | 3/3/4/3/4/4 | 67 | VAR diagonal avec innovations corrélées ; gain de variance ≠ signal de rendement. |
| Changement objectif | Modéliser le temps jusqu'à un choc plutôt que le sens du rendement | 3/4/4/3/5/4 | 74 | Analyse de survie discrète avec interruptions censurées, témoin régime+actif cible, évaluer Brier dépendant du temps sur cohorte identique. |
| Changement modèle | Graphe prédictif vs graphes placebo, P3 | 2/2/3/2/3/3 | 47 | Arêtes réorientées et ridge apparié ; coût non justifié tant que les couches simples n'ont pas de gain confirmé. |

Sélection proposée : **horloge et contrôles** (prérequis), **criblage non linéaire** (contre-exemple injecté justifie le coût d'un petit test), **repli vers la cible seule** (change l'unité d'évaluation, couvre les absences). Revue contradictoire : la première ne distingue pas une nouvelle commune non mesurée, la seconde ne transforme pas une relation non linéaire en rendement net, la troisième pourrait ne gagner que parce qu'elle évite d'émettre ; comparer face à l'abstention basique sur mêmes événements. Le vrai contrat autorisé demeure celui actuel ; aucune de ces méthodes n'a été acceptée sur données confirmatoires.
