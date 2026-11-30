# Actualités MT5 pertinentes par instrument — migration vers World‑Intel

**Statut :** direction choisie par l’utilisateur ; périmètre et seuils proposés pour revue. Ce document n’autorise pas un déploiement.

## Pourquoi

Le 30 novembre 2026 vers 11:20 UTC, la watchlist comptait 13 indices et 5 matières premières. Les 60 titres de `/api/news` venaient de trois médias crypto. Sur les dernières 24 h, 0 des 126 décisions non-probes de Jev avec identifiant de requête sur ces instruments contenaient `recent_headlines` ; 126 contenaient le Fear & Greed crypto. Ce relevé est un point de départ, pas une mesure de rentabilité.

World‑Intel a fourni, dans la fenêtre de six heures échantillonnée, 46 titres Finance et 9 Énergie distincts par lien. Les règles actuelles n’en associaient que 3 et 4 respectivement à la watchlist. L’article CNBC sur les futures Nasdaq manquait `US100.pro` ; un titre sur des prêteurs indiens gagés sur l’or était étiqueté `GOLD.pro`. Il faut améliorer à la fois la source et la sélection.

## Choix de conception

| Approche | Conséquence |
|---|---|
| Filtrer seulement les trois RSS crypto | Nettoie l’écran mais laisse la plupart des décisions sans actualité. |
| Remplacer les URL par tous les titres World‑Intel | Plus de titres, mêmes erreurs de routage ; une panne peut ressembler à une journée calme. |
| **World‑Intel ciblé, routage par instrument et comparaison parallèle** | Direction retenue. Mesure l’apport avant de modifier le contexte de Jev. |

- **Source :** client MCP local en lecture seule, indépendant du processus OpenCode et de la connexion MT5. Collecter `intel_news_feed` pour `finance`, `energy`, `europe`, `asia_pacific` selon les instruments actifs. Les RSS crypto et leur indicateur de sentiment ne sont pertinents que pour des instruments crypto. Les cours d’exécution restent ceux de MT5. Ni score macro composite ni GDELT obligatoire, ni nouvel appel LLM pour classer les titres.
- **Sélection :** utiliser l’identité de l’instrument, ses alias vérifiés et des règles explicables. Conserver publication UTC, première réception locale, éditeur, lien, instrument(s) et motif. Une même dépêche ne doit pas compter plusieurs fois. Une date future, inconnue ou supérieure à six heures exclut le titre du contexte décisionnel. Un flux périmé, indisponible ou partiellement dégradé est identifié comme tel ; pas de substitution silencieuse.
- **Pertinence indirecte :** privilégier le lien direct ou une exposition macro explicite. Une entreprise est membre d’un indice ou cotée sur une place : cela seul ne suffit pas à prendre l’une des trois places chez Jev. La dépêche reste accessible dans « Tous les titres ».
- **Consommateurs :** News ouvre sur « Ma watchlist ». Le filtre « Tous les titres » montre les autres nouvelles des catégories collectées. Jev reçoit au maximum trois titres pertinents de six heures ; le superviseur conserve sa limite de cinq et ses restrictions supplémentaires depuis l’ouverture. Aucun titre ne déclenche seul un ordre, une analyse OpenRouter additionnelle ou une activation du superviseur.
- **Source commune demandée pour Jev :** en mode `world_intel`, News et les décisions principales de Jev lisent la même collecte et les mêmes règles de pertinence. Pour un instrument au même instant, les trois premiers titres admissibles de sa sélection sont ceux transmis à Jev, dans le même ordre. L’onglet peut agréger davantage de titres sur toute la watchlist ; Jev n’effectue aucune recherche parallèle. Une décision passée se vérifie sur son dossier enregistré, pas sur un écran qui a été rafraîchi depuis.
- **Calendrier :** conserver la source d’événements planifiés et les contrôles existants. Au relevé, 11 symboles étaient en état `unavailable`, 7 en état `unmapped` : causes différentes. Mapper un indice pour les actualités ne prouve pas sa couverture calendrier. Un calendrier inconnu bloque les nouvelles entrées, sans bloquer la gestion des positions. Ne pas traiter des articles World‑Intel comme une preuve d’absence d’annonce.
- **Mise en service proposée :** témoin historique et candidat évalués aux mêmes instants, puis cinq séances de marché en parallèle sans changer les entrées de Jev. Adopter le nouveau contexte seulement si la pertinence est confirmée. L’activation de l’observation des positions et Auto-trade restent deux réglages indépendants.

**Décisions proposées à la réalisation :** collecte toutes les cinq minutes, tests sur cas annotés et passage par étapes réversibles. L’engagement porte sur la qualité des informations transmises, pas sur le sens des marchés ou le P&L.
