# Backtest Jev — graphique et replay

## Objectif

Faire du graphique le point d’entrée de l’onglet **Backtest**. L’utilisateur veut les contrôles de replay inspirés de TradingView, à la fois pour suivre un run en cours et pour revoir un run enregistré. Il veut conserver le style du projet : **pas de deuxième thème, de nouvelle bibliothèque de graphiques, ni d’écran séparé**.

## Approches

- **Relecture des runs finis uniquement :** simple et sans appel externe, mais ne permet pas de suivre le calcul.
- **Suivi du calcul uniquement :** montre les décisions en temps réel, mais ne permet pas de les revoir.
- **Choix validé : un même graphique, deux modes.** Le graphique suit les décisions à mesure qu’elles sont enregistrées, ou se pilote manuellement pour revoir les données disponibles. Aucun clic de lecture n’envoie de requête à Jev.

## Écran

```text
Backtest · Simulation     [Instrument] [M5/M15] [Période] [Aperçu]
                         [Budget et données ▾] [Lancer le backtest]
┌─────────────────────────────────────┬──────────────────────────┐
│ Chandeliers · prix · date UTC       │ Décision à cet instant  │
│ Curseur de lecture et annotations   │ Action / motif / état    │
│                                     │ Entrée, SL, TP si connus │
├─────────────────────────────────────┴──────────────────────────┤
│ Début · ◀ · Lecture/Pause · ▶ · Vitesse · Frise · Suivre le run │
└─────────────────────────────────────────────────────────────────┘
Résultats · Journal · Historique des runs
```

Réutiliser le rendu graphique déjà en service dans `web-next/components/Charts.tsx` (Lightweight Charts, couleurs de chandeliers, axes, curseur, typographie et grille). Isoler l'état du graphique Backtest : il ne lit ni ne modifie la sélection ou le flux du Monitor. Réutiliser les boutons, panneaux et variables CSS du terminal ; les seuls styles locaux ajoutés servent à la disposition. Sur mobile, le graphique, ses commandes et le détail s’empilent sans débordement horizontal. Les marqueurs ont un texte ou une légende, pas seulement une couleur. Les vitesses initiales sont 1×, 2× et 5× ; un pas suit la prochaine bougie disponible (pas de bougies inventées pendant les fermetures).

La synthèse d’aperçu indique le nombre d’instants, le plafond, les avertissements qui changent le résultat et l’absence de frais avant lancement. Les plages UTC, la préparation et la liste des trous restent accessibles sous « Budget et données ». Rien ne préremplit une autorisation de dépense ni ne change les plafonds existants.

## Contrat de lecture

- **Aperçu :** charger les bougies M5/M15 figées pour cet aperçu, avec une préparation visible à gauche si disponible. Explorer les prix avant tout run reste gratuit ; aucun résultat Jev ne doit être fabriqué. La première ouverture place le curseur au début de la période demandée.
- **Suivre le run :** se positionner au dernier instant traité et avancer quand une nouvelle étape est enregistrée. Avant la première étape, rester en attente au début. Le lecteur ne saute pas en avant lorsqu’il est mis en pause ou que l’utilisateur remonte la frise. « Suivre le run » revient au dernier instant traité. Pause, vitesse et frise n’arrêtent ni ne reprennent le worker ; les commandes payantes existantes restent séparées.
- **Borne du suivi :** le dernier instant traité est l’horodatage de la dernière étape enregistrée, pas l’horodatage d’un résultat futur déjà calculé et stocké dans cette étape. Une sortie déjà connue du simulateur reste cachée tant que la borne du replay ne l’atteint pas.
- **Rejouer :** un run enregistré, arrêté ou interrompu reste visionnable. La lecture manuelle, le pas et la frise ne dévoilent que les chandeliers clôturés au curseur, y compris au retour en arrière. Un run actif ou incomplet plafonne la lecture au dernier instant traité. Une fois le calcul terminé, le replay peut avancer jusqu’à la fin de la période et, si nécessaire, jusqu’à une sortie enregistrée après la période, avec cette extension explicitement signalée. Ne jamais dépasser la couverture historique stockée.
- **Fin et rechargement :** seule la réussite terminale `completed` avec tous les instants traités ouvre la fin et les sorties tardives. Les autres statuts restent bornés. Mémoriser par run la position et le mode ; après rechargement, restaurer le curseur manuel en pause à la dernière position valide, ou restaurer le suivi si c’était le mode choisi.
- **Sorties après la période :** les archives conservent les bougies M5/M15 jusqu’à la borne de décision, puis le détail M1. Agréger ce détail à la cadence du graphique uniquement pour les intervalles complets. Si la dernière sortie survient avant la clôture du prochain chandelier, avancer le curseur jusqu’à la sortie sans afficher ce chandelier non clôturé ; conserver son horodatage et son prix exacts dans le panneau.
- **Décisions et exécution :** afficher la décision et son motif à l’instant du signal, pas le résultat ultérieur. Afficher l’entrée et ses niveaux lorsque le prix exécutable est connu, puis la sortie et son résultat uniquement à son horodatage simulé. Distinguer « Jev a proposé un sens », « position simulée ouverte », « signal expiré », « données insuffisantes » et « pas de trade ». Un veto calendrier ou une réponse invalide ne crée pas de marqueur de trade. Pour les anciennes étapes, utiliser uniquement les horodatages et paramètres enregistrés ; laisser les valeurs absentes indisponibles.
- **Séparation :** garder le score au prix de décision distinct du P&L exécutable. Le graphique montre le scénario original ; les autres restent disponibles dans le tableau de comparaison. Les résultats globaux sont explicitement nommés « Rapport du run entier » pour ne pas les confondre avec l’état à l’instant du curseur.

## Données et isolation

Lire les bougies et les événements via des routes GET dédiées au Backtest, à partir de l’aperçu et du journal SQLite existants, sans ouvrir de connexion broker ni appeler Jev. Paginer les fenêtres de données et exposer leurs limites. La route de replay renvoie des événements typés, séparés par instant (décision, entrée, sortie), plutôt que des objets d’exécution complets qui révéleraient plus tôt le dénouement. Le contrôle temporel est appliqué au rendu, à la frise et aux annotations ; en suivi de run actif, l’API limite aussi les événements au dernier instant effectivement traité. Les réponses tardives d’un autre aperçu ou run ne remplacent jamais le graphique ou le panneau sélectionné.

Si l’instantané d’origine est absent, afficher « Historique de prix indisponible » et les décisions encore enregistrées si elles sont lisibles. Ne jamais substituer le cours live, un autre instantané ou un nouvel import.

L’architecture peut réutiliser l’interrogation périodique existante : pas d’infrastructure de streaming supplémentaire pour cette version. Les routes et la couche de lecture n’altèrent ni Auto-trade, ni les positions, ni le modèle live. Pas de retour de Signaux V2.

## Recette

- Aperçu sans appel payant et bougies visibles ; lancement uniquement via la commande existante et son budget explicite.
- Panneau et marqueurs synchronisés : sur un fixture avec une entrée après le signal et une sortie après une bougie ultérieure, ni la sortie ni son P&L n’apparaissent trop tôt, y compris après un aller-retour sur la frise.
- Run en cours : données nouvelles, pause locale, reprise du suivi, arrêt du calcul séparé ; run enregistré : même graphique et aucun nouvel appel Jev.
- Course entre deux sélections, reprise après rechargement, trous d’historique, veto calendrier et absence de trades.
- Contrôle navigateur aux largeurs 1440, 900 et 390 px ; poids des réponses borné sur une longue période ; clavier et boutons accessibles. En l’absence d’une nouvelle demande de déploiement, recette locale seulement.
