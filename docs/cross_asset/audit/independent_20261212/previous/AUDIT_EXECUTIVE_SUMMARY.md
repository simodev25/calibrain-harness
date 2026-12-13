# Synthèse exécutive — Audit indépendant XASSET

**Décision : NO GO pour un moteur prédictif opérationnel. CONDITIONAL GO pour la recherche locale en lecture seule.** Aucun test final de marché, aucune relation réelle validée, aucun chiffre d'avantage économique. La cible 9/10 n'est pas atteinte ; ne pas brancher XASSET sur le moteur d'ordres ni sur les poids de Jev.

Avant correction, les vérifications ciblées ont reproduit trois défauts critiques : dépendances de feature postérieures à une décision « observée », crédit de performance à un prédicteur affine redondant, validation excessive dans un scénario nul à dépendance persistante. En parallèle, les calculs déclarés sur 48 expériences archivées ont été reproduits par une jointure et un ridge NumPy indépendants. Un calcul peut être reproductible tout en ayant un contrat scientifique insuffisant.

L'audit a vérifié le broker réel MT5 démo en lecture seule et deux nouvelles campagnes, M5 puis H1, total 16 rejets. Le cycle H1 a accepté des propositions structurées de DeepSeek, puis le runner les a testées et rejetées. Le test de marché réellement disponible n'est ni une validation indépendante ni une preuve de causalité. Le navigateur a été lancé sur des archives réelles avec le démarrage de l'exécuteur remplacé par une fixture pour garantir qu'aucun ordre ne soit possible.

Remédiations vérifiées : traçage temporel transitif, résidualisation ex ante contre la baseline, validation plus prudente et versionnée, identités broker non ambiguës, meilleure isolation des pannes et des campagnes, cadence H4 du broker et états UI/API explicites. Les calculs H4 fournissent une observation historique ; la taille maximale des fenêtres actuelles ne permet pas une validation H4 crédible. Le flux FRED n'a pas été activé.

Voir [rapport final](FINAL_AUDIT_REPORT.md), [comparaison chiffrée](BEFORE_AFTER_COMPARISON.md), [matrice](REQUIREMENTS_TRACEABILITY.md) et [registre des anomalies](FINDINGS_REGISTER.json).
