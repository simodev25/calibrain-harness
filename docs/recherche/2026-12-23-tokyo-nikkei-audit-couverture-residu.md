# Tokyo Nikkei : audit des 33 signaux non évalués

**Décision : conserver les seuils et les 31 entrées.** La lecture directe
de l'archive OANDA résout deux refus techniques au début du Testeur,
mais confirme le refus des 31 autres séances. Les deux dates récupérées
ne passent pas le filtre : aucune entrée supplémentaire.

| Classement MT5 sur six mois | Audit des ticks OANDA | Séances |
|---|---|---:|
| Cotation manquante | Les cotations valides avant la borne sont trop anciennes dans l'archive | 20 |
| Paires désynchronisées | Les deux cotations sont fraîches, mais leur écart dépasse 2 s | 11 |
| Cotation manquante au lancement | Cotations exploitables dans l'archive, résidu opposé au signal | 2 |

## Où la couverture se perd

- **21 fenêtres de cinq secondes sans cotation utilisable sur 20
  journées :** EUR/USD à **09:30 Tokyo** dans 14 fenêtres, EUR/USD à
  09:15 dans 5, GBP/USD à 09:30 dans 2. Le dernier tick valable précède
  la borne de **5,020 à 18,066 s**. Le suivant arrive **51 à 1 455 ms
  après** la borne : on ne l'utilise pas dans un signal censé être figé
  avant la borne.
- **11 journées désynchronisées**, 12 bornes défaillantes : écart entre
  les dernières cotations EUR/USD et GBP/USD sur la borne de **2,130 à
  4,820 s**. Rien ne manque à l'enregistrement de ces bornes : c'est
  l'écart mesuré qui dépasse la règle.
- **23 et 24 juin :** les quatre cotations sont présentes en lecture
  directe. Le journal natif montre que le premier refus précède la
  disponibilité des ticks EUR/USD et que le second précède celle des
  ticks GBP/USD. C'est cohérent avec une initialisation progressive du
  banc sur les premières requêtes ; ce n'est pas un manque de ticks dans
  l'archive. Le résidu donne `skip` sur les deux dates.

## Périmètre et portée

**444 lectures** : 33 journées à auditer et 4 témoins, deux paires, deux
bornes, trois requêtes (fenêtre originale, consultation élargie de
diagnostic `COPY_TICKS_INFO`, et la même en `COPY_TICKS_ALL`). Les 148
lectures de la fenêtre originale ont répondu sans erreur ; elles
reproduisent exactement les cotations ou absences de l'export initial.
Le choix du tick dans la fenêtre est identique dans les trois lectures.
12 fichiers mensuels de cache sur 14 sont identiques au manifeste du
Testeur ; l'égalité invoquée est celle des cotations auditées, pas celle
de tous les fichiers.

Cela ne prouve pas qu'aucun autre flux ne possède de cotations plus
fréquentes, ni que l'archive est une trace certifiée de ce qu'aurait reçu
un client en direct. Cela établit qu'en relisant **cette archive OANDA**
sans modifier les seuils, on passerait de **40 à 42 signaux évaluables
sur 73**, toujours **31 gardés**. Ce rapprochement ne remplace pas le
[résultat natif](2026-12-23-tokyo-nikkei-residu-mt5-six-mois.md).

Prochaine vérification : sur les observations futures, journaliser le
symbole, la borne et l'âge ou l'écart, ainsi que l'état du flux au
démarrage. Ne pas élargir les seuils sur ces données déjà étudiées.
Aucun EA, ordre, paramètre ou changement du démo et des **2 % partagés**.
L'observation programmée du 24 décembre reste séparée et inchangée.

Preuves locales : `tokyo-nikkei-couverture-audit-SHb144vd/audit-icd_4kc3`
(`archive-probes.jsonl`, `audit-summary.json`, `audit-bounds.csv`,
`audit-missing.csv`, `audit-unsynced.csv`, `audit-decisions.csv`, empreintes).
