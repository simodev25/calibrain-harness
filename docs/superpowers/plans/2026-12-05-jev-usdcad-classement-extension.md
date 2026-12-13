# USD/CAD M15 — extension du test de classement d’amplitude

**Objectif.** Terminer la [confirmation USD/CAD](2026-12-05-jev-usdcad-classement-validation.md) sans modifier le modèle, la fiche « niveaux + volatilité », le profil, les témoins ni la règle de classement. Aucun ordre, changement live ou calendrier économique archivé. Même compte OANDA TMS démo vérifié. Le lot original de 43 fenêtres est intact et n'a encore reçu aucune réponse Jev ; ses issues ne servent pas à choisir la prolongation.

- [x] **Période supplémentaire réservée : 12 octobre–8 novembre 2026 inclus UTC** (quatre semaines, fin exclusive 9 novembre à 00:00). Vérifier absence de décisions et de replays USD/CAD dans les journaux principaux, importer en lecture seule puis valider M1 Last contre M5 natives. Écarter le bloc de trois heures du changement d'heure du 25 octobre qui ne peut pas être converti de manière bijective ; vérifier qu'il ne contient aucune M5 native. Aucun prix imputé, aucune modification des archives existantes.
- [x] **Sélection avant les issues.** Sur les quatre nouvelles semaines, reprendre la sélection par maturité, max cinq fenêtres par semaine et deux par jour, M1 complète et aucun chevauchement. Garder les 43 fenêtres originales et les **17 premières nouvelles au plus**, dans l'ordre chronologique, pour respecter le plafond initial de 60 appels. Si la couverture combinée reste sous 45 fenêtres ou dix semaines, aucun appel. Viser 55–60 sans réduire le minimum. Contrôler l'intégrité du panneau, la provenance de chaque chemin et que les sept questions/fiche V restent identiques à la construction précédente. Cette extension est décidée sur la couverture seule, sans lire les labels du nouveau lot.
- [x] **Run unique.** Un dossier V par fenêtre, Jev 1.14 (`typesafe/jev-1.14-20261014`), version et tarif vérifiés, pas de retry. Maximum 60 tentatives et 660 660 µUSD confirmés + réservés ; aucune dépense pour les témoins. Réutiliser le runner et scoreur de confirmation dans un dossier et un journal nouveaux. Pas de nouveau modèle ou réglage. Contrôler avant/après compte, modèle et Auto-trade.
- [x] **Rapport.** Même AUC principale intra-semaine, mêmes trois comparaisons et conditions d'admission après appels (45 notées, ≥8 semaines mixtes et ≥12 par classe) et intervalles descriptifs appariés à 90 %. Produire aussi AUC globale et Brier, vérifier issues, scores et coûts indépendamment. Pas de retouche si résultat décevant. L'extension est évaluée avec les fenêtres originales, pas séparément comme un deuxième test confirmatoire. Le lot de découverte 2025 reste distinct.

**Dossier isolé :** `data/analyses/2026-12-05-jev-usdcad-classement-extension/`. Vérifier par tests l'immutabilité du lot initial, le cap chronologique, le refus de chevauchement, la provenance et les gardes de dépense ; exécuter la suite Python et les vérifications des études précédentes. Pas de changement produit, de commit ou de push.

## Préparation et gel

- Journaux principaux : 0 réponse ni replay USD/CAD sur la période supplémentaire. Le courtier est vérifié OANDA TMS démo et le graphique USD/CAD est en Last. Extension : **28 607 minutes vérifiées, 5 728 / 5 728 M5 conformes**. Le bloc ambigu du 25 octobre a été exclu après vérification qu'il n'avait aucune M5 native ; aucune bougie n'a été reconstituée à cet endroit. Le journal de sélection M15 conserve les ruptures d'horloge. SHA-256 de l'archive de l'extension `d6617111c56464be1b8ed62630142402cbdc57ec4abeb7c048d8f1775ca7d2ff`.
- **43 fenêtres originales intactes + 17 des 19 nouvelles éligibles**, 60 fenêtres, 14 semaines sur 16, seuil atteint. Couverture des nouvelles semaines W42–W45 : 5/5/4/3 retenues, contre 5/5/4/5 admissibles. Les deux dernières sont laissées de côté uniquement pour respecter le plafond. SHA-256 du panneau combiné `e16847b82ce79505517175687afacf8ab57489ab625a87b99695fe0951db8778`. L'ancien panneau est vérifié par hash avant chaque lecture ; son journal n'existe pas.
- **807 tests Python réussis**, dont les quatre nouveaux tests de l'extension (cap chronologique, refus des dates hors période, chevauchement et données insuffisantes). Échec initial attendu avant la création du module, puis réussite. Le comparatif Forex d'origine (102 fenêtres) a aussi été revérifié prix par prix, sans rappeler le modèle.

## Résultat sur le lot combiné

**60/60 fenêtres évaluées**, du 20 juillet au 8 novembre 2026, 14 semaines représentées, 12 semaines avec mouvement et non-mouvement, 26 franchissements d'au moins un stop (43,33 %) et 34 non-franchissements. Les critères de couverture pour l'évaluation sont remplis. L'AUC intra-semaine repose sur 54 comparaisons éligibles et non sur 54 nouvelles observations indépendantes.

| Prévision | AUC intra-semaine ↑ | AUC globale ↑ | Brier ↓ | Probabilité moyenne |
|---|---:|---:|---:|---:|
| Fréquences historiques | 0,64815 | 0,71889 | **0,20556** | 45,53 % |
| Référence contextuelle sans Jev | **0,68519** | 0,71267 | 0,20787 | 46,24 % |
| Jev 1.14 + « niveaux et volatilité » | **0,68519** | 0,70136 | 0,23532 | 56,70 % |

| Gain d'AUC intra-semaine de Jev | Point estimé | Intervalle descriptif à 90 % |
|---|---:|---|
| Face au hasard (0,50) | +0,18519 | [+0,03704 ; +0,33333] |
| Face aux fréquences historiques | +0,03704 | [−0,06061 ; +0,13208] |
| Face au contexte seul | 0,00000 | [−0,13043 ; +0,11765] |

**Pas de confirmation d'un apport supplémentaire.** Le classement Jev n'est pas aléatoire sur ce lot, mais un témoin contextuel simple atteint le même point estimé intra-semaine. L'écart face à l'historique est incertain ; l'AUC globale de Jev est en retrait et ses probabilités restent trop hautes, pour un Brier moins bon que les deux témoins. Ne pas réajuster le biais ou les poids sur ce lot, ne pas activer de filtre d'amplitude et ne pas modifier le live. Ce test ne concerne ni la direction, ni le TP/SL, ni le rendement exécuté.

**60/60 appels réussis**, coût confirmé **0,010631 USD** (réserve incertaine nulle), plafond 0,660660 USD. Démo, Jev 1.14 actif et Auto-trade identiques avant/après. `verify_extension.py` a relu le journal et les dossiers d'origine, puis recompté les 60 issues avec un autre calcul de barrière, les AUC par rangs, le Brier en décimales, les intervalles et le coût. Aucun ordre, déploiement, commit ni push.
