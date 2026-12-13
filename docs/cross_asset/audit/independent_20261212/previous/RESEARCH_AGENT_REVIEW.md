# Agent de recherche — comportement observé

Les deux essais **exécutés pendant l'audit** utilisent des DB isolées et un pont MT5 démo lecture seule. [AGENT_EVIDENCE.json](AGENT_EVIDENCE.json) donne IDs, timestamps, types d'essai et montants déclarés. Archives audit sous `data/xasset-audit-evidence/2026-12-12/`, exclues de Git.

| Mission | Barres | Screening | Plans | Verdict | LLM |
|---|---:|---:|---:|---|---|
| 1–12 déc., M5, 4 symboles | 9 954 | 48 | 8, 4 scorés | 8 rejetés | 1 DeepSeek, aucun objet admis, coût USD 0,00011086 |
| 21 sept.–12 déc., H1, 5 symboles | 7 059 | 80 | 8, 5 scorés | 8 rejetés | 1 DeepSeek, 2 propositions utilisées, USD 0,000143088 |

Les périodes sont `start` inclus et `stop` exclus. Les deux cadres exploratoires se chevauchent en calendrier et ne sont pas des validations indépendantes. L'agent H1 n'a pas validé sa meilleure observation (~+4,07 % de MSE skill) ; partir de sa fiche d'expérience pour vérifier effectif, CI et stabilité. Ces deux campagnes n'ont déclenché aucun ordre.

Le chemin réel observe le panel, découpe avant le midpoint, sélectionne une grille directionnelle, construit des conditions de choc prédéfinies mais paramétrées par les observations, et accepte des règles structurées du modèle seulement après validation. Les seuils **ne sont pas** inventés par le LLM. Le CLI avance la même machine à états que le runtime. Pause/reprise et lease ont été testées sur un journal SQLite, pas sur une session payante utilisateur. Après correction, un job impossible est terminal et libère la file.

Limites d'autonomie : la mémoire est surtout un **journal d'expériences**, pas une recherche de connaissances : déduplication par signature dans le run, par protocole exact et cadence automatique, pas de requête des contre-exemples/stabilité inter-runs ni de mémoire sémantique. Le choix des méthodes est fait par l'algorithme fixe, pas par un planner capable de substituer VAR ou une autre méthode. Le challenger est déterministe dans le même processus, ne fait pas de réexécution adverse systématique, et la soumission réelle au coffre requiert un superviseur CLI : étapes 8–13 initiales ne sont donc couvertes que partiellement. Pas d'endpoint d'ordres, pas de sandbox nécessaire pour du JSON fermé ; ne jamais ajouter d'exécution de texte généré sans en redéfinir la frontière.
