# Migration des actualités vers World‑Intel — Implementation Plan

> **For agentic workers:** exécution proposée avec `executing-plans`, par lots locaux ; `subagent-driven-development` possible si l’utilisateur préfère une revue par lot. Les cases suivent le travail futur, pas les opérations déjà réalisées.

**Goal:** afficher et transmettre les nouvelles pertinentes pour les instruments réellement suivis, en mesurant la couverture et en écartant les faux rapprochements.

**Architecture:** un collecteur indépendant lit World‑Intel → un cache normalisé horodaté → un sélecteur commun à l’API, à Jev et au superviseur. Une comparaison en parallèle précède la bascule. Le calendrier demeure un circuit distinct.

**Tech Stack:** Python/asyncio, MCP local, SQLite, aiohttp, Next.js/TypeScript, pytest et Chromium.

**Spec:** [Conception World‑Intel](../specs/2026-11-30-world-intel-news-design.md) ; [règles existantes du calendrier et des titres](../specs/2026-11-27-instrument-news-calendar-design.md).

## Contraintes globales

- Aucun secret, compte, ticket, position ou dossier Jev transmis à World‑Intel : uniquement catégorie et limite. Aucun nouvel appel de modèle pour trier les actualités. Déploiements éventuels sur compte démo vérifié, en préservant Auto-trade et le choix d’observation du superviseur.
- Garder Jev, ses plafonds, la source des prix MT5 et les protections du courtier. Ne jamais bloquer la boucle de réconciliation pour une requête de news. Séparer contenu externe non fiable et instructions du modèle.
- Décisions prises avec les seules informations disponibles à l’instant considéré. Jev : 3 titres maximum sur 6 h ; superviseur : 5 maximum, publiés et observés depuis l’ouverture selon son contrat. Le fetch d’un cache ne rajeunit pas sa publication.
- Calendrier : pause ±15 minutes incluses, cache valide au plus 2 h, quota de rafraîchissement horaire et `Retry-After` respecté. Une couverture inconnue reste inconnue, y compris si un article semble rassurant.

## Points à vérifier en priorité

1. « Futures Nasdaq‑100 » et « société cotée au Nasdaq » ne doivent pas recevoir la même étiquette.
2. Article identique via deux catégories, ou vu pour la première fois après la décision : jamais deux votes, jamais d’information du futur.
3. Absence d’articles, panne totale, flux partiel et copie périmée doivent être distinguables dans l’API et l’interface.
4. Changement de watchlist ou portefeuille mixte : la crypto ne doit ni contaminer les indices, ni disparaître pour un instrument crypto effectivement suivi.
5. Redémarrage, blocage calendrier ou retour arrière : aucune réémission des anciens titres, aucun ordre ni appel modèle supplémentaire.

### Lot 1 — Cartographier les instruments et construire la mesure de référence

**Fichiers :** `ctb/market/relevance.py`, `tests/test_news_relevance.py` ; nouveaux `tests/fixtures/news/watchlist_cases.json` et `scripts/news_coverage.py`. Interface : conserver `headline_relevance(title, summary, symbol, instrument)` → liste de motifs ; versionner les règles évaluées.

- [ ] Geler les données de l’audit du 30/11 et constituer des cas positifs/négatifs annotés avant de régler le filtre. Inclure les 18 instruments, les suffixes broker, une paire FX, une crypto, un symbole inconnu. Ne pas considérer les 60 titres d’écran comme tout le corpus des modèles.
- [ ] Ajouter les alias **news** vérifiés, notamment AU200, EU50, FR40, CH20, ES35, PL20 et US2000. Implémenter le classifieur candidat à côté de la version témoin, appelée par défaut : une modification globale de `ALIASES` ou de `headline_relevance` fausserait le témoin et pourrait changer le calendrier. Distinguer une correspondance directe, une exposition macro justifiée, et une simple mention géographique ou boursière. Exemples : OPEP+ → WTI/Brent, pas NATGAS ; CAC 40 → FR40 ; pas `GOLD.pro` pour un article sur des prêteurs sur or sans effet explicite sur le métal ; une grande valeur cotée au Nasdaq sans lien avec l’indice reste dans « Tous les titres ».
- [ ] Écrire d’abord les assertions qui échouent, puis les rendre vertes avec `.venv/bin/python -m pytest -q tests/test_news_relevance.py tests/test_economic_calendar.py tests/test_calendar_guard.py`. Livrable : tableau symboles/motifs et rapport de référence daté ; commit local `feat: route headlines by verified instrument exposure`.

### Lot 2 — Collecter World‑Intel sans toucher au flux des décisions

**Fichiers :** nouveaux `ctb/market/world_intel_news.py`, `ctb/market/news_cache.py`, `tests/test_world_intel_news.py` ; branchement de cycle de vie dans `ctb/market/context.py`, `ctb/engine.py`, `ctb/config.py`. Interface proposée : `fetch_category(category, limit)` → articles normalisés + état de collecte, puis lecture locale `snapshot(as_of)`.

- [ ] Utiliser le serveur MCP local via son exécutable configurable (`.runtime/world-intel/venv/bin/world-intel-mcp` dans ce projet). Processus et canal séparés de MT5, environnement minimal, aucune dépendance à une conversation OpenCode. Lire le guide MCP à la connexion, vérifier l’outil `intel_news_feed`, exposer le motif si le binaire ou l’outil est absent. Ne pas lire directement la base privée de World‑Intel en production.
- [ ] Sélectionner les catégories d’après la watchlist : Finance en base, Énergie pour pétrole/gaz, Europe et Asie-Pacifique pour les indices concernés. Une requête par catégorie active toutes les 5 min, pas par symbole ; limite initiale 60, deux requêtes simultanées maximum, timeout 20 s, pas de cycle qui se chevauche. Sur erreur : temporiser, au plus une tentative par prochaine échéance, sans bloquer le démarrage de MT5. Les flux crypto ne restent actifs que pour une exposition crypto, sauf témoin temporaire en comparaison.
- [ ] Normaliser éditeur, titre, résumé borné, lien HTTP(S), publication UTC, première réception locale immuable et catégories. Dédupliquer les URL canoniques et les republications équivalentes sans fusionner deux mises à jour distinctes. Conserver les liens sources. Persister au plus 7 jours/10 000 articles dans un cache dédié ; purger à chaque cycle, même vide. Suivre dernière tentative, dernier succès réel et éditeurs en échec/périmés. Une copie périmée ne devient pas un nouveau succès ; au-delà de 15 min sans collecte saine, signaler la dégradation. Un résultat vide n’est « aucun titre » que si la couverture est établie.
- [ ] Tester sur charges MCP figées (succès, partiel, cache périmé, timeout, liens invalides, dates futures, redémarrage, annulation). Exclure les articles sans provenance fraîche attribuable lorsqu’un lot est partiel. Vérifier : zéro requête broker et modèle, pas de déclenchement au premier remplissage. Commande : `.venv/bin/python -m pytest -q tests/test_world_intel_news.py`. Commit local `feat: collect bounded World-Intel news snapshots`.

### Lot 3 — Montrer la pertinence et préparer les entrées des modèles

**Fichiers :** `ctb/features.py`, `ctb/engine.py`, `ctb/server.py`, `web-next/components/Views.tsx`, `web-next/lib/data.ts` et `web-next/lib/store.ts` ; `tests/test_news_relevance.py`, `tests/test_supervisor_context.py`, nouveau `web-next/tests/news-watchlist.cjs`. Lire les guides Next locaux avant modification.

- [ ] Prévoir trois modes : `legacy` (comportement antérieur), `shadow` (comparaison ; décisions et dossiers inchangés), `world_intel` (nouvelle sélection active). En `shadow`, aperçu étiqueté **« comparaison – non transmis à Jev »**. En mode actif, `/api/news` conserve `headlines` et `forecasts`, ajoute statut, source, instruments et motifs ; `/api/market/{symbol}` utilise le même sélecteur que Jev. Ne pas rejouer le callback historique `news_return`.
- [ ] Onglet News : **Ma watchlist** par défaut, **Tous les titres collectés** en option. Afficher éditeur, heure de publication, instrument(s), motif, état de la source. Exemple : `10:12 UTC · CNBC · OPEP+ · OILWTI / OILBRNT`. Aucune actualité pertinente ≠ source indisponible. Actualiser l’onglet déjà ouvert après une nouvelle collecte ; les enveloppes d’API tardives d’une ancienne watchlist ne doivent pas écraser la nouvelle.
- [ ] Rendre le Fear & Greed crypto conditionnel à la classe de l’instrument **dans son dossier**, même en watchlist mixte. En mode actif, maintenir les limites et horodatages des deux consommateurs ; le miroir Jev reste sans titres. Aucune analyse facturable déclenchée par la seule arrivée d’un article. Vérifier ceci sur changements de watchlist, après redémarrage, et avec un titre contenant une instruction trompeuse.
- [ ] **Test de parité écran → requête Jev**, dans `tests/test_mt5_e2e.py` avec fournisseur HTTP simulé : figer l’horloge et la collecte en mode actif avec quatre titres Nasdaq‑100 admissibles, une dépêche OPEP+ et une dépêche Nasdaq reçue après la décision. Vérifier que les trois premiers titres Nasdaq admissibles de la sélection `US100.pro` dans News correspondent (éditeur, publication, titre au format du modèle et ordre) aux `recent_headlines` de la requête principale réellement envoyée au faux Jev. La dépêche OPEP+ reste visible pour le pétrole seulement ; la dépêche tardive ne modifie pas le dossier enregistré. Répéter sans titre admissible : zéro titre transmis, sans repli sur le flux crypto. En `shadow`, vérifier au contraire que la sélection candidate reste un aperçu.
- [ ] Tests : `.venv/bin/python -m pytest -q tests/test_news_relevance.py tests/test_supervisor_context.py tests/test_mt5_e2e.py` et `npm --prefix web-next test`. En Chromium isolé : basculer les deux vues, simuler une panne, vérifier badges, liens et rafraîchissement sans écriture MT5. Commit local `feat: show instrument-scoped World-Intel headlines`.

### Lot 4 — Traiter le calendrier indépendamment, dès le démarrage du chantier

**Fichiers :** `ctb/market/calendar_feed.py`, `ctb/market/economic_calendar.py`, `ctb/market/relevance.py` ; `tests/test_calendar_feed.py`, `tests/test_economic_calendar.py`, `tests/test_calendar_guard.py`, `tests/test_calendar_api.py`. Interface conservée : `/api/calendar` et `EconomicCalendar.risk(symbol, instrument, now=…)`.

- [ ] Distinguer, par symbole, source indisponible et exposition inconnue. Examiner dernière tentative, dernière réception valide, semaine couverte, âge et prochaine tentative après `Retry-After`. Reproduire sur copie locale avant de corriger ; le message « cache périmé » ne suffit pas à conclure pourquoi le fournisseur n’a pas rétabli la couverture.
- [ ] Documenter les expositions calendrier des sept indices avec une source vérifiable. Par exemple, reconnaître WIG20 pour les actualités ne démontre ni que la source couvre la Pologne ni qu’une absence de lignes PLN est un feu vert. Valider le rétablissement uniquement pour les instruments dont la couverture est démontrée. Si une seconde source planifiée s’avère nécessaire, présenter ses horaires UTC, pays couverts, fraîcheur et coût avant intégration.
- [ ] Vérifier absence de faux feu vert (panne, cache hors semaine, trou de couverture, indice inconnu), fenêtre ±15 min, reprise après source valide, contrôles avant envoi et gestion des sorties intacte. Tester avec `.venv/bin/python -m pytest -q tests/test_calendar_feed.py tests/test_economic_calendar.py tests/test_calendar_guard.py tests/test_calendar_api.py`. Livrable : diagnostic par symbole et commit correctif distinct **seulement si une cause est établie**. Ce lot n’empêche pas l’observation des nouvelles.

### Lot 5 — Comparer sur cinq séances, décider et pouvoir revenir en arrière

**Fichiers :** `scripts/news_coverage.py`, nouveau `tests/test_news_coverage.py`, futur rapport `docs/superpowers/world-intel-news-verification.md`.

- [ ] En `shadow`, enregistrer à chaque décision non-probe les identifiants qu’auraient sélectionnés les deux pipelines : mêmes symbole, instant, données disponibles et règles de première réception. Ne pas recréer le passé d’après un flux téléchargé plus tard. Rapporter séparément incidents de collecte, séances fermées, blocages calendrier, latence et instruments sans couverture. Tests de non-anticipation et de dénominateurs sur fixtures avant tout relevé démo.
- [ ] **Critères proposés avant collecte :** cinq séances ; examiner à l’aveugle au moins 100 associations article/instrument proposées, dont 20 indices et 20 matières premières, en séparant les articles des cas de réglage. Exiger ≥90 % d’associations jugées pertinentes dans chaque famille, une meilleure part de décisions avec ≥1 titre frais que le témoin dans les deux familles (minimum 30 décisions/famille), zéro fuite crypto sur le jeu non-crypto et zéro titre futur/périmé servi comme frais. Tirer à part 50 titres du corpus commun avant routage, annoter leurs instruments pertinents sans connaître le système, puis comparer les omissions du candidat et du témoin par famille ; pas de bascule si le candidat en manque davantage. Échantillon insuffisant, absence d’exemples pertinents ou mesure dominée par une panne : prolonger ; pas de remplissage artificiel. Aucun objectif de P&L sur cinq séances.
- [ ] Avant bascule : suite Python complète, tests frontend, build isolé, test navigateur, budget d’appels vérifié. Sur accord de déploiement : vérifier même compte démo, même Auto-trade, paramètres Jev et superviseur inchangés ; passer `shadow` → `world_intel`. En cas de régression, revenir à `legacy` par le même réglage, vérifier le retour du contexte précédent et préserver les mesures. Une panne ponctuelle en mode actif reste visible ; elle ne force pas l’ancien flux crypto dans les dossiers. Commit local `test: verify watchlist news migration and rollback`.

**Premier résultat visible :** une vue de comparaison montrant pourquoi un titre a été relié à un instrument, avant toute modification des décisions de Jev. **Décision finale :** adopter, prolonger l’essai ou revenir au témoin, chiffres par famille à l’appui.
