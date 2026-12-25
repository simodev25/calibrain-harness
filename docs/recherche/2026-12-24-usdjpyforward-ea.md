# USDJPYForward : EA de graphique attaché au démo

**État : attaché au profil `VigiePartage2` le 24/12/2026 à 15:33 (Paris), sur
accord explicite du propriétaire, avec le risque qualifié de 0,50 %.** Le
garde partagé v3 est **obligatoire** sur graphique. Aucun ordre n'a encore
été envoyé par cet EA : la première fenêtre Tokyo viendra.

## Mise en service (faite)

1. Compte vérifié : démo EUR hedging, **zéro position, zéro ordre**.
2. Binaire compilé en laboratoire isolé (0 erreur, 0 avertissement) et
   installé dans `MQL5/Experts/OpenCode/USDJPYForward/USDJPYForward.ex5`
   (empreinte `5a677f6a…`).
3. Graphique `USDJPY.pro` M15 ajouté au profil : le profil listait déjà
   `chart05.chr` dans `order.wnd`, le fichier manquait — il a été créé au
   format des autres graphiques (**CRLF**).
4. Paramètres : `InpRiskPercent=0.50`, `InpAllowChart=true`, `InpMagic=2026122401`,
   stop 20 pips, sortie 15 min.
5. Chargement confirmé au journal : `USDJPYFORWARD v1.01 … risque 0.50% …
   magic 2026122401` et `SBG_MODE configured shared=2.00% registry=SBG3 …
   symbol=USDJPY.pro … eligible=1 terminal=1 ea=1`.

Binaires et procédure de retour arrière :
`mql5/releases/USDJPYForward-v1.01-VigiePartage2/`.

**Effet de bord à connaître** : les trois Forward sont passés en « reprise
prudente » à cause des redémarrages du terminal pendant la séance de
New York du 24/12 — ils n'ouvrent **aucune nouvelle entrée aujourd'hui**,
par conception.

## Ce qui a été construit

`mql5/Experts/OpenCode/USDJPYForward/` : `USDJPYForward.mq5` (EA de
graphique), `TokyoRules.mqh` (fenêtres, signal, filtre dollar),
`JapanHolidays.mqh` **copié à l'identique** du paquet publié,
`JapanHolidays2027.mqh` (extension 2027, fichier séparé pour laisser
l'artefact publié intact), et `mql5/Presets/USDJPYForward.set`. Les fichiers
de recherche publiés ne sont pas modifiés.

Règles reprises sans changement : fenêtre 09:15 → 09:30 Tokyo, un ordre par
jour bancaire, confirmation USD/JPY + Nikkei de même sens, filtre dollar
(retard ≤ 5 s, écart EUR/GBP ≤ 2 s), entrée entre 09:30:01 et 09:30:05,
stop **20 pips** (du prix demandé), **aucun TP**, sortie **15 minutes**
après l'exécution, risque demandé **0,50 %**, lots arrondis vers le bas. Le
**garde partagé v3** plafonne la taille à la part du robot ; les sorties ne
dépendent jamais du garde.

## Corrections après relecture indépendante (24/12/2026)

| Défaut relevé | Correction |
|---|---|
| Le garde des 2 % pouvait être **désactivé** sur graphique, et le compte n'était pas vérifié | `GuardRequired()` : sur graphique le garde s'applique **toujours**, l'option ne peut le désactiver qu'en Testeur. `ChartAuthorised()` refuse l'initialisation hors compte **62644067 / OANDATMS-MT5 / démo / EUR / hedging**, hors magic `2026122401`, et hors paramètres qualifiés (stop 20, durée 15, risque ≤ 0,50 %, symboles de contrôle exacts) |
| La sortie à 15 min pouvait être **perdue** après un redémarrage, une confirmation tardive ou en présence d'une position tierce sur le symbole | La sortie ne dépend plus d'un minuteur en mémoire : `CloseDuePositions` relit les positions du robot (symbole **et** magic, compte hedging) et dérive l'échéance de l'heure d'exécution enregistrée par le courtier (`POSITION_TIME_MSC`). Chaque position est fermée **par son ticket** |
| Un redémarrage pouvait **rejouer la séance** | `DayAlreadyTraded()` interroge l'historique du compte (magic, symbole, `DEAL_ENTRY_IN`) au changement de jour et **juste avant l'envoi**. Historique illisible = refus. Un envoi incertain reste protégé par l'incertitude persistée du journal du garde |
| Le plafond de notionnel **mélangeait USD et EUR** | `NotionalCapLots()` exprime le plafond de 10× l'équité dans la **devise du compte** : conversion EUR/USD au taux **bid** (le plus défavorable), plafond nul = pas d'ordre |
| Le **calendrier s'arrêtait fin 2026** | Table 2027 ajoutée (Cabinet Office, jour de remplacement du 22 mars compris) et **borne de couverture** : au-delà du 31/12/2027, `TokyoAnchors` refuse d'ouvrir au lieu de supposer un jour férié |
| Un traitement lent pouvait **envoyer hors fenêtre** | Contrôle de fenêtre refait juste avant l'envoi ; abandon propre (`NK_OPEN_REFUSED fenetre depassee`) |
| La lecture EUR/USD du plafond **perturbait le filtre dollar** (un signal classé « manquant » passait à « désynchronisé ») | Le taux du jour est lu **au changement de jour**, et **pas du tout** en compte USD : la référence en USD redevient bit à bit identique (compteurs 33/17 comme le rapport publié). Un contrôle compare en plus les signaux **retenus** entre la référence et l'exécution sous garde |
| Déviation d'exécution **implicite** | `SetDeviationInPoints(20)`, valeur du banc de référence |
| Le banc ne verrouillait pas les invariants | `audit_guarded_run()` : appariement complet envois/entrées/sorties, compteurs, stop exactement à 20 pips, risque admis ≤ part, sortie soit temporisée (895–915 s) soit au stop. Testé sur données fabriquées |
| Traçabilité des données | `data-effective.sha256` archive les empreintes **effectives** ; `--strict-data` refuse toute substitution |

## Preuves

| Contrôle | Résultat |
|---|---|
| Règles partagées en C++ (fenêtres, fériés 2026 et 2027, 1–3 janvier, 31 décembre, hors couverture, signal, alignement, résidu) | **20 tests, tous verts** |
| Compilation en laboratoire isolé | **0 erreur, 0 avertissement** |
| **Parité annuelle**, garde désactivé, 24/12/2025 → 24/12/2026 | **62 entrées, deals identiques au rapport publié** ; compteurs **identiques** au rapport publié (observés 242, accordés 129, retenus 62, rejetés 17, manquants 33, désynchronisés 17) |
| **Fidélité du filtre dollar** entre la référence (USD) et l'exécution sous garde (EUR) | **mêmes signaux retenus** (contrôle automatique dans le banc) |
| Garde **activé**, allocation v3 à 4 robots (0,50 %), audit renforcé | **57 entrées admises sur 62 signaux retenus** (129 accordés), 5 refus, `errors=0`, aucune réconciliation requise, chaque stop à 20 pips, chaque risque admis sous la part |
| Suite du dépôt | **2 283 réussis, 10 ignorés** |

Relevé du 24/12/2026 (laboratoire isolé) : compilation **0 erreur, 0
avertissement** ; parité annuelle **62 entrées, deals identiques** avec les
**mêmes compteurs que le rapport publié** ; banc garde **57 entrées admises
sur 62 signaux retenus** (129 accordés), 5 refus, `errors=0`, aucune
réconciliation requise, aucune taille au-dessus de la demande de l'EA,
chaque stop à 20 pips, chaque risque admis sous la part de 0,50 % ; le
filtre dollar **retient les mêmes signaux** en référence et sous garde.

Le garde refuse 5 signaux sur 62 avec « aucun volume autorisé dans le budget
restant ». **L'hypothèse « 0,45 % admettrait les 62 signaux » n'a pas été
rejouée** et n'est donc pas retenue : le message de refus agrège plusieurs
conditions. Ce point reste ouvert.

Sous garde, en compte EUR, un signal d'abstention sur l'année change de
motif (« manquant » au lieu de « désynchronisé ») parce que le plafond de
notionnel doit lire EUR/USD. Le contrôle de fidélité vérifie que les
**signaux retenus** sont les mêmes que la référence : c'est le cas
(62 = 62). Aucun ordre n'est concerné.

## Limites

- La fenêtre annuelle est celle qui a servi à retenir le filtre dollar :
  la parité prouve la **fidélité de l'implémentation**, pas la rentabilité.
- Les ticks USD/JPY de **décembre 2026** ne peuvent pas être figés : c'est
  le mois en cours et le terminal continue de les alimenter. Le fichier
  exact du paquet n'est plus disponible ; la parité ci-dessus est donc un
  **essai exploratoire** (substitution signalée, empreintes effectives
  archivées). Un rejeu **strict** exigerait de retrouver le fichier figé, ou
  de figer les données avant de les rejouer.
- Les ticks du mois en cours ne sont pas la seule faiblesse de traçabilité :
  la couverture réellement jouée et les séries de conversion sont archivées
  via `data-effective.sha256` mais ne sont pas figées au sens du manifeste.
- Pas de mesure démo : aucun ordre n'a été envoyé par cet EA.
- Le garde plafonne à l'**admission** : il ne suit pas l'exposition après
  exécution, et une position sans stop fait refuser toutes les nouvelles
  entrées du compte (hérité, fail-closed).

## Retour arrière

1. **Vérifier que le robot est à plat** (aucune position USD/JPY au magic
   `2026122401`).
2. Arrêter le terminal.
3. Supprimer `MQL5/Profiles/Charts/VigiePartage2/chart05.chr`, ou restaurer
   le profil sauvegardé dans
   `.superpowers/sdd/2026-12-24-budget-partage-dynamique/avant-attache/VigiePartage2/`.
4. Redémarrer le terminal. La ligne USDJPYForward peut rester dans la liste
   du budget : sans EA, elle n'envoie aucun ordre.
5. **Avant le 31/12/2027** : étendre `JapanHolidays2027.mqh` avec la liste
   2028, sinon l'EA refuse d'ouvrir.

[Protocole](../superpowers/specs/2026-12-24-usdjpyforward-ea-design.md).
Preuves locales : `usdjpyforward-*` sous le dossier temporaire OpenCode
(compilation, rapports de parité et de garde, journaux, empreintes
attendues et effectives) et
`mql5/releases/USDJPYForward-v1.01-VigiePartage2/`.
