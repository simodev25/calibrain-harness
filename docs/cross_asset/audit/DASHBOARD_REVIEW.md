# Audit indépendant du dashboard XASSET — 12 décembre 2026

**Verdict §16 de l’audit / §20 du Master Prompt : couverture partielle.** L’onglet du terminal est relié au backend. Il permet d’inspecter les observations et les expériences, mais ne couvre pas toute l’exploration demandée. Priorité : empêcher la confusion entre mesure absente, mesure filtrée et requête en échec.

**Réaudit après correction.** Le build isolé et le scénario Chromium complet sont passés ([sortie](independent_20261212/chromium_after.txt), [JSON final](independent_20261212/ui_results.json), [JSON initial partiel](independent_20261212/before/ui_results.json)). 107,6 ms clic→matrice et 5,806 s de récupération automatique après retrait de l'erreur, mesures locales sur fixture, pas SLA. Les compteurs excluent maintenant la chauffe, les panneaux vérifiés signalent explicitement la panne, le filtre conserve les relations multifacteurs entières, et le replay vérifie lecture, pas, changement de paire, `NOT_CONFIGURED` et fin d'archive. La fixture de replay a aussi été réparée pour relayer l'overview complet (le premier passage omettait `settings`) ; ce premier échec n'était pas un bug de l'application. Les références « avant » dans la suite du rapport sont conservées. Un 503 de l'overview laisse encore les contrôles de la dernière vue connus : XA-20 reste ouvert. Aucun redémarrage de 8812/8813.

## Périmètre et reproduction

Depuis `calibrain-harness`, sur macOS avec les dépendances locales et Chromium Playwright déjà installés :

```sh
.venv/bin/python -B docs/cross_asset/audit/independent_20261212/ui_audit.py
```

Le [lanceur](independent_20261212/ui_audit.py) copie les **sources actuelles** et `node_modules` par `cp -cR`, puis lance `npm run build` en répertoire temporaire. `CTB_UI_DIR` pointe vers ce nouvel export, servi par `ctb.server.make_app` sur un port éphémère de `127.0.0.1`. Environnement nettoyé, HOME, configuration et SQLite temporaires. Aucun accès à un compte, une clé, un service existant ou un modèle réel. Le moteur, les backtests et le planificateur sont neutralisés ; l’agent local avance manuellement sur les campagnes préparées. Les actions navigateur testent le journal et l’API, pas le travail asynchrone du collecteur.

**Toutes les mesures de marché, captures et campagnes jointes sont synthétiques**, y compris lorsque l’interface affiche « MT5 demo ». Graine 517, horloge relative, huit instruments dont cinq alimentés en M5, un en retard et trois sans historique. Choc et rupture calculés par le code produit. Cas SHADOW peuplé : lecture du coffre remplacée par une relation de test, tables de prévisions et résultats préremplies ; aucune validation scientifique déduite. Replay : mode archive simulé sur `/api/overview`, routes `register_replay` ajoutées exclusivement au serveur de test, sans clé. Le terminal normal ne propose le replay qu’en prévisualisation d’archive (`web-next/components/Terminal.tsx:28-31,89-94`).

## Couverture des 13 vues

Référentiel : `Calibrain-Cross-Asset-Intelligence-Master-Prompt.md:423-445`. Dans la suite, **X** = `web-next/components/XAsset.tsx`, **R** = `ctb/cross_asset/runtime.py`. Les vues sont regroupées en panneaux, pas nécessairement en pages.

| Vue | Réalisé et limites observables | Source |
|---|---|---|
| Vue marché | Symbole exact, classe/type, état, clôture UTC, variation logarithmique, structure/volatilité. Pas de session par actif ; retard et fermeture ne sont pas distingués. | X:298-320 ; R:103-127 |
| Matrice | Pearson/Spearman, cadence, fenêtre, effectifs et signe ; pas de courbe d’évolution. Les paires sans mesure peuvent remplir toute la grille de `— n=0`. | X:89-107,300-306 ; `ctb/cross_asset/quant.py:237-249` |
| Graphe | Liste dirigée de sources conjointes validées et délai en barres. Maximum 24 groupes sans indication de troncature. Pas de signe, force, voisinage entrant/sortant ni sélection du statut. | X:126-141 ; R:520-532 |
| Radar | Diagnostic descriptif des 12 plus grands coefficients absolus à +1 barre avec témoins 0/−1. Le radar reste en corrélation linéaire même si la matrice passe à Spearman. Pas de distribution des délais ni de stabilité reliée à la preuve hors échantillon. | X:109-124,380-401 ; R:134-141 ; `ctb/cross_asset/lead_lag.py:9-25` |
| Chocs | Rendement, z robuste, heure de clôture et de détection. Pas de propagation aux autres actifs, de seuil expliqué ni de cadence dans la liste. | X:334-338 ; R:128-133,331-339 |
| Régimes | Tendance et volatilité dans le tableau ; courbe Treasury conditionnelle, pas de suivi des transitions ou de score macro/risque. L’API renvoie `unknown` pour ces axes. | X:318,326-333 ; R:127 |
| Ruptures | Comparaison référence/récent, effectifs, intervalle, UTC, avertissement exploratoire. Pas de lien entre alerte et relation suspendue. | X:168-180 ; R:511-513 |
| Signaux | Rendement prévu, baseline, réalisé, version, émission, entrée, fin et intervalle empirique. L’avertissement de couverture est dans un survol ; pas de probabilité calibrée disponible. Distinction rendement/probabilité correcte. | X:143-164 ; `ctb/cross_asset/shadow.py:231-247` |
| Fiche relation | État, version, délai, horizon, n, q, échéance et identifiant de preuve. Manquent conditions dans cette fiche, graphique historique, distribution conditionnelle, baselines, contre-exemples et détail de validation. Les conditions des hypothèses sont ailleurs. | X:339-353,390-397 ; R:569-576 |
| Agent | Jours, budget, commandes de campagne, planification, décisions et journal. Mission peu explicite ; pas de budget consommé par modèle. | X:360-404 ; R:553-612 |
| Historique | Manifeste données/code, hypothèses, contrôles, décisions, n hors échantillon, gain MSE et objections. Pas d’accès paginé au-delà de 40 campagnes ; détails de méthode incomplets. | X:378-403 ; `ctb/cross_asset/research.py:190-196` |
| Modèles | Performance shadow et suspension ; la comparaison ne fournit que des motifs de blocage. Pas de calibration ou comparaison Kairos/Jev/XASSET affichée. | X:158-164,356-359 ; R:495-500 ; `ctb/cross_asset/ablation.py:132-138` |
| Qualité | Intégrée au marché. Fraîcheur et trous partiels ; âge, instant d’ingestion, ponctualité, incidents et avertissements par source incomplètement exposés. | X:308-319 ; R:121-127 |

## Points de contrôle prioritaires

**P1 — Fenêtre et couverture.** Le compteur `bars_in_window` inclut les barres préparatoires : R:92-107,121-125 charge jusqu’à `window + 25` puis expose `len(candles)` ; X:314-318 le restitue tel quel. La matrice a sa propre borne (R:134-135). Les trous ne sont comptés qu’entre deux observations ; une série amputée des 12 dernières barres peut indiquer `STALE` et zéro trou. Garder la préhistoire pour le calcul, compter seulement les clôtures attendues sur la fenêtre définie, séparer trous internes, retard terminal et fermetures connues. Tester 80/160, bornes exactes, retard, fermeture et absence totale sans imputation.

**P1 — Panne assimilée à une absence.** Sept réponses 503 injectées simultanément (matrice, graph, chocs, ruptures, macro, prévisions, performance) : l’alerte globale cite les échecs et le radar reste utilisable, mais des événements présents disparaissent avec « No persisted live shocks » et « No correlation break recorded ». X:228-252 remplace les réponses par des listes vides ; X:354-355 utilise le statut global, pas celui des deux lectures shadow. R:514-526 et `ctb/cross_asset/demo_pilot.py:295-296` peuvent aussi renvoyer un statut métier avec HTTP 200. Rendre chaque panneau sensible aux états chargement, erreur, indisponibilité, vide confirmé et filtre vide. Tester 503 puis rétablissement, et HTTP 200 `NOT_QUALIFIED` ; interdire toute conclusion négative avant une réponse valide.

**P2 — Couverture fonctionnelle.** X:300-306,370-383 offre classe, cadence, méthode, fenêtre et décision d’expérience. La décision ne remplace pas un statut de relation, la fenêtre ne remplace pas une période UTC. Manquent symbole, régime, statut, session et plage de dates sur le dashboard. Le sélecteur du replay n’agit pas sur les observations. Ajouter des filtres avec portée explicite, puis un explorateur relié aux preuves, versionné et paginé. Tester une relation multisource, une suspendue, une expirée, une 25e relation et une 41e campagne ; chaque total doit indiquer sa population et sa troncature.

**P3 — Lecture.** `web-next/app/globals.css:8-9,18,25,66,74,238-239,273-275` et X:99-103 : sur une cellule à +1, le texte de l’effectif `#7d838d` sur fond vert à 21 % donne environ **3:1** de contraste (estimation sRGB sur le fond `#141518`, hors survol). Viser au moins 4,5:1 pour les petits caractères, vérifier les deux signes et le zoom à 200 %. Conserver les signes et le tiret pour une valeur absente.

## Pièces de contrôle

[Scénarios](independent_20261212/ui_checks.py) · [Résultats JSON](independent_20261212/ui_results.json) · Captures synthétiques : [bureau](independent_20261212/ui_desktop.png), [390 px](independent_20261212/ui_narrow.png), [pannes](independent_20261212/ui_faults.png). La barre de statut fixe traverse la capture pleine page à la hauteur du premier écran ; cette image seule ne prouve pas une occultation permanente.
