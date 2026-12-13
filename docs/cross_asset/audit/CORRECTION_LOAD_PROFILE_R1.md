# Profil de charge XASSET R1 — seuils fixés avant l'exécution

Qualification **locale et synthétique** seulement. Seize instruments (cap actuel), M5, historique 1 000 barres par instrument. Serveur aiohttp avec les vraies routes XASSET, sans MT5, tâches de trading ni LLM. Huit clients concurrents, mélange à parts égales des endpoints `overview`, `data-quality`, `correlations` et `timing`, 20 appels par client. Le benchmark ne mesure ni la collecte réelle en tâche de fond, ni un déploiement multi-utilisateur.

Critères : zéro erreur/timeout, p95 globale ≤ 1 000 ms, p95 de chaque endpoint ≤ 1 500 ms, augmentation RSS maximale du processus ≤ 256 MiB, timeout de 10 s par requête et arrêt propre. Rapporter également latences et tailles par endpoint, wall time, CPU et taille du journal. Si échec, documenter avant de modifier. Aucun résultat synthétique compté comme un vrai signal.
