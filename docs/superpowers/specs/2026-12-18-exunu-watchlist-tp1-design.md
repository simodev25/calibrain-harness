# EXUNU M15 : même règle de TP1 sur toute la watchlist

Étendre la règle [Forex M15](2026-12-18-exunu-forex-tp1-design.md) à tous les symboles analysés par EXUNU en M15, y compris GOLD, SILVER et les autres CFD. Réutiliser la règle commune, plutôt qu'une liste par famille qui laisserait les futurs symboles hors du contrôle. H1/H4, les autres stratégies et la watchlist ne changent pas.

Vérifier les zones dans l'ordre de proximité ; sauter une entrée déjà franchie ou un bracket invalide. Exiger un ratio d'au moins 2:1 à TP1 après le spread frais du symbole et l'estimation de commission aller-retour réglée dans Calibrain. Valider les prix au pas MT5 et recontrôler le ratio avant l'envoi du même LIMIT. TP2 reste analytique. En l'absence de frais ou de cotation vérifiables, ne pas créer de nouvel ordre. Conserver un LIMIT projeté déjà soumis lors d'une réanalyse manuelle sur le même M15 ; expiration, annulation et garde-fous existants inchangés.

Pas de rejeu, pas d'ordre de test transmis et pas de modification des positions. Déployer uniquement sur le compte démo vérifié si la bascule est sûre, en conservant l'état d'Auto-trade et les plafonds.
