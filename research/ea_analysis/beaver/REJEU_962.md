# Branche 962 : rejeu autonome du signal jusqu’à la sortie

Depuis `calibrain-harness` :

```sh
.venv/bin/python -B -m research.ea_analysis.beaver.replay_962
```

Le programme simule uniquement la branche **962**, à partir du cache M1 épinglé : premier rapprochement journalier par sens, cotation d’exécution, protections initiales, suivi puis clôture. Il réutilise les règles déjà documentées, sans ajustement. **Aucun ticket natif n’entre dans la simulation.** La comparaison se fait ensuite avec le journal et les CSV [Titan](TITAN_MODE36.md), filtrés par magic et rapprochés par ticket. Les prix du JSON sont des centimes et les horaires, ceux du testeur.

| Période (2026) | Hypothèse de calendrier | Traces complètes exactes / observées | Entrées en trop |
|---|---|---:|---|
| 23–30 octobre | Aucun veto | 5/5 | 26 oct. 00:00:40 (achat), 28 oct. 01:02:40 (achat) |
| 3–30 novembre | Aucun veto | 17/17 | 6 nov. 02:30:20 (vente) |
| 23–30 octobre | Veto exploratoire NFP/FOMC | 5/5 | 26 oct. 00:00:40 (achat) |
| 3–30 novembre | Veto exploratoire NFP/FOMC | 17/17 | Aucune |

Une trace complète reprend la seconde, le sens, le fill, le SL et le TP initiaux, toute la séquence de modifications de stop et la sortie à la seconde, au prix et au motif. Les **11 modifications natives** sur ces 22 positions sont exactes. Les signaux en trop sont conservés **avec leurs sorties simulées** ; notamment l’achat du 26 octobre à **4 003,56** suivi d’une sortie SL simulée à **3 999,33** à 00:04:40. Aucun signal natif ne manque. Le calendrier explique deux écarts sur ce corpus, sans preuve de la règle du vendeur.

**Portée : 22 traces correctes sur 23 produites avec le veto ; pas de reconstruction complète.** Les périodes sont déjà ouvertes et les cotations sont synthétiques OHLC M1. L’admission est hypothétique et immédiate (ask achat, bid vente) ; pas de carnet partagé, de test de marge, de slippage, de frais ni de mesure de rentabilité. Le prochain gain de connaissance doit expliquer le silence du 26 octobre sans perdre la vraie vente à 00:45:40 sur la même séance. Pas besoin de relancer MT5 pour reproduire cette comparaison.

**Contre-épreuve du 26 octobre :** [retarder le premier signal ou consommer le sens dès la réouverture](REOUVERTURE_962.md). Seule la seconde variante parmi ces deux explications reproduit le silence observé ; elle reste exploratoire, sans changement du rejeu figé.
