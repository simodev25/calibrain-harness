# Observateur de portefeuille MT5 — plan d’implémentation

> **Pour l'exécution :** utiliser `superpowers:executing-plans` en mode direct. Étapes suivies avec cases à cocher.

> **Ruling après revue :** le lecteur accepte une session déjà ouverte mais ne l'initialise pas. La commande consomme des instantanés ; le suivi direct est bloqué faute de mode SDK garanti sans lancement du terminal.

**Objectif :** produire un rapport local par robot, sans écriture MT5, extensible par configuration.

**Architecture :** séparer registre/calcul pur, lecture de MT5, et commande de restitution. Réutiliser `BrokerClock` et `EconomicCalendar` existants ; ne pas toucher à l'exécuteur ni au superviseur Jev.

**Outils :** Python 3.11+, bibliothèque standard, pytest, SDK Windows MT5 sous Wine déjà installé.

**Spec :** [Observateur V1](../specs/2026-12-22-portfolio-observer-design.md).

## Contraintes communes et contrôles

- Compte démo exact `OANDATMS-MT5:62644067` ; `Europe/Warsaw` ; ne pas se connecter à un autre compte, relancer le terminal ou modifier MT5. Pas de service installé, pas de déploiement, pas de push.
- Ne pas écraser le travail présent sur `qlib`. À l'exécution, vérifier la branche et l'état ; travailler dans une branche de travail isolée si recouvrement, sans déplacer ni nettoyer les modifications existantes.
- Des snapshots incomplets, un compte qui change, un magic ambigu, une sortie sans entrée vérifiable ou une conversion au futur tick sont signalés et n'alimentent pas le score. Les tests ci-dessous doivent tous le couvrir.
- Deux budgets théoriques (1,50 %, 2,00 %), révision lundi 00:00 serveur, fenêtre de 20 clôtures, seuil ±0,10 R, modulation maximale `min(0.10 * budget, 0.30 * part_neutre)`. Pause uniquement indicative.

### 1 — Registre, transactions et estimation du risque

**Fichiers :** `ctb/portfolio_observer/ledger.py`, `configs/portfolio-observer.demo.json`, `tests/test_portfolio_observer_ledger.py` (dans `calibrain-harness/`).

**Interfaces :** `parse_registry(raw: dict) -> Registry`, `reconcile(snapshot: Snapshot, registry: Registry) -> Ledger`, `initial_risk(entry: Entry, contract: Contract, conversion: Quote | None) -> float | None`. `Ledger` expose des clôtures complètes `(robot_id, position_id, closed_utc_ms, net, initial_risk)` et les non-attribués séparément. `Snapshot` transporte les faits, l'état et leurs horodatages ; `Registry` ne contient pas de secrets.

- [ ] Tests : une fixture ajoute un quatrième robot sans code ; deux robots ne peuvent pas revendiquer `(2026122007, "EURUSD.pro")` ; un deal de sortie `magic=0` est rapproché par l'entrée de même `position_id`; clôtures partielles non cumulées en trades pleins, et reversal/netting ambigu exclu du score ; un ordre sans stop initial ne produit pas de R ; un tick FX postérieur à l'entrée ne convertit rien ; contrat linéaire en USD et compte EUR : perte de 100 USD convertie à `bid EURUSD=1.25` donne un risque estimé de 80 EUR. Détecter un historique limité sans entrée et les doubles deals sans doubler le P&L.
- [ ] Lancer `python3 -B -m pytest -q -p no:cacheprovider tests/test_portfolio_observer_ledger.py` depuis `calibrain-harness/` et constater l'échec attendu.
- [ ] Implémenter les trois interfaces et fournir les trois entrées du registre (`2026122010/GOLD.pro/USD`, `2026122007/EURUSD.pro/EUR+USD`, `2026122108/GBPUSD.pro/GBP+USD`). P&L = profit, commission, swap et frais associés ; protéger les devises/métadonnées non prises en charge au lieu d'improviser des taux.
- [ ] Relancer les tests du registre et de la conversion ; attendre tous les tests verts.

### 2 — Évaluateur déterministe et annonces

**Fichiers :** `ctb/portfolio_observer/policy.py`, `tests/test_portfolio_observer_policy.py`.

**Interface :** `evaluate(registry: Registry, ledger: Ledger, calendar_snapshot: dict | None, now_utc_ms: int) -> Report`. `Report` sépare `recommendations`, `calendar`, `known_exposure`, `unknown_exposure` et la source de chaque chiffre.

- [ ] Tests : fixture à trois robots produit à 2 % des cibles 0,4667 %, 0,6667 %, 0,8667 % quand l'un cède et l'autre est éligible ; aucune décision n'utilise la clôture du lundi à 00:00 ni un trade futur ; 19 clôtures ou une clôture au risque inconnu dans les 20 ne donnent pas de score. En l'absence de gagnant éligible, le budget cédé reste inutilisé. Pause suggérée uniquement lors du deuxième abaissement hebdomadaire avec trois nouvelles clôtures ; ne modifie aucun ordre ni l'exposition du rapport. Un réglage à 11 robots ne produit ni part négative ni somme supérieure au plafond.
- [ ] Tests calendrier : une annonce USD majeure dans la fenêtre est signalée à Gold, EUR et GBP ; une annonce GBP ne concerne pas Gold ; un calendrier périmé ou une couverture de devise inconnue affiche `indisponible` et jamais `aucune annonce`. Les positions protégées et les ordres d'entrée en attente sont recensés séparément ; l'absence de stop reste `inconnu`.
- [ ] Lancer les tests de `test_portfolio_observer_policy.py` ; constater le rouge prévu.
- [ ] Mettre en œuvre `evaluate` avec une horloge injectée. Réutiliser `EconomicCalendar.install` et `.status`, puis appliquer les devises explicites du registre aux événements majeurs validés. Expliquer les alertes position ouverte vs nouvelle entrée, sans publier un incident fictif pour un signal invisible.
- [ ] Relancer les tests de politique et de calendrier ; attendre tous les tests verts.

### 3 — Lecture native, lancement local et rapport

**Fichiers :** `ctb/portfolio_observer/mt5_reader.py`, `scripts/portfolio-observer.py`, `tests/test_portfolio_observer_reader.py`, `tests/test_portfolio_observer_cli.py`, `docs/portfolio-observer.md`.

**Interfaces :** `read_snapshot(sdk, registry: Registry, now_utc_ms: int) -> Snapshot`; CLI `--config`, `--output`, `--once` (défaut), `--interval 60` en suivi explicite. Rapport JSON ou ligne JSON horodatée en suivi avec état MT5/calendrier et mention `observation_only`.

- [ ] Tests lecteur : compte réel ou mauvais serveur refusés avant historique, compte changeant avant retour tue le snapshot ; `None` en lecture = erreur et pas portefeuille vide ; MT5 absent, CLI sans `login` ni voie d'ordre ; ordres d'entrée et exposition existante ne sont jamais modifiés. Injecter une source synthétique qui lève si une méthode d'écriture est appelée. Test CLI bout en bout avec quatre robots via fixture sans MT5.
- [ ] Lancer les deux tests nouveaux ; constater le rouge prévu.
- [ ] Implémenter le lecteur en limitant les appels à la session existante, `account_info`, `terminal_info`, `positions_get`, `orders_get`, historiques, métadonnées et cotations. Utiliser `BrokerClock` pour les dates. Lire les ticks de conversion à ou avant l'entrée ; vérifier compte et connexion une deuxième fois avant publication. Aucune modification du Market Watch ni mise en veille imposée. Lancer sous Wine seulement si le terminal est déjà ouvert.
- [ ] Implémenter le mode local sans boucle par défaut ; en suivi, temporiser les lectures et rafraîchir le calendrier séparément (délai borné, source fixe, cache explicitement daté). Documenter l'ajout d'un robot et les limites des signaux propriétaires. Les journaux n'affichent pas les positions non attribuées autrement qu'en compte/statut.
- [ ] Lancer les nouveaux tests, puis `python3 -B -m pytest -q -p no:cacheprovider tests` ; distinguer toute régression préexistante. Vérifier une lecture ponctuelle du compte démo via le SDK du terminal existant, aucun ordre ni installation. Livrer le chemin de commande et les preuves ou préciser le blocage, sans promettre de suivi permanent.
