# Essai : nouvelles propositions et observateurs XASSET

Campagne exploratoire `4a3f00c08b8044fc80fe4ff07323fea9`, sur une copie locale du journal. Les **44 281 bougies M5** proviennent des archives MT5 démo du 16 novembre au 11 décembre 2026 UTC. L'empreinte des données est identique à la campagne d'origine `d2e03040b1d74f4da46309fe92869f4d`. L'expérience teste le flux de travail, pas une aptitude à la prévision en direct.

1. Une seule requête DeepSeek V4.1 Flash, coût renvoyé **0,0001097094 USD**, sous les plafonds existants du fournisseur. Contexte : compteurs de la première moitié, IDs d'instruments et groupes sources/cible déjà essayés ou proposés, sans prix ni résultats de la partie notée. Trois propositions acceptées. Pour chaque proposition, la combinaison « ensemble des sources + cible » est absente des journaux consultés, même indépendamment du délai, de l'horizon et des seuils. Cette nouveauté est relative à ces journaux, pas à l'ensemble des recherches possibles.
2. XASSET non modifié a calculé trois nouveaux tests pour les propositions et réutilisé neuf résultats automatiques strictement identiques. Mêmes références, fenêtres chronologiques et seuils de développement que la campagne existante. Un sous-agent différent a relu chaque proposition DeepSeek. Aucun verdict n'est produit ni modifié par un observateur.
3. Vérifications : une seule réservation du fournisseur, trois résultats nouveaux et douze expériences dans le journal isolé, campagne absente du journal affiché sur `8812`. Les quatre services, l'observateur MT5 et le verrou marché ne sont pas modifiés ; aucune prédiction publiée. Pas d'intégration automatique au tableau de bord lors de cet essai.

Preuves locales depuis la racine du dépôt : `data/xasset-evidence/2026-12-13/proposal-review-4a3f00c0/report.json` et `review-1.json` à `review-3.json`. Chaque dossier de relecture contient la règle exacte, le contrôle utilisé, tous les motifs et les résultats des deux variantes d'entraînement.

## Commentaires des sous-agents, réconciliés avec le journal

| Proposition | Lecture du sous-agent |
|---|---|
| US500 en baisse inhabituelle + WTI en hausse → or, délai/horizon 5/15 min (`b39289c6d8`) | **136/200** observations, quatre fenêtres. Gain apparent **+0,57 %** (+0,56 % en glissant), mais incertitude compatible avec zéro et seulement trois fenêtres favorables dans les deux variantes. Ne pas conclure sur ce volume. |
| Argent en hausse + USD/JPY dont le rendement standardisé est au plus +1 → EUR/USD, 15/30 min (`00f6de9bf0`) | **292** observations sur cinq fenêtres. Erreur supérieure de **1,68 %** à la référence EUR/USD + GBP/USD (+1,21 % en erreur avec entraînement glissant) ; une seule fenêtre favorable dans les deux variantes. Rejet sur cet historique, pas manque de données. |
| Or en hausse + accélération du US100 négative + rendement standardisé du WTI au moins −0,5 → US500, 5/30 min (`b368133953`) | **186/200** observations sur cinq fenêtres ; gain **−2,10 %** en entraînement cumulatif et **+3,29 %** en glissant. Les deux intervalles incluent zéro et le résultat change de signe selon l'entraînement. Ni couverture ni stabilité suffisantes. |

Les variantes sont notées sur le même historique ; elles ne sont pas des validations indépendantes. Les valeurs de gain sont les variations relatives de l'erreur quadratique moyenne par rapport à la référence, pas des rendements de marché.
