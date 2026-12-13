"""Modèle de référence du Combo approximatif Gold Beaver.

Miroir testable en Python des règles CONFIRMÉES portées dans l'expert MQL5
(`MQL5/Experts/OpenCode/Beaver962963/`). Sert de fixture aux tests et au
comparateur d'écarts (Task 5). Chaque fonction documente la règle et ses
sources ; les écarts (règles non identifiables) sont dans la spec.

Aucune exception codée en dur : ce modèle est une approximation assumée.
"""

MAGIC_909 = 909
UBS_MAGICS = (987, 988, 989)
HOGGY_MAGICS = (945, 946, 947, 948, 949, 950, 951, 952, 953, 959)

# Décalage intérieur (centimes) du niveau UBS sous l'extrême opposé des 96 M15.
UBS_OFFSET = {987: 200, 988: 100, 989: 100}
# Bracket UBS : SL/TP (centimes) depuis le niveau.
UBS_SL, UBS_TP = 300, 1000


# ---------------------------------------------------------------- Task 1 : marge

def lot_natif(balance):
    """Lot natif = solde réalisé × 0,0000116, au centième (BRANCHES.md)."""
    return round(balance * 0.0000116, 2)


def admit(res_buy, res_sell, side, need, free):
    """Budget d'admission : max(résa achat, résa vente + besoin) ≤ marge libre.

    `side` : +1 achat, -1 vente. Règle confirmée (COMBO_RECHERCHE_ETAT.md).
    """
    rb = res_buy + (need if side == 1 else 0.0)
    rs = res_sell + (need if side == -1 else 0.0)
    return max(rb, rs) <= free


def admission_order(requests):
    """Priorité entre requêtes simultanées : ordre des magics croissants.

    Approximation assumée : la priorité native n'est pas identifiée.
    """
    return sorted(requests, key=lambda r: r['magic'])


def sweep(pendings, free, threshold=0.95):
    """Retrait 95 % : tant qu'un côté dépasse `threshold × marge libre`, retirer
    le ticket au prix d'entrée demandé le plus haut (égalité → plus grand ticket).

    Utilise une copie de travail ; renvoie la liste des tickets retirés dans
    l'ordre (LOGIQUE_DECISION.md).
    """
    live = [dict(p) for p in pendings]
    removed = []
    for _ in range(10000):
        worst = None
        for side in (1, -1):
            res = sum(p['margin'] for p in live if p['side'] == side)
            if res < threshold * free:
                continue
            for p in live:
                if p['side'] != side:
                    continue
                if (worst is None or p['price'] > worst['price']
                        or (p['price'] == worst['price'] and p['ticket'] > worst['ticket'])):
                    worst = p
        if worst is None:
            break
        live.remove(worst)
        removed.append(worst)
    return removed


# ---------------------------------------------------------------- Task 2 : UBS

def ubs_level(highs, lows, side, offset):
    """Niveau d'un stop 3/10 : extrême opposé des 96 M15 terminées, décalé vers
    l'intérieur de `offset` centimes. Achat -> plus haut - offset ; vente ->
    plus bas + offset (spec §987/988/989)."""
    hs, ls = highs[-96:], lows[-96:]
    off = offset / 100.0
    if side == 1:
        return max(hs) - off
    return min(ls) + off


def ubs_trail(side, peak, dist):
    """Stop candidat de suivi : `dist` dollars derrière l'extrême favorable.

    989 : dist = 0,80 $. 987/988 : dist = proxy 1 % du range de la dernière
    séance (approximation assumée)."""
    return peak - side * dist


def ubs_market_close(side, price, cand):
    """Clôture marché si le stop candidat est déjà dépassé (989, 37/37 connus)."""
    return side * (price - cand) < 0


# ------------------------------------------------------------ Task 3 : Hoggy

# Bracket initial par magic (SL, TP) en centimes. Signatures confirmées
# (BRANCHES.md §famille pivot) ; les paires 950/953 et 951/959 partagent une
# signature. Mapping 946/948/951/959 partiellement déduit des exports natifs
# (voir ROBOT_COMBO_APPROX_RESULTATS.md) — écart documenté.
HOGGY_BRACKET = {
    945: (190, 1500),
    946: (200, 1400),
    947: (220, 1400),
    948: (220, 2100),
    949: (230, 1400),
    950: (180, 1600),
    951: (200, 1500),
    952: (210, 1300),
    953: (180, 1600),
    959: (200, 1500),
}


def hoggy_bracket(magic):
    """Bracket (SL, TP) en centimes de la signature du magic."""
    return HOGGY_BRACKET[magic]


def hoggy_level(pivots_c, exec_c, side, sl_c, band_c=675):
    """Niveau d'un stop pivot : on retient le pivot confirmé non cassé le plus
    proche du côté exécutable, rentré de `sl_c` vers l'intérieur (le SL retombe
    alors sur le pivot). Band de déclenchement ≤ `band_c` (≈ 6,75 $).

    `pivots_c` : extrêmes directionnels confirmés (sommets pour l'achat, creux
    pour la vente), en centimes. Approx. assumée (spec §945-953)."""
    best = None
    for p in pivots_c:
        lvl = p - side * sl_c
        if side * (lvl - exec_c) <= 0:      # le niveau doit rester devant l'exécutable
            continue
        if abs(lvl - exec_c) > band_c:
            continue
        if best is None or abs(lvl - exec_c) < abs(best - exec_c):
            best = lvl
    return best


# ---------------------------------------------------------------- Task 4 : 909

def init_909():
    """Micro-lot marché posé au démarrage (spec §909). Reproduit tel quel."""
    return dict(magic=909, side=1, lot=0.01, sl_c=108, tp_c=0)
