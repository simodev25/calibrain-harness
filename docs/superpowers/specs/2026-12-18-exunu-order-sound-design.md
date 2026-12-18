# Bip EXUNU à la confirmation d'un ordre MT5

Quand MT5 confirme un nouveau LIMIT EXUNU avec un ticket correspondant à la demande, le Monitor joue le même bip que pour les autres trades, sous le même réglage **Sound ON / OFF**. Il n'attend pas l'ouverture d'une position et le bip ne modifie aucun comportement de trading.

Le serveur publie une notification temps réel après l'enregistrement de la confirmation directe dans le journal. Le navigateur réutilise le lecteur audio et les protections existantes : compte affiché, confirmation fraîche postérieure à l'ouverture de la page, un bip par ticket dans la session, aucun signal mémorisé pour être joué plus tard. Une analyse, un refus, une annulation, une synchronisation d'un ancien ticket ou un remplissage EXUNU ne doit pas produire ce bip.

Réutiliser le flux WebSocket et le son existant avec un type de notification distinct. Lire « MT5 order submitted » à l'écran ou rechercher le texte dans l'historique serait fragile et risquerait de rejouer un ticket. Une alerte séparée avec son propre réglage ne respecterait pas le comportement demandé.
