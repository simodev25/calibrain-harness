# BTC V1 — chantier de recherche « un BTCUSD rentable »

> **Statut :** en cours. Le commanditaire est absent et a demandé une exécution
> autonome (« ne t'arrête pas, fais tous les tests que tu penses utiles »).
> Chaque décision prise à sa place est marquée **Appel :** pour qu'il puisse
> la corriger au retour. Aucun ordre réel n'est envoyé par ce chantier.

## Intention et pourquoi

Décider, sur preuves, si `BTCUSD` peut porter une V1 **défendable** — et si oui,
en figer la spécification et le protocole de validation prospective. Le clone
BTC montre déjà un edge directionnel mesuré sur ticks exécutables dans **deux
fenêtres indépendantes** (+71 R en 2025, +123 R en 2026, IC au-dessus de zéro,
positif après 1 pb). C'est le seul clone dans ce cas. La question n'est donc pas
« existe-t-il un signal ? » mais « cet edge survit-il à la robustesse, aux coûts
et à une exécution réelle, et peut-on le figer sans se raconter d'histoire ? ».

## Objectifs

1. Reproduire le socle documenté, indépendamment, avec un harnais gelé.
2. Éprouver sa **robustesse** : walk-forward, régimes, moteurs, sensibilité aux
   paramètres et aux coûts, concentration des gains.
3. Générer et tester des hypothèses **non évidentes** d'amélioration.
4. Si l'edge survit : figer une spécification BTC V1 + un protocole prospectif
   gelé (mêmes règles que l'ETH : aucune retouche après le début).
5. Sinon : produire un verdict négatif explicite et arrêter.

## Non-objectifs

- Aucun ordre, aucune activation, aucun changement de `VALIDATED_MODELS`.
- Ne pas toucher ETH V1, Gold, Jev, leurs routes ou l'Auto-trade.
- Ne pas optimiser les paramètres sur la fenêtre qui sert à juger.

## Anti-objectifs (ce qui rendrait le chantier nuisible)

- Conclure « rentable » depuis une seule fenêtre ou depuis le M1 reconstruit.
- Sélectionner des paramètres sur la période de test.
- Ignorer commission, spread, financement, glissement.
- Déployer sans test prospectif.
- Casser un autre modèle en modifiant du code partagé.

## Contraintes

- Données : `data/tick-cache/BTCUSD`, 475 jours (2025-01-02 → 2026-12-11), ticks
  exécutables, ~3,6 % de fenêtres non vérifiées concentrées 20h–23h UTC.
- Le M1 du testeur sert de chauffe (45 j) pour les pivots ; le signal est jugé
  sur les ticks.
- Harnais existant : `research/ea_analysis/scraper_gold/clone_tick_verdict.py`.
- Le compte de trading et le terminal ne sont pas sollicités.

## Approches considérées

| # | Approche | Ce qu'elle apporte | Ce qu'elle coûte |
|---|---|---|---|
| **A** | Valider `scraper-btc` tel quel (route clone, ordres stop du moteur) | Le moins de code neuf ; c'est déjà mesuré | Prend tous les placements ; beaucoup de stops ; pas de filtre d'exécution |
| **B** | Un pilote BTC V1 calqué sur l'ETH (pivot + double confirmation bid/ask) | Entrées sélectives, exécution réaliste, journal durable | Beaucoup de code neuf ; l'ETH montre que la confirmation peut tuer le signal |
| **C** | Hybride : placements du clone + porte de confirmation V1 + sorties adaptées BTC | Garde l'edge mesuré et ajoute le contrôle d'exécution | Complexité moyenne ; à mesurer avant de coder |

**Appel :** mesurer d'abord (Phases 0–2) pour savoir si l'edge brut survit à
l'exécution, **puis** choisir A ou C. Construire B avant de savoir serait du
travail jeté. Si la Phase 1 montre que la confirmation détruit l'edge, on
retombe sur A ; sinon C.

## Ce qui est décidé

- Le chantier est **mesure seule** tant que le verdict n'est pas positif.
- Deux fenêtres déjà vues (2025, 2026) ne suffisent pas : il faut du
  **walk-forward** (entraînement/évaluation avec purge et embargo) et un
  protocole prospectif gelé avant tout ordre.
- La métrique de décision est le **R net après coûts** et le **retour signé
  entrée→sortie** (edge directionnel), pas le net brut.
- Toute hypothèse est testée avec la même discipline que l'ETH : un candidat
  qui n'améliore que la fenêtre d'entraînement est rejeté.

## Ce qui reste au constructeur

- Choisir les bornes exactes du walk-forward et la taille de l'embargo.
- Définir les régimes (heure UTC, volatilité réalisée, tendance) sans fuite.
- Décider quelles hypothèses de la Phase 2 méritent un test complet.
- Trancher A vs C à la lumière des Phases 0–2.

## Critères de verdict (gelés avant exécution)

Un candidat BTC V1 est **retenu pour test prospectif** si, sur les fenêtres
d'évaluation walk-forward :

1. R net après 1 pb > 0 sur **chaque** segment d'évaluation (pas seulement la
   moyenne) ;
2. IC95 du R moyen entièrement > 0 sur la fenêtre d'évaluation complète ;
3. le retour signé entrée→sortie reste > 0 et significatif ;
4. les quatre moteurs (A/B/C/D) ne sont pas tous dépendants d'un seul ;
5. aucun paramètre n'a été choisi sur la fenêtre d'évaluation.

Sinon : **rejet**, documenté, et le clone BTC reste en observation.
