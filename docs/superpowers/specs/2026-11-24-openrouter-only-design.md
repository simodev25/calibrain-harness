# OpenRouter comme fournisseur unique

## Objectif

Utiliser Jev depuis OpenRouter, avec une seule clé de modèle et une sélection du
modèle dans l'interface. OpenRouter devient le seul fournisseur autorisé pour
les nouveaux appels de modèles, y compris les appels de test et auxiliaires.

## Approches

- Ajouter OpenRouter aux accès directs Kairos et Jev : rejeté par l'utilisateur,
  qui souhaite un fournisseur unique.
- Rediriger seulement l'accès Jev existant : conserve une configuration et une
  interface ambiguës, et laisse un accès direct Kairos.
- Fournisseur unique OpenRouter, modèle Jev sélectionnable : approche retenue
  conformément à la demande.

## Fonctionnement proposé

- Appels via `https://openrouter.ai/api/v1/systemone`, compatible avec le contrat
  existant `model`, `state`, `questions` et `answers`.
- Secret unique `OPENROUTER_API_KEY`, sauvegardé côté serveur avec les protections
  existantes ; aucune réutilisation implicite des anciennes clés.
- Dans KEYS : une seule carte fournisseur de modèles, OpenRouter, avec sauvegarde
  et test de connexion. Les cartes Bybit restent inchangées.
- Dans MODEL : fournisseur OpenRouter affiché et sélection des modèles Jev
  explicitement pris en charge (`typesafe/jev-1.14` par défaut et
  `typesafe/jev-1.13`). Pas de Jev Router, qui choisit d'autres modèles, ni de
  modèles conversationnels.
- Ne pas dépendre du catalogue général `/api/v1/models` pour découvrir Jev :
  le catalogue public consulté ne contient pas les modèles Jev System One
  documentés. La liste initiale est explicite et validée côté serveur.
- Identité du modèle conservée dans les décisions et les runs. Changer de modèle
  n'est permis que sans position du bot ouverte et démarre un nouveau run ;
  l'évaluation et la calibration ne mélangent pas les modèles.
- Les configurations historiques de fournisseurs directs ne peuvent pas
  réactiver un appel direct. Préserver les données et les secrets historiques,
  mais ne plus utiliser les anciennes clés pour les nouveaux appels.
- Les prévisions news_return propres à Kairos sont désactivées ; les actualités
  publiques et leur affichage restent disponibles.
- Questions, validation des réponses, budgets, risque et exécution Bybit sont
  conservés. Le trading automatique reste désactivé sur cette installation.

## Hors périmètre

Modèles de chat génériques, nouvel exchange, modification de stratégie,
suppression de l'historique, entraînement et appels API payants sans clé fournie.

## Vérification prévue

Tests hors réseau du routage OpenRouter, de l'authentification, du contrat de
réponse et des erreurs ; sélection de modèle et isolation des résultats ;
contrôle que les anciennes configurations ne déclenchent aucun appel direct.
Tests Python existants, vérification TypeScript, compilation de l'interface,
puis vérification locale de l'API et de l'interface.

Un test réel de Jev nécessite une clé OpenRouter ; ne pas prétendre avoir
vérifié une connexion réelle sans cette clé.

## Résultat de l'implémentation

Implémenté sur `feat/openrouter-only`. Revue indépendante suivie d'une passe de
corrections : récupération des anciennes positions en gestion seule, rejet des
réponses réseau tardives et validation typée du test de clé.

Vérifications hors réseau : 124 tests Python, 6 tests UI et 1 test desktop passent ;
vérification TypeScript et compilation statique réussies. API/interface locales
vérifiées avec Jev 1.14, aucune clé modèle configurée et trading désactivé.

Limite mineure différée : certains probes miroir non appariés sont sous-comptés
dans les métriques de cohérence filtrées lorsque la symétrisation est désactivée.
Cela ne change pas l'exécution des ordres. Authentification/facturation réelles
OpenRouter, exécution Bybit réelle et packaging Electron non testés.

## Références consultées

- https://openrouter.ai/docs/guides/community/jev
- https://openrouter.ai/docs/guides/community/typesafe-sdk

## Avancement

- [x] Examiner l'intégration existante et la documentation OpenRouter.
- [x] Définir l'approche avec l'utilisateur : OpenRouter uniquement.
- [x] Écrire la proposition.
- [x] Obtenir la validation de cette proposition.
- [x] Écrire le plan d'implémentation après validation.
