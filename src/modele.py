"""Modèle de données de FestiGuide : sépare ce qui est permanent (le festival) de ce qui change (l'édition,
les passages d'artistes, les offres de billets). Voir docs/DATABASE_SCHEMA.md.

Tout est calculé à partir de festivals.json et de ses compléments : rien n'est écrit, rien n'est deviné.
Une information absente vaut None et un statut la décrit ; elle n'est jamais remplacée par une valeur supposée.
"""
import datetime
import re
import unicodedata

MOIS = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre", "novembre", "décembre"]
JOURS = ["lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche"]


def norm(s):
    s = unicodedata.normalize("NFD", str(s or ""))
    return "".join(c for c in s if unicodedata.category(c) != "Mn").lower()


_MN = [norm(m) for m in MOIS]


# ---------- éditions ----------

def annee_edition(f):
    """Année de l'édition présentée par la fiche : celle des dates confirmées, sinon celle écrite dans `dates`, sinon None."""
    if f.get("iso"):
        return f["iso"][0][:4]
    m = re.search(r"\b(20\d\d)\b", f.get("dates") or "")
    return m[1] if m else None


def annee_lineup(f):
    """Année de la programmation connue, d'après `lineup_edition` puis `last_label`. None si elle n'est pas écrite."""
    if not f.get("lineup"):
        return None
    m = re.search(r"\b(20\d\d)\b", f.get("lineup_edition") or "") or re.search(r"\b(20\d\d)\b", f.get("last_label") or "")
    return m[1] if m else None


def statut_lineup(f):
    """annoncee : programmation de l'édition présentée. passee : édition antérieure. a_verifier : année inconnue. non_publiee."""
    if not f.get("lineup"):
        return "non_publiee"
    al, ae = annee_lineup(f), annee_edition(f)
    if not al:
        return "a_verifier"
    if ae and al == ae:
        return "annoncee"
    if not ae and int(al) > datetime.date.today().year:
        return "annoncee"
    return "passee"


def statut_dates(f, jour=None):
    jour = jour or datetime.date.today().isoformat()
    if f.get("iso"):
        return "expiree" if f["iso"][1] < jour else "confirmee"
    return "a_confirmer"


# ---------- passages ----------

def decoupe_artiste(a):
    """« Orelsan (dimanche 29 août) » → (« Orelsan », « dimanche 29 août »)."""
    m = re.match(r"^(.+?) \(([^()]+)\)$", a)
    return (m[1].strip(), m[2].strip()) if m else (a.strip(), None)


def jour_iso(detail, iso):
    """Date exacte d'un passage quand le texte la donne et qu'elle tombe dans l'édition ; sinon None."""
    if not detail or not iso:
        return None
    t, a, b = norm(detail), datetime.date.fromisoformat(iso[0]), datetime.date.fromisoformat(iso[1])
    mois = "|".join(_MN)
    m = re.search(rf"\b(\d{{1,2}})(?:er)? ({mois})\b", t)
    if m:
        j, mo = int(m[1]), _MN.index(m[2]) + 1
    else:
        m = re.match(r"(\d{1,2})/(\d{1,2})\b", t)
        if m:
            j, mo = int(m[1]), int(m[2])
        else:
            m = re.match(rf"(?:{'|'.join(JOURS)}) (\d{{1,2}})(?:er)?\b", t)
            jours = [a + datetime.timedelta(n) for n in range((b - a).days + 1)]
            if m:
                ok = [d for d in jours if d.day == int(m[1])]
            else:
                m = re.match(rf"({'|'.join(JOURS)})\b", t)
                ok = [d for d in jours if m and d.weekday() == JOURS.index(m[1])]
            return ok[0].isoformat() if len(ok) == 1 else None
    for an in {a.year, b.year}:
        try:
            d = datetime.date(an, mo, j)
        except ValueError:
            continue
        if a <= d <= b:
            return d.isoformat()
    return None


# ---------- offres ----------

def statut_offre(label, valeur):
    """Ce que dit le texte relevé, rien de plus. « a_verifier » : le relevé ne dit pas si l'offre est encore en vente."""
    t = norm(f"{label} {valeur}")
    if re.search(r"\bepuis|\bsold ?out|\bcomplet(?:e|s|es)?\b", t):
        return "epuise"
    if re.search(r"bientot|pas encore en vente|a venir|mise en vente", t):
        return "bientot"
    if re.search(r"non (?:publi|communiqu|annonc)", t):
        return "non_annonce"
    return "a_verifier"


def type_offre(label):
    t = norm(label)
    for cle, motif in (("parking", r"parking"), ("camping", r"camping|tente|glamping|van\b|camping-car"),
                       ("enfant", r"enfant|\bans\b(?=.*moins)|moins de \d+ ans|\d+ ?(?:a|-) ?\d+ ans"),
                       ("vip", r"\bvip\b|premium|\bor\b|comfort|privilege"),
                       ("reduit", r"reduit|etudiant|pass culture|pmr|demandeur"),
                       ("pass", r"pass|combi|week-?end|[2-9] jours|abonnement|integral"), ("jour", r"jour|soir|billet|concert")):
        if re.search(motif, t):
            return cle
    return "autre"


# ---------- services ----------

# Phrases de sur_place.json dont le sens ne se lit pas dans les premiers mots. Relues une à une le 15/12/2026.
CAMPING_CAS = {"astropolis": "non", "aluna-festival": "partenaire", "panoramas-festival": "partenaire",
               "rendez-vous-de-l-erdre": "partenaire", "decibulles": "pmr", "snowboxx": "non",
               "festival-django-reinhardt": "partenaire", "festival-du-chant-de-marin": "non", "main-square-festival": "partenaire"}


def camping(f, sp):
    """oui : le festival a son camping. partenaire : camping extérieur cité par le festival. pmr : réservé aux PMR.
    non : le festival dit qu'il n'y en a pas. None : on ne sait pas (jamais présenté comme « non »)."""
    if f["slug"] in CAMPING_CAS:
        return CAMPING_CAS[f["slug"]]
    t = norm((sp.get("camping") or [""])[0])
    if t:
        return "non" if re.match(r"pas de camping|il n'y a pas|le festival n'a pas", t) else "oui"
    return "oui" if any(type_offre(a) == "camping" for a, _ in (f.get("prices") or [])) else None


# ---------- qualité ----------

CRITERES = [
    ("dates", "Dates confirmées", lambda f, s: bool(f.get("iso"))),
    ("lieu", "Lieu précis", lambda f, s: bool(f.get("venue"))),
    ("prix", "Prix relevé", lambda f, s: f.get("price_from") is not None or norm(f.get("price_label")).startswith(("gratuit", "entree libre"))),
    ("programmation", "Programmation de l'édition", lambda f, s: statut_lineup(f) == "annoncee"),
    ("acces", "Accès", lambda f, s: bool(f.get("access"))),
    ("services", "Services sur place", lambda f, s: sum(1 for v in s.values() if isinstance(v, list)) >= 2),
    ("officiel", "Site officiel", lambda f, s: str(f.get("official") or "").startswith("http")),
    ("sources", "Deux sources ou plus", lambda f, s: len(f.get("sources") or []) >= 2),
]


def completude(f, sp):
    """Part des critères remplis (0 à 100) et liste de ce qui manque."""
    manque = [lab for _, lab, test in CRITERES if not test(f, sp)]
    return round(100 * (len(CRITERES) - len(manque)) / len(CRITERES)), manque


# ---------- construction ----------

def type_source(url, officiel):
    h = re.sub(r"^https?://(www\.)?", "", url or "").split("/")[0].lower()
    ho = re.sub(r"^https?://(www\.)?", "", officiel or "").split("/")[0].lower()
    if ho and (h == ho or h.endswith("." + ho) or ho.endswith("." + h)):
        return "officiel"
    if re.search(r"ticketmaster|weezevent|shotgun|fnacspectacles|seetickets|dice\.fm|paylogic|festicket|billet", h):
        return "billetterie"
    if re.search(r"tourism|visit|jetaime|office|\.gouv\.fr|ville|mairie|agglo|region|departement", h):
        return "institution"
    if re.search(r"instagram|facebook|tiktok|youtube|x\.com|twitter", h):
        return "reseau_social"
    if "musicfestivalwizard" in h:
        return "agregateur"
    return "media_ou_autre"


def construire(fests, sur_place, affiches, depts):
    """Tables du modèle (listes de dictionnaires reliés par identifiants)."""
    t = {k: [] for k in ("festivals", "editions", "venues", "artists", "performances", "ticket_offers", "practical_info", "sources", "images")}
    artistes = {}
    for f in fests:
        s, sp = f["slug"], sur_place.get(f["slug"], {})
        an = annee_edition(f)
        eid, vid = f"{s}:{an or 'prochaine'}", f"{s}:lieu"
        score, manque = completude(f, sp)
        t["festivals"].append({"id": s, "nom": f["name"], "type": f.get("type"), "genres": f.get("genres") or [], "presentation": f.get("about"),
                               "site_officiel": f.get("official"), "mois_habituels": f.get("mois") or []})
        t["venues"].append({"id": vid, "nom": f.get("venue"), "ville": f.get("city"), "departement": depts.get(s), "region": f.get("region"),
                            "pays": f.get("country"), "geo": f.get("geo"), "precision_geo": "commune" if f.get("geo") else None})
        t["editions"].append({"id": eid, "festival": s, "lieu": vid, "annee": an, "debut": (f.get("iso") or [None])[0], "fin": (f.get("iso") or [None, None])[1],
                              "dates_texte": f.get("dates"), "statut_dates": statut_dates(f), "statut_programmation": statut_lineup(f),
                              "note_statut": f.get("status_note"), "frequentation": f.get("visiteurs"), "completude": score, "manque": manque})
        al = annee_lineup(f)
        ed_l = f"{s}:{al}" if al else f"{s}:inconnue"
        if f.get("lineup") and ed_l != eid:  # édition antérieure, gardée comme historique
            t["editions"].append({"id": ed_l, "festival": s, "lieu": vid, "annee": al, "debut": None, "fin": None, "dates_texte": f.get("last_dates"),
                                  "statut_dates": "passee" if al else "a_verifier", "statut_programmation": "passee" if al else "a_verifier",
                                  "note_statut": f.get("last_label"), "frequentation": None, "completude": None, "manque": []})
        st = statut_lineup(f)
        for a in f.get("lineup") or []:
            nom, detail = decoupe_artiste(a)
            aid = re.sub(r"[^a-z0-9]+", "-", norm(nom)).strip("-")
            artistes.setdefault(aid, nom)
            t["performances"].append({"edition": ed_l, "artiste": aid, "detail": detail, "statut": st,
                                      "jour": jour_iso(detail, f.get("iso")) if st == "annoncee" else None})
        for lab, val in f.get("prices") or []:
            m = re.search(r"\b(20\d\d)\b", lab + " " + val)
            t["ticket_offers"].append({"edition": f"{s}:{m[1]}" if m else None, "festival": s, "libelle": lab, "valeur": val, "type": type_offre(lab),
                                       "statut": statut_offre(lab, val), "note": f.get("prices_note")})
        for k, v in sp.items():
            if isinstance(v, list):
                t["practical_info"].append({"festival": s, "categorie": k, "texte": v[0], "source": v[1], "edition": sp.get("edition"), "verifie_le": sp.get("releve")})
        for lab, url in f.get("sources") or []:
            t["sources"].append({"festival": s, "titre": lab, "url": url, "type": type_source(url, f.get("official"))})
        if s in affiches:
            im = affiches[s]
            t["images"].append({"festival": s, "fichier": f"affiches/{s}.webp", "largeur": im.get("w"), "hauteur": im.get("h"), "source": im.get("source"),
                                "edition": im.get("edition"), "auteur": im.get("auteur"), "licence": im.get("licence")})
    t["artists"] = [{"id": k, "nom": v} for k, v in sorted(artistes.items())]
    return t
