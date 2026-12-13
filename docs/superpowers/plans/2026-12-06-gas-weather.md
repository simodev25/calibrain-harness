# X22 gas-weather Implementation Plan

> Recherche locale hors ligne, lecture seule sur le courtier. Protocole : `research/gas_weather/PROTOCOL.md`.

**Goal:** mesurer si une révision froide de la prévision GEFS produit un rendement net du gaz APRÈS publication, ou si le mouvement est déjà payé.

**Architecture:** trois extractions datées (météo GEFS + horodatage publication ; cotations NATGAS.pro ; pondérations CONUS), puis une jointure causale et un score hors ligne avec témoins et borne de dérive pré-publication.

**Tech Stack:** Python + `eccodes` (isolé via uv) pour décoder la température 2 m ; `curl`/AWS pour S3 ; lecture MT5 native en lecture seule pour les quotes.

## Global Constraints
Compte démo ; une règle ; aucun ordre ; aucun réglage sur le test ; horodatage par `Last-Modified`, pas par l'heure de cycle.

## Review Focus
Fichier publié ≠ cycle initialisé ; dérive pré-publication ; `geavg` et HDD ; heure de séance du CFD ; jours inconnus.

### Étapes
- [x] Extraire, par cycle 12Z, le `GWHDD` `+1…+7` et le `T_release` (max des Last-Modified) → `research/gas_weather/weather/`.
      *(Sous-tâche météo livrée : températures ponctuelles 2 m + horodatages de publication,
      grille CONUS fixe, 2020-12-01→2021-02-28 et 2022-12-01→2023-02-28 ; voir `weather/RESULTS.md`.
      Le GWHDD/pondérations restent à faire — hors périmètre de cette extraction.)*
- [x] Capturer les bid/ask `NATGAS.pro` sur une grille horaire autour de chaque `T_release` → `research/gas_weather/quotes/`.
- [x] Figer les pondérations CONUS documentées → `research/gas_weather/weights/`.
- [ ] Joindre, seuil appris, score test, témoins, borne de dérive → `RESULTS.md` + sorties gelées.
  - **Abandonnée avant scoring** : barrière de coût ~22 bp (spread médian) et idée encombrée. Voir [RESULTS.md](../../research/gas_weather/RESULTS.md).
