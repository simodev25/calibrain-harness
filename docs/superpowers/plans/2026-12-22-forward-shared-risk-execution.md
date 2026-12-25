# Garde exécutable de risque partagé — plan

> **Exécution ciblée :** utiliser `superpowers:executing-plans`, qualification isolée avant démo.

**Objectif :** garder le risque cumulé réservé aux stops des nouvelles entrées sous 2 % sur le démo, sans toucher aux sorties existantes.

**Architecture :** politique Python déjà testée, transport d'allocations non
exécutable, garde natif commun et verrou avant envoi. Un compteur par graphique
ou un calcul après acceptation ne suffisent pas.

**Outils :** Python, MQL5, trois EA Forward, testeur MT5 sous Wine en copie isolée.

**Spec :** [Garde des entrées](../specs/2026-12-22-forward-shared-risk-execution.md).

## Contraintes et points de revue

- Démo OANDA exact, pas d'activation implicite, mode actuel conservé. Ne jamais modifier, fermer ou redimensionner une position ouverte à cause du nouveau budget.
- Tester en priorité deux demandes identiques au même instant, une clôture d'ordre encore non confirmée, une requête à résultat inconnu, une reprise et un lot minimum qui ne rentre pas. Une absence de protection connue ne vaut pas zéro risque.

### 1 — Contrat d'allocation

- [x] Ajouter `ctb/portfolio_observer/execution_budget.py` et ses tests : compte démo exact, 2 % cumulés au plus, cibles neutres distinctes d'un score, ancien rapport refusé et champs de pause non exécutables. Produire un fichier complet par remplacement, distinct du tableau de bord.
- [x] Démontrer les refus sur fichier tronqué, séquence régressive, mauvais compte, ancienneté, candidat inconnu. Ne pas utiliser l'export natif « non attesté » pour augmenter une cible.

### 2 — Admission et rapprochement MQL5

- [ ] Dans une copie des sources, construire `mql5/Include/OpenCode/SharedStopBudget.mqh`, puis intégrer au point d'envoi des trois Forward. Réserver sous verrou commun ; inclure positions et pendings, utiliser le calcul de perte broker en devise du compte, arrondir les lots vers le bas. Tester d'abord l'invariant de plafond avec un EA de qualification sans ordre réel.
- [ ] Tester deux entrées concurrentes, EURUSD avec deux stops, reconnexion avec un ordre encore vivant, refus broker et exécution incertaine ; seules les confirmations autorisent la libération. Vérifier qu'une règle indisponible ne bloque jamais les sorties ni la désactivation d'un ordre d'entrée.
- [ ] Vérifier notamment que le verrou de source de Gold (0,75 %/1 %) reste intact en mode historique et que le mode partagé intervient explicitement au niveau du calcul de lot, sans maquiller le réglage de l'EA.

### 3 — Qualification, puis décision de bascule

- [ ] Compilation sans avertissement des trois variantes, contrôle de non-régression des journaux de référence en mode historique, tests natifs d'intégration et tests Python.
- [ ] Observer la réservation et la réconciliation sur copies isolées. Préparer procédure de reprise et de retour au mode historique ; laisser l'activation réelle du démo jusqu'à validation des preuves et de la bascule. Aucun compte réel.
