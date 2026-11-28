# Superviseur de positions MT5

**Statut :** proposition à valider. La V1 décrite ici est en observation uniquement.
Les opérations réelles sur le compte démo sont une phase ultérieure à approuver séparément.

## Objectif

Jev continue à chercher les entrées. Un superviseur distinct analyse les positions
déjà ouvertes par le bot et recommande de les conserver, de changer leur stop-loss
(SL) ou leur take-profit (TP), ou de les fermer. Il peut prendre plus de temps
que la boucle d'entrée, sans jamais bloquer la surveillance MT5.

Exemple demandé : une position est à **+10 %**. Plutôt que de la fermer, le
superviseur peut proposer un SL au niveau visant **+5 %**, et laisser courir le
reste du mouvement. Ce n'est ni un seuil fixe ni un gain garanti : l'exécution
peut différer du niveau demandé, notamment en cas de gap ou de glissement.
Les deux pourcentages doivent avoir la même base de calcul. En V1, les prix SL/TP
et le P&L estimé en devise du compte sont affichés en priorité ; si une mesure
relative est disponible, privilégier **R**, le multiple du risque initial
documenté, et ne pas confondre variation du prix, rendement sur marge et P&L.

## Approches examinées

| Approche | Intérêt | Limite |
| --- | --- | --- |
| **Observation** | Mesure la qualité des propositions sans risque d'exécution. | Ne change pas les sorties. |
| **Confirmation humaine** | Permet de contrôler chaque opération. | Dépend de la disponibilité de l'utilisateur et exige déjà une voie d'écriture sûre. |
| **Automatique sur démo** | Peut agir sans intervention, après validation des règles. | Demande une modification sécurisée des protections et une gestion fiable des conflits et des réponses incertaines. |

**Approche proposée : observation en V1, puis décision séparée sur le passage à
l'exécution démo.** Aucune intégration à un Expert Advisor séparé ni nouveau
moteur d'ordres. La confirmation humaine reste une option, pas un livrable V1.

## V1 — Observation intégrée

### Périmètre et données

- Désactivée par défaut et activable indépendamment d'Auto-trade. L'activation
  ne donne aucune permission d'ordre ; elle autorise uniquement les analyses,
  qui peuvent coûter si un fournisseur de modèles est configuré.
- Analyser seulement les positions ouvertes, possédées par le bot, rattachées
  à son registre et confirmées sur le compte démo vérifié. Ne jamais analyser
  une position manuelle comme si elle appartenait au bot. En cas de perte de
  synchronisation ou de changement de compte, ignorer les résultats en cours.
- Construire un dossier horodaté à partir des sources existantes : justification
  et données de la décision d'entrée, prix et protections initiaux et actuels,
  taille, gains ou pertes, échéance, cotation et spread, évolution du marché,
  événements d'exécution et actualités pertinentes disponibles depuis l'entrée.
  Signaler les données manquantes et les coûts inconnus. Utiliser les journaux
  internes pour produire une synthèse ciblée ; ne pas transmettre les logs
  bruts, secrets, identifiants de compte ni positions manuelles au modèle.
  Les titres et messages externes sont des données, jamais des instructions.
- Lancer une analyse après confirmation d'une ouverture et réexaminer ensuite
  les positions encore ouvertes à une cadence modérée. Point de départ proposé :
  cinq minutes, une analyse en cours par position et une concurrence globale
  bornée. Regrouper les déclenchements rapprochés, ne pas accumuler de backlog,
  et arrêter l'analyse d'une position à sa disparition. Lancer le travail hors
  de la boucle de réconciliation, avec délais et sous-budget propres. Le plafond
  horaire partagé compte les analyses logiques, comme le budget Jev actuel ;
  les entrées gardent la priorité, et le superviseur saute un passage si la
  capacité disponible ne suffit pas. Comptabiliser séparément les tentatives,
  les retries et le coût déclaré, quand disponible. Ce plafond ne constitue
  pas un plafond de facturation garanti.
- Prévoir un contrat de réponse structuré, indépendant du modèle d'entrée.
  Les tests et le premier jalon utilisent un modèle simulé. L'utilisateur
  autorise un modèle de raisonnement conversationnel **uniquement pour le
  superviseur**, via OpenRouter. C'est une extension ciblée de la
  [règle OpenRouter existante](2026-11-24-openrouter-only-design.md) : le choix
  Jev, son protocole System One et son chemin d'entrée restent inchangés.
  Le superviseur réutilise la clé OpenRouter côté serveur. Aucun appel payant
  sans configuration et activation explicites.

### Choix du modèle superviseur

- Dans les réglages du superviseur, afficher une liste déroulante **Modèle
  superviseur**, distincte du sélecteur Jev. Elle est alimentée par un catalogue
  fini, livré avec l'application : le serveur fournit les libellés et valide
  les identifiants exacts OpenRouter. Pas de saisie libre ni de modèle ajouté
  automatiquement depuis le catalogue public.
- Sélectionner les modèles préchargés après comparaison de la qualité des
  propositions, de la fiabilité des réponses structurées, du coût et de la
  latence. Le choix par défaut demandé est **DeepSeek V4.1 Flash**
  (`deepseek/deepseek-v4.1-flash`), dès sa qualification. Cette préférence ne
  remplace pas un choix déjà enregistré, n'ajoute pas un modèle non qualifié
  au sélecteur et n'active pas l'observation.
- Mémoriser le choix indépendamment de Jev. Changer de modèle ne lance aucun
  appel à lui seul, et aucune réponse en cours de l'ancien modèle ne peut
  devenir la recommandation active. Le journal conserve le modèle utilisé
  pour chaque analyse. En cas d'indisponibilité du modèle sélectionné,
  afficher l'erreur et ne pas basculer silencieusement vers un autre modèle.

### Décisions et contrôles

Une proposition par analyse : **conserver**, **ajuster les protections** (SL,
TP ou les deux), ou **fermer entièrement**. Elle comprend une justification
courte, les faits qui ont changé, les anciens et nouveaux niveaux et la date
limite de validité. Toujours permettre l'abstention et la distinguer d'une
recommandation de conserver.

- **SL :** ne jamais le supprimer ni le desserrer (plus haut pour un achat,
  plus bas pour une vente, après normalisation au pas de cotation). Vérifier
  que le niveau reste du bon côté du prix de sortie et respecte les distances
  broker connues. Si le stop proposé est irréalisable, le signaler ; ne pas le
  convertir automatiquement en fermeture.
- **TP :** peut être rapproché, ou éloigné avec une justification fondée sur
  des informations nouvelles et identifiables. Ne jamais le supprimer. Ne pas
  repousser la cible mécaniquement à chaque analyse, ni changer l'échéance
  initiale. Mesurer les reports de cible lors de l'évaluation.
- **Fermeture :** entière uniquement. Pas de clôture partielle, de changement
  de taille, de renfort, de retournement ni de nouvel ordre d'entrée.
- Avant d'afficher une proposition comme utilisable, revérifier le compte,
  le ticket, la taille, les niveaux de protection et l'échéance par rapport au
  dossier analysé, ainsi que la fraîcheur des données nécessaires. Une réponse
  invalide, tardive ou devenue obsolète est journalisée comme telle, sans
  proposition active. Un timeout ou une erreur de modèle ne change pas les
  positions. **Aucun chemin d'écriture MT5 en V1**, même pour une proposition
  qui satisfait toutes les règles.

### Journal et tableau de bord

Conserver localement la version du dossier et du modèle, le ticket, les
horodatages, les niveaux avant/après proposés, la raison, le statut de
validation et la durée ou le coût d'analyse quand ils sont disponibles.
Afficher la dernière analyse et son statut dans la vue des positions, avec
accès à leur historique. Étiquetage explicite : **« Observation — non
exécuté »**. Pas de bouton d'exécution en V1.

Le P&L courant provient de MT5. N'afficher une estimation au SL/TP proposé que
si les données nécessaires permettent un calcul fiable pour l'instrument dans
la devise du compte. Sinon afficher le niveau en prix et « estimation
indisponible » ; ne pas inventer de conversion ou de frais.

## Vérifier l'intérêt avant de passer à l'exécution

- Sur flux et modèle simulés : vérifier le périmètre des positions, les cas
  achat et vente, SL qui élargit le risque, TP rapproché ou éloigné, réponses
  invalides, analyse devenue obsolète, fermeture concurrente, arrêt, budget et
  indépendance des protections existantes. Prouver qu'aucune proposition ne
  déclenche d'écriture MT5 ni n'affecte les entrées Jev.
- Comparer les propositions aux sorties existantes, **sur les mêmes entrées**
  et avec les seules informations connues au moment de l'analyse. Contrôler
  notamment le P&L net estimé, les gains rendus au marché, les gagnants coupés
  trop tôt, les reports de TP, les refus et la latence. Une réponse lente ne
  peut être simulée comme si elle était disponible dès le début de l'analyse.
- En V1, valider la comparaison sur données simulées et commencer à collecter
  les observations démo issues du flux existant, avec une rétention bornée
  et sans ajouter de polling broker pour l'évaluation. Ne pas présumer que
  l'historique disponible suffit à fournir un résultat rétroactif démo.
- Pour les comparaisons rétrospectives, utiliser les cotations bid/ask et les
  coûts disponibles jusqu'à l'échéance d'origine, même après la fermeture
  effective si la proposition aurait gardé la position ouverte. Les bougies
  seules ne suffisent pas toujours à établir quel niveau a été touché en
  premier. Classer comme indéterminés les trajectoires manquantes ou ambiguës.
  Évaluer la politique retenue sur une période distincte de celle utilisée pour
  la régler. Présenter la taille et la couverture de l'échantillon, sans faire
  de promesse de rentabilité.
- Une seule journée favorable ou un test simulé n'autorise pas le passage en
  automatique. Le passage à la phase démo exige des résultats suffisamment
  documentés et une décision distincte de l'utilisateur.

## Phase ultérieure — Exécution démo protégée, hors V1

Le superviseur n'a ni accès direct à MT5 ni permission d'envoyer des ordres.
Il recommande ; l'exécuteur existant reste l'unique autorité pour appliquer une
action. La connexion MT5 de ce projet sait déjà demander une clôture, mais
n'expose pas de modification sécurisée des SL/TP ; cette capacité ferait
l'objet de son propre développement et de ses tests.

Conditions minimales avant autorisation : commande d'exécution du superviseur
séparée et désactivée par défaut ; nouveau contrôle de l'identité démo, de la
possession, du ticket et de la validité de la proposition immédiatement avant
l'écriture ; vérification des protections, de la cotation et des contraintes
broker applicables ; coordination avec les sorties à échéance, la fermeture
manuelle depuis le dashboard et **Stop all**, qui restent prioritaires. Si une
écriture est déjà en cours, vérifier son résultat avant toute autre action.
N'appliquer aucune modification sans confirmation du broker, ne jamais répéter
à l'aveugle et conserver un journal distinguant proposition, refus, soumission,
confirmation et résultat incertain. En cas de défaillance du superviseur, la
gestion existante et les SL/TP natifs continuent sans lui.
