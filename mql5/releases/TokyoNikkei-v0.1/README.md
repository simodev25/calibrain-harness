# Tokyo Nikkei v0.1 — Testeur MT5 uniquement

Cette livraison fige la **confirmation Nikkei simple, avec stop de 20 pips**.
Pas de double impulsion, pas de branche de l'après-midi, pas de signal
d'annonce. La v0.1 est le numéro du dossier ; le binaire et ses sources
conservent leurs nom et version internes, sans recompilation.

## Règles et paramètres

| Paramètre | Valeur |
|---|---|
| Symbole tradé | `USDJPY.pro`, graphique du Testeur M15 |
| Confirmation | `JP225.pro`, 15 bougies M1 clôturées entre 9 h 15 et 9 h 30 Tokyo |
| Direction | Acheter si USD/JPY et JP225 montent ; vendre si les deux baissent ; sinon s'abstenir |
| Entrée | Premier tick entre 9 h 30 min 01 s et 9 h 30 min 05 s, heure du Japon |
| Fréquence | Un ordre maximum par jour ouvré bancaire japonais ; aucune annonce utilisée |
| Stop | **20 pips**, avec `InpStop=true` dans [Tester-stop20.ini](Tester-stop20.ini) |
| Objectif | Aucun TP ; sortir à la première cotation après **15 min** depuis l'exécution simulée si la position est encore ouverte |
| Lots | Risque nominal **0,50 %** de l'équité au prix demandé, arrondi vers le bas ; notionnel ≤10× l'équité |
| Rejeu | 10 000 USD fictifs, ticks réels OANDA (`Model=4`), délai de 100 ms |

`InpStop=false` existe dans le binaire historique pour reproduire le
témoin sans stop. **Il ne correspond pas à cette v0.1 protégée.** Ne pas
utiliser un profil prenant les paramètres par défaut du binaire. Les jours
fériés sont figés pour l'historique testé ; un autre millésime doit faire
l'objet d'une vérification de calendrier avant un nouveau test.

## Résultat de la passe livrée

**129 trades, +262,65 USD, PF 1,34, drawdown d'équité 2,08 %.** Période
paramétrée du 24/12/2025 au 24/12/2026 exclu ; dernier tick réellement
joué le 22/12/2026 à 23:59:58 heure serveur. Un stop exécuté. La surcharge
hypothétique de **1,7 pip par trade** donne **−282,32 USD**. Le seul trade
du 3 août a gagné **321,95 USD** ; sans lui, **−59,30 USD et PF 0,92**.
Pas de validation indépendante, pas de validation FTMO.

## Contenu

- [Binaire `.ex5`](TokyoNikkeiNativeLab.ex5),
  [source `.mq5`](TokyoNikkeiNativeLab.mq5) et
  [calendrier inclus](JapanHolidays.mqh) : ceux du test natif d'origine.
- [Configuration protégée du Testeur](Tester-stop20.ini). Pour rejouer
  dans un **laboratoire MT5 isolé**, le binaire doit être dans le chemin
  `MQL5/Experts/TokyoNikkei-v0.1/` **de ce laboratoire**. Jamais sur un
  graphique ; l'EA refuse le mode graphique et le mode optimisation.
  Utiliser l'historique du serveur **`OANDATMS-MT5`** : la conversion vers
  l'ouverture de Tokyo suppose l'heure de Varsovie (**UTC+1** en hiver,
  **UTC+2** en été). Un serveur réglé autrement décale le signal.
  L'historique de cotations OANDA n'est pas redistribué dans le dossier.
- [Rapport natif](NKLab_2u0o1_39_stop20.htm),
  [trades rapprochés](stop20-trades.csv) et [empreintes](SHA256SUMS).
  Le rapport garde son nom interne et ses images d'origine.

**Non déployé.** Ce n'est pas un quatrième robot actif, ni une allocation
de 0,50 % ajoutée aux 2 % du démo. Le profil actif, les trois Forward et
leur plafond partagé n'ont pas changé.
