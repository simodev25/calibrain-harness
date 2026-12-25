# USD/JPY confirmé Nikkei : huit sélections d'entrée

**But.** À la demande de l'utilisateur, chercher un PF d'au moins **1,30**
en agissant sur les entrées plutôt qu'en affinant la grille de TP/SL déjà
rejetée. Cette exploration reprend des dates déjà vues. Elle ne sert pas à
annoncer une validation indépendante ni à lancer un robot.

## Point commun et variantes

Reprendre les 887 séances appariées du [test Nikkei](../../recherche/2026-12-23-usdjpy-tokyo-nikkei-confirmation.md),
dont les 534 signaux de même sens. Une seule décision par jour ; mêmes
signaux et mêmes cotations USD/JPY ; sortie temporelle d'origine à environ
09:45 Tokyo ; pas de TP, de SL, de levier ou de calendrier d'annonces. Les
60 premières séances appariées alimentent les fenêtres glissantes et sont
écartées **pour toutes** les variantes et le témoin. Les médianes et
sommes glissantes n'utilisent que les 60 séances appariées antérieures.

| Variante | Différence par rapport aux entrées communes USD/JPY + Nikkei |
|---|---|
| Spread bas | Cote d'entrée avec spread au plus égal à la médiane des 60 séances. |
| Double impulsion | Amplitudes du yen et du Nikkei au moins égales à leurs médianes respectives. |
| Nikkei en avance | Amplitude Nikkei au moins médiane, amplitude USD/JPY strictement sous sa médiane. |
| Achats seuls | Uniquement les signaux haussiers déjà confirmés. |
| Ventes seules | Uniquement les signaux baissiers déjà confirmés. |
| Persistance à 09:35 | Garder le sens initial si le milieu juste avant 09:35 a continué dans ce sens depuis l'entrée théorique. Entrer au premier tick entre 09:35:01 et 09:35:05. |
| Repli à 09:35 | Même procédure, mais entrer si le milieu a reculé dans le sens opposé au signal initial. |
| Régime récent positif | Entrer seulement si le témoin confirmé a un cumul net bid/ask strictement positif sur les 60 séances précédentes. |

Pour les variantes retardées, le milieu de confirmation doit être coté
strictement avant 09:35, avec au plus 5 secondes d'âge. La sortie reste
à l'heure de clôture d'origine, et la cote d'entrée doit être disponible
dans la tolérance. Cotation absente ou signe nul : abstention, zéro pip.
Achat à l'ask et sortie au bid ; vente inverse. Le témoin et les variantes
à 09:30 utilisent l'entrée et le résultat exacts du rejeu d'origine.
Le stress ajoute **1,7 pip** par trade pris, pas par jour observé.

## Comparaison et décision

Sur **2023–2024**, classer les huit variantes par **net stressé moyen par
séance commune**, y compris les abstentions, puis par net bid/ask et nom.
Écarter du classement un effectif de moins de 30 trades sur ce bloc. Le
témoin est toujours affiché et n'entre pas dans le classement. Vérifier
le réglage de tête sur **2025–octobre 2026** sans changer la règle. Montrer
aussi les PF isolés de la grille, sans sélectionner un modèle sur le bloc
contrôle. Au moins **100 trades au total**, au moins **30 dans chaque
bloc**, **PF ≥ 1,30**, net stressé positif et amélioration du net vs témoin
dans les deux blocs avant tout approfondissement. Un PF ponctuel sur un
petit sous-groupe ne suffit pas. Pas de nouvelle série de seuils après
lecture de cette expérience ; même en cas de succès, nouvelles dates
requises avant une comparaison portefeuille à **2 % de risque total**.

Calcul hors ligne, aucun EA, ordre, signal d'annonce ou changement du démo.
