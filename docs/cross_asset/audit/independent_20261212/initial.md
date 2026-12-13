# Audit initial — constat arrêté avant correction le 12 décembre 2026

**NO GO prédictif ; 4,90/10.** Évaluation indépendante du dépôt local sur `c59019c7c68f6b1b179468da70c3cb0eadebcbb7` **avec fichiers non suivis**. Le référentiel exact, retrouvé dans `~/Downloads/Calibrain-Cross-Asset-Intelligence-Master-Prompt.md`, a pour SHA-256 `6ef3040b9a30449872e85e9bce399d6ab0178bce76c5916dc59750b08fffa0cf`. Les traces ci-dessous sont dans `docs/cross_asset/audit/independent_20261212/`. Les rapports plus anciens sont dans `previous/`, ne constituent pas une preuve de ce tour et ne doivent pas être comparés comme si le référentiel était identique.

## Constat reproductible

- `pytest_before.txt` et `node_before.txt` : 1 320 succès, 2 omissions Beaver, 107 succès Node. La suite existante laisse néanmoins passer les 14 cas de `red.txt` et `red_extra.txt`, reproduits avec `.venv/bin/python -m pytest -q tests/cross_asset/test_independent_audit.py --tb=short`.
- **P0, frontière temporelle** : import direct d'une bougie clôturant à 600 s mais déclarée disponible à 305 s accepté par `MarketData.ingest`. Un panel déjà calculé donne 31 rendements à 9 600 s au lieu de 30, et une rupture inclut un rendement dont le prédécesseur n'est pas encore reçu. Ce sont des contre-exemples aux interfaces de calcul ; le normaliseur MT5 et la présélection SQLite du runtime réduisent l'exposition. Aucun résultat de marché contaminé n'est démontré.
- **P0, preuve** : le verdict interne ne refuse pas un skill MSE de 1,2, 601 blocs sur 600 observations, une référence indiquant 1 % au lieu des 20 % fournis ou un nombre impossible de blocs positifs. Injection au niveau du calcul, pas de chemin d'ordre ni de promotion de marché constaté.
- **P1** : le shadow émet sur fixture malgré la fermeture de la source ou du contrôle au calendrier, là où le validateur exclut l'instant ; le DSL accepte des conditions incompatibles et distingue deux intersections identiques. Une valeur entière trop grande fait lever `OverflowError` hors gestion d'une bougie invalide.
- **P2** : délai de récupération après timeout de sonde de cotation attaché au prochain M5 ; raison perdue. `services_before.json` montre des interruptions réelles mais n'en attribue pas la cause. Contexte du commentaire ambigu (`gold-cfd` vs `GOLD.pro`, qualification globale non contextualisée). `/api/cross-asset/v1/overview` : 404 sur 8800 et 8801, recherche seulement sur 8812 et 8813.
- `data_before.json` : compte démo vérifié en lecture seule ; 2 236 bougies sur 8 symboles puis 0 réinsertion. Archives : 120 406 lignes, aucune réception ≤ 45 s. Courbe US quotidienne observée hors prédiction. Calendrier contractuel, roll et échantillon prospectif non établis. `npm_prod.json` et `pip_env.json` : 12 avis sur pip, aucun signalement sur les paquets de production npm avec cette interrogation.
- Les études parallèles de puissance, de performance, du navigateur et d'ablation seront conservées séparément. Pas de crédit anticipé pour leurs résultats. Défauts structurels : `MARKET_POLICY_QUALIFIED=False`, pas de bras A–F appariés observés, intégration prédictive non démontrée ; agents et fenêtres statistiques limités, coûts de trading non modélisés. Ces limites ne se résolvent pas en changeant les seuils.

## Barème initial

Ordre du §21 de la mission. Jugement technique, pas une probabilité. 0 absent, 5 partiel exercé, 8 intégré avec limites documentées, 10 qualifié dans son usage.

|Dimension|Poids|Note|Motif|
|---|---:|---:|---|
|Couverture|10|5|Ingestion/DSL, manque contagion et contexte utilisable|
|Architecture|10|6|Réemploi du pont et d'aiohttp, décalage entre instances et sources|
|Données|10|5|Vrai backfill, contrat d'import incomplet, sessions non attestées|
|Science|20|4|Fenêtres temporelles existantes, contre-exemples de disponibilité|
|Autonomie|15|5|Cycle déterministe et mémoire limitée, règles impossibles acceptées|
|Validation|15|4|Séparation et abstention ; incohérences acceptées, manque de preuve réelle|
|Code/tests|5|7|Base importante, 14 contre-exemples hors couverture|
|Sécurité|5|6|Lecture seule vérifiée ; séparation des identités non attestée|
|Performance|5|5|Deux passes courtes chronométrées, limite 16 actifs configurés|
|Dashboard/exploitation|5|5|API de recherche disponible mais couverture et état de source incomplets|

Les limites de l'instantané s'appliquent même si un test suivant est vert. Ce rapport est figé avant modification des modules.
