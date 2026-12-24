// Extension de la table des feries du Cabinet au-dela du paquet de recherche
// publie (mql5/releases/TokyoNikkei-v0.1-filtre-dollar/JapanHolidays.mqh, qui
// s'arrete en 2026). Ce fichier separe garde l'artefact publie intact.
// Source : Cabinet Office, liste 2027 (Reiwa 9), jour de remplacement du
// 22 mars 2027 (le 21 mars tombe un dimanche) compris. Verifie le 24/12/2026.
// A ETENDRE AVANT LE 31/12/2027 : la liste 2028 est publiee en fevrier 2027,
// et TokyoAnchors refuse d'ouvrir hors couverture.
const int cabinet_holidays_2027[]={20270101,20270111,20270211,20270223,20270321,20270322,
                                   20270429,20270503,20270504,20270505,20270719,20270811,
                                   20270920,20270923,20271011,20271103,20271123};
