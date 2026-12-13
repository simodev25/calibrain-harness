# MCP auto-reconnect Implementation Plan

> **For agentic workers:** TDD strict. Étapes en cases à cocher.

**Goal:** rendre le client MCP du moteur auto-réparateur après une déconnexion.

**Architecture:** un surveillant testable `McpGuard` (horloge et sommeil injectables) relance `Mt5McpClient` après un délai de déconnexion, avec backoff borné ; une tâche de moteur le fait tourner.

**Tech Stack:** Python 3.12, asyncio, pytest.

**Spec:** `docs/superpowers/specs/2026-12-07-mcp-autoreconnect-design.md`

## Global Constraints
Ne pas modifier la logique de décision, les seuils, l'exécution. Défauts : `interval=10`, `min_down=20`, `base_backoff=30`, `max_backoff=300`.

## Review Focus
Ne pas relancer pendant l'arrêt du moteur ; ne pas boucler sans backoff ; ne pas démarrer l'exécuteur deux fois ; `restart()` sûr pendant une déconnexion.

---

### Task 1 — `McpGuard` testable

**Files:** Create `tests/test_mcp_guard.py`, `ctb/broker/mcp_guard.py`

**Interfaces:**
- Produces: `McpGuard(client, *, interval, min_down, base_backoff, max_backoff, on_event, clock=time.monotonic, sleep=asyncio.sleep)` ; `async def run()` ; `client` expose `connected: bool` et `async def restart()`.

- [ ] Step 1 (RED): écrire les tests avec un faux client et une horloge/sommeil factices :
  - client connecté → `restart()` jamais appelé ;
  - client déconnecté moins de `min_down` → pas encore appelé ;
  - après `min_down` → appelé une fois, puis `on_event("ok")` ;
  - si `restart()` échoue → pas de relance avant `backoff`, puis backoff doublé ;
  - après retour au connecté → compteur réinitialisé ;
  - `run()` s'arrête quand la tâche est annulée.
- [ ] Step 2 (RED): lancer, voir échouer (module absent).
- [ ] Step 3 (GREEN): implémenter `McpGuard`.
- [ ] Step 4: relancer, voir passer.

### Task 2 — `Mt5McpClient.restart()`

**Files:** Modify `ctb/broker/mt5_mcp.py`; Test dans `tests/test_mcp_guard.py` (ou un fichier dédié)

**Interfaces:**
- Consumes: `start()`, `stop()` existants.
- Produces: `async def restart(self)`.

- [ ] Step 1 (RED): test — après un `stop()`, `restart()` rappelle `start()` (ordre/faux objet), et un `restart()` pendant une déconnexion ne lève pas.
- [ ] Step 2: le voir échouer.
- [ ] Step 3 (GREEN): implémenter `restart()`.
- [ ] Step 4: le voir passer.

### Task 3 — câblage moteur

**Files:** Modify `ctb/engine.py` (après `mcp.start()`, ajouter la tâche à `self.tasks`; helper `_on_mcp_event` qui écrit un événement ; après reconnexion, démarrer l'exécuteur si démo et pas déjà démarré)

- [ ] Step 1 (RED): test à faux moteur/client vérifiant qu'une `mcp-guard` est bien créée et que `_on_mcp_event` écrit un événement et déclenche `_start_executor` une seule fois.
- [ ] Step 2: le voir échouer.
- [ ] Step 3 (GREEN): implémenter le câblage.
- [ ] Step 4: le voir passer ; lancer la suite complète du projet.

### Task 4 — déploiement + relance

- [x] Sauvegarder les fichiers du release (`*.bak-YYYYMMDD-HHMMSS`), copier `ctb/broker/mcp_guard.py`, `ctb/broker/mt5_mcp.py`, `ctb/engine.py` dans `data/deploy-backtest-mps-zb9acw38/release/`. Sauvegarde : `.backup-20261207-095442`.
- [x] Relancer l'app et vérifier `/api/overview` `connected:true`, `error:null`. Fait.
- [~] Test réel de reprise : **non concluant**. `kill`/`SIGSTOP` sur le pid Wine affiché n'atteint pas le processus Windows du bridge, et le moteur n'appelle MT5 qu'aux clôtures de bougie — la déconnexion ne se déclenche pas dans une fenêtre de test. Preuve disponible : tests unitaires (8), suite complète (953 passés), garde présent dans le release déployé. Validation en conditions réelles attendue au prochain blocage authentique : l'app doit se reconnecter seule et journaliser `mt5_reconnect`.
