# Gold Beaver v5.58 — ce que montrent les deux captures du visuel

Fichiers utilisateur : `Screenshot at Dec 06 22-36-18.png` (SHA-256 `f8cab0c82a1aca83418d09f780ae9fe902485891e901209bfc7024a8224a90f2`) et `Screenshot at Dec 06 22-36-46.png` (`41ea67344ae3ca623786851239010d4afc02f6be122b6d42d06914e63d114572`). Écran `GOLD.pro,M15`, `v5.58`, `lot 11.6`, `magic 909`. Un ordre du screenshot a un volume de **0,13 lot**, pas 11,6 lots. Ce paramètre ne fournit pas à lui seul le pourcentage perdu au stop.

## Deux menus, deux décisions

- **Running preset : GOLD ALL (BAL)** est le mode actif à l'instant photographié. Les 20 libellés visibles sont V2 Legacy, HiWR v2, V3 Triple v2, HiWR v3, V3 A-Dual, GOLD ALL, F-Dual, Combo Safe, F90 Twin, Combo Beast, Combo Safe Plus, Combo Reaper Plus, Combo Reaper, GOLD ALL V2, UBS Scalp C, UBS Scalp C Plus, G-Host Scalper, Titan Scalper, Hoggy Scalper et Combo Scalper. Ce sont des choix, pas la preuve de 20 signaux simultanés ou indépendants. La [fiche de l'auteur](https://www.mql5.com/en/market/product/177869) décrit GOLD ALL comme un mode combiné ; la liste spécifique de la capture prime sur une description commerciale générale.
- **Protection : Auto → Smooth** pour le preset à l'écran. `Off` = sorties d'origine ; `Smooth` = passage plus tôt au seuil de rentabilité ; `Smooth + Guard` = Smooth et demi-stop sur les ordres regroupés ; `De-Overlap` = écarter les ordres regroupés ; `Max` = Smooth + De-Overlap ; `Max + Guard` ajoute le demi-stop. `Auto` choisit la protection prévue pour ce preset d'après le libellé. Les seuils numériques, l'unité du « demi-stop » et le critère de regroupement ne sont pas montrés. Un seuil de prix protégé ne garantit pas le gain en argent après glissement/frais.
- **82 %** apparaît sur le panneau, avec `stats: MT5 back-test 2020–2026` en bas et le graphique positionné en février **2018**. Cela ne permet pas d'attribuer 82 % de gagnants à ce test, à la période visible ou au compte réel. Ne pas en faire une variable de décision historique.

## Le cas du sell-stop à 1 320,98

Piste vérifiée dans `Tester/Agent-127.0.0.1-3000/logs/20261206.log`, **run visuel démarré à 22:34:35**. Les heures ci-dessous sont les heures simulées du courtier et non les heures de défilement sur le Mac. Le premier ordre est visible sur la capture ; il n'a pas lui-même été exécuté.

| Date et heure simulées | Observation |
|---|---|
| 22 février 2018, 08:00 | La barre M1 de 08:00 a un plus bas à **1 320,98**. C'est le plus bas observé de la séance jusqu'à 12:00. |
| 22 février, 12:00 | Placement `sell stop 0.13 GOLD.pro at 1320.98 sl: 1327.60 tp: 1315.70`, bid/ask **1 323,64 / 1 323,66**. Le niveau correspond exactement au creux déjà formé quatre heures plus tôt. |
| 26 février, 00:00 puis 00:05 | Expiration du ticket **499**, puis nouvelle demande au même niveau, mêmes SL et TP, bid/ask **1 329,86 / 1 329,88**. L'écart au bid passe de **2,66** à **8,88** sans que l'entrée change. |
| 27 février, 16:44:40 | Déclenchement du ticket **507** ; deal **326**, vente exécutée à **1 320,98**. |
| 27 février, 16:46:40 | Le SL du ticket passe à **1 320,68**, donc 0,30 du côté gagnant pour une vente ; TP inchangé à **1 315,70**. |
| 27 février, 17:44:40 | TP déclenché ; deal **329**, achat de clôture à **1 315,70**. Mouvement capté : **5,28 dollars de prix par once** ; ce montant n'est pas un P&L de compte. |

Le log d'initialisation du test visuel indique Combo Scalper (38), tandis que le panneau à l'instant des captures indique GOLD ALL. Le journal seul ne date pas le basculement de l'interface. **Ne pas fusionner ce cas avec le run non visuel à PF 1,78** (démarrage 22:08), où tous les commentaires d'entrée sont `GBeaver ComboScalper Smth`. Une correspondance ponctuelle avec un creux **n'établit pas** que GOLD ALL utilise systématiquement le plus bas du jour : pivot intrajournalier et minimum glissant peuvent coïncider.
