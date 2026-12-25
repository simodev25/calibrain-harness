# Binaires SBG3 installés sur `VigiePartage2` (bascule du 24/12/2026)

- `GoldForward.ex5`, `EURUSDForward.ex5`, `GBPUSDForward.ex5` : EA compilés
  avec `#include <OpenCode/SharedStopBudgetV3.mqh>` (budget piloté par la
  liste des robots), installés le 24/12/2026 à 14:08 (Paris) dans
  `MQL5/Experts/OpenCode/VigiePartage2/`. Compilation en laboratoire isolé,
  **0 erreur, 0 avertissement**.
- `deploye-SBG2-avant-bascule/` : binaires SBG2 qui étaient en place avant la
  bascule, identiques à `mql5/releases/SharedStopBudget-SBG2-deploye/`.
- Les sources des EA du dépôt n'ont **pas** été modifiées ; seul l'include a
  été remplacé dans les copies de laboratoire avant compilation.

Retour arrière : recopier `deploye-SBG2-avant-bascule/*.ex5` dans
`MQL5/Experts/OpenCode/VigiePartage2/`, recharger les EA, arrêter le publieur
v3 et relancer `scripts/forward-risk-budget.py --follow`. Les fichiers SBG2
(`shared-stop-budget.tsv`, journal, marqueur) sont intacts.
