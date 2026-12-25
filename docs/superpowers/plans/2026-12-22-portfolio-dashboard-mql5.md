# Tableau de bord MQL5 — plan d’implémentation

> **Exécution :** utiliser `superpowers:executing-plans` en mode direct, avec les cases ci-dessous.

**Objectif :** afficher dans MT5 la vigie des robots, native, soignée, sans aucun bouton, alimentée automatiquement.

**Architecture :** indicateur MQL5 avec classe de collecte et classe de rendu canvas ; fichiers locaux versionnés. Python conserve le calcul et le registre validés et publie une vue affichable distincte.

**Outils :** MQL5 Standard Library (`CCanvas`), Python 3.11+, pytest, MetaEditor sous Wine en environnement isolé.

**Spec :** [Tableau de bord MQL5](../specs/2026-12-22-portfolio-dashboard-mql5-design.md).

## Contraintes communes et points de revue

- Aucun bouton, aucun ordre, aucun changement de compte, d'Auto-trading ou d'EA. Compte démo exact `OANDATMS-MT5:62644067`. Pas de DLL, démarrage du terminal par Python, installation de service ou déploiement principal.
- Âge maximal du rapport : 120 s, jamais de fichier futur. MQL5 vérifie l'identité au dessin ; Python contrôle l'identité et l'horloge dans le flux. `HistorySelect=true` n'atteste pas la couverture ; pas de classification si elle n'est pas établie.
- Ne pas écraser le travail précédent : rester dans le worktree isolé du superviseur, vérifier les fichiers non suivis, pas de fusion ni push.
- Contrôles : données d'un autre compte ou d'un autre terminal → rejet ; fichier écrit à moitié → aucun chiffre actif ; changement d'heure → rejet ou conversion exacte ; pas de stop/FX → risque inconnu ; panneau étroit, symbole changé ou retrait → pas de double panneau ni contrôle résiduel ; configuration d'un quatrième EA sans modification du MQL5.

### 1 — Contrats de transport et projection graphique

**Fichiers :** `ctb/portfolio_observer/dashboard.py`, `scripts/portfolio-dashboard.py`, `tests/test_portfolio_dashboard.py`.

**Interfaces :** `decode_native_export(text: str, registry: Registry, now_ms: int) -> Snapshot` ; `render_panel(report: dict, registry: Registry, now_ms: int) -> str`. Commande Python `--bridge-dir PATH --once|--follow --interval 30 [--no-calendar]`, lecture exclusive de `native.json`, publication `panel.tsv` par écriture temporaire et `os.replace`. Aucune initialisation SDK. Réutiliser `reconcile`, `evaluate`, la vérification d'ordre chronologique et le cache calendrier existants, sans second calcul stratégique.

- [ ] Tests : version/identité/fichier futur/périmé ou partiel rejetés ; `2026-12-22 17:00:00` serveur → `16:00:00Z`, `2026-10-25 02:30:00` serveur rejeté ; couverture `null` → score `null` ; absence de stop/FX → risque inconnu. Avec la fixture typée, résultat observé séparé des cibles ; quatrième robot affiché, accents préservés, aucune tabulation/nouvelle ligne injectée dans une cellule. Sur export incorrect, publier une trame `unavailable` sans conserver les valeurs actives du rapport précédent.
- [ ] Lancer `python3 -B -m pytest -q -p no:cacheprovider tests/test_portfolio_dashboard.py` et constater le rouge.
- [ ] Transport `native.json` v1 : enveloppe `{version: 1, account, captured_utc_ms, server_now_ms, history_status, snapshot}`. `snapshot` contient les champs du format JSON existant hors `utc_ms` ; les dates broker en ms restent brutes, `history_coverage` vaut `null` si non attestée. Python normalise les dates, dont celles des cotations de conversion, avant `decode_snapshot`. La date fiable de collecte devient `utc_ms` ; le dernier tick ne la remplace pas. N'alimenter `risk_amount` que sur contrat linéaire et stop vérifiable, avec FX bid/ask fraîche et direction correcte ; stop-limit ou cotation périmée restent inconnus.
- [ ] Projeter en UTF-8 TSV `PO_DASHBOARD_V1` avec en-tête `meta` (compte, serveur, heure UTC de la source, statut, nombre de lignes robots/annonces, nombre de lignes KPI), puis enregistrements `kpi`, `robot`, `alert`, enfin `end`. Données françaises prêtes à dessiner et cibles numériques facultatives sans recalcul MQL5. Chaque ligne a un nombre de champs fixe ; interdire les retours à la ligne et caractères de contrôle dans les champs, conserver les accents. `unavailable` ne porte pas de chiffres de risque ou de cibles actives.
- [ ] Relancer les tests ciblés, puis vérifier par un test CLI sur dossier temporaire le passage export → rapport sans réseau ni MT5.

### 2 — Collecteur et panneau natifs, sans bouton

**Fichiers :** `mql5/Indicators/OpenCode/PortfolioDashboard/PortfolioDashboard.mq5`, `PortfolioCapture.mqh` et `PortfolioView.mqh` dans le même dossier ; `tests/test_portfolio_dashboard_mql5.py` pour les garde-fous et le contrat du source.

**Interfaces :** `CPortfolioCapture::Publish(const string directory)` écrit le transport de la tâche 1 et vérifie l'identité avant et après collecte ; `CPortfolioDashboard::Render(const string directory)` ne dessine que le rapport entièrement validé, et `Destroy()` libère son unique canvas. Intervalle collecte 30 s, lecture 2 s et source au plus 120 s. Via `OnChartEvent`, traiter les changements de taille seulement ; aucun gestionnaire de clic.

- [ ] Tests : source compilée comme indicateur (pas Expert Advisor) ; pas de `CButton`, `OBJ_BUTTON`, `CTrade`, `OrderSend`, `#import` ni appel au Market Watch ; pas de collecte après identification inattendue ; cas natifs à exercer en qualification : fichier expiré/corrompu, largeur réduite, retrait, réattache, absence de rafales et aucun objet de commande.
- [ ] Lancer `python3 -B -m pytest -q -p no:cacheprovider tests/test_portfolio_dashboard_mql5.py` avant création du code et constater le rouge.
- [ ] Implémenter collecte par `HistorySelect`, `HistoryDealGetTicket`, `HistoryOrderGetTicket`, `PositionGetTicket`, `OrderGetTicket`, `SymbolInfoTick` et propriétés en lecture. Pas de `OrderCalcProfit` dans l'indicateur. Vérifier les valeurs retournées ; requêtes historiques/FX bornées et espacées pour préserver la boucle graphique. Fichier temporaire distinct puis `FileMove` dans le dossier dédié ; écrire un état indisponible plutôt qu'un compte vide lors d'un échec connecté. Aucune couverture attestée par l'indicateur seule.
- [ ] Implémenter la carte graphite et le tableau avec `CCanvas.CreateBitmapLabel` non sélectionnable. Étriqué : rendre les colonnes essentielles et annoncer les lignes non visibles. Garder les couleurs secondaires au texte. En `OnDeinit`, stopper le timer et détruire exclusivement la ressource de l'indicateur. Ne pas ajouter de contrôle ni modifier la bibliothèque standard.
- [ ] Relancer les deux tests ciblés. Compiler via une copie de MetaEditor et des `Include` sous Wine dans un répertoire temporaire isolé ; conserver le log natif qui doit montrer zéro erreur. Ne jamais utiliser un `/config` visant le terminal principal.

### 3 — Qualification visuelle et remise

**Fichiers :** `docs/portfolio-dashboard-mql5.md` (lancement, configuration, captures et limites).

- [ ] Dans une instance isolée, rendre une trame fictive qui montre deux risques séparés, quota théorique 2 % et états mixtes ; vérifier le rendu et l'absence de bouton à largeur normale et réduite. Changer d'unité de temps, retirer l'indicateur et vérifier la disparition du canvas. Tester une trame périmée et le retrait du fichier Python ; le panneau doit masquer les chiffres actifs.
- [ ] Sur compte prévu vérifié ou sur transport fictif selon la disponibilité du laboratoire, contrôler deux exports successifs distincts et le rafraîchissement de la vue. Ne pas créer de position pour la qualification ; ne pas installer l'indicateur dans l'instance principale. Si impossible, consigner précisément ce qui n'a pas été vérifié.
- [ ] Exécuter `python3 -B -m pytest -q -p no:cacheprovider tests` ; documenter les preuves, la commande de démarrage manuel du lien et l'ajout d'un robot par configuration.
