# Tokyo Nikkei : observation prospective du résidu dollar

**Décision.** Figer le plan 3, le comparer à la v0.1 sans le modifier. Les
dates jusqu'au 23/12/2026 ne sont pas prospectives. Une observation datée
au réveil de l'ordinateur après l'heure du signal n'est pas rattrapée.

- À partir du **24/12/2026**, jours bancaires japonais seulement, dans le
  calendrier public déjà utilisé (inclure les fermetures bancaires des
  2 et 3 janvier et du 31 décembre). La première fenêtre commence à
  09:30 JST. L'observateur doit être armé avant 09:30:01. Si le signal
  ne peut pas être écrit sur disque avant 09:30:05, la date est
  indisponible. Le journal est publié atomiquement après ce contrôle.
- Signal v0.1 inchangé : 15 bougies `JP225.pro` M1 closes, début USD/JPY
  dans les 5 secondes après 09:15 et fin strictement avant 09:30, dans
  les 5 secondes précédentes. L'entrée reste une cote observée entre
  09:30:01 et 09:30:05. Fixer la décision ainsi que bid/ask avant de lire
  l'issue ; noter les raisons d'abstention et de données manquantes.
- Résidu figé du [plan 3](2026-12-23-tokyo-nikkei-plans-3-4-design.md) :
  `r_USDJPY + (r_EURUSD + r_GBPUSD)/2`, rendements logarithmiques.
  Les deux contrôles utilisent le dernier tick strictement antérieur à
  chacune des deux bornes (retard ≤ 5 s et écart EUR/GBP ≤ 2 s). Relever
  les ticks en lecture seule dès la fenêtre, journaliser leurs heures et
  leur fraîcheur. Pas de report de valeur, pas de seuil élargi pour
  augmenter artificiellement la couverture, pas de recherche de réglage.
- Comparateur : mêmes séances de signal où le résidu est évaluable.
  Séparer la couverture de la performance. Toute évaluation des sorties
  est un rejeu sur cotations, pas une exécution : stop 20 pips, pas de TP,
  horizon 15 minutes et surcharge de 1,7 pip. Ne pas tirer de conclusion
  sur le PF sans au moins 100 opérations filtrées sur ces nouvelles dates.
- Aucun ordre, aucun EA, aucune annonce, aucune écriture dans les fichiers
  de MT5. L'observateur éventuel tourne dans le laboratoire OANDA de
  lecture seule et journalise dans un dossier séparé. Il n'est ni un
  service permanent ni une promesse de fonctionner si le Mac dort. La
  v0.1 et le terminal actif avec ses **2 % partagés** restent inchangés.
