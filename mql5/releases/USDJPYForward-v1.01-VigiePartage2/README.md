# USDJPYForward v1.01 attaché au profil `VigiePartage2` (24/12/2026 15:33 Paris)

- `USDJPYForward.ex5` : EA Tokyo Nikkei v0.1 + filtre dollar, compilé en
  laboratoire isolé (**0 erreur, 0 avertissement**), garde partagé v3
  **obligatoire** sur graphique. Installé dans
  `MQL5/Experts/OpenCode/USDJPYForward/USDJPYForward.ex5`.
- `chart05.chr` : graphique `USDJPY.pro` M15 ajouté au profil, EA attaché.
  Le profil listait déjà `chart05.chr` dans `order.wnd` ; le fichier
  manquait, il a été créé (fin de ligne **CRLF**, comme les autres).
  Paramètres : `InpRiskPercent=0.50`, `InpAllowChart=true`,
  `InpSharedStopBudget=true`, `InpMagic=2026122401`, stop 20 pips,
  sortie 15 min.

Preuve de chargement (journal du terminal, 15:33:51) :
`USDJPYFORWARD v1.01: compte DEMO 62644067 (OANDATMS-MT5), risque 0.50%, magic 2026122401, Auto-trade terminal=1, EA=1.`
et `SBG_MODE configured shared=2.00% registry=SBG3 ... symbol=USDJPY.pro ... eligible=1 terminal=1 ea=1`.

## Retour arrière

1. Vérifier que le robot est **à plat** (aucune position USD/JPY au magic
   2026122401).
2. Arrêter le terminal.
3. Restaurer le profil sauvegardé
   (`.superpowers/sdd/2026-12-24-budget-partage-dynamique/avant-attache/VigiePartage2/`)
   ou simplement supprimer `chart05.chr` : le graphique ne sera plus ouvert.
4. Redémarrer le terminal. La ligne USDJPYForward peut rester dans la liste
   du budget : sans EA, elle n'envoie aucun ordre.
