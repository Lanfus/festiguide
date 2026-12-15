"""Unité des prix : une journée, un pass ou une seule place. Sert au tri, au comparateur et au calculateur de budget.

Tout est lu dans price_label et dans le tableau des prix de la fiche. Ce qui n'y est pas écrit reste inconnu : aucune
unité n'est devinée. Seule opération faite : pass divisé par son nombre de jours, toujours affiché comme « calculé »."""
import re

JOUR = r"\b(jour|journee|soir|soiree|nuit|dimanche|lundi|mardi|mercredi|jeudi|vendredi|samedi|days?)\b"
PLACE = r"\b(concert|spectacle|place|defile|creation)\b"
BILLET = r"(billets?|tickets?|pass|forfait|combi|week-?end|jour|journee|soiree|super early|\d jours?|lundi|mardi|mercredi|jeudi|vendredi|samedi|dimanche)\b"
REDUIT = r"reduit|etudiant|jeune|enfant|kids|teens|campus|voisin|\bans\b|solidaire|accompagn|rookie|generation|psh|pmr|culture|ardennais|riverain|spadois|duo\b|trio\b|friends|\bfan\b|prix d.amis|\bado\b|doux|groupe|\boffre\b|noel|pack"
AUTRE = r"camping|vip|after|\blolla\+|club|platinium|glamping|parking|frais|indicatif|backyard|royal|superpass|black pass|hors les murs|sur place|le jour meme|a venir|bientot"
EPUISE = r"epuis|complet|sold ?out|non disponible|indisponible|plus de place"


def montant(b, val):
    """(montant, « dès ») du début d'une valeur : « 94 à 99 € selon la date » → (94.0, True). None si ce n'est pas un montant."""
    m = re.match(r"(des |a partir de |de )?(\d+(?:[.,]\d+)?)(?: ?€)?( a \d+(?:[.,]\d+)?)? ?€?", b.norm(val).replace("\u202f", " ").replace("\u00a0", " "))
    if not m or "€" not in val:
        return None
    return float(m[2].replace(",", ".")), bool(m[1] or m[3])


def est_reduit(b, t):
    """Vrai si le libellé est celui d'un tarif réduit. « adulte (16 ans et +) » est un plein tarif."""
    return bool(re.search(REDUIT, re.sub(r"adultes?( \([^)]*\)| \d+-\d+ ans)?", "", b.norm(t))))


def nb_jours(b, lab):
    """Nombre de jours couverts par un billet, d'après son libellé. None si le libellé ne le dit pas."""
    n = b.norm(lab)
    m = re.search(r"\b(\d+) (?:jours?|nuits?|soirs?|soirees?)\b", n)
    if m:
        return int(m[1])
    if re.search(r"\b(pass|forfait|combi\w*|week-?end|abonnement)\b", n) and not re.search(r"par jour|/ jour", n):
        return None
    return 1 if re.search(JOUR, n) else None


def formules(b, f):
    """[(jours, prix, « dès »)] : le billet plein tarif le moins cher pour chaque durée, encore en vente, de la même année
    que le prix affiché. Ni tarif réduit, ni VIP, ni camping compris."""
    if f.get("type") in ("concert", "saison", "classique") or b.is_free(f):
        return []
    an, out, vus = b.tarif_annee(f), {}, {}
    for lab, val in f.get("prices") or []:
        n = b.norm(lab)
        ans = re.findall(r"20\d\d", lab)
        if est_reduit(b, lab) or re.search(f"{AUTRE}|{EPUISE}", n) or re.search(EPUISE, re.split(r"[(;,]", b.norm(val), maxsplit=1)[-1] if "reduit" not in b.norm(val) else "") \
                or re.search(PLACE, n) or (an and ans and an not in ans):
            continue
        if not re.match(BILLET, n):
            continue
        j, m = nb_jours(b, lab), montant(b, val)
        if j is None and re.search(r"week-?end", n) and "+" not in n and (b.duree(f) or 9) <= 3:
            j = b.duree(f)
        if j and m:
            vus.setdefault(j, set()).add(m[0])
            if j not in out or m[0] < out[j][0]:
                out[j] = m
    u, j = unite(b, f)  # le prix affiché en grand fait foi pour sa durée
    seg = b.norm(b.segment_prix(f))
    if u in ("jour", "pass") and j and not reduit(b, f) and not re.search(EPUISE, seg):
        vus.setdefault(j, set()).add(float(f["price_from"]))
        out[j] = (float(f["price_from"]), seg.startswith("des ") if j not in out or out[j][0] != f["price_from"] else out[j][1])
    # « dès » aussi quand plusieurs prix existent pour la même durée (le dimanche moins cher que le samedi, par exemple)
    return [(j, out[j][0], out[j][1] or len(vus[j]) > 1) for j in sorted(out)]


def reduit(b, f):
    """Vrai si le prix le plus bas de la fiche est un tarif réduit."""
    return est_reduit(b, b.segment_prix(f)) or any(
        est_reduit(b, lab) and (montant(b, val) or (None,))[0] == float(f["price_from"]) for lab, val in f.get("prices") or [])


def unite(b, f):
    """« libre », « jour », « pass », « sejour », « place » (un seul concert), ou None si la fiche ne le dit pas ; et le nombre de jours."""
    if b.prix_num(f) is None:
        return None, None
    if b.is_free(f):
        return "libre", 1
    if f.get("type") == "concert":
        return "place", None
    x, textes = float(f["price_from"]), [b.segment_prix(f)]
    textes += [lab for lab, val in f.get("prices") or [] if (montant(b, val) or (None,))[0] == x]
    for t in textes:
        n = b.norm(t)
        if "sejour" in n:
            return "sejour", None
        if re.search(r"\bentree du parc\b", n):
            return "jour", 1
        if re.search(r"week-?end", n) and f.get("iso"):
            return "pass", b.duree(f)
        j = nb_jours(b, t)
        if j and j > 1:
            return "pass", j
        if re.search(PLACE, n) and not re.search(r"\b1 (jour|soir)\b", n):
            return "place", None
        if j == 1:
            return "jour", 1
    return None, None


def par_jour(b, f):
    """(prix d'une journée, calculé ?) : billet 1 jour relevé, sinon pass divisé par ses jours. None quand ça n'a pas de sens
    (place pour un seul concert, séjour avec hébergement) ou quand l'unité est inconnue."""
    u, j = unite(b, f)
    if b.prix_num(f) is None:
        return None
    if u == "libre":
        return 0, False
    un = [p for n, p, _ in formules(b, f) if n == 1]
    if u == "jour":
        return (un[0] if un and reduit(b, f) else b.prix_num(f)), False
    if un and u != "place":
        return un[0], False
    if u == "pass" and j:
        return round(b.prix_num(f) / j, 2), True
    return None
