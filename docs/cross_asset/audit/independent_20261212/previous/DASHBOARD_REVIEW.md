# Dashboard et tests navigateur

**Contrôle effectué:** build Next.js réel puis Chromium/Playwright sur le serveur de Calibrain en loopback. Le journal d'expérience est réel ; la fixture remplace délibérément le démarrage de l'exécuteur et, pour ce test UI, l'ingestion. Le test séparé `live_smoke.py` vérifie collecte réelle et endpoints, sans moteur d'ordres. Ne pas fusionner ces deux preuves en une preuve live de prédictions.

| Écran / comportement | Couverture |
|---|---|
| Navigation, contrôle du statut | L'onglet et la commande XASSET ouvrent le terminal ; les commandes sont absentes en lecture seule. « Disabled » est distinct d'un démarrage en échec. Test API d'une cadence non supportée ; pas d'alerte fictive « active ». |
| Market Overview et Data Quality | Vues alimentées par API ; tri au niveau des classes et cadence présente ; fermeture/stale et pas de données ont de vrais états. Manque filtres détaillés, décomposition des trous et licences par feed. Pas de données live réutilisées comme synthétique. |
| Heatmap et régimes | Pearson/Spearman, fenêtre et timeframe ; valeur 0 distincte du manque via test React. Le navigateur sur archive valide le rendu des panneaux, **pas** la mesure live de toutes les cellules. Volatilité/structure affichables, axes macro/risque détaillés absents. |
| Chocs et ruptures | Panneaux reliés à leurs endpoints ; test de non-interprétation prédictive des cassures. Aucun rollup de stress multi-actifs qualifié. |
| Lead–Lag / Agent / historique | Plan de règles, débats de baseline et négatifs consultables ; selection et affichage de campagnes réelles. Actions pause/reprise/cancel validées côté journal/API sur fixtures, pas toutes en navigateur. Le démarrage/requête peut être relancé après un succès avec une nouvelle clé ; déduplication serveur demeure. HELP ne liste pas encore XASSET. |
| Registre, graphe, prévisions | Registre informatif oui, vrai graphe graphique NON ; « coffre non configuré » n'est plus identique à « aucun verdict ». Shadow affiche le retour prévu, baseline et résultat, jamais le score présenté comme probabilité. Valeurs de vrai marché encore vides par absence de relation. |
| Modèles | Les blocages d'ablation apparaissent dans l'onglet, aucun score inventé. |
| Pannes | Test navigateur avec `/macro` 503 : le reste de l'onglet charge, la panne locale est visible. Backend conserve statut d'échec XASSET sans arrêter le terminal. Les pannes multiples et tous états SOAK n'ont pas été exercés. |

Commandes reproductibles : `npm --prefix web-next run build` ; `.venv/bin/python tests/browser_xasset.py data/xasset-evidence/2026-12-12/xasset-m15-followup-2026-12-12.xasset.sqlite3` et variante avec l'archive réelle H1 de l'audit. Pas de Lighthouse, basse résolution exhaustive ou instrumentation de latence JS ; la mesure endpoint loopback est distincte.
