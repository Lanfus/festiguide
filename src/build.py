#!/usr/bin/env python3
"""Génère le site FestiGuide à partir de festivals.json."""
import hashlib, html, json, re, shutil, sys, unicodedata, urllib.parse
from collections import Counter
from pathlib import Path

sys.dont_write_bytecode = True
import modele as M
import plateforme as P
import tarifs as T

esc = lambda s: html.escape(str(s), quote=True)

ICONS = {
    "loupe": '<circle cx="10.5" cy="10.5" r="6.5"/><path d="M15.5 15.5 21 21"/>',
    "filtre": '<path d="M4 7h10M18 7h2M4 17h2M10 17h10"/><circle cx="16" cy="7" r="2"/><circle cx="8" cy="17" r="2"/>',
    "liste": '<path d="M4 6h16M4 12h16M4 18h16"/>',
    "cadre": '<path d="M4 9V4h5M15 4h5v5M20 15v5h-5M9 20H4v-5"/>',
    "comparer": '<rect x="3.5" y="4" width="7" height="16" rx="1.5"/><rect x="13.5" y="4" width="7" height="16" rx="1.5"/>',
    "pause": '<path d="M9 5v14M15 5v14"/>',
    "lecture": '<path d="M7 4.5v15l12-7.5z"/>',
    "pin": '<path d="M12 21s-7-6.2-7-11a7 7 0 0 1 14 0c0 4.8-7 11-7 11z"/><circle cx="12" cy="10" r="2.5"/>',
    "cal": '<rect x="3" y="5" width="18" height="16" rx="2"/><path d="M3 10h18M8 3v4M16 3v4"/>',
    "ticket": '<path d="M4 7h16v3a2 2 0 0 0 0 4v3H4v-3a2 2 0 0 0 0-4z"/>',
    "map": '<path d="M9 4 3 6v14l6-2 6 2 6-2V4l-6 2z"/><path d="M9 4v14M15 6v14"/>',
    "check": '<path d="M5 12.5l4.5 4.5L19 7.5"/>',
    "alert": '<path d="M12 4 2.5 20h19z"/><path d="M12 10v4.5M12 17.5v.01"/>',
    "share": '<path d="M12 15V4M8 8l4-4 4 4M5 13v6h14v-6"/>',
    "ext": '<path d="M9 6h9v9M18 6 6 18"/>',
    "heart": '<path d="M12 20s-7.5-4.6-7.5-10.2A4.3 4.3 0 0 1 12 7.2a4.3 4.3 0 0 1 7.5 2.6C19.5 15.4 12 20 12 20z"/>',
    "retour": '<path d="M19 12H5M11 6l-6 6 6 6"/>',
    "verre": '<path d="M7 4h10l-1.2 7.5a3.9 3.9 0 0 1-7.6 0z"/><path d="M12 15v5M8.5 20h7M7.6 8h8.8"/>',
    "couverts": '<path d="M7 3v7a2 2 0 0 0 2 2v9M11 3v7a2 2 0 0 1-2 2M9 3v6"/><path d="M17 21V3c-2 1.5-3 4-3 7 0 2 1 3 3 3"/>',
    "goutte": '<path d="M12 3.5s-6 6.6-6 10.8a6 6 0 0 0 12 0C18 10.1 12 3.5 12 3.5z"/><path d="M9.2 14.6a3 3 0 0 0 2.6 2.7"/>',
    "etoile": '<path d="M12 3.8l2.5 5.2 5.6.7-4.1 3.9 1 5.6-5-2.7-5 2.7 1-5.6-4.1-3.9 5.6-.7z"/>',
    "tente": '<path d="M2.5 20h19M4.5 20 12 7.5 19.5 20M12 7.5 10 4.5M12 7.5l2-3M12 12.5 9.5 20M12 12.5l2.5 7.5"/>',
    "parking": '<rect x="3.5" y="3.5" width="17" height="17" rx="3"/><path d="M10 17V7.5h3.2a2.7 2.7 0 0 1 0 5.4H10"/>',
    "pmr": '<circle cx="11" cy="4.5" r="1.6"/><path d="M11 7.5v6h5.5l2 5M11 10.5h4.5"/><path d="M8.5 10.3a5.3 5.3 0 1 0 6.6 7.3"/>',
    "cadenas": '<rect x="5" y="10.5" width="14" height="10" rx="2"/><path d="M8 10.5V7.5a4 4 0 0 1 8 0v3M12 14.5v2.5"/>',
    "carte": '<rect x="3" y="5.5" width="18" height="13" rx="2"/><path d="M3 10h18M7 15h3"/>',
    "train": '<rect x="6" y="3.5" width="12" height="13" rx="3"/><path d="M6 10.5h12M9.5 13.5v.01M14.5 13.5v.01M8.5 20l2-3.5M15.5 20l-2-3.5"/>',
    "ville": '<path d="M3.5 20.5h17M5.5 20.5V9l5-3v14.5M10.5 20.5V4h8v16.5"/><path d="M13.5 8h2M13.5 11.5h2M13.5 15h2M7.5 12h1M7.5 15.5h1"/>',
    "type": '<path d="M3.5 12.5V4h8.5l8.5 8.5-8 8z"/><circle cx="8" cy="8.5" r="1.4"/>',
    "note": '<path d="M9 18V5.5l11-2v12"/><circle cx="6.5" cy="18" r="2.5"/><circle cx="17.5" cy="15.5" r="2.5"/><path d="M9 9.5l11-2"/>',
    "micro": '<rect x="9" y="3" width="6" height="11" rx="3"/><path d="M5.5 11a6.5 6.5 0 0 0 13 0M12 17.5V21M8.5 21h7"/>',
    "lune": '<path d="M20 14.2A8 8 0 1 1 9.8 4a6.4 6.4 0 0 0 10.2 10.2z"/>',
    "soleil": '<circle cx="12" cy="12" r="4"/><path d="M12 3v2M12 19v2M3 12h2M19 12h2M5.6 5.6 7 7M17 17l1.4 1.4M5.6 18.4 7 17M17 7l1.4-1.4"/>',
    "info": '<circle cx="12" cy="12" r="9"/><path d="M12 11v5.5M12 7.8v.01"/>',
    "euro": '<path d="M17.5 6.3A7 7 0 1 0 17.5 17.7"/><path d="M4 10.3h9M4 13.7h9"/>',
    "image": '<rect x="4" y="3" width="16" height="18" rx="1.5"/><circle cx="9.5" cy="8.5" r="1.8"/><path d="M4 17l5-5 4 4 2.5-2.5L20 18"/>',
}


def ic(name):
    """Icône en trait fin (une seule taille et une seule épaisseur pour tout le site)."""
    return f'<svg class="i" viewBox="0 0 24 24" aria-hidden="true">{ICONS[name]}</svg>'
EXT = ic("ext").replace('class="i"', 'class="i ext"')  # lien vers un autre site
SITE = "FestiGuide"
UPDATED = "17 novembre 2026"  # remplacé dans build() par la date de la fiche la plus récemment modifiée
LASTMOD_FILE = Path(__file__).resolve().parent / "lastmod.json"


def date_fr(iso):
    a, m, j = iso.split("-")
    return f"{'1er' if int(j) == 1 else int(j)} {MOIS_ORDRE[int(m) - 1]} {a}"


def premier(s):
    """Typographie : « 1 – 4 juillet » → « 1er – 4 juillet », « 30 juillet – 1 août » → « 30 juillet – 1er août ».
    Appliqué seulement à l'affichage (build) : festivals.json garde le texte tel que la mise à jour l'écrit."""
    mois = "|".join(MOIS_ORDRE)
    return re.sub(rf"(?<![\d,.])1(?= (?:–|-|au \d|(?:{mois})\b))", "1er", s or "")


def fiche_dates(fests):
    """Date de dernière modification de chaque fiche : change seulement quand ses données changent
    (empreinte du JSON du festival, gardée dans src/lastmod.json). Sert au « Mis à jour le » et au <lastmod> du sitemap."""
    import datetime
    try:
        old = json.loads(LASTMOD_FILE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        old = {}
    today = datetime.date.today().isoformat()
    new = {}
    for f in fests:
        # « type » (classement éditorial) est exclu : le changer ne modifie pas les infos de la fiche.
        h = hashlib.sha1(json.dumps({k: v for k, v in f.items() if k != "type"}, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()[:16]
        prev = old.get(f["slug"])
        new[f["slug"]] = {"h": h, "d": prev["d"] if prev and prev.get("h") == h else today}
    LASTMOD_FILE.write_text(json.dumps(new, ensure_ascii=False, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    return {k: v["d"] for k, v in new.items()}
# Nom de domaine personnel (ex. "lefestiguide.fr"). Vide = le site reste sur lanfus.github.io/festiguide.
# Ne le remplir qu'APRÈS avoir réglé les DNS chez le registrar (voir README › Passer sur un vrai nom de domaine) :
# build.py écrit alors le fichier CNAME et GitHub redirige l'ancienne adresse vers la nouvelle.
DOMAINE = "lefestiguide.fr"
BASE_URL = f"https://{DOMAINE}" if DOMAINE else "https://lanfus.github.io/festiguide"
EDITEUR = "Florent H."
CONTACT = "contact.festiguide@gmail.com"
# ---------- à remplir par Florent (vide = fonctionnalité désactivée, rien n'est chargé ni affiché) ----------
# Mesure d'audience GoatCounter, sans cookie : le code choisi à l'inscription sur goatcounter.com
# (ex. "festiguide" pour https://festiguide.goatcounter.com).
GOATCOUNTER = "lanfus"
# Newsletter Brevo : l'adresse « action » du formulaire Brevo (…sibforms.com/serve/…), voir README.
NEWSLETTER_ACTION = "https://f9bc5982.sibforms.com/serve/MUIFAN7XhHdaCARXq_hbErklvqlHojt6KVsEGk9pAfHIdxAeHpZuvTdeJl3twijdmE8ry9LNXFVB0R_ibEULP-AJvoT9WSxcF1dJWmc8LVv0Z0dcp7_zinNWfSWmOuyPFlN5MQGgweDZI_Z4sJKoPU9nrzo5jQbeixDYv9KmRWjIiDtukogwtEaohiL2dX0SBPNkVy3PpOc0daQ1_A=="
# Témoignage personnel affiché en tête du guide sécurité (expérience terrain). Vide = bloc masqué.
GUIDE_TEMOIGNAGE = ""

LEGAL_PAGES = ["mentions-legales.html", "conditions-utilisation.html", "confidentialite.html", "cookies.html"]
OUT = Path(sys.argv[2] if len(sys.argv) > 2 else ".")
# Affiches et visuels officiels : src/affiches/<slug>.webp + src/affiches.json (dimensions et source).
# Une fiche sans entrée affiche l'encart « Affiche non disponible ».
AFFICHES_DIR = Path(__file__).parent / "affiches"
_aff = Path(__file__).parent / "affiches.json"
AFFICHES = json.loads(_aff.read_text(encoding="utf-8")) if _aff.exists() else {}


def tuile_duree(f, dj):
    """Tuile « Durée » ; pour un concert, le nombre de dates (deux soirs espacés ne font pas « 4 jours »)."""
    if f.get("type") == "concert" and f.get("iso"):
        n = len(re.findall(r"\b\d{1,2}\b", re.sub(r"\b\d{4}\b", "", f.get("dates") or ""))) or 1
        return f'<li><small>Dates</small><b>{n} {"dates" if n > 1 else "date"}</b></li>'
    v = ("Saison de " + str(round(dj / 30.4)) + " mois" if dj > 60 else str(dj) + (" jours" if dj > 1 else " jour")) if dj else "À confirmer"
    return f'<li><small>Durée</small><b>{v}</b></li>'


def affiche_html(f):
    a = AFFICHES.get(f["slug"])
    if a and (AFFICHES_DIR / f'{f["slug"]}.webp').exists():
        v = hashlib.md5((AFFICHES_DIR / f'{f["slug"]}.webp').read_bytes()).hexdigest()[:6]
        ed = str(a.get("edition") or "")  # facultatif dans affiches.json
        an = f["iso"][0][:4] if f.get("iso") else ""
        if a.get("logo"):
            alt, cap, cls = f"Logo : {f['name']}", f"Logo officiel © {f['name']}", ""
        elif ed and an and ed[:4] < an:
            alt = f"Affiche de l'édition {ed} de {f['name']}"
            cap, cls = f"Affiche de l'édition {ed}, pas celle de {an} : ses artistes ne sont pas ceux de {an}", " ancienne"
        elif ed:
            alt, cap, cls = f"Affiche officielle {ed} de {f['name']}", f"Affiche officielle {ed} © {f['name']}", ""
        else:
            alt, cap, cls = f"Visuel de {f['name']}", f"Visuel du festival, année non précisée © {f['name']}", ""
        return (f'<figure class="affiche{cls}"><img src="affiches/{f["slug"]}.webp?v={v}" width="{a["w"]}" height="{a["h"]}" '
                f'alt="{esc(alt)}" loading="eager" decoding="async">'
                f'<figcaption>{esc(cap)}</figcaption></figure>')
    return (f'<figure class="affiche vide" aria-label="Affiche non disponible"><div class="aff-ph">{ic("image")}'
            f'<b>Affiche non disponible</b><span>{esc(f["name"])}</span></div>'
            f'<figcaption>Le visuel officiel sera ajouté dès sa publication</figcaption></figure>')

MOIS_ORDRE = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet",
              "août", "septembre", "octobre", "novembre", "décembre"]


# Types d'évènement (demandé par Florent le 11/12/2026, pour distinguer les formats et faciliter la recherche).
# Clé stockée dans festivals.json (champ « type »), libellé court des filtres, phrase d'explication.
TYPES = {
    "plein-air": ("Grand festival en plein air", "Plusieurs scènes sur un site en plein air, souvent avec camping."),
    "ville": ("En ville et en salles", "Concerts répartis dans une ville, ses salles, ses rues ou ses places."),
    "saison": ("Saison de concerts", "Un lieu, un ou deux concerts par soir pendant plusieurs semaines."),
    "classique": ("Classique et opéra", "Musique classique, baroque, sacrée ou lyrique."),
    "montagne": ("Au ski et en montagne", "Concerts en station, souvent avec forfait et hébergement."),
    # Ajouté le 11/12/2026 à la demande de Florent : grands concerts (stades, arènes), hors pages de listes « festivals ».
    "concert": ("Concert", "Un artiste, une ou plusieurs dates dans un stade, une arène ou une grande salle."),
}


ABBR = {"janvier": "janv.", "février": "févr.", "avril": "avr.", "juillet": "juil.", "septembre": "sept.",
        "octobre": "oct.", "novembre": "nov.", "décembre": "déc."}


MOIS_COURT = {"janvier": "janv.", "février": "févr.", "mars": "mars", "avril": "avr.", "mai": "mai", "juin": "juin",
              "juillet": "juil.", "août": "août", "septembre": "sept.", "octobre": "oct.", "novembre": "nov.", "décembre": "déc."}


_dep = Path(__file__).parent / "departements.json"
DEPTS = json.loads(_dep.read_text(encoding="utf-8")) if _dep.exists() else {}


def dept_html(f):
    """Numéro de département à côté de la ville (src/departements.json, tiré une fois de geo.api.gouv.fr d'après `geo`)."""
    d = DEPTS.get(f["slug"])
    return f' <span class="dp" title="Département {d}">{d}</span>' if d and f.get("country") != "Belgique" else ""


def date_block(f):
    """Colonne de dates de la liste : le mois en haut, le(s) jour(s) en dessous, puis le département, à la même taille.
    Sans dates confirmées : mois habituel + tiret « à confirmer » (rien d'inventé)."""
    if f.get("iso"):
        a, b = f["iso"]
        ma, mb = MOIS_ORDRE[int(a[5:7]) - 1], MOIS_ORDRE[int(b[5:7]) - 1]
        d1, d2 = int(a[8:10]), int(b[8:10])
        big = str(d1) if a == b or ma != mb else f"{d1}–{d2}"
        fin = f'<i>au {d2} {esc(MOIS_COURT[mb])}</i>' if ma != mb else ""  # « 25 mars / au 23 sept. », jamais « 25–23 »
        return f'<div class="when" title="{esc(f.get("dates") or "")}"><span>{esc(MOIS_COURT[ma])}</span><b>{big}</b>{fin}</div>'
    m = f.get("mois") or []
    top = MOIS_COURT.get(m[0], m[0]) if m else "—"
    return (f'<div class="when tbc" title="Dates à confirmer"><span>{esc(top)}</span><b aria-hidden="true">—</b>'
            f'<span class="sr">dates à confirmer</span></div>')


_fr = Path(__file__).parent / "frontieres.json"
FRONTIERES = json.loads(_fr.read_text(encoding="utf-8")) if _fr.exists() else None


VILLES_MOBILE = {"Paris", "Bruxelles", "Lyon", "Marseille", "Lille", "Toulouse", "Bordeaux", "Strasbourg", "Nantes",
                 "Rennes", "Montpellier", "Nice", "Liège", "Clermont-Ferrand", "Dijon", "Brest", "Limoges"}


def _etiquettes_villes(villes, cercles, cadre, corps):
    """Place les noms de villes sans qu'ils touchent un autre nom ni un point de festival. Un nom sans place libre est omis."""
    x0c, y0c, x1c, y1c = cadre
    prises, out = [], []
    for v in villes:
        lw, lh = corps * .56 * len(v["n"]) + 4, corps * 1.05
        place = None
        for e in (corps * .5, corps * 1.1, corps * 1.8):
            for dx, dy, ancre in ((e, corps * .35, "start"), (-e, corps * .35, "end"), (0, -e, "middle"), (0, e + corps * .75, "middle"),
                                  (e * .8, -e * .6, "start"), (-e * .8, -e * .6, "end"), (e * .8, e * .6 + corps * .7, "start"), (-e * .8, e * .6 + corps * .7, "end")):
                x0 = v["x"] + dx - (lw if ancre == "end" else lw / 2 if ancre == "middle" else 0)
                y0 = v["y"] + dy - corps * .82
                b = (x0, y0, x0 + lw, y0 + lh)
                if b[0] < x0c or b[2] > x1c or b[1] < y0c or b[3] > y1c:
                    continue
                if any(b[2] > q[0] and b[0] < q[2] and b[3] > q[1] and b[1] < q[3] for q in prises):
                    continue
                if any((max(b[0], min(cx, b[2])) - cx) ** 2 + (max(b[1], min(cy, b[3])) - cy) ** 2 < (r + 2) ** 2 for cx, cy, r in cercles):
                    continue
                place = (v["n"], v["x"] + dx, v["y"] + dy, ancre)
                prises.append(b)
                break
            if place:
                break
        if place:
            out.append(place)
    return out


def _groupes_points(places, r1, rn):
    """Regroupe les festivals jusqu'à ce qu'aucun point ne touche son voisin (r1 : point seul, rn : groupe)."""
    gr = [[x, y, [k]] for k, (x, y, _) in enumerate(places)]
    while True:
        pire = None
        for a in range(len(gr)):
            for b in range(a + 1, len(gr)):
                d = ((gr[a][0] - gr[b][0]) ** 2 + (gr[a][1] - gr[b][1]) ** 2) ** .5
                mini = sum(rn if len(g[2]) > 1 else r1 for g in (gr[a], gr[b])) + 3
                if d < mini and (pire is None or d - mini < pire[0]):
                    pire = (d - mini, a, b)
        if pire is None:
            return gr
        _, a, b = pire
        na, nb = len(gr[a][2]), len(gr[b][2])
        gr[a] = [(gr[a][0] * na + gr[b][0] * nb) / (na + nb), (gr[a][1] * na + gr[b][1] * nb) / (na + nb), gr[a][2] + gr[b][2]]
        del gr[b]


def _polygones(d):
    return [[tuple(map(float, p)) for p in re.findall(r"(-?[\d.]+) (-?[\d.]+)", m)] for m in d.split("M")[1:]]


def _frontiere_belge():
    """Points de la frontière France / Belgique : la partie du contour belge partagée avec le contour français
    (tracé des pays, une seule ligne continue ; les provinces et départements, simplifiés à part, laissent des trous)."""
    pays = _polygones(FRONTIERES["principaux"])
    france = max(pays, key=len)
    belgique = max((r for r in pays if r is not france), key=lambda r: -min(y for _, y in r))
    commun = [k for k, p in enumerate(belgique) if p in set(france)]
    return belgique[commun[0]:commun[-1] + 1] if commun else []


def _dans(x, y, polys):
    dedans = False
    for r in polys:
        for (x1, y1), (x2, y2) in zip(r, r[1:] + r[:1]):
            if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
                dedans = not dedans
    return dedans


_PROV = []


def province_de(f):
    """Province belge d'après la position ; None sans coordonnées ou hors Belgique."""
    g = f.get("geo")
    if f.get("country") != "Belgique" or not g or not FRONTIERES:
        return None
    if f.get("region") == "Bruxelles-Capitale":  # trop petite sur la carte simplifiée pour s'y fier
        return next((d["n"] for d in FRONTIERES["departements"] if d["c"] == "BE" and "Bruxelles" in d["n"]), None)
    lon0, lon1, lat0, lat1 = FRONTIERES["cadre"]
    x, y = (g[1] - lon0) / (lon1 - lon0) * FRONTIERES["largeur"], (lat1 - g[0]) / (lat1 - lat0) * FRONTIERES["hauteur"]
    if not _PROV:
        _PROV.extend((d["n"], _polygones(d["d"])) for d in FRONTIERES["departements"] if d["c"] == "BE" and "Bruxelles" not in d["n"])
    for n, polys in _PROV:
        if _dans(x, y, polys):
            return n
    # bord de mer ou frontière simplifiée : la province au sommet le plus proche
    return min(_PROV, key=lambda p: min((a - x) ** 2 + (b - y) ** 2 for r in p[1] for a, b in r))[0]


def taille_dep(d):
    pts = [p for r in _polygones(d["d"]) for p in r]
    return (max(x for x, _ in pts) - min(x for x, _ in pts)) * (max(y for _, y in pts) - min(y for _, y in pts))


# Vidéo d'accueil (grand écran) : Tom Fisk, licence Pexels. Lieu inconnu, donc toujours dite « d'illustration ».
VIDEO_SOURCE = "https://www.pexels.com/video/aerial-shot-of-an-outdoor-stage-performance-2361938/"
# Photo d'accueil (téléphone et tablette) : Hoolen, CC BY 4.0. Auteur, licence et « recadrée » doivent rester affichés à côté.
PHOTO_SOURCE = "https://commons.wikimedia.org/wiki/File:Festival_Musilac_-_Sc%C3%A8nes_principales_au_soleil_couchant.jpg"


def carte_html(fests):
    """Carte interactive du bandeau d'accueil, régénérée à chaque build à partir de festivals.json :
    frontières, départements, provinces et grandes villes (Natural Earth, domaine public, voir src/frontieres.py)
    et un point par festival ou concert à son vrai emplacement. Les points proches sont regroupés."""
    if not FRONTIERES:
        return ""
    lon0, lon1, lat0, lat1 = FRONTIERES["cadre"]
    w, h = FRONTIERES["largeur"], FRONTIERES["hauteur"]
    places, hors = [], []
    for f in sorted(fests, key=lambda f: -(f.get("visiteurs") or 0)):
        g = f.get("geo")
        if not g or not (lat0 < g[0] < lat1 and lon0 < g[1] < lon1):
            hors.append(f["slug"])
            continue
        places.append(((g[1] - lon0) / (lon1 - lon0) * w, (lat1 - g[0]) / (lat1 - lat0) * h, f))
    if hors:
        print(f"Carte d'accueil : {len(hors)} sans coordonnées (pas de point) : {', '.join(hors)}")
    # Cadre resserré sur la France et la Belgique : rien de perdu autour, la carte est plus grande
    cadre = (40, 14, 988, 984)
    fiches = [[f["name"], f.get("city") or "", f.get("dates") or "Dates à confirmer", f["slug"], prix_coupe(f)[0]] for _, _, f in places]
    groupes, calques = [], ""
    ligne = _frontiere_belge()
    # La frontière compte comme un obstacle : aucun nom de ville ne passe dessus
    obstacles = [(x1 + (x2 - x1) * t / 4, y1 + (y2 - y1) * t / 4, 3) for (x1, y1), (x2, y2) in zip(ligne, ligne[1:]) for t in range(4)]
    # Deux dessins : points et noms plus gros sur petit écran, plus fins sur grand écran
    for cl, r1, rn, corps, villes in (("c-petit", 13, 24, 29, [v for v in FRONTIERES.get("villes", []) if v["n"] in VILLES_MOBILE]),
                                      ("c-grand", 8, 15, 18, FRONTIERES.get("villes", []))):
        gr = sorted(_groupes_points(places, r1, rn), key=lambda g: len(g[2]))
        pts = ""
        for x, y, ks in gr:
            ks = sorted(ks, key=lambda k: norm(fiches[k][0]))
            n = len(groupes)
            groupes.append([round(x), round(y), ks])
            pts += (f'<g class="c-pt c-n" data-i="{n}"><circle cx="{x:.0f}" cy="{y:.0f}" r="{rn}"/><text x="{x:.0f}" y="{y + rn * .4:.0f}">{len(ks)}</text></g>'
                    if len(ks) > 1 else f'<g class="c-pt" data-i="{n}"><circle cx="{x:.0f}" cy="{y:.0f}" r="{r1}"/></g>')
        cercles = [(x, y, rn if len(ks) > 1 else r1) for x, y, ks in gr]
        noms = "".join(f'<text x="{x:.0f}" y="{y:.0f}" text-anchor="{a}">{esc(n)}</text>'
                       for n, x, y, a in _etiquettes_villes(villes, cercles + obstacles, (cadre[0] + 4, cadre[1] + 4, cadre[2] - 4, cadre[3] - 4), corps))
        calques += f'<g class="{cl}"><g class="c-villes" aria-hidden="true">{noms}</g><g class="c-points">{pts}</g></g>'
    # Nombre de fiches par département (numéro de src/departements.json) ou province belge (position sur la carte)
    deps = ""
    # Les plus petits en dernier (au-dessus) : sinon Bruxelles ou Paris sont couverts par leurs voisins
    for d in sorted(FRONTIERES.get("departements", []), key=taille_dep, reverse=True):
        nb = sum(1 for x, y, f in places if (province_de(f) == d["n"] if d["c"] == "BE" else DEPTS.get(f["slug"]) == d["c"]))
        deps += f'<path d="{d["d"]}" data-n="{esc(d["n"])}{"" if d["c"] == "BE" else " (" + d["c"] + ")"}" data-k="{nb}"/>'
    donnees = json.dumps({"f": fiches, "g": groupes}, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    return (f'<svg class="carte" viewBox="{cadre[0]} {cadre[1]} {cadre[2] - cadre[0]} {cadre[3] - cadre[1]}" role="img" aria-label="Carte des {len(places)} festivals et concerts du guide en France et en Belgique">'
            f'<path class="c-pays" d="{FRONTIERES["principaux"]}"/><g class="c-deps">{deps}</g><path class="c-front" d="M{"L".join(f"{x:.0f} {y:.0f}" for x, y in ligne)}"/>{calques}</svg>'
            f'<script type="application/json" id="carte-data">{donnees}</script>')


_sp = Path(__file__).parent / "sur_place.json"
SUR_PLACE = json.loads(_sp.read_text(encoding="utf-8")) if _sp.exists() else {}
SP_LABELS = [("bar", "Bar"), ("restauration", "Restauration"), ("eau", "Eau potable"), ("animations", "Animations et jeux"),
             ("camping", "Camping"), ("parking", "Parking"), ("pmr", "Accès PMR"), ("consigne", "Consigne"), ("cashless", "Paiement")]
SP_ICONES = {"bar": "verre", "restauration": "couverts", "eau": "goutte", "animations": "etoile", "camping": "tente",
             "parking": "parking", "pmr": "pmr", "consigne": "cadenas", "cashless": "carte"}


def sur_place_html(f):
    """« Sur place » : équipements relevés sur le site officiel (src/sur_place.json), chacun avec sa page source.
    Rien n'est affiché pour une catégorie absente : on n'en déduit jamais qu'elle n'existe pas."""
    sp = SUR_PLACE.get(f["slug"])
    if not sp:
        return ""
    rows = "".join(f'<div><dt>{ic(SP_ICONES[k])}{lab}</dt><dd>{esc(sp[k][0])} <a href="{esc(sp[k][1])}" target="_blank" rel="noopener">source</a></dd></div>'
                   for k, lab in SP_LABELS if sp.get(k))
    if not rows:
        return ""
    ed = f", édition {esc(sp['edition'])}" if sp.get("edition") else ""
    pmr = (" Pour une demande d'accès PMR, passe par la page officielle indiquée." if sp.get("pmr") else "")
    return (f'<section class="box"><h2>{ic("tente")}Sur place : équipements et services</h2><dl class="onsite">{rows}</dl>'
            f'<p class="small">Relevé le {date_fr(sp["releve"])} sur le site officiel{ed}. Une catégorie absente veut dire qu’on ne l’a pas trouvée, pas qu’elle n’existe pas.{pmr}</p></section>')


def affiche_src(f):
    """Chemin versionné de l'affiche officielle déjà présente dans src/affiches, ou None."""
    a = AFFICHES.get(f["slug"])
    fp = AFFICHES_DIR / f'{f["slug"]}.webp'
    if not (a and fp.exists()):
        return None
    return f'affiches/{f["slug"]}.webp?v={hashlib.md5(fp.read_bytes()).hexdigest()[:6]}', a["w"], a["h"]


def artiste_html(a):
    """Nom d'artiste ; la précision finale entre parenthèses (jour, scène) est affichée en petit."""
    m = re.match(r"^(.+?) (\([^()]+\))$", a)
    return f'{esc(m[1])} <small>{esc(m[2])}</small>' if m else esc(a)


def carte_fest(f, attrs="", titre="h3", complet=False):
    """Carte d'un festival, la même sur l'accueil et sur les pages de listes : affiche entière sur la couleur de ses
    bords (src/fonds_affiches.py), dates, cœur, nom, lieu, styles et prix. Sans visuel : le nom sur un aplat.
    `complet` (pages de listes) : dates en toutes lettres et, sur les pages de lieu, le résumé du festival."""
    gros, detail = prix_coupe(f)
    px = (f'<b>{esc(gros)}</b>' + (f'<i>{esc(detail)}</i>' if detail else "")) if gros else esc(f.get("price_label") or "Tarifs non publiés")
    pj = T.par_jour(sys.modules[__name__], f)
    if pj and pj[1]:
        px += f'<i class="pj">≈ {round(pj[0])} € par jour (calculé)</i>'
    lieu = esc(f.get("city") or "") + dept_html(f)
    if f.get("region") and f.get("region") not in (f.get("city") or ""):
        lieu += f' <span class="reg">· {esc(f["region"])}</span>'
    styles = "".join(genre_html(g) for g in (f.get("genres") or [])[:3])
    af = affiche_src(f)
    if af:
        fond = AFFICHES[f["slug"]].get("fond")
        thumb = (f'<span class="thumb"{f" style=" + chr(34) + "background:" + fond + chr(34) if fond else ""}><img src="{af[0]}" width="{af[1]}" height="{af[2]}" alt="" '
                 f'loading="lazy" decoding="async"></span>')
    else:
        teinte = int(hashlib.md5(f["slug"].encode()).hexdigest(), 16) % 3
        thumb = f'<span class="thumb nom-seul t{teinte}" aria-hidden="true"><span>{esc(f.get("short") or f["name"])}</span></span>'
    cd = f'<span class="cd" data-start="{f["iso"][0]}" data-end="{f["iso"][1]}"></span>' if f.get("iso") else ""
    visit = f'<span class="vis">≈ {fmt_n(f["visiteurs"])} visiteurs</span>' if f.get("visiteurs") else ""
    dates = f'<p class="meta quand">{esc(f.get("dates") or "Dates à confirmer")}</p>' if complet else ""
    return f'''<article class="card"{attrs}>
  {thumb}{date_block(f)}<button type="button" class="fav" data-slug="{f["slug"]}" aria-pressed="false" aria-label="Garder {esc(f["name"])} dans ma liste" title="Garder dans ma liste">{ic("heart")}</button>
  <div class="what"><{titre} class="nom"><a href="{f["slug"]}.html">{esc(f["name"])}</a></{titre}>{dates}
  <p class="meta">{lieu}</p>{('<p class="styles">' + styles + '</p>') if styles else ""}{('<p class="gl-desc">' + esc(resume(f)) + '</p>') if complet == "lieu" and resume(f) else ""}</div>
  <div class="aside"><span class="price{"" if gros else " na"}">{px}</span><span class="infos">{cd}{visit}<span class="km" hidden></span></span></div>
</article>
'''


def actus_html(fests, LASTMOD):
    """« Dernières actualités » : les fiches dont les données ont changé le plus récemment (src/lastmod.json),
    avec la note de programmation ou de dates déjà écrite dans la fiche. Rien d'autre."""
    def phrase(t):
        t = (t or "").split(" : ")[0].split(". ")[0].split(" ; ")[0].split(" (relevé")[0].strip().rstrip(".")
        return t if len(t) <= 80 else t[:77].rsplit(" ", 1)[0] + "…"
    top = sorted(fests, key=lambda f: (LASTMOD[f["slug"]], f.get("visiteurs") or 0), reverse=True)[:6]
    li = ""
    for f in top:
        d = LASTMOD[f["slug"]]
        jour = f"{int(d[8:10])} {MOIS_COURT[MOIS_ORDRE[int(d[5:7]) - 1]]}"
        note = phrase(f.get("lineup_note")) or phrase(f.get("status_note"))
        li += (f'<li><time datetime="{d}">{jour}</time><a href="{f["slug"]}.html">{esc(f["name"])}</a>'
               f'{("<p>" + esc(note) + "</p>") if note else ""}</li>')
    return (f'<aside class="news" aria-labelledby="news-h"><h2 id="news-h">Dernières actualités</h2><ol>{li}</ol>'
            f'<p class="small">Fiches mises à jour le plus récemment, d\'après leurs sources.</p></aside>')


def norm(s):
    s = unicodedata.normalize("NFD", str(s))
    return "".join(c for c in s if unicodedata.category(c) != "Mn").lower()


GENRE_FAMILLES = [
    ("electro", "électro|techno|house|trance|drum & bass|bass|dubstep|ambient"),
    ("rock", "rock|metal|hard rock|hard music|punk|indie|rock indé|pop-rock|musiques extrêmes|musiques alternatives"),
    ("pop", "pop|chanson|chanson francophone|musiques actuelles|découvertes"),
    ("rap", "rap|hip-hop|dancehall|cultures urbaines|musiques urbaines"),
    ("jazz", "jazz|soul|blues|funk|guitare|piano"),
    ("classique", "musique classique|opéra|musique baroque|musique sacrée|musique contemporaine"),
    ("monde", "musiques du monde|reggae|folk|musiques celtiques|fest-noz|musiques bretonnes|traditions bretonnes|chants de marins|musiques caribéennes|musiques latines"),
]
_GFAM = {}
for _fam, _lst in GENRE_FAMILLES:
    for _g in _lst.split("|"):
        _GFAM[norm(_g)] = _fam


def genre_html(g):
    """Nom du genre précédé de sa pastille de couleur (repère visuel ; le nom reste toujours écrit)."""
    return f'<span class="g"><i class="gd gd-{_GFAM.get(norm(g), "autre")}" aria-hidden="true"></i>{esc(g)}</span>'


def tri_key(f):
    """Ordre chronologique : date de début si elle est publiée, sinon mois habituel de la prochaine
    occurrence (placé après les festivals datés du même mois), puis les festivals sans mois connu."""
    if f.get("iso"):
        return (0, f["iso"][0])
    mois = f.get("mois") or []
    if mois and mois[0] in MOIS_ORDRE:
        import datetime
        today = datetime.date.today()
        m = MOIS_ORDRE.index(mois[0]) + 1
        annee = today.year if m >= today.month else today.year + 1
        return (0, f"{annee}-{m:02d}-99")
    return (1, "")


def is_free(f):
    """Entrée libre : seulement si le libellé de prix le dit (Cannes a price_from 0 mais reste sur accréditation)."""
    return norm(f.get("price_label") or "").startswith(("gratuit", "entree libre"))


def prix_num(f):
    p = f.get("price_from")
    if p is None or (p == 0 and not is_free(f)):
        return None
    return p


def fmt_n(n):
    return f"{int(n):,}".replace(",", "\u202f")


def duree(f):
    from datetime import date
    if not f.get("iso"):
        return None
    a, b = (date.fromisoformat(x) for x in f["iso"])
    return (b - a).days + 1


def ics(f):
    """Fichier agenda (.ics) généré pour les festivals aux dates confirmées. Aucun service tiers."""
    from datetime import date, timedelta
    a, b = (date.fromisoformat(x) for x in f["iso"])
    e = lambda s: str(s).replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,")
    lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//FestiGuide//FR", "CALSCALE:GREGORIAN", "BEGIN:VEVENT",
             f"UID:{f['slug']}-{a:%Y%m%d}@lanfus.github.io", "DTSTAMP:20261113T000000Z",
             f"DTSTART;VALUE=DATE:{a:%Y%m%d}", f"DTEND;VALUE=DATE:{(b + timedelta(days=1)):%Y%m%d}",
             f"SUMMARY:{e(f['name'])}", f"LOCATION:{e(f.get('venue') or f.get('city') or '')}",
             f"DESCRIPTION:{e('Fiche FestiGuide : ' + BASE_URL + '/' + f['slug'] + '.html')}",
             f"URL:{str(f.get('official') or '').split(' ')[0] or BASE_URL + '/' + f['slug'] + '.html'}", "END:VEVENT", "END:VCALENDAR"]
    return "\r\n".join(lines) + "\r\n"


def annee_cible(fests):
    """Année la plus fréquente parmi les dates confirmées (None s'il n'y en a aucune) : jamais devinée."""
    annees = Counter(f["iso"][0][:4] for f in fests if f.get("iso"))
    return annees.most_common(1)[0][0] if annees else None


GENRES_PROGRAMME = {"Musique classique", "Opéra", "Musique baroque", "Musique sacrée", "Musique contemporaine"}


def mot_lineup(f):
    """« programme » pour le classique et l'opéra (requêtes Search Console du 28/11/2026 :
    « festival aix en provence 2027 programme », « programme opéra aix en provence 2027 »), « programmation »
    sinon (27/11/2026 : « cabaret vert programmation », « nuits sonores programmation »… ; « line-up » est rare)."""
    return "programme" if set(f.get("genres") or []) & GENRES_PROGRAMME else "programmation"


def annee_prochaine(f):
    """Année de la prochaine édition : celle des dates confirmées, sinon celle du mois habituel à venir
    (les gens cherchent « rampage 2027 » avant l'annonce). None si le mois est inconnu ou si cette année
    est déjà celle de la dernière édition connue : on ne devine pas."""
    if f.get("iso"):
        return f["iso"][0][:4]
    mois = f.get("mois") or []
    if not mois or mois[0] not in MOIS_ORDRE:
        return None
    import datetime
    today = datetime.date.today()
    m = MOIS_ORDRE.index(mois[0]) + 1
    an = str(today.year if m > today.month else today.year + 1)
    if an in (f.get("last_label") or "") + (f.get("last_dates") or ""):
        return None
    return an


# Essai du 15/12/2026, à juger dans Search Console après 28 jours : « programmation vieilles charrues 2027 »,
# 472 affichages en position 4,5 et 0 clic. Sert seulement quand la programmation de l'édition annoncée est connue.
TITRES_ESSAI = {"vieilles-charrues": "Vieilles Charrues {an} : programmation par jour, prix, dates"}


def make_title(f):
    """Titre de page de 60 caractères maximum (au-delà, Google le coupe), avec les mots des requêtes
    Search Console : année, « prix des billets », « programmation ». Sans dates confirmées, le titre dit
    « dates à confirmer » pour ne rien promettre."""
    n = f.get("nom_seo") or f.get("short") or f["name"]
    an = annee_prochaine(f)
    if f["slug"] in TITRES_ESSAI and f.get("lineup_edition") == edition_annee(f):
        return TITRES_ESSAI[f["slug"]].format(an=edition_annee(f))
    lu = mot_lineup(f)
    noms = [f"{n} {an}", n] if an and an not in n else [n]
    if f.get("iso") and f.get("type") == "concert":
        # Concerts : pas de « programmation », les requêtes visent les billets et les dates
        gabarits = (" : dates, billets et accès", " : dates et billets", " : billets")
        if (f.get("price_from") and float(f["price_from"]) > 0 and tarif_annee(f) == edition_annee(f)
                and disponibilite(f) != "SoldOut"):
            p = fmt_prix(f["price_from"])
            gabarits = (f" : billets dès {p}, dates",) + gabarits
    elif f.get("iso"):
        gabarits = (f" : dates, prix des billets, {lu}", f" : dates, prix, {lu}", " : dates, prix, programme",
                    " : dates, prix, line-up", " : dates et prix")
        # « programme » avant « line-up » quand « programmation » ne tient pas (Search Console, 02–08/12/2026 :
        # « programme vieilles charrues 2027 » en position 3 et « programmation vieilles charrues 2027 » en
        # position 8, 0 clic ; « line-up » ne figure dans aucune de ces requêtes).
        # Requête la plus fréquente dans Search Console (relevé du 10/12/2026) : « <festival> 2027 prix ».
        # Le prix minimum va dans le titre seulement s'il est celui de l'édition annoncée et pas épuisé.
        if (f.get("price_from") and float(f["price_from"]) > 0 and not is_free(f)
                and tarif_annee(f) == edition_annee(f) and disponibilite(f) != "SoldOut"):
            p = fmt_prix(f["price_from"])
            gabarits = (f" : prix des billets dès {p}, dates", f" : billets dès {p}, dates") + gabarits
    else:
        gabarits = (f" : dates à confirmer, prix, {lu}", " : dates à confirmer, prix", f" : dates, prix, {lu}", " : dates et prix")
    for nom in noms:
        for g in gabarits:
            if len(nom + g) <= 60:
                return nom + g
    return f"{n} | {SITE}"


def edition_annee(f):
    return f["iso"][0][:4] if f.get("iso") else None


def segment_prix(f):
    """Partie de price_label qui porte le prix minimum (« soirée dès 36 € (tarif 2026) » dans
    « Pass Days 2027 dès 140 € ; soirée dès 36 € (tarif 2026) »)."""
    lab = (f.get("price_label") or "").strip()
    segs = [x.strip() for x in lab.split(";") if x.strip()] or [""]
    if f.get("price_from") is not None:
        x = float(f["price_from"])
        cible = (f"{x:.2f}".replace(".", ",") if x % 1 else str(int(x)))
        for sg in segs:
            if re.search(rf"(?<![\d,]){re.escape(cible)}(?:,0+)?\s*€", sg):
                return sg
    return segs[0]


def prix_coupe(f):
    """(montant à afficher en grand, précision) tirés de price_label : « dès 89 € / jour (2027) » → (« dès 89 € », « par jour (2027) »).
    Montant vide quand la fiche ne donne aucun prix. Rien n'est calculé ni deviné."""
    lab = (f.get("price_label") or "").strip()
    if is_free(f):
        return "Entrée libre", ""
    sg = segment_prix(f)
    m = re.search(r"(?i)(?:\bde\s+[\d.,]+(?:\s*[€£])?\s*à\s*|\bdès\s+|\bà partir de\s+)?\d[\d\u202f\u00a0.,]*\s*[€£]", sg)
    if not m:
        if re.search(r"(?i)^prix libre", lab):
            return "Prix libre", lab[10:].strip()
        if re.search(r"(?i)^complet", lab):
            return "Complet", lab[7:].strip()
        return "", lab
    gros = m.group(0)
    gros = gros[0].lower() + gros[1:]
    avant, apres = sg[:m.start()].strip(" :,"), sg[m.end():].strip(" :,")
    avant = re.sub(r"\s+à$", "", avant)
    apres = re.sub(r"^/\s*", "par ", apres)
    note = avant + ((" " if apres.startswith("(") else " : ") if avant and apres else "") + apres
    if f.get("type") == "concert":  # l'unité est connue : une place pour ce concert
        note = re.sub(r"^(?!la place)", "la place ", note).strip()
    m2 = re.fullmatch(r"\(([^()]*)\)(.*)", note)
    if m2:  # « (2027), complet » → « tarif 2027, complet »
        note = ("tarif " if re.fullmatch(r"20\d\d", m2.group(1)) else "") + m2.group(1) + m2.group(2)
    # Une autre partie du libellé qui annonce « complet » ne doit jamais disparaître
    for autre in lab.split(";"):
        if autre.strip() != sg and re.search(r"(?i)complet|épuisé|plus de place", autre):
            note += " ; " + autre.strip()
    return gros, note


def prix_phares(f, n=3):
    """Premières lignes du tableau des prix, courtes et encore en vente, reprises en haut de la fiche."""
    an, out = tarif_annee(f), []
    for lab, val in f.get("prices") or []:
        if re.search(T.EPUISE, norm(lab + " " + val)) or not re.search(r"\d\s*[€£]", val) or len(val) > 16:
            continue
        if re.search(r"reduit|etudiant|jeune|enfant|kids|campus|voisin|\bans\b|solidaire|accompagn", norm(lab)):
            continue  # les tarifs réduits restent dans le tableau complet, avec leurs conditions
        court = re.sub(rf"\s*\((?:édition |tarif )?{an}\)|\s+{an}\b", "", lab) if an else lab
        if len(court) <= 58:
            out.append((court.strip(), val))
    return out[:n] if len(out) > 1 else []


def tarif_annee(f):
    """Année des tarifs : celle écrite à côté du prix minimum dans price_label, sinon l'édition citée par
    prices_note (« édition 2027 »). None si on ne sait pas : on ne la devine jamais."""
    m = re.search(r"20\d\d", segment_prix(f))
    if m:
        return m.group(0)
    m = re.search(r"(?:édition|^Tarifs) (20\d\d)", f.get("prices_note") or "")
    return m.group(1) if m else None


def fmt_prix(x):
    x = float(x)
    return (f"{x:.2f}".replace(".", ",") if x % 1 else f"{int(x)}") + " €"


def prix_extrait(f):
    """« Billets dès 59,89 €/jour (tarif 2026) » pour la meta description, construit seulement à partir de
    price_from / price_label. L'année n'est ajoutée que si elle diffère de celle de l'édition."""
    if is_free(f):
        return "Entrée libre"
    if f.get("price_from") is None:
        return ""
    sg = segment_prix(f)
    m2 = re.search(r"(?i)\bde\s+([\d.,]+)\s*à\s*([\d.,]+)\s*€\s*(.*)$", sg)
    m = re.search(r"[\d.,]+\s*€\s*(.*)$", sg)
    if m2:
        base, reste = f"Billets de {m2.group(1)} à {m2.group(2)} €", m2.group(3)
    else:
        base, reste = f"Billets dès {fmt_prix(f['price_from'])}", (m.group(1) if m else "")
    paren = re.search(r"\(([^)]*)\)", reste)
    note = paren.group(1).strip() if paren else ""
    unite = re.sub(r"\([^)]*\)", "", reste).strip()
    if not unite and re.search(r"(?i)billet 1 jour", note):
        unite, note = "/ jour", ""
    u = norm(unite)
    if re.fullmatch(r"/ ?jour|le jour|la journee|le billet jour|le billet 1 jour|le pass 1 jour", u):
        unite = "/jour"
    elif re.fullmatch(r"/ ?soir(ee)?|la soiree", u):
        unite = "/soirée"
    elif u == "le concert":
        unite = "/concert"
    unite = re.sub(r"^le billet (du )?", "le ", unite)
    txt = base + (unite if unite.startswith("/") else (" " + unite if unite else ""))
    an, ed = tarif_annee(f), edition_annee(f)
    extra = []
    if an and an != ed:
        extra.append(f"tarif {an}")
    elif note and not re.search(r"20\d\d", note) and len(note) <= 20:
        extra.append(note)
    if "epuis" in norm(sg):
        extra.append("complet")
    return txt + (f" ({', '.join(extra)})" if extra else "")


def complet(f):
    """« tout » : le billet affiché est épuisé ; « partie » : une partie seulement (des dates ou des pass) ; None sinon.
    Lu dans price_label, écrit d'après une source officielle."""
    n = norm(f.get("price_label") or "")
    if not re.search(r"\bepuis|\bsold ?out|\bcomplet", n):
        return None
    return "partie" if ";" in n or "premieres" in n else "tout"


def disponibilite(f):
    """« availability » de l'offre JSON-LD (demandé par Search Console, données structurées Événements),
    déduit uniquement des notes sourcées de la fiche, jamais deviné :
    - SoldOut : le tarif affiché (price_label) est marqué épuisé / sold out / complet ;
    - InStock : entrée libre, ou les notes disent que la billetterie est ouverte ou que les tarifs ont été
      relevés sur la billetterie officielle, sans aucune mention d'épuisement ni d'ouverture encore à venir ;
    - None (champ absent) dans tous les autres cas, par exemple quand une partie des billets est épuisée."""
    import datetime
    if is_free(f):
        return "InStock"
    c = complet(f)
    if c:
        return "SoldOut" if c == "tout" else None
    notes = norm(" ".join([f.get("prices_note") or "", f.get("status_note") or ""]))
    if re.search(r"\bepuis|\bsold ?out|\bcomplet|pas encore en vente|pas encore ouverte", notes):
        return None
    mois = "|".join(norm(m) for m in MOIS_ORDRE)
    today = datetime.date.today()
    for j, m, a in re.findall(rf"(?:\bouv\w*|mise? en vente|en vente)\D{{0,25}}?(\d{{1,2}})(?:er)? ({mois}) (20\d\d)", notes):
        if datetime.date(int(a), [norm(x) for x in MOIS_ORDRE].index(m) + 1, int(j)) > today:
            return None  # billetterie qui n'ouvre que plus tard
    if re.search(r"billetterie (officielle )?(est )?ouverte|billets? (sont )?en vente|en vente depuis|ouverte depuis"
                 r"|(releves?|publies?|affiches?) sur (la page )?(la )?billetterie", notes):
        return "InStock"
    return None


def sans_accent(t):
    return unicodedata.normalize("NFD", t).encode("ascii", "ignore").decode()


def lieu_extrait(f):
    ville = re.sub(r"\s*\(.*?\)", "", f.get("city") or "").strip()
    if not ville:
        return ""
    if ville.lower().startswith("partout"):
        return ville[0].lower() + ville[1:]
    if ville.startswith("Val-de-"):
        return "dans le " + ville
    for art, prep in (("Le ", "au "), ("Les ", "aux ")):
        if ville.startswith(art):
            return prep + ville[len(art):]
    return "à " + ville


def liste_fr(mots):
    return mots[0] if len(mots) == 1 else ", ".join(mots[:-1]) + " et " + mots[-1]


def tetes_affiche(f, n=3):
    """Premiers noms du line-up, seulement s'il appartient à l'édition datée (même règle que le JSON-LD
    performer) : jamais les artistes d'une édition passée. Sans la précision entre parenthèses."""
    ed = edition_annee(f)
    if not (f.get("lineup") and ed and ed in (f.get("lineup_edition") or f.get("last_label") or "")):
        return []
    return [re.sub(r"\s*\([^()]*\)$", "", a).strip() for a in f["lineup"][:n]]


def make_desc(f):
    """Meta description de 140 à 160 caractères, écrite uniquement avec les données de la fiche.
    Priorité : dates, lieu, prix (jamais coupés), puis contenu de la fiche, accroche, style."""
    nom = f.get("nom_seo") or f["name"]
    ed = edition_annee(f)
    lieu = lieu_extrait(f)
    ville = re.sub(r"\s*\(.*?\)", "", f.get("city") or "").strip()
    if ville and sans_accent(ville).lower() in sans_accent(nom).lower():
        lieu = ""  # « Jazz à Vienne à Vienne » : la ville est déjà dans le nom
    if f.get("iso"):
        dates = (f.get("dates") or "").strip()
        if ed and ed not in nom and dates.endswith(" " + ed):
            dates = dates[: -len(ed) - 1]
        tete = f'{nom}{" " + ed if ed and ed not in nom else ""} : {dates}{" " + lieu if lieu else ""}.'
    else:
        tete = f'{nom}{" " + lieu if lieu else ""} : prochaines dates à confirmer.'
    prix = prix_extrait(f)
    infos = [mot for champ, mot in (("lineup", mot_lineup(f)), ("access", "accès"), ("tips", "conseils")) if f.get(champ)]
    if not prix and f.get("prices"):
        infos.insert(0, "prix des billets")
    noms = tetes_affiche(f)
    if noms:
        # Les noms disent mieux que le mot « programmation » ce qu'il y a sur la fiche, et laissent la place
        # aux têtes d'affiche (demandé par Florent le 02/12/2026).
        infos = [m for m in infos if m != mot_lineup(f)]
        if len(infos) < 2:
            infos = []  # « Billets dès 54 €/jour et conseils. » se lit mal : on garde seulement « accès et conseils »
    while True:
        if prix:
            phrase = liste_fr([prix] + infos) + "."
        elif infos:
            phrase = "À lire : " + liste_fr(infos) + "."
        else:
            phrase = ""
        if len(tete) + 1 + len(phrase) <= 160 or not infos:
            break
        infos.pop()
    desc = tete + (" " + phrase if phrase else "")
    accroche = re.split(r"(?<=[.!?])\s", (f.get("about") or "").strip())[0]
    # Sans prix ni têtes d'affiche, « À lire : conseils. » ne dit rien au lecteur : la première phrase du
    # descriptif passe devant quand elle tient (Search Console, 17/11–15/12/2026 : Tomorrowland Belgique,
    # environ 900 affichages en position 8 à 9 sur « tomorrowland 2027 belgique » / « date tomorrowland 2027 »,
    # 1 clic ; sa première phrase donne le calendrier officiel des ventes).
    if not prix and not noms and len(infos) <= 1 and accroche and len(tete) + 1 + len(accroche) <= 160:
        desc = tete + " " + accroche
        if len(desc) + 1 + len(phrase) <= 160 and phrase:
            desc += " " + phrase
    # Têtes d'affiche de l'édition annoncée : après les dates et le prix, avant le descriptif. Autant de noms
    # que la limite de 160 caractères le permet (3 au plus) ; s'il n'y a pas la place pour un seul nom,
    # on retire « conseils » puis « accès », jamais les dates ni le prix.
    while noms:
        aff = "À l'affiche : " + liste_fr(noms).rstrip(".") + "."  # « Fontaines D.C.. » → un seul point
        if len(desc) + 1 + len(aff) <= 160:
            desc += " " + aff
            break
        if len(noms) > 1:
            noms.pop()
        elif infos:
            infos.pop()
            phrase = (liste_fr([prix] + infos) + ".") if prix else (("À lire : " + liste_fr(infos) + ".") if infos else "")
            desc = tete + (" " + phrase if phrase else "")
        else:
            break
    genres = ", ".join((f.get("genres") or [])[:2])
    complements = [accroche if accroche not in desc else "", f"Style : {genres}." if genres else "",
                   "Dates, lieu, style et lien vers la billetterie officielle.",
                   "Sources citées sur la fiche.", "Site officiel en lien.", "Infos sourcées."]
    for m in complements:
        if len(desc) >= 140:
            break
        if m and len(desc) + 1 + len(m) <= 160:
            desc += " " + m
    return desc


def related(f, fests, n=4):
    """Festivals proches par région, mois et genre, pour le maillage interne.
    À score égal, on prend les voisins dans l'ordre chronologique pour varier les liens."""
    pos = {g["slug"]: i for i, g in enumerate(fests)}

    def score(g):
        s = 3 if g.get("region") and g.get("region") == f.get("region") else 0
        s += 2 if set(g.get("mois") or []) & set(f.get("mois") or []) else 0
        return s + len(set(g.get("genres") or []) & set(f.get("genres") or []))

    cands = [g for g in fests if g["slug"] != f["slug"]]
    cands.sort(key=lambda g: (-score(g), (pos[g["slug"]] - pos[f["slug"]]) % len(fests)))
    return cands[:n]


# ---------- pages de regroupement (mois, style, région) ----------
MIN_MOIS, MIN_REGION, MIN_GENRE = 3, 5, 5
MIN_BUDGET, BUDGET_MAX = 8, 50
MIN_COMBO_REGION, MIN_COMBO_GENRE = 5, 8
GENRE_PAGES = {
    "Électro": ("festivals-electro", "Festivals électro"),
    "Pop": ("festivals-pop", "Festivals pop"),
    "Rock": ("festivals-rock", "Festivals rock"),
    "Rap": ("festivals-rap", "Festivals rap"),
    "Jazz": ("festivals-jazz", "Festivals de jazz"),
    "Musique classique": ("festivals-musique-classique", "Festivals de musique classique"),
    "Musiques du monde": ("festivals-musiques-du-monde", "Festivals de musiques du monde"),
    "Techno": ("festivals-techno", "Festivals techno"),
    "Hip-hop": ("festivals-hip-hop", "Festivals hip-hop"),
    "Musiques actuelles": ("festivals-musiques-actuelles", "Festivals de musiques actuelles"),
    "Chanson": ("festivals-chanson", "Festivals de chanson"),
    "Indie": ("festivals-indie", "Festivals indie"),
    "Soul": ("festivals-soul", "Festivals soul"),
    "Festival en montagne": ("festivals-musique-en-montagne", "Festivals de musique en montagne"),
    "Metal": ("festivals-metal", "Festivals metal"),
    "House": ("festivals-house", "Festivals house"),
}
REGION_PREP = {"Grand Est": "dans le Grand Est", "Pays de la Loire": "dans les Pays de la Loire",
               "Bruxelles-Capitale": "à Bruxelles"}
# Comment les gens nomment ces régions dans Google (Search Console, 30/11/2026 : « festival sud de la france »,
# « festival cote d'azur ») : ajouté au titre quand il tient, à la description et au premier paragraphe.
REGION_ZONE = {"Occitanie": "sud de la France",
               "Provence-Alpes-Côte d'Azur": "sud de la France"}


def slugify(s):
    import re
    return re.sub(r"[^a-z0-9]+", "-", norm(s)).strip("-")


def resume(f):
    """Deux premières phrases de la présentation de la fiche, pour les pages de région (chaque festival n'est que dans une région)."""
    t = (f.get("about") or "").strip()
    ph = re.findall(r".+?[.!?](?=\s+[A-ZÀ-Ý0-9«]|$)", t)
    out = " ".join(x.strip() for x in ph[:2]) if ph else t
    return out if len(out) <= 320 else (ph[0].strip() if ph else out[:317] + "…")


def calendrier(lst):
    """Saison mois par mois, tirée des dates des fiches ; les dates à confirmer sont listées à part."""
    par = {}
    sans = []
    for f in lst:
        ms = f.get("mois") or []
        if f.get("status") != "Dates annoncées" or not ms:
            sans.append(f)
            continue
        par.setdefault(ms[0], []).append(f)
    if len(par) < 2:
        return ""
    lis = ""
    for m in MOIS_ORDRE:
        if m in par:
            fs = sorted(par[m], key=tri_key)
            lis += (f'<li><b>{esc(m.capitalize())}</b> : ' + " ; ".join(
                f'<a href="{f["slug"]}.html">{esc(f["name"])}</a> ({esc(f.get("city") or "")}, {esc(f.get("dates") or "")})' for f in fs) + "</li>\n")
    if sans:
        lis += '<li><b>Dates à confirmer</b> : ' + " ; ".join(f'<a href="{f["slug"]}.html">{esc(f["name"])}</a>' for f in sans) + "</li>\n"
    return f'<section class="box saison"><h2>Calendrier de la saison</h2>\n<ul>\n{lis}</ul></section>\n'


def group_defs(fests):
    """Pages de listes (par mois, style, région, pays), uniquement quand elles ont assez de festivals pour ne pas être creuses."""
    defs = []
    fests = [f for f in fests if f.get("type") != "concert"]  # les concerts n'entrent pas dans les listes de festivals
    for m in MOIS_ORDRE:
        lst = [f for f in fests if m in (f.get("mois") or [])]
        if len(lst) >= MIN_MOIS:
            defs.append({"slug": f"festivals-musique-{slugify(m)}", "h1": f"Festivals de musique en {m}",
                         "kind": "mois", "label": m.capitalize(), "list": lst, "ou": f"en {m}", "mois": m})
    counts = {}
    for f in fests:
        for g in (f.get("genres") or []):
            counts[g] = counts.get(g, 0) + 1
    for g, (slug, h1) in GENRE_PAGES.items():
        lst = [f for f in fests if g in (f.get("genres") or [])]
        if len(lst) >= MIN_GENRE:
            defs.append({"slug": slug, "h1": h1, "kind": "style", "label": h1.replace("Festivals de ", "").replace("Festivals ", "").capitalize(),
                         "list": lst, "ou": f"dans le style « {g} »"})
    lst = [f for f in fests if f.get("country") == "Belgique"]
    if len(lst) >= MIN_REGION:
        defs.append({"slug": "festivals-musique-belgique", "h1": "Festivals de musique en Belgique", "kind": "lieu",
                     "label": "Belgique", "list": lst, "ou": "en Belgique"})
    for r in sorted({f.get("region") for f in fests if f.get("region")}, key=norm):
        lst = [f for f in fests if f.get("region") == r]
        if len(lst) >= MIN_REGION:
            ou = REGION_PREP.get(r, f"en {r}")
            defs.append({"slug": f"festivals-musique-{slugify(r)}", "h1": f"Festivals de musique {ou}", "kind": "lieu",
                         "label": r, "list": lst, "ou": ou, "zone": REGION_ZONE.get(r)})
    # Pages d'intention : ce que les gens tapent vraiment (« festival pas cher », « festival juillet Bretagne », « festival rock juillet »).
    # Seuils plus hauts que les autres listes pour ne jamais publier de page creuse.
    lst = [f for f in fests if prix_num(f) is not None and prix_num(f) <= BUDGET_MAX]
    if len(lst) >= MIN_BUDGET:
        defs.append({"slug": "festivals-pas-chers", "h1": f"Festivals pas chers : billet à {BUDGET_MAX} € ou moins", "kind": "budget",
                     "label": f"{BUDGET_MAX} € ou moins", "list": lst, "ou": f"avec un billet d'entrée à {BUDGET_MAX} € ou moins", "tri": "prix"})
    # Page « gratuits » demandée par Florent le 04/12/2026 : seulement les festivals dont le libellé de prix dit
    # « gratuit » ou « entrée libre » (is_free), même s'ils sont peu nombreux.
    lst = [f for f in fests if is_free(f)]
    if lst:
        defs.append({"slug": "festivals-gratuits", "h1": "Festivals de musique gratuits", "kind": "budget", "free": True,
                     "label": "Gratuits", "list": lst, "ou": "en entrée libre"})
    for m in MOIS_ORDRE:
        for r in sorted({f.get("region") for f in fests if f.get("region")}, key=norm):
            lst = [f for f in fests if m in (f.get("mois") or []) and f.get("region") == r]
            if len(lst) >= MIN_COMBO_REGION:
                ou = f"en {m} " + REGION_PREP.get(r, f"en {r}")
                defs.append({"slug": f"festivals-{slugify(m)}-{slugify(r)}", "h1": f"Festivals {ou}", "kind": "combo",
                             "label": f"{m.capitalize()} · {r}", "list": lst, "ou": ou, "mois": m, "region": r})
    for m in ("juin", "juillet", "août"):
        for g, (slug, h1) in GENRE_PAGES.items():
            lst = [f for f in fests if m in (f.get("mois") or []) and g in (f.get("genres") or [])]
            if len(lst) >= MIN_COMBO_GENRE:
                defs.append({"slug": f"{slug}-{slugify(m)}", "h1": f"{h1} en {m}", "kind": "combo",
                             "label": f"{h1.replace('Festivals de ', '').replace('Festivals ', '').capitalize()} · {m}",
                             "list": lst, "ou": f"dans le style « {g} » en {m}"})
    # Style × Belgique (Search Console, 30/11/2026 : « festival rock belgique », « festival belgique 2027 »)
    for g, (slug, h1) in GENRE_PAGES.items():
        lst = [f for f in fests if f.get("country") == "Belgique" and g in (f.get("genres") or [])]
        if len(lst) >= MIN_COMBO_GENRE:
            defs.append({"slug": f"{slug}-belgique", "h1": f"{h1} en Belgique", "kind": "combo",
                         "label": f"{h1.replace('Festivals de ', '').replace('Festivals ', '').capitalize()} · Belgique",
                         "list": lst, "ou": f"dans le style « {g} » en Belgique"})
    return defs + P.defs_en_plus(sys.modules[__name__], fests)


# Tri des listes pour Google (16/12/2026) : 23 pages sur 27 inspectées étaient sorties de l'index, et les listes
# n'avaient que 6 % de texte propre. Les listes contenues dans une autre restent en ligne, à la même adresse,
# mais en noindex et hors sitemap. Pour en remettre une dans Google : l'ajouter à COMBOS_INDEXES ou la retirer ci-dessous.
COMBOS_INDEXES = {"festivals-juillet-occitanie", "festivals-juillet-bretagne"}  # 5 clics ou plus en 28 jours
LISTES_HORS_INDEX = {
    "festivals-pres-de-paris", "festivals-pres-de-bruxelles", "festivals-pres-de-marseille", "festivals-pres-de-nantes",  # = page de la région
    "festivals-soul", "festivals-musiques-actuelles",
}
MIN_MOIS_INDEX = 5  # en dessous, une page de mois est trop courte pour Google


def indexable(d):
    """Cette page de liste doit-elle être proposée à Google ?"""
    if d["slug"] in LISTES_HORS_INDEX:
        return False
    if d["kind"] == "combo":
        return d["slug"] in COMBOS_INDEXES
    return d["kind"] != "mois" or len(d["list"]) >= MIN_MOIS_INDEX


def group_title(h1, an=None, geo=""):
    """Titre d'une page de liste : avec l'année des dates confirmées et la zone quand ça tient en 60 caractères."""
    noms = [f"{h1} {an}", h1] if an else [h1]
    for nom in noms:
        for t in ((f"{nom}{geo} : dates, prix", f"{nom}{geo}") if geo else ()) + (f"{nom} : dates, prix | {SITE}", f"{nom} | {SITE}"):
            if len(t) <= 60:
                return t
    return h1 if len(h1) <= 60 else h1[:60]


def nav_groups(defs, current=None):
    blocs = [("mois", "Par mois"), ("style", "Par style"), ("lieu", "Par lieu"), ("budget", "Par budget"), ("proche", "Près d'une grande ville, avec camping"), ("combo", "Par mois et région ou style")]
    out = ""
    for kind, titre in blocs:
        items = [d for d in defs if d["kind"] == kind]
        if not items:
            continue
        lis = "".join(
            (f'<li><span class="cur">{esc(d["label"])} <b>{len(d["list"])}</b></span></li>' if d["slug"] == current
             else f'<li><a href="{d["slug"]}.html">{esc(d["label"])} <b>{len(d["list"])}</b></a></li>') for d in items)
        out += f'<h3>{titre}</h3><ul class="chips-nav">{lis}</ul>\n'
    return out


def voir_aussi(f, defs):
    """Liens vers les pages de listes proposées à Google qui contiennent ce festival (mois, styles, lieu, budget).
    Avant le 04/12/2026 : deux styles et deux pages d'intention au plus. Search Console montrait alors une vingtaine
    de pages de listes sans aucune impression, peu liées depuis les fiches. Depuis le 16/12/2026, les listes hors
    index ne sont plus liées ici : elles restent accessibles depuis « Explorer d'autres festivals » sur les listes."""
    ordre = {"mois": 0, "style": 1, "lieu": 2, "budget": 3, "combo": 4}
    links = [f'<a href="{d["slug"]}.html">{esc(d["h1"])}</a>'
             for d in sorted((d for d in defs if f in d["list"] and indexable(d)), key=lambda d: ordre.get(d["kind"], 9))]
    return ("<p class=\"small see\">Voir aussi : " + " · ".join(links) + "</p>") if links else ""


def group_page(d, defs, fests):
    if d.get("tri") == "prix":
        lst = sorted(d["list"], key=lambda f: (prix_num(f), tri_key(f)))
    elif d.get("ville"):
        lst = sorted(d["list"], key=lambda f: (round(P.km(d["centre"], f["geo"])), tri_key(f)))
    else:
        lst = sorted(d["list"], key=lambda f: (-(f.get("visiteurs") or 0), tri_key(f)))
    n = len(lst)
    conf = [f for f in lst if f.get("status") == "Dates annoncées"]
    gros = sorted([f for f in lst if f.get("visiteurs")], key=lambda f: -f["visiteurs"])[:3]
    prix = [(prix_num(f), f) for f in lst if prix_num(f) is not None]
    free = [f for f in lst if is_free(f)]
    zone = d.get("zone")
    p1 = f"{n} festivals de musique sont référencés {d['ou']}{(' (' + zone + ')') if zone else ''} sur {SITE}, dont {len(conf)} aux dates de la prochaine édition déjà confirmées par une source officielle."
    if gros:
        p1 += " Les plus gros d'après la fréquentation publiée de leur dernière édition : " + ", ".join(
            f"{g['name']} (environ {fmt_n(g['visiteurs'])} visiteurs)" for g in gros) + "."
    bits = []
    if d.get("free"):
        prix = free = []
        bits.append("Entrée libre d'après le site officiel ou la dernière édition : vérifie sur la fiche de chaque festival, certains concerts ou espaces peuvent rester payants.")
    if prix:
        pm, fm = min(prix, key=lambda x: x[0])
        bits.append(f"Le ticket d'entrée le plus bas relevé : {fm['name']}, {fm.get('price_label') or str(pm) + ' €'}, d'après la dernière grille tarifaire publiée.")
    if free:
        bits.append(f"{len(free)} festival{'s' if len(free) > 1 else ''} à entrée libre.")
    if d["kind"] in ("style", "lieu", "budget", "proche"):
        cnt = {}
        for f in lst:
            for m in (f.get("mois") or []):
                cnt[m] = cnt.get(m, 0) + 1
        if cnt:
            top = max(MOIS_ORDRE, key=lambda m: cnt.get(m, 0))
            bits.append(f"Le mois le plus chargé est {top} ({cnt[top]} festivals).")
    p2 = " ".join(bits)
    if d.get("ville"):
        tr = [P.trajet(f) for f in lst]
        na, nn, loin = sum(1 for a, z in tr if a or z), sum(1 for a, z in tr if z), lst[-1]
        p1 = (f"{n} festivals à moins de {P.RAYON_PROCHE} km de {d['ville']}, du plus proche au plus éloigné ({loin['name']}, {round(P.km(d['centre'], loin['geo']))} km). "
              f"{len(conf)} ont des dates confirmées. {na} donnent un trajet sans voiture" + (f", dont {nn} avec une info sur le retour de nuit." if nn else "."))
    petit = d.get("mois") and n <= 8
    plus = P.bloc_trajets(sys.modules[__name__], d, lst) if d.get("ville") else (
        P.bloc_bref(sys.modules[__name__], d, lst) + P.bloc_voisins(sys.modules[__name__], d, lst, fests) if petit else "")
    rows = "".join(carte_fest(f, titre="h2", complet="lieu" if d["kind"] == "lieu" else True) for f in lst)
    an = annee_cible(d["list"])
    tete = f"{n} festivals de musique {d['ou']}" + (f" ({zone})" if zone else "") + (f" {an}" if an else "")
    fin = f" Dates, prix et accès, dont {len(conf)} aux dates confirmées."
    desc = f"{tete} :{fin}"
    noms = []
    for g in lst:
        if len(noms) == 4:
            break
        cand = noms + [g.get("short") or g["name"]]
        essai = f"{tete} : {', '.join(cand)}…{fin}"
        if len(essai) > 160:
            continue  # nom trop long : on essaie le suivant au lieu de s'arrêter (descriptions < 140)
        noms = cand
    if noms:
        desc = f"{tete} : {', '.join(noms)}…{fin}"
    desc = desc if len(desc) <= 160 else desc[:157] + "…"
    titre = group_title(d["h1"], annee_cible(d["list"]), " en France et Belgique" if d["kind"] in ("mois", "style") else (f" ({zone})" if zone else ""))
    if d.get("ville"):
        titre = f"Festivals près de {d['ville']}{f' {an}' if an else ''} : y aller sans voiture"
        desc = f"{n} festivals à moins de {P.RAYON_PROCHE} km de {d['ville']}, classés par distance : gare, métro, navettes, retour de nuit, dates{f' {an}' if an else ''} et prix."
    url = f"{BASE_URL}/{d['slug']}.html"
    ld = '<script type="application/ld+json">' + json.dumps({"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": 1, "name": "Accueil", "item": f"{BASE_URL}/"},
        {"@type": "ListItem", "position": 2, "name": d["h1"], "item": url}]}, ensure_ascii=False).replace("</", "<\\/") + "</script>\n"
    ld += '<script type="application/ld+json">' + json.dumps({"@context": "https://schema.org", "@type": "ItemList", "name": d["h1"],
        "numberOfItems": n, "itemListElement": [{"@type": "ListItem", "position": i + 1, "name": f["name"], "url": f'{BASE_URL}/{f["slug"]}.html'} for i, f in enumerate(lst)]}, ensure_ascii=False).replace("</", "<\\/") + "</script>\n"
    page = head(titre, desc, url, ("" if indexable(d) else '<meta name="robots" content="noindex">\n') + ld)
    page += f'''<main id="contenu" class="wrap fiche groupe">
<div class="bandeau"><nav class="crumb" aria-label="Fil d'Ariane"><a href="index.html">Accueil</a> › <span>{esc(d["h1"])}</span></nav>
<h1>{esc(d["h1"])}</h1>
<p class="lead">{esc(p1)}</p>
{('<p>' + esc(p2) + '</p>') if p2 else ""}{'<p><a class="btn ghost" href="#sans-voiture">Voir les trajets sans voiture</a></p>' if d.get("ville") and plus else ""}</div>
<div class="grid{" detail" if d["kind"] == "lieu" else ""}">
{rows}</div>
{plus}{calendrier(lst) if d["kind"] == "lieu" or d.get("ville") else ""}<section class="box explore"><h2>Explorer d'autres festivals</h2>
{nav_groups(defs, d["slug"])}<p><a href="explorer.html">Voir tous les festivals, avec filtres et carte</a></p></section>
<p class="small">Les dates marquées « à confirmer » n'ont pas encore été annoncées par une source officielle : vérifiez toujours sur le site du festival avant d'acheter un billet.</p>
</main>
{foot()}
</body></html>
'''
    return page


FAVICON = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64">
<rect width="64" height="64" rx="14" fill="#234b57"/>
<path d="M32 10l5.5 16.5L54 32l-16.5 5.5L32 54l-5.5-16.5L10 32l16.5-5.5z" fill="#ff5f52"/>
</svg>
"""


# Mode clair / sombre : suit le réglage de l'appareil, sauf si le visiteur a choisi avec le bouton (choix gardé
# dans son navigateur). Dans l'en-tête et non dans script.js : toutes les pages ne le chargent pas, et la couleur
# doit être posée avant l'affichage. Sans JavaScript : mode clair, pas de bouton.
THEME_BTN = ('<button class="theme" type="button" aria-label="Passer en mode sombre" title="Passer en mode sombre">'
             + ic("lune").replace('class="i"', 'class="i i-lune"') + ic("soleil").replace('class="i"', 'class="i i-soleil"') + "</button>")
THEME_JS = '''<script>(function(){var h=document.documentElement,K="fg-theme",q=window.matchMedia&&matchMedia("(prefers-color-scheme: dark)");function lu(){try{var v=localStorage.getItem(K);return v==="dark"||v==="light"?v:""}catch(e){return ""}}function pose(t){h.setAttribute("data-theme",t);var m=document.querySelector("meta[name=theme-color]");if(m)m.content=t==="dark"?"#0b0b0b":"#ffffff";var b=document.querySelector(".theme"),l=t==="dark"?"Passer en mode clair":"Passer en mode sombre";if(b){b.setAttribute("aria-label",l);b.title=l}}function maj(){pose(lu()||"dark")}maj();document.addEventListener("DOMContentLoaded",maj);addEventListener("pageshow",maj);addEventListener("storage",maj);if(q&&q.addEventListener)q.addEventListener("change",maj);document.addEventListener("click",function(e){if(!e.target.closest||!e.target.closest(".theme"))return;var t=h.getAttribute("data-theme")==="dark"?"light":"dark";try{localStorage.setItem(K,t)}catch(x){}pose(t)})})();</script>'''


MENU = [("explorer.html", "Explorer"), ("explorer.html?vue=carte", "Carte"), ("artistes.html", "Artistes"), ("guide-festival.html", "Guide pratique")]


def menu(canonical):
    ici = canonical.rsplit("/", 1)[-1]
    return "".join(f'<a href="{u}"{" aria-current=" + chr(34) + "page" + chr(34) if u == ici else ""}>{n}</a>' for u, n in MENU)


def head(title, desc, canonical, extra=""):
    return f'''<!DOCTYPE html>
<html lang="fr">
<head>
<meta charset="utf-8">
<script>try{{document.documentElement.classList.add("js");if(sessionStorage.getItem("fg-vu"))document.documentElement.classList.add("vu");sessionStorage.setItem("fg-vu","1")}}catch(e){{}}</script>
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="theme-color" content="#ffffff">
{THEME_JS}
<meta name="google-site-verification" content="-dZV6mVuMr0xR11z0I5KrbklOmMtcFE7X_o8ikekrAo" />
<meta name="google-site-verification" content="5xCTOPiFWbg2MLwQC0pUDpysYnz3dnjGqJgbENc3qoE" />
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<link rel="canonical" href="{esc(canonical)}">
<link rel="icon" href="favicon.svg" type="image/svg+xml">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:type" content="website">
<meta property="og:locale" content="fr_FR">
<meta property="og:site_name" content="{SITE}">
<meta property="og:url" content="{esc(canonical)}">
<meta property="og:image" content="{BASE_URL}/og-image.png">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="{SITE} : dates, lieux, prix et line-up des grands festivals">
<meta name="twitter:card" content="summary_large_image">
<link rel="preload" href="fonts/big-shoulders-display.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="style.css?v={CSS_V}">
<script>(function(){{var K="fg-vt-last",h=document.documentElement;function idx(){{var t=history.state;return t&&typeof t==="object"?t.fgi:undefined}}function sens(){{try{{var c=idx(),l=+sessionStorage.getItem(K);h.classList.toggle("vt-retour",c!==undefined&&!!l&&c<l)}}catch(x){{}}}}sens();try{{if(idx()===undefined){{var n=(+sessionStorage.getItem("fg-vt-max")||0)+1;sessionStorage.setItem("fg-vt-max",n);var t=history.state&&typeof history.state==="object"?history.state:{{}};t.fgi=n;history.replaceState(t,"")}}}}catch(x){{}}function quitte(){{try{{var i=idx();if(i!==undefined)sessionStorage.setItem(K,i)}}catch(x){{}}}}addEventListener("pageswap",quitte);addEventListener("pagehide",quitte);addEventListener("pageshow",function(e){{if(e.persisted)sens()}})}})();</script>
{extra}</head>
<body>
<a class="skip" href="#contenu">Aller au contenu</a>
<header class="top"><div class="wrap"><a class="brand" href="index.html">Festi<span>Guide</span></a><nav id="menu" aria-label="Principal">{menu(canonical)}</nav>
<div class="outils"><a class="ico" href="explorer.html#q" aria-label="Rechercher">{ic("loupe")}</a><a class="ico nav-liste" href="ma-liste.html">{ic("heart")}<span class="nl-t">Ma liste</span><span class="fav-n" hidden></span></a>{THEME_BTN}<button type="button" class="ico burger" aria-expanded="false" aria-controls="menu" aria-label="Menu">{ic("liste")}</button></div></div></header>
'''


def foot(scripts=""):
    return f'''<footer><div class="wrap">
<div class="foot-id"><a class="brand" href="index.html">Festi<span>Guide</span></a>
<p>Informations rassemblées le {UPDATED} depuis des sources publiques, citées en bas de chaque fiche. Dates, prix et programmations changent souvent : vérifiez toujours sur le site officiel avant d'acheter un billet. {SITE} n'est affilié à aucun festival et ne vend aucun billet.</p></div>
<nav class="foot-nav" aria-label="Le site"><b>Le site</b><a href="explorer.html">Explorer les festivals</a><a href="explorer.html?vue=carte">Carte</a><a href="trouver-mon-festival.html">Trouver mon festival</a><a href="artistes.html">Artistes</a><a href="comparer.html">Comparer</a><a href="ma-liste.html">Ma liste</a></nav>
<nav class="foot-nav" aria-label="Préparer"><b>Préparer</b><a href="guide-festival.html">Guide pratique</a><a href="{GUIDE_SLUG}">Guide sécurité</a><a href="festivals-avec-camping.html">Avec camping</a><a href="festivals-gratuits.html">Gratuits</a><a href="festivals-pas-chers.html">Pas chers</a></nav>
<nav class="foot-nav" aria-label="Informations"><b>Informations</b><a href="a-propos.html">À propos et sources</a><a href="mailto:{CONTACT}">Contact</a><a href="mentions-legales.html">Mentions légales</a><a href="conditions-utilisation.html">Conditions d'utilisation</a><a href="confidentialite.html">Confidentialité</a><a href="cookies.html">Cookies</a></nav>
<p class="foot-copy">© 2026 {SITE} — Éditeur : {EDITEUR}</p>
</div></footer>
<script defer src="script.js?v={JS_V}" data-index="index-festivals.js?v={IDX_V}"></script>{scripts}
''' + (f'<script data-goatcounter="https://{GOATCOUNTER}.goatcounter.com/count" async src="goatcounter.js"></script>\n' if GOATCOUNTER else "")


def newsletter_form(f=None, genres=()):
    """Formulaire d'alerte Brevo, en HTML simple : aucun script tiers, rien n'est envoyé avant le clic sur « S'inscrire ».
    Brevo envoie ensuite un e-mail de confirmation (double opt-in, à activer dans Brevo)."""
    if not NEWSLETTER_ACTION:
        return ""
    if f:
        titre = ("Être prévenu quand les dates sont confirmées" if not f.get("iso")
                 else "Être prévenu des nouveautés : artistes, billets, infos pratiques")
        extra = f'<input type="hidden" name="FESTIVAL" value="{esc(f["slug"])}">'
        ctx = f"fiche-{f['slug']}"
    else:
        titre = "Alerte festivals : un e-mail quand de nouvelles dates sont confirmées"
        opts = "".join(f"<option>{esc(g)}</option>" for g in genres)
        extra = (f'<label class="nl-l">Ton style préféré (facultatif)<select name="STYLE"><option value="">Tous les styles</option>{opts}</select></label>'
                 if genres else "")
        ctx = "accueil"
    return f'''<section class="nl" aria-labelledby="nl-t-{ctx}">
<h2 id="nl-t-{ctx}">{esc(titre)}</h2>
<p class="small">Un e-mail seulement quand il y a du nouveau. Pas de pub, désinscription en un clic.</p>
<form method="POST" action="{esc(NEWSLETTER_ACTION)}" data-goatcounter-click="newsletter-{esc(ctx)}">
<label class="nl-l">Ton e-mail<input type="email" name="EMAIL" required autocomplete="email" placeholder="toi@exemple.fr"></label>
{extra}
<input type="text" name="email_address_check" value="" class="nl-hp" tabindex="-1" autocomplete="off" aria-hidden="true">
<input type="hidden" name="locale" value="fr">
<input type="hidden" name="html_type" value="simple">
<input type="hidden" name="SOURCE" value="{esc(ctx)}">
<label class="nl-ok"><input type="checkbox" name="OPT_IN" value="1" required><span>J'ai 15 ans ou plus et j'accepte de recevoir les alertes {SITE} par e-mail. Je peux me désinscrire à tout moment. Détails dans la <a href="confidentialite.html">politique de confidentialité</a>.</span></label>
<button type="submit" class="btn">S'inscrire</button>
</form>
</section>
'''


def euros(v):
    """Montant d'un relevé (« 59,90 € » → 59.9). None si la case ne contient pas un prix seul."""
    m = re.fullmatch(r"(\d+(?:,\d+)?) €", v)
    return float(m.group(1).replace(",", ".")) if m else None


def releves_html(f):
    """« Évolution des prix » : les prix lus à deux dates, saisis dans la fiche. Seul l'écart est calculé."""
    r = f.get("releves")
    if not r:
        return ""
    lignes = ""
    for lab, avant, apres in r["lignes"]:
        x, y = euros(avant), euros(apres)
        ec = "" if x is None or y is None else "stable" if x == y else ("+" if y > x else "−") + fmt_prix(abs(y - x))
        lignes += f'<tr><th scope="row">{esc(lab)}</th><td>{esc(avant)}</td><td>{esc(apres)}</td><td>{ec}</td></tr>'
    d1, d2 = r["dates"]
    return (f'<section class="box" id="evolution"><h2>{ic("euro")}Évolution des prix</h2><table class="evo"><thead><tr><th scope="col">Billet</th>'
            f'<th scope="col">{esc(d1)}</th><th scope="col">{esc(d2)}</th><th scope="col">Écart</th></tr></thead><tbody>{lignes}</tbody></table>'
            f'<p class="small">{esc(r["note"])}</p></section>\n')


def calendrier_html(f):
    """« Ce qui sort, et quand » : dates d'annonce de l'édition passée et ce qui est publié pour la suivante, saisis dans la fiche."""
    c = f.get("calendrier")
    if not c:
        return ""
    d1, d2 = c["dates"]
    lignes = "".join(f'<tr><th scope="row">{esc(e)}</th><td>{esc(a)}</td><td>{esc(b)}</td></tr>' for e, a, b in c["lignes"])
    return (f'<section class="box" id="calendrier"><h2>{ic("cal")}Ce qui sort, et quand</h2><table class="evo cal"><thead><tr><th scope="col">Étape</th>'
            f'<th scope="col">{esc(d1)}</th><th scope="col">{esc(d2)}</th></tr></thead><tbody>{lignes}</tbody></table>'
            f'<p class="small">{esc(c["note"])}</p></section>\n')


def exemples_html(f):
    """Exemples de budget : uniquement des prix publiés, le total est leur somme."""
    out = ""
    for e in f.get("exemples") or []:
        total = sum(euros(m) for _, m in e["lignes"])
        li = "".join(f'<tr><th scope="row">{esc(a)}</th><td>{esc(m)}</td></tr>' for a, m in e["lignes"])
        out += (f'<table class="evo"><caption>{esc(e["titre"])}</caption><tbody>{li}</tbody>'
                f'<tfoot><tr><th scope="row">Total</th><td>{fmt_prix(total)}</td></tr></tfoot></table>')
    return f'<h3>Exemples avec les prix publiés</h3>{out}<p class="small">{esc(f["exemples_note"])}</p><h3>Avec tes montants</h3>' if out else ""


def budget_fields(f):
    """Champs du calculateur de budget : le visiteur saisit ses montants, le site n'estime rien.
    Le billet n'est prérempli que si un tarif a été relevé (prix le plus bas, à ajuster)."""
    pn = prix_num(f)
    pre = f' value="{pn:g}"' if pn else ""
    hint = (f'<span class="small">Prix le plus bas relevé : {esc(f.get("price_label") or pn)}. À ajuster.</span>' if pn
            else '<span class="small">Tarifs détaillés dans la fiche, plus haut.</span>' if f.get("prices")
            else '<span class="small">Tarif non relevé : consulte le site officiel.</span>')
    fo = T.formules(sys.modules[__name__], f)
    choix = ""
    if len(fo) > 1:
        dj, an = duree(f), tarif_annee(f)
        x0 = pn if any(p == pn for _, p, _ in fo) else fo[0][1]
        opt = "".join(f'<option value="{p:g}"{" selected" if p == x0 else ""}>{"1 jour" if j == 1 else f"Pass {j} jours"} : {"dès " if d else ""}{fmt_prix(p)}</option>' for j, p, d in fo)
        choix = (f'<label class="bf" for="b-form">Formule</label><select class="bi" id="b-form">{opt}<option value="">Autre montant</option></select>'
                 f'<span class="small">Plein tarif le moins cher relevé pour chaque durée{f" ({an})" if an else ""}, hors billets épuisés.{" Ce sont les prix d’une édition passée." if an and an != (f.get("iso") or ["2027"])[0][:4] else ""}{f" Le festival dure {dj} jours." if dj and dj > 1 else ""}</span>')
        pre = f' value="{x0:g}"'
        hint = ""
    rows = [("b-pers", "Personnes", ' value="1" min="1" max="20"', ""),
            ("b-bil", "Billet (par personne, €)", pre + ' min="0"', hint),
            ("b-trans", "Transport aller-retour (par personne, €)", ' min="0"', ""),
            ("b-loge", "Camping ou hébergement (par personne, €)", ' min="0"', ""),
            ("b-vie", "Repas, boissons, sur place (par personne, €)", ' min="0"', "")]
    out = "".join(f'<label class="bf" for="{i}">{t}</label><input class="bi" id="{i}" type="number" inputmode="decimal" step="any"{a}>{h}' for i, t, a, h in rows)
    return f'<div class="budget" data-budget>{choix}{out}</div>'


def build(fests):
    global UPDATED
    OUT.mkdir(parents=True, exist_ok=True)
    LASTMOD = fiche_dates(fests)  # empreinte des données brutes : la typographie ci-dessous ne change pas « Mis à jour le »
    fests = [dict(f, **{k: premier(f[k]) for k in ("dates", "last_dates") if f.get(k)}) for f in fests]
    UPDATED = date_fr(max(LASTMOD.values()))
    fests = sorted(fests, key=tri_key)
    defs = group_defs(fests)
    P.preparer(sys.modules[__name__], fests)

    mois_dispo = [m for m in MOIS_ORDRE if any(m in (f.get("mois") or []) for f in fests)]
    regions = sorted({f.get("region") for f in fests if f.get("region")}, key=norm)

    # ---------- page d'accueil ----------
    import datetime
    jour = datetime.date.today().isoformat()
    dispo = {d["slug"] for d in defs}
    vrais = [f for f in fests if f.get("type") != "concert"]
    mcount = {m: sum(1 for f in fests if m in (f.get("mois") or [])) for m in mois_dispo}

    def lien_mois(m):
        s = f"festivals-musique-{slugify(m)}"
        return f"{s}.html" if s in dispo else f"explorer.html?mois={m}"
    months_html = "".join(f'<a class="mt" href="{lien_mois(m)}"><span>{ABBR.get(m, m)}</span><b>{mcount[m]}<i> festival{"s" if mcount[m] > 1 else ""}</i></b></a>' for m in mois_dispo)
    styles_html = "".join(f'<li><a href="{d["slug"]}.html">{esc(d["label"])} <b>{len(d["list"])}</b></a></li>'
                          for d in sorted((d for d in defs if d["kind"] == "style"), key=lambda d: -len(d["list"])))
    villes = {re.sub(r"\s*\(.*?\)", "", f["city"]) for f in fests if f.get("city")}
    nb_art = len({M.norm(M.decoupe_artiste(a)[0]) for f in fests if M.statut_lineup(f) == "annoncee" for a in f["lineup"]})
    chiffres = '<ul class="chiffres">' + "".join(
        f'<li><b>{n}</b><span>{esc(t)}</span></li>' for n, t in [
            (len(vrais), "festivals"), (sum(1 for f in fests if f.get("iso")), "dates confirmées"), (len(villes), "villes"), (nb_art, "artistes annoncés")]) + '</ul>'
    opt = lambda vals: "".join(f"<option>{esc(v)}</option>" for v in vals)
    cartes = lambda l: "".join(carte_fest(f) for f in l)
    prochains = [f for f in vrais if f.get("iso") and f["iso"][1] >= jour][:14]
    gros = sorted((f for f in vrais if f.get("visiteurs") and f.get("iso")), key=lambda f: -f["visiteurs"])[:8]
    pris = {f["slug"] for f in gros + prochains[:8]}
    lineups = sorted((f for f in vrais if M.statut_lineup(f) == "annoncee" and f["slug"] not in pris and affiche_src(f)),
                     key=lambda f: (LASTMOD[f["slug"]], len(f["lineup"])), reverse=True)[:8]
    an = annee_cible(fests)
    idx = head(
        f"Festivals de musique {an} : dates et prix | {SITE}" if an else f"{len(fests)} festivals de musique : dates, prix | {SITE}",
        f"{len(fests)} festivals et concerts en France et en Belgique classés par date : dates 2027, lieu, prix, line-up, accès et site officiel. Rock, électro, rap, jazz.",
        f"{BASE_URL}/",
        # Validation Bing Webmaster Tools : à garder en ligne, sinon Bing retire l'accès
        extra='<meta name="msvalidate.01" content="2E24F25867DDFE24180E3C5AF7DFE87C" />\n<script type="application/ld+json">' + json.dumps({"@context": "https://schema.org", "@graph": [
            {"@type": "WebSite", "@id": BASE_URL + "/#site", "name": SITE, "url": BASE_URL + "/", "inLanguage": "fr-FR", "description": "Guide gratuit des festivals de musique en France et en Belgique.", "publisher": {"@id": BASE_URL + "/#editeur"}},
            {"@type": "Organization", "@id": BASE_URL + "/#editeur", "name": SITE, "url": BASE_URL + "/", "logo": BASE_URL + "/favicon.svg", "email": CONTACT}]}, ensure_ascii=False).replace("</", "<\\/") + "</script>\n")
    idx += f'''<main id="contenu">
<section class="hero"><picture class="photo"><source media="(max-width:979px)" srcset="photos/accueil-mobile-800.webp 800w, photos/accueil-mobile-1400.webp 1400w" sizes="100vw" width="800" height="500"><img src="photos/accueil-video-1920.webp" srcset="photos/accueil-video-1200.webp 1200w, photos/accueil-video-1920.webp 1920w" sizes="100vw" width="1920" height="942" alt="Grande scène d'un festival de musique en plein air" fetchpriority="high"></picture>
<div class="wrap"><div class="boite">
<h1>Trouve ton prochain festival</h1>
<p class="accroche">Dates, prix, programmation et accès des festivals de musique en France et en Belgique, avec leurs sources.</p>
<form class="filters" id="recherche" role="search" aria-label="Trouver un festival" action="explorer.html" method="get">
<div><input id="q" name="q" type="search" placeholder="Festival, artiste, ville ou style" aria-label="Rechercher un festival, un artiste, une ville ou un style" enterkeyhint="search" data-suggest></div>
<select id="mois" name="mois" aria-label="Mois"><option value="">Mois</option>{"".join(f'<option value="{m}">{m.capitalize()}</option>' for m in mois_dispo)}</select>
<select id="region" name="region" aria-label="Région"><option value="">Région</option>{opt(regions)}</select>
<button type="submit" class="btn" id="voir">Rechercher</button>
<a href="explorer.html?proche=1" id="geo" class="geo-btn" data-goatcounter-click="pres-de-chez-moi">{ic("pin")}Près de chez moi</a>
</form>
</div></div>
<div class="credit"><p class="c-photo"><a href="musilac.html">Musilac</a>, juillet 2026. Photo recadrée : <a href="{PHOTO_SOURCE}" rel="noopener">Hoolen</a>, <a href="https://creativecommons.org/licenses/by/4.0/deed.fr" rel="license noopener">CC BY 4.0</a></p>
<p class="c-video">Vidéo d'illustration : <a href="{VIDEO_SOURCE}" rel="noopener">Tom Fisk, Pexels</a></p>
<button type="button" class="pause" data-video="photos/accueil" hidden>{ic("pause")}{ic("lecture")}<span class="vh">Mettre la vidéo en pause</span></button></div></section>
<section class="carte-s"><div class="wrap"><h2>Les festivals sur la carte</h2>
<p>Touche un point pour voir le festival, ou un département pour savoir combien il en compte.</p>
{chiffres}
<a class="btn" href="explorer.html?vue=carte">Ouvrir la grande carte</a></div>{carte_html(fests)}</section>
<section class="wrap quick" aria-label="Festivals par mois"><div class="months">{months_html}</div></section>
<section class="wrap sec"><div class="sec-t"><h2>Les prochains festivals</h2><a href="explorer.html">Tout voir</a></div>
<div class="grid" data-prochains>{cartes(prochains)}</div></section>
<section class="wrap sec"><div class="sec-t"><h2>Choisis ton style</h2><a href="explorer.html">Tous les filtres</a></div>
<ul class="styles-t">{styles_html}</ul></section>
<section class="wrap sec"><div class="sec-t"><h2>Les plus fréquentés</h2><a href="explorer.html?tri=affluence">Le classement</a></div>
<p>D'après la fréquentation publiée de leur dernière édition, citée sur chaque fiche.</p>
<div class="grid">{cartes(gros)}</div></section>
<section class="wrap sec"><div class="sec-t"><h2>Programmation {an} annoncée</h2><a href="explorer.html?lineup=1">Toutes les programmations</a></div>
<div class="grid">{cartes(lineups)}</div></section>
<section class="wrap sec"><h2 class="vh">Outils</h2><div class="duo duo4">
<a href="trouver-mon-festival.html"><b>Trouve ton festival</b><span>Donne ton style, ton budget et ton mois : chaque proposition dit pourquoi elle te correspond.</span></a>
<a href="artistes.html"><b>Où joue ton artiste ?</b><span>Tape un nom et vois les festivals où il est annoncé, avec le jour quand il est connu.</span></a>
<a href="comparer.html"><b>Compare avant d'acheter</b><span>Quatre festivals côte à côte : dates, prix, camping, artistes en commun.</span></a>
<a href="guide-festival.html"><b>Prépare ton festival</b><span>Budget, camping, transport, équipement et accessibilité, plus le guide sécurité.</span></a></div></section>
<div class="wrap">{actus_html(fests, LASTMOD)}</div>
<div class="wrap">{newsletter_form(None, sorted(Counter(g for f in fests for g in (f.get("genres") or [])), key=lambda g: (-sum(g in (f.get("genres") or []) for f in fests), norm(g)))[:8])}</div>
<section class="wrap note explore"><h2>Explorer par mois, style ou lieu</h2>
{nav_groups(defs)}</section>
<section class="wrap note"><h2>Comment lire ces infos</h2>
<p>Une date est <strong>confirmée</strong> seulement si une source officielle la publie. Sinon la fiche donne le mois habituel et dit « Dates à confirmer ». Les prix et les affiches sont parfois ceux de l'édition précédente : l'année est alors écrite. <a href="a-propos.html">Sources et méthode</a></p>
</section>
</main>
{foot()}</body></html>
'''
    shutil.copytree(Path(__file__).parent / "photos", OUT / "photos", dirs_exist_ok=True)
    (OUT / "index.html").write_text(idx, encoding="utf-8")

    # ---------- fiches ----------
    for f in fests:
        crumb_ld = {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Accueil", "item": f"{BASE_URL}/"},
            {"@type": "ListItem", "position": 2, "name": f["name"], "item": f'{BASE_URL}/{f["slug"]}.html'}]}
        ld = '<script type="application/ld+json">' + json.dumps(crumb_ld, ensure_ascii=False).replace("</", "<\\/") + "</script>\n"
        desc = make_desc(f)
        if f.get("iso"):
            data = {"@context": "https://schema.org", "@type": "MusicEvent" if f.get("type") == "concert" else "Festival", "name": f["name"], "description": desc,
                    "startDate": f["iso"][0], "endDate": f["iso"][1],
                    "eventStatus": "https://schema.org/EventScheduled",
                    "eventAttendanceMode": "https://schema.org/OfflineEventAttendanceMode",
                    "location": {"@type": "Place", "name": f.get("venue") or f.get("city"),
                                 "address": {"@type": "PostalAddress", "addressLocality": re.sub(r"\s*\(.*?\)", "", f.get("city") or ""),
                                             "addressRegion": f.get("region"),
                                             "addressCountry": "BE" if f.get("country") == "Belgique" else "FR"}},
                    "url": f.get("official")}
            if f.get("geo"):
                data["location"]["geo"] = {"@type": "GeoCoordinates", "latitude": f["geo"][0], "longitude": f["geo"][1]}
            # Champs recommandés par Google (Search Console, « Événements ») : seulement avec des données sourcées.
            annee = f["iso"][0][:4]
            aff = AFFICHES.get(f["slug"]) and (AFFICHES_DIR / f'{f["slug"]}.webp').exists()
            data["image"] = [f'{BASE_URL}/affiches/{f["slug"]}.webp' if aff else f"{BASE_URL}/og-image.png"]
            if f.get("official"):
                # Le site officiel est celui de l'organisateur : on le désigne par le nom du festival.
                data["organizer"] = {"@type": "Organization", "name": f["name"], "url": f["official"]}
            if f.get("lineup") and annee in (f.get("lineup_edition") or f.get("last_label") or ""):
                # Line-up de l'édition datée uniquement (pas celui d'une édition passée)
                # Sans la précision entre parenthèses (« Muse (jeudi 15 juillet) » → « Muse »)
                data["performer"] = [{"@type": "PerformingGroup", "name": re.sub(r"\s*\([^()]*\)$", "", a)} for a in f["lineup"]]
            if is_free(f) or (f.get("price_from") is not None and tarif_annee(f) == annee):
                # Prix de l'édition datée uniquement : un tarif d'une édition passée n'est pas une offre
                data["offers"] = {"@type": "Offer", "price": 0 if is_free(f) else f["price_from"], "priceCurrency": "EUR",
                                  "url": f.get("official") or f'{BASE_URL}/{f["slug"]}.html'}
                dispo = disponibilite(f)
                if dispo:
                    data["offers"]["availability"] = f"https://schema.org/{dispo}"
            ld +='<script type="application/ld+json">' + json.dumps(data, ensure_ascii=False).replace("</", "<\\/") + "</script>\n"
        p = head(make_title(f), desc, f'{BASE_URL}/{f["slug"]}.html', ld)
        alt = P.alternatives(sys.modules[__name__], f, fests)
        voisins = "".join(
            f'<li><a href="{g["slug"]}.html">{esc(g["name"])}</a><span class="small">{esc(g.get("city") or "")} · {esc(g.get("dates") or "Dates à confirmer")}</span></li>'
            for g in related(f, [g for g in fests if g["slug"] not in {a["slug"] for a, _ in alt}]))
        prices = f.get("prices") or []
        rows = "".join(f"<tr><td>{esc(a)}</td><td>{esc(b).replace(' €', '&nbsp;€')}</td></tr>" for a, b in prices) \
            or '<tr><td colspan="2">Tarifs pas encore publiés pour la prochaine édition.</td></tr>'
        chips = P.lineup_html(sys.modules[__name__], f)
        acc = "".join(f"<li>{esc(a)}</li>" for a in (f.get("access") or [])) or "<li>Voir le site officiel.</li>"
        tips = "".join(f"<li>{esc(a)}</li>" for a in (f.get("tips") or [])) or "<li>Rien de particulier à signaler.</li>"
        if f["slug"] in VECU_FESTIVALS:
            tips = f'<li>L\'éditeur de {SITE} y a travaillé à la sécurité en 2025 : <a href="{GUIDE_SLUG}#vecu">ses conseils</a></li>' + tips
        src = "".join(f'<li><a href="{esc(u)}" target="_blank" rel="noopener">{esc(t)}</a></li>' for t, u in (f.get("sources") or []))
        # Liens utiles : les plans officiels vont dans « Plan et localisation » (lien, jamais recopiés), le reste dans « Y aller »
        liens = f.get("liens") or []
        plans = [(t, u) for t, u in liens if norm(t).startswith("plan")]
        autres = [(t, u) for t, u in liens if not norm(t).startswith("plan")]
        def plan_type(u):  # type du fichier officiel, d'après l'adresse : le bouton l'annonce
            ext = urllib.parse.urlparse(u).path.lower().rsplit(".", 1)[-1]
            return "PDF" if ext == "pdf" else "image" if ext in ("jpg", "jpeg", "png", "webp", "gif", "svg") else "page web"
        plan_html = ('<p class="plan-links">' + "".join(
            f'<a class="btn ghost" href="{esc(u)}" target="_blank" rel="noopener" data-goatcounter-click="plan-{f["slug"]}">{ic("map")}<span>{esc(t)}<span class="plan-type"> · {plan_type(u)}</span></span>{EXT}</a>'
            for t, u in plans) + '</p><p class="small">Plan publié par le festival, sur son site officiel : il peut changer d\'une édition à l\'autre.</p>'
            '<details class="plan-save"><summary>Garder le plan sur son téléphone ou son ordinateur</summary><ul>'
            '<li><strong>iPhone</strong> : ouvrez le plan, puis touchez Partager et « Enregistrer l\'image » (pour un PDF : « Enregistrer dans Fichiers »).</li>'
            '<li><strong>Android</strong> : ouvrez le plan, puis appui long sur l\'image et « Télécharger l\'image » (pour un PDF : menu à trois points, puis « Télécharger »).</li>'
            '<li><strong>Ordinateur</strong> : ouvrez le plan, puis clic droit et « Enregistrer sous ».</li>'
            '</ul><p class="small">Le fichier reste sur le site du festival : FestiGuide n\'en garde pas de copie.</p></details>') if plans \
            else ('' if f.get("type") == "concert" else '<p class="small">Pas de plan trouvé sur le site officiel pour l\'instant : il paraît en général quelques semaines avant l\'édition.</p>')
        utiles = ('<h3 class="utiles">Pages utiles' + ('' if f.get("type") == "concert" else ' du festival') + '</h3><ul class="src">' + "".join(
            f'<li><a href="{esc(u)}" target="_blank" rel="noopener">{esc(t)}{EXT}</a></li>' for t, u in autres) + '</ul>') if autres else ""
        gen = "".join(f'<span class="tag">{genre_html(g)}</span>' for g in (f.get("genres") or []))
        q = html.escape((f.get("maps_q") or f.get("city") or "").replace(" ", "+"), quote=True)
        official = f.get("official") or ""
        social = re.search(r"//(www\.)?(instagram|facebook)\.com/", official)  # pas de site : la page tenue par le festival n'est pas une billetterie
        dj = duree(f)
        cdt = f'<span class="cd big" data-start="{f["iso"][0]}" data-end="{f["iso"][1]}"></span>' if f.get("iso") else "<b>À confirmer</b>"
        tiles = f'''<ul class="tiles">
<li><small>Départ</small>{cdt}</li>
{tuile_duree(f, dj)}
<li><small>Où</small><b>{esc(f.get("city") or "")}</b></li>
{('<li><small>Fréquentation</small><b>≈ ' + fmt_n(f["visiteurs"]) + '</b></li>') if f.get("visiteurs") else ""}
</ul>
{('<p class="small">Fréquentation : ' + esc(f.get("visiteurs_note") or "") + '</p>') if f.get("visiteurs") else ""}'''
        actions = f'''<p class="actions">{('<a class="btn ghost" href="' + f["slug"] + '.ics" download rel="nofollow" data-goatcounter-click="agenda-' + f["slug"] + '">' + ic("cal") + 'Ajouter à mon agenda</a>') if f.get("iso") else ""}<button type="button" class="btn ghost fav fav-btn" data-slug="{f["slug"]}" aria-pressed="false" data-goatcounter-click="liste-{f["slug"]}">{ic("heart")}<span class="fav-lbl">Ajouter à ma liste</span></button><a class="btn ghost" href="comparer.html?f={f["slug"]}" rel="nofollow">{ic("comparer")}Comparer</a><button type="button" class="btn ghost share-btn" data-title="{esc(f["name"])}" data-goatcounter-click="partage-{f["slug"]}"><span class="ico-swap">{ic("share")}{ic("check")}</span><span class="lbl">Partager</span></button><span class="small share-msg" aria-live="polite"></span></p>'''
        if f.get("iso"):
            (OUT / f'{f["slug"]}.ics').write_text(ics(f), encoding="utf-8", newline="")
        px_big, px_note = prix_coupe(f)
        if not px_big:
            # « Non relevé » et non « à venir » : la billetterie est parfois ouverte sans que le prix ait pu être lu
            px_big = "Voir les tarifs" if f.get("prices") else "Pas encore publié" if "non publi" in norm(px_note) else "Prix non relevé"
            px_note = px_note or "Voir la billetterie officielle"
        passe_btn = (f'<a class="btn passe-btn" href="{esc(official)}" target="_blank" rel="noopener" data-goatcounter-click="passe-{f["slug"]}">{"Page officielle" if social else "Billetterie officielle"}{EXT}</a>'
                     if official else "")
        dates_txt = f.get("dates") or "Dates à confirmer"
        phares = "".join(f"<li><span>{esc(a)}</span><b>{esc(b)}</b></li>" for a, b in prix_phares(f))
        phares = f'<ul class="passe-prix">{phares}</ul>' if phares else ""
        tous = f'<a class="passe-lien" href="#prix">Tous les tarifs</a>' if len(prices) > 1 else ""
        # Programmation : ce que les visiteurs cherchent juste après le prix. Jamais les artistes d'une autre édition.
        tetes = tetes_affiche(f, 4)
        if tetes and not (f.get("type") == "concert" and len(tetes) < 2):
            reste = len(f["lineup"]) - len(tetes)
            prog = f'<b>{esc(" · ".join(tetes))}</b>' + (f'<a class="passe-lien" href="#programme">et {reste} autre{"s" if reste > 1 else ""} artiste{"s" if reste > 1 else ""}</a>' if reste > 0 else "")
        elif f.get("type") != "concert" and f.get("lineup"):
            prog = '<span>Programmation pas encore annoncée pour la prochaine édition.</span><a class="passe-lien" href="#programme">Voir la dernière programmation connue</a>'
        else:
            prog = ""
        prog = f'<div class="passe-prog"><small>{ic("micro")}À l\'affiche</small>{prog}</div>' if prog else ""
        passe = f'''<div class="passe">
<div class="passe-billet"><small>{ic("ticket")}Prix des billets</small><b{' class="long"' if len(px_big) > 12 else ''}>{esc(px_big)}</b>{('<span>' + esc(px_note) + '</span>') if px_note else ""}{phares}<div class="passe-act">{passe_btn}{tous}</div></div>
<div class="passe-dates"><small>{ic("cal")}{"Prochaine date" if f.get("type") == "concert" else "Prochaine édition"}</small><b{' class="long"' if len(dates_txt) > 26 else ''}>{esc(dates_txt)}</b><span>{esc(f.get("city") or "")}</span></div>
{prog}</div>'''
        lien_off = f'<a class="btn" href="{esc(official)}" target="_blank" rel="noopener" data-goatcounter-click="billetterie-{f["slug"]}" data-goatcounter-title="Billetterie {esc(f["name"])}">{"Page officielle du festival" if social else "Site officiel et billetterie"}{EXT}</a>' if official else '<p class="small">Site officiel non renseigné.</p>'
        # Téléphone : prix et billetterie toujours à portée, une fois le bloc prix sorti de l'écran (script.js)
        barre = (f'<div class="barre" hidden><span><b>{esc(px_big)}</b><small>{esc(px_note or "")}</small></span><a class="btn" href="{esc(official)}" target="_blank" '
                 f'rel="noopener" data-goatcounter-click="barre-{f["slug"]}">{"Page officielle" if social else "Billetterie"}{EXT}</a></div>\n') if official else ""
        # Raccourcis en tête : prix, dates, programme et plan à portée dès le premier écran, puis collés sous l'en-tête
        toc = ('<nav class="toc" aria-label="Sur cette page"><span>Sur cette page</span><a href="#prix">Prix</a><a href="#dates">Dates</a><a href="#programme">Programme</a>'
               '<a href="#lieu">Plan</a><a href="#y-aller">Y aller</a><a href="#a-savoir">À savoir</a><a href="#budget">Budget</a></nav>')
        p += f'''<main id="contenu" class="wrap fiche">
{toc}
<div class="bandeau"><nav class="crumb" aria-label="Fil d'Ariane"><a href="index.html">Accueil</a> › <a href="explorer.html">Festivals</a> › <span>{esc(f["name"])}</span></nav>
<p class="kicker"><span class="k-type">{esc(TYPES[f["type"]][0]) if f.get("type") in TYPES else "Festival"}</span>{"".join(genre_html(g) for g in (f.get("genres") or [])[:3])}</p>
<div class="fiche-top">
<h1>{esc(f.get("nom_seo") or f["name"])}{(' <span class="an">' + f["iso"][0][:4] + '</span>') if f.get("iso") and f["iso"][0][:4] not in (f.get("nom_seo") or f["name"]) else ""}</h1>
{affiche_html(f)}
{passe}
<div class="fiche-intro">
<p class="lead">{esc(f.get("about") or "")}</p>
{actions}
</div>
</div></div>
{tiles}
<div class="two">
<section class="box" id="prix"><h2>{ic("ticket")}Prix des billets</h2>
<table class="prices">{rows}</table>
<p class="small">{esc(f.get("prices_note") or "")}</p>
</section>
<section class="box" id="dates"><h2>{ic("cal")}{("Dates " + f["iso"][0][:4] + " et lieu") if f.get("iso") else "Prochaine édition : dates à confirmer"}</h2>
<ul class="facts">
<li>{ic("cal")}<strong>Dates :</strong> <span class="c-date">{esc(f.get("dates") or "À confirmer")}</span></li>
<li>{ic("pin")}<strong>Lieu :</strong> {esc(f.get("venue") or f.get("city") or "")}</li>
<li>{ic("ville")}<strong>Ville :</strong> {esc(f.get("city") or "")}{(", " + esc(f["region"])) if f.get("region") else ""}, {esc(f.get("country") or "France")}</li>
<li>{ic("type")}<strong>Type :</strong> {esc(TYPES[f["type"]][0]) if f.get("type") in TYPES else "Festival"}</li>
<li>{ic("note")}<strong>Style :</strong> {gen}</li>
</ul>
<p class="small">{esc(f.get("status_note") or "")}</p>
{lien_off}
</section>
</div>
{releves_html(f)}{calendrier_html(f)}{P.bloc_alternatives(sys.modules[__name__], f, alt)}<section class="box" id="programme"><h2>{ic("micro")}{("Programmation (line-up) " + esc(f["lineup_edition"])) if f.get("lineup_edition") else ("Programmation (line-up) : " + esc(f.get("last_label") or "dernière édition") + ((" (" + esc(f["last_dates"]) + ")") if f.get("last_dates") else ""))}</h2>
{chips}
<p class="small">{esc(f.get("lineup_note") or "")}</p>
</section>
<section class="box" id="lieu"><h2>{ic("pin")}Adresse et plan</h2>
<div class="map-wrap" data-map-src="https://www.google.com/maps?q={q}&amp;output=embed" data-map-title="Carte : {esc(f["name"])}">
  <div class="map-ph">
    <p class="map-ph-title">{ic("map")}Carte non chargée</p>
    <p class="small">Cette carte est fournie par Google Maps. En l'affichant, vous autorisez Google à recevoir votre adresse IP et à déposer des cookies sur votre appareil. Rien n'est envoyé à Google tant que vous ne cliquez pas.</p>
    <button type="button" class="btn map-btn">Afficher la carte</button>
    <p class="small">Vous pouvez aussi <a href="https://www.google.com/maps/search/?api=1&amp;query={q}" target="_blank" rel="noopener">ouvrir le lieu dans Google Maps{EXT}</a> — ou lire notre <a href="cookies.html">politique de cookies</a>.</p>
  </div>
</div>
{plan_html}
</section>
<div class="two">
<section class="box" id="y-aller"><h2>{ic("train")}Y aller</h2><ul>{acc}</ul>{utiles}</section>
{sur_place_html(f)}
<section class="box" id="a-savoir"><h2>{ic("info")}À savoir</h2><ul>{tips}</ul>
<p class="small">Billets, chaleur, bruit, fouilles : lire le <a href="guide-securite-festival.html">guide sécurité festival</a>.</p></section>
</div>
{newsletter_form(f)}
<section class="box" id="budget"><h2>{ic("euro")}Calculer mon budget</h2>
{exemples_html(f)}<p class="small">Entre tes montants, le total se calcule ici dans ton navigateur. Rien n'est enregistré ni envoyé.</p>
{budget_fields(f)}
<p class="budget-total" aria-live="polite"></p></section>
<section class="box"><h2>Autres festivals à découvrir</h2><ul class="rel">{voisins}</ul>
{voir_aussi(f, defs)}</section>
<section class="box" id="sources"><h2>Fiabilité et sources</h2>{P.fiabilite_html(sys.modules[__name__], f, LASTMOD[f["slug"]])}<ul class="src">{src}</ul><p class="small">Mis à jour le {date_fr(LASTMOD[f["slug"]])}. <a href="a-propos.html">Comment lire ces statuts</a></p></section>
</main>
{barre}{foot()}
</body></html>
'''
        (OUT / f'{f["slug"]}.html').write_text(p, encoding="utf-8")

    for f in fests:
        if not f.get("iso"):
            (OUT / f'{f["slug"]}.ics').unlink(missing_ok=True)

    for d in defs:
        (OUT / f'{d["slug"]}.html').write_text(group_page(d, defs, fests), encoding="utf-8")

    build_legal(len(fests))
    build_guide(fests)
    if NEWSLETTER_ACTION:
        build_inscription()
    P.ecrire(sys.modules[__name__], fests, defs)
    build_404(fests)
    # Fichiers propres à GitHub Pages : pas de traitement Jekyll, et le domaine personnel s'il est choisi.
    (OUT / ".nojekyll").write_text("", encoding="utf-8")
    if DOMAINE:
        (OUT / "CNAME").write_text(DOMAINE + "\n", encoding="utf-8")
    elif (OUT / "CNAME").exists():
        (OUT / "CNAME").unlink()
    shutil.copy(Path(__file__).parent / "goatcounter.js", OUT / "goatcounter.js")
    # Affiches : copie miroir de src/affiches vers <sortie>/affiches (les fichiers retirés disparaissent aussi).
    dest = OUT / "affiches"
    dest.mkdir(exist_ok=True)
    garder = {p.name for p in AFFICHES_DIR.glob("*.webp")} if AFFICHES_DIR.exists() else set()
    for p in dest.glob("*.webp"):
        if p.name not in garder:
            p.unlink()
    for n in garder:
        if (AFFICHES_DIR / n).resolve() != (dest / n).resolve():
            shutil.copy(AFFICHES_DIR / n, dest / n)

    # ---------- sitemap + robots ----------
    def lm(d):
        return f"<lastmod>{d}</lastmod>" if d else ""
    plus_recent = max(LASTMOD.values())
    pages = [("", plus_recent), ("explorer.html", plus_recent), ("artistes.html", plus_recent), ("guide-festival.html", None), (GUIDE_SLUG, None), ("a-propos.html", None)]
    pages += [(f'{d["slug"]}.html', max(LASTMOD[x["slug"]] for x in d["list"])) for d in defs if indexable(d)]
    pages += [(f'{f["slug"]}.html', LASTMOD[f["slug"]]) for f in fests]
    pages += [(x, None) for x in LEGAL_PAGES]
    urls = "".join(f"  <url><loc>{BASE_URL}/{s}</loc>{lm(d)}</url>\n" for s, d in pages)
    (OUT / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + urls + "</urlset>\n", encoding="utf-8")
    (OUT / "robots.txt").write_text(f"User-agent: *\nAllow: /\n\nSitemap: {BASE_URL}/sitemap.xml\n", encoding="utf-8")
    llms = f"""# {SITE}

> Annuaire gratuit de {len(fests)} festivals et concerts en France et en Belgique : dates, lieu, prix, line-up, accès et site officiel. Chaque fiche cite ses sources. Aucun billet n'est vendu ici : les achats se font sur les billetteries officielles.

Règles de lecture : une date n'est donnée comme confirmée (« Dates annoncées ») que si une source officielle la confirme ; sinon la fiche indique « Dates à confirmer ». Données indicatives, à vérifier sur le site officiel du festival.

## Pages principales
- [Accueil]({BASE_URL}/): prochains festivals, carte, styles
- [Explorer]({BASE_URL}/explorer.html): liste complète avec filtres (style, date, prix, région, camping, distance) et carte
- [Artistes]({BASE_URL}/artistes.html): dans quels festivals un artiste est annoncé
- [Guide pratique]({BASE_URL}/guide-festival.html): budget, camping, transport, équipement, accessibilité
- [À propos et méthode]({BASE_URL}/a-propos.html): sources, sens des statuts, contact
- [Guide sécurité festival]({BASE_URL}/{GUIDE_SLUG}): billets et revente, fouilles, bruit, chaleur, secours, avec sources officielles
- [Plan du site (sitemap)]({BASE_URL}/sitemap.xml): une page par festival, au format {BASE_URL}/<slug>.html
- [Conditions d'utilisation]({BASE_URL}/conditions-utilisation.html)
- [Mentions légales]({BASE_URL}/mentions-legales.html)
- [Politique de confidentialité]({BASE_URL}/confidentialite.html)
- [Politique de cookies]({BASE_URL}/cookies.html)

## Listes par mois, style et lieu
""" + "".join(f"- [{d['h1']}]({BASE_URL}/{d['slug']}.html): {len(d['list'])} festivals\n" for d in defs) + """
## Festivals
""" + "".join(f"- [{f['name']}]({BASE_URL}/{f['slug']}.html): {f.get('city','')}, {f.get('dates') or 'Dates à confirmer'}\n" for f in fests)
    (OUT / "llms.txt").write_text(llms, encoding="utf-8")
    (OUT / "favicon.svg").write_text(FAVICON, encoding="utf-8")
    og = Path(__file__).parent / "og-image.png"  # image de partage : source dans og-image.html
    if og.exists() and og.resolve() != (OUT / "og-image.png").resolve():
        shutil.copy(og, OUT / "og-image.png")
    return fests


GUIDE_SLUG = "guide-securite-festival.html"
GUIDE_SOURCES = [
    ("Code pénal, article 313-6-2 (revente de billets) — Légifrance", "https://www.legifrance.gouv.fr/codes/article_lc/LEGIARTI000025492294"),
    ("Décret n° 2017-1244 du 7 août 2017 relatif aux sons amplifiés — Légifrance", "https://www.legifrance.gouv.fr/jorf/id/JORFTEXT000035388481"),
    ("Les recommandations en cas de vague de chaleur — ministère de la Santé", "https://sante.gouv.fr/les-recommandations-en-cas-de-vague-de-chaleur"),
    ("Les fortes chaleurs nous concernent tous — Santé publique France", "https://www.santepubliquefrance.fr/les-actualites/les-fortes-chaleurs-nous-concernent-tous-adoptons-les-bons-reflexes"),
    ("Drogues Info Service — drogues.gouv.fr", "https://www.drogues.gouv.fr/drogues-info-service-informer-dialoguer-et-offrir-une-aide-personnalisee"),
]


# Vécu de l'éditeur, raconté par lui le 25/12/2026 : n'y ajouter que ce qu'il dit lui-même
VECU_FESTIVALS = ("solidays", "we-love-green", "peacock-society", "dream-nation", "yardland-festival")
VECU_HTML = """<section class="box" id="vecu"><h2>Vu de l'intérieur : mes conseils après une saison à la sécurité</h2>
<p>En 2025, j'ai travaillé à la sécurité de {festivals}, sur toutes leurs dates. Voici ce que j'aurais aimé savoir avant d'y mettre les pieds, pour y travailler ou pour faire la fête.</p>
<h3>Le retour se prépare avant l'aller</h3>
<p>J'y allais en voiture, garé dans un parking privé ou dans la rue, avec au moins 30 minutes d'avance. Le plus long, c'est de repartir. En quittant le site un peu avant la fin, tu peux gagner 30 à 45 minutes de bouchons.</p>
<h3>Les files d'attente</h3>
<p>À l'entrée, j'ai vu des files avancer à un rythme correct. Le bar va vite, les toilettes hommes aussi. Côté femmes, il y a très souvent la queue : n'attends pas le dernier moment.</p>
<h3>Le budget sur place</h3>
<p>Compte au moins deux fois le prix d'un supermarché pour manger et boire.</p>
<h3>Tes affaires</h3>
<p>Personne ne les surveillera à ta place. Prends le strict minimum et attache ton téléphone à toi. Il te faut de quoi payer à manger, appeler et demander de l'aide. La carte est acceptée, et une montre connectée peut suffire.</p>
<h3>Viens avec quelqu'un</h3>
<p>Restez ensemble. En cas de problème, cette personne pourra t'aider ou aller chercher du secours.</p>
<h3>La drogue</h3>
<p>Il peut toujours y avoir un coin où ça circule et où ça se vend. Passe ton chemin : ça peut finir très mal. Si quelqu'un va mal, préviens tout de suite les secouristes ou la sécurité, <a href="#secours">les numéros utiles sont plus bas</a>.</p>
<h3>Ce que j'en retiens</h3>
<p>La foule qui s'amuse avec toi. Personne n'est là pour te regarder ni se moquer, et l'ambiance est bonne presque partout.</p>
<p>En 2025 toujours, j'ai travaillé à la sécurité d'Indochine à l'Accor Arena (Bercy). Le public était plus âgé, très respectueux, et j'ai été surpris de voir à quel point c'était agréable. Deux défauts : le prix de la nourriture, et la fosse sans chaise, donc 3 à 4 heures debout.</p>
<p class="small">Témoignage de {editeur}, éditeur de {site}. Il raconte la saison 2025 et n'engage aucun festival : vérifie les règles de l'édition où tu vas.</p>
</section>"""


def build_guide(fests):
    """Guide pratique : uniquement des règles sourcées (liste GUIDE_SOURCES) et des réflexes de bon sens.
    Les exemples de festivals viennent de festivals.json, rien n'est inventé."""
    revente = [f for f in fests if any("revente" in norm(t) for t in (f.get("tips") or []) + [a for a, _ in (f.get("prices") or [])])]
    canicule = [f for f in fests if "canicule" in norm(f.get("status_note") or "")]
    lien = lambda f: f'<a href="{f["slug"]}.html">{esc(f["name"])}</a>'
    ex_revente = (f'<p>Sur {SITE}, {len(revente)} fiches signalent une revente officielle : '
                  + ", ".join(lien(f) for f in revente) + ". Pour les autres, cherche « revente » dans la FAQ du site officiel.</p>") if revente else ""
    ex_chaleur = "".join(f'<p>Ce n\'est pas théorique : {lien(f)} — {esc(f["status_note"])}</p>' for f in canicule[:1])
    temoin = (f'<blockquote class="temoin"><p>{esc(GUIDE_TEMOIGNAGE)}</p><footer>— {EDITEUR}, sécurité événementielle en festival</footer></blockquote>'
              if GUIDE_TEMOIGNAGE else "")
    par_slug = {f["slug"]: f for f in fests}
    noms = [lien(par_slug[s]) for s in VECU_FESTIVALS if s in par_slug]
    vecu = VECU_HTML.format(festivals=", ".join(noms[:-1]) + " et " + noms[-1], editeur=EDITEUR, site=SITE)
    src = "".join(f'<li><a href="{esc(u)}" target="_blank" rel="noopener">{esc(t)}{EXT}</a></li>' for t, u in GUIDE_SOURCES)
    url = f"{BASE_URL}/{GUIDE_SLUG}"
    title = "Sécurité en festival : billets, bruit, chaleur | " + SITE
    desc = "Éviter les faux billets, passer les fouilles, protéger ses oreilles, tenir sous la chaleur : les règles officielles et les bons réflexes avant un festival."
    ld = '<script type="application/ld+json">' + json.dumps({"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": 1, "name": "Accueil", "item": f"{BASE_URL}/"},
        {"@type": "ListItem", "position": 2, "name": "Guide sécurité festival", "item": url}]}, ensure_ascii=False).replace("</", "<\\/") + "</script>\n"
    ld += '<script type="application/ld+json">' + json.dumps({"@context": "https://schema.org", "@type": "Article", "headline": "Guide sécurité festival",
        "description": desc, "inLanguage": "fr-FR", "author": {"@type": "Person", "name": EDITEUR}, "publisher": {"@type": "Organization", "name": SITE},
        "mainEntityOfPage": url}, ensure_ascii=False).replace("</", "<\\/") + "</script>\n"
    p = head(title, desc, url, ld)
    p += f'''<main id="contenu" class="wrap fiche guide">
<div class="bandeau"><nav class="crumb" aria-label="Fil d'Ariane"><a href="index.html">Accueil</a> › <span>Guide sécurité festival</span></nav>
<h1>Guide sécurité festival</h1>
<p class="lead">Acheter un billet sans se faire avoir, passer l'entrée sans perdre une heure, tenir plusieurs jours au soleil et devant les enceintes. Chaque règle citée renvoie à sa source officielle, en bas de page.</p></div>
{temoin}
<nav class="toc" aria-label="Sommaire"><ol>
<li><a href="#vecu">Vu de l'intérieur</a></li><li><a href="#billets">Billets</a></li><li><a href="#entree">Entrée et fouilles</a></li><li><a href="#bruit">Bruit</a></li>
<li><a href="#chaleur">Chaleur</a></li><li><a href="#secours">Malaise, alcool, drogues</a></li><li><a href="#sac">Le sac</a></li>
</ol></nav>

{vecu}

<section class="box" id="billets"><h2>1. Billets : seulement l'officiel</h2>
<p>Achète sur la billetterie officielle du festival ou sur sa plateforme de revente officielle. Chaque fiche {SITE} renvoie vers le site officiel, jamais vers un revendeur.</p>
<p><strong>Ce que dit la loi :</strong> en France, revendre des billets de spectacle de manière habituelle sans l'autorisation de l'organisateur est puni de 15 000 € d'amende (article 313-6-2 du Code pénal). Un billet acheté sur un site de revente non autorisé n'a donc aucune garantie d'être valable.</p>
<ul class="facts">
<li><strong>Signal d'alerte :</strong> le vendeur demande un virement, un coupon ou un paiement « entre proches », sans protection acheteur.</li>
<li><strong>Signal d'alerte :</strong> un prix bien plus bas que le tarif officiel, ou une pression pour payer tout de suite.</li>
<li><strong>Signal d'alerte :</strong> un billet envoyé en capture d'écran. Un e-billet se copie en deux secondes : s'il a été vendu plusieurs fois, seule la première personne scannée entre.</li>
</ul>
{ex_revente}
</section>

<section class="box" id="entree"><h2>2. Entrée et fouilles</h2>
<p>Palpation et fouille des sacs sont la règle à l'entrée des grands festivals. Aux heures d'ouverture et avant les têtes d'affiche, la file peut être longue : arrive tôt.</p>
<ul class="facts">
<li>La liste des objets interdits change d'un festival à l'autre (contenants, gourdes, chaises, parapluies, batteries…) : lis la FAQ du site officiel avant de faire ton sac. Ce qui est refusé à l'entrée ne t'est pas toujours rendu.</li>
<li>Un petit sac se contrôle plus vite qu'un gros.</li>
<li>Garde ton billet et ta pièce d'identité à portée de main : certains festivals vérifient l'identité (billets nominatifs, âge).</li>
</ul>
</section>

<section class="box" id="bruit"><h2>3. Bruit : protège tes oreilles</h2>
<p>En France, le décret du 7 août 2017 limite le son à 102 décibels (dB(A)) en moyenne sur 15 minutes partout où le public a accès, et oblige l'organisateur à <strong>mettre gratuitement des protections auditives</strong> à la disposition du public. Demande-les à l'accueil ou aux stands d'information.</p>
<ul class="facts">
<li>Ne reste pas collé aux enceintes et fais des pauses au calme.</li>
<li>Des sifflements dans les oreilles qui durent encore le lendemain sont un signal à prendre au sérieux : parles-en à un médecin.</li>
</ul>
</section>

<section class="box" id="chaleur"><h2>4. Chaleur : boire avant d'avoir soif</h2>
<p>Le ministère de la Santé recommande, en cas de fortes chaleurs, de <strong>boire régulièrement sans attendre d'avoir soif</strong>, d'éviter l'alcool, qui favorise la déshydratation, et de se protéger la tête du soleil.</p>
{ex_chaleur}
<ul class="facts">
<li>Repère les points d'eau et les zones d'ombre en arrivant.</li>
<li>Casquette, crème solaire, vêtements clairs et amples.</li>
<li>Mange vraiment : un repas solide aide l'organisme à tenir.</li>
</ul>
</section>

<section class="box" id="secours"><h2>5. Malaise, alcool, drogues</h2>
<ul class="facts">
<li>Repère les postes de secours sur le plan du festival dès ton arrivée.</li>
<li>Un ami ne va pas bien ? Ne le laisse pas seul : préviens les secouristes ou l'équipe de sécurité la plus proche.</li>
<li>Urgence : <strong>15</strong> (SAMU) ou <strong>112</strong> (numéro d'urgence européen, aussi en Belgique).</li>
<li>Questions sur l'alcool ou les drogues : <strong>Drogues Info Service, 0 800 23 13 13</strong>, gratuit et anonyme, 7 jours sur 7 de 8 h à 2 h.</li>
<li>Ne laisse pas ton verre sans surveillance.</li>
</ul>
</section>

<section class="box" id="sac"><h2>6. Le sac du festivalier</h2>
<ul class="facts">
<li>Billet et pièce d'identité</li>
<li>Bouchons d'oreilles (ou ceux distribués sur place)</li>
<li>Casquette, crème solaire, coupe-vent</li>
<li>Téléphone chargé, et une batterie si le festival l'autorise</li>
<li>Un moyen de paiement accepté sur place : beaucoup de festivals fonctionnent sans espèces, vérifie sur le site officiel</li>
<li>Un point de rendez-vous fixé à l'avance avec tes amis : le réseau mobile sature souvent</li>
</ul>
</section>

<section class="box"><h2>Sources</h2><ul class="src">{src}</ul>
<p class="small">Les règles citées sont celles du droit français. En Belgique, les règles sur le son et la revente sont différentes : vérifie sur le site officiel du festival. Ce guide est informatif et ne remplace pas les consignes des organisateurs ni un avis médical. Mis à jour le {UPDATED}.</p></section>
<p><a href="index.html">Trouver un festival</a></p>
</main>
{foot()}</body></html>
'''
    (OUT / GUIDE_SLUG).write_text(p, encoding="utf-8")


def build_inscription():
    """Pages de retour de Brevo (à renseigner dans Brevo › formulaire › Paramètres) : après l'envoi, puis après le clic de confirmation.
    Hors sitemap et en noindex : elles n'ont d'intérêt que dans le parcours d'inscription."""
    pages = [
        ("inscription-envoyee.html", "Vérifie ta boîte mail",
         "Inscription presque terminée : clique sur le lien de confirmation reçu par e-mail.",
         "<p class=\"lead\">Il reste une étape : tu viens de recevoir un e-mail de confirmation. Clique sur le lien qu'il contient pour activer l'alerte.</p>"
         "<p>Rien reçu d'ici quelques minutes ? Regarde dans les courriers indésirables ou l'onglet Promotions. Sans clic de confirmation, aucune alerte ne te sera envoyée et ton adresse n'est pas ajoutée à la liste.</p>"),
        ("inscription-confirmee.html", "C'est confirmé",
         "Inscription à l'alerte FestiGuide confirmée.",
         "<p class=\"lead\">Ton inscription est confirmée. Tu recevras un e-mail quand il y a du nouveau : dates confirmées, line-up, billetterie.</p>"
         "<p>Pas de pub, et chaque e-mail contient un lien de désinscription. Détails dans la <a href=\"confidentialite.html\">politique de confidentialité</a>.</p>"),
    ]
    for slug, title, desc, body in pages:
        p = head(f"{title} | {SITE}", desc, f"{BASE_URL}/{slug}", '<meta name="robots" content="noindex">\n')
        p += f'''<main id="contenu" class="wrap legal">
<h1>{esc(title)}</h1>
{body}
<p><a class="btn" href="index.html">Voir les festivals</a> <a href="{GUIDE_SLUG}">Lire le guide sécurité</a></p>
</main>
{foot()}</body></html>
'''
        (OUT / slug).write_text(p, encoding="utf-8")


def build_404(fests):
    """Page affichée par GitHub Pages pour toute adresse inconnue (anciennes fiches retirées, faute de frappe).
    <base> : la page peut être servie depuis n'importe quel chemin, les liens relatifs doivent partir de la racine du site."""
    gros = sorted([f for f in fests if f.get("visiteurs")], key=lambda f: -f["visiteurs"])[:6]
    liens = "".join(f'<li><a href="{f["slug"]}.html">{esc(f["name"])}</a></li>' for f in gros)
    p = head(f"Page introuvable | {SITE}", "Cette page n'existe pas ou plus. Retrouve tous les festivals de musique sur FestiGuide.",
             f"{BASE_URL}/404.html", '<meta name="robots" content="noindex">\n')
    p = p.replace('<meta charset="utf-8">', f'<meta charset="utf-8">\n<base href="{BASE_URL}/">', 1)
    p += f'''<main id="contenu" class="wrap legal">
<h1>Page introuvable</h1>
<p class="lead">Cette page n'existe pas ou plus. Le festival a peut-être été retiré de l'annuaire, ou l'adresse contient une faute de frappe.</p>
<p><a class="btn" href="index.html">Voir tous les festivals</a> <a href="{GUIDE_SLUG}">Lire le guide sécurité</a></p>
<h2>Les plus gros festivals</h2>
<ul>{liens}</ul>
</main>
{foot()}</body></html>
'''
    (OUT / "404.html").write_text(p, encoding="utf-8")


def legal_page(slug, title, desc, body):
    p = head(f"{title} | {SITE}", desc, f"{BASE_URL}/{slug}")
    p += f'''<main id="contenu" class="wrap legal">
<p class="crumb"><a href="index.html">{ic("retour")}Retour au site</a></p>
<h1>{esc(title)}</h1>
{body}
<p class="small upd">Dernière mise à jour : {UPDATED}.</p>
</main>
{foot()}</body></html>
'''
    (OUT / slug).write_text(p, encoding="utf-8")


def build_legal(nb):
    # Textes qui dépendent des outils activés en haut du fichier (GOATCOUNTER, NEWSLETTER_ACTION).
    gc_privacy = "https://www.goatcounter.com/help/privacy"
    resume_collecte = (f'<li>{ic("check")}<strong>Aucun compte, aucun formulaire</strong> sur ce site</li>' if not NEWSLETTER_ACTION else
                       f'<li>{ic("check")}<strong>Aucun compte.</strong> Un seul formulaire : l\'alerte e-mail, facultative, envoyée à Brevo seulement si vous cliquez sur « S\'inscrire »</li>')
    collecte = ("<p><strong>Rien.</strong> {SITE} est un site statique : il n'y a ni base de données, ni formulaire, ni espace membre"
                + ("" if GOATCOUNTER else ", ni outil de mesure d'audience")
                + ". Vous pouvez consulter l'intégralité du site sans transmettre la moindre donnée personnelle à l'éditeur.</p>").replace("{SITE}", SITE)
    if NEWSLETTER_ACTION:
        collecte = (f"<p>{SITE} est un site statique, sans base de données ni espace membre. Vous pouvez consulter tout le site sans transmettre de donnée personnelle. "
                    "La seule exception est l'alerte e-mail, si vous choisissez de vous y inscrire (voir ci-dessous).</p>")
    audience = ('''<p>Le site est déclaré auprès de la <strong>Google Search Console</strong>, un outil qui indique à l'éditeur quelles requêtes de recherche mènent au site. Cet outil ne dépose aucun cookie sur votre appareil, n'ajoute aucun script à la page et ne fournit que des statistiques agrégées et anonymes. Il ne permet pas d'identifier un visiteur.</p>''')
    if GOATCOUNTER:
        audience += f'''<p>Le site utilise aussi <strong>GoatCounter</strong>, un outil de statistiques de fréquentation <strong>sans cookie</strong>. À chaque page vue, il reçoit la page consultée, la page de provenance, le type de navigateur et d'écran, et le pays déduit de l'adresse IP. D'après sa documentation, GoatCounter ne conserve pas l'adresse IP et n'utilise aucun identifiant persistant permettant de suivre un visiteur d'un site à l'autre. Il compte aussi les clics sur quelques boutons (billetterie, agenda, partage, inscription) pour savoir quelles fiches sont utiles.</p>
<ul class="facts">
<li><strong>Finalité :</strong> statistiques agrégées de fréquentation, pour améliorer le site</li>
<li><strong>Base légale :</strong> intérêt légitime de l'éditeur (article 6.1.f du RGPD) ; outil sans cookie, configuré pour se limiter à la mesure d'audience</li>
<li><strong>Destinataire :</strong> GoatCounter, en sous-traitant ; le script est hébergé sur {SITE} lui-même</li>
</ul>
<p class="small">Détails : <a href="{gc_privacy}" target="_blank" rel="noopener">politique de confidentialité de GoatCounter{EXT}</a>.</p>'''
    else:
        audience += "<p>Aucun outil de mesure d'audience de type Google Analytics n'est installé. Si cela devait changer, cette page serait mise à jour avant la mise en ligne.</p>"
    newsletter = ""
    if NEWSLETTER_ACTION:
        newsletter = f'''<section class="box"><h2>Alerte e-mail (newsletter)</h2>
<p>Si vous vous inscrivez à l'alerte e-mail, votre adresse électronique est envoyée à <strong>Brevo</strong>, le service d'envoi utilisé par l'éditeur, avec, si vous les indiquez, le festival ou le style qui vous intéresse et la page d'inscription. Brevo vous envoie d'abord un e-mail de confirmation : sans clic de votre part, vous ne recevez rien.</p>
<ul class="facts">
<li><strong>Finalité :</strong> vous prévenir quand des dates, une programmation ou une billetterie sont annoncées</li>
<li><strong>Base légale :</strong> votre consentement (article 6.1.a du RGPD), donné par la case à cocher et confirmé par e-mail</li>
<li><strong>Destinataire :</strong> l'éditeur et Brevo (Sendinblue SAS), en sous-traitant</li>
<li><strong>Conservation :</strong> jusqu'à votre désinscription ; une adresse sans aucune ouverture pendant 3 ans est supprimée</li>
<li><strong>Retrait :</strong> lien de désinscription en bas de chaque e-mail, ou demande à <a href="mailto:{CONTACT}">{CONTACT}</a></li>
</ul>
<p class="small">Aucune adresse n'est vendue, louée ni utilisée pour de la publicité.</p>
</section>
'''
    cu_donnees = ("Le site ne dépose aucun cookie et ne collecte aucune donnée personnelle par lui-même."
                  if not (NEWSLETTER_ACTION or GOATCOUNTER) else
                  "Le site ne dépose aucun cookie. " + ("Il mesure sa fréquentation sans cookie avec GoatCounter. " if GOATCOUNTER else "")
                  + ("La seule donnée personnelle collectée est l'adresse e-mail des personnes qui s'inscrivent à l'alerte. " if NEWSLETTER_ACTION else ""))
    cookies_gc = (f'''<section class="box"><h2>Statistiques sans cookie</h2>
<p>Le site mesure sa fréquentation avec GoatCounter, qui fonctionne <strong>sans cookie</strong>. Le script lit seulement un réglage local réservé à l'éditeur (pour exclure ses propres visites) et n'écrit rien sur votre appareil. Détails dans la <a href="confidentialite.html">politique de confidentialité</a>.</p>
</section>
''' if GOATCOUNTER else "")
    # ---------- mentions légales ----------
    legal_page("mentions-legales.html", "Mentions légales",
               f"Mentions légales de {SITE}, annuaire des festivals de musique : éditeur du site, hébergeur, contact, propriété intellectuelle et droit applicable.", f'''
<section class="box"><h2>Éditeur du site</h2>
<ul class="facts">
<li><strong>Éditeur :</strong> {EDITEUR}, particulier</li>
<li><strong>Statut :</strong> site personnel sans activité commerciale</li>
<li><strong>Contact :</strong> <a href="mailto:{CONTACT}">{CONTACT}</a></li>
<li><strong>Directeur de la publication :</strong> {EDITEUR}</li>
</ul>
<p class="small">Conformément à l'article 6, III, 2 de la loi n° 2004-575 du 21 juin 2004 pour la confiance dans l'économie numérique (LCEN), l'éditeur non professionnel d'un site peut ne pas publier son adresse postale, à condition d'avoir communiqué ses éléments d'identification à son hébergeur. Ils ne sont communicables que sur réquisition de l'autorité judiciaire.</p>
</section>

<section class="box"><h2>Hébergeur</h2>
<p>Le site est hébergé par GitHub Pages, service de :</p>
<ul class="facts">
<li><strong>Société :</strong> GitHub, Inc.</li>
<li><strong>Adresse :</strong> 88 Colin P. Kelly Jr. Street, San Francisco, CA 94107, États-Unis</li>
<li><strong>Site :</strong> <a href="https://github.com" target="_blank" rel="noopener">github.com</a></li>
</ul>
</section>

<section class="box"><h2>Objet du site</h2>
<p>{SITE} est un annuaire d'information qui rassemble les dates, lieux, tarifs et programmations de {nb} grands festivals. C'est un projet personnel, réalisé à titre non lucratif et pédagogique.</p>
<p><strong>Ce site ne vend aucun billet</strong>, ne prend aucune commission et n'est affilié, sponsorisé ni mandaté par aucun des festivals cités. Les achats se font exclusivement sur les billetteries officielles, vers lesquelles chaque fiche renvoie.</p>
</section>

<section class="box"><h2>Exactitude des informations</h2>
<p>Les informations sont rassemblées à partir de sources publiques, citées au bas de chaque fiche. Les dates, tarifs et programmations des festivals changent fréquemment, et certaines informations peuvent être périmées, incomplètes ou erronées.</p>
<p>Elles sont fournies à titre indicatif et sans garantie. <strong>Vérifiez toujours l'information sur le site officiel du festival avant d'acheter un billet, de réserver un hébergement ou de vous déplacer.</strong> La responsabilité de l'éditeur ne saurait être engagée en cas d'erreur, d'omission ou de modification intervenue après publication.</p>
<p>Vous avez repéré une erreur ? Signalez-la à <a href="mailto:{CONTACT}">{CONTACT}</a>, elle sera corrigée.</p>
</section>

<section class="box"><h2>Propriété intellectuelle</h2>
<p>Les textes rédigés pour ce site, sa mise en page et son code sont la propriété de l'éditeur. Ils peuvent être cités avec un lien vers la page d'origine.</p>
<p>Les noms, marques et logos des festivals appartiennent à leurs titulaires respectifs et ne sont mentionnés qu'à des fins d'information.</p>
<p>Les affiches et visuels officiels présentés sur les fiches restent la propriété exclusive des festivals et de leurs auteurs. Ils sont reproduits en format réduit, avec mention du festival, dans le seul but d'illustrer l'information sur l'événement. Tout ayant droit qui souhaite le retrait ou le remplacement d'un visuel peut écrire à <a href="mailto:{CONTACT}">{CONTACT}</a> : il sera retiré sous 72 heures.</p>
</section>

<section class="box"><h2>Liens externes</h2>
<p>Ce site contient des liens vers des sites tiers, notamment les sites officiels des festivals et les sources citées. L'éditeur n'exerce aucun contrôle sur leur contenu et décline toute responsabilité à leur égard.</p>
</section>

<section class="box"><h2>Droit applicable</h2>
<p>Le présent site est soumis au droit français. En cas de litige, une solution amiable est recherchée en priorité. À défaut, et sous réserve des règles impératives de protection du consommateur, les tribunaux français sont compétents.</p>
<p>Les conditions d'usage du site figurent dans les <a href="conditions-utilisation.html">conditions d'utilisation</a>.</p>
</section>
''')

    # ---------- conditions d'utilisation ----------
    legal_page("conditions-utilisation.html", "Conditions d'utilisation",
               f"Conditions d'utilisation de {SITE} : accès gratuit, informations indicatives, classement des festivals, usage autorisé, droit applicable.", f'''
<section class="box"><h2>En résumé</h2>
<ul class="facts">
<li>{SITE} est un <strong>annuaire d'information gratuit</strong>, sans compte, sans paiement et sans vente de billets</li>
<li>Les informations sont <strong>indicatives</strong> : vérifiez toujours sur le site officiel du festival</li>
<li>Aucun placement payant : le classement ne dépend d'aucune rémunération</li>
<li>Vous pouvez citer le site avec un lien ; l'extraction en masse de la base n'est pas autorisée</li>
</ul>
</section>

<section class="box"><h2>Objet et acceptation</h2>
<p>Les présentes conditions encadrent l'usage du site {SITE}, édité par {EDITEUR} (voir les <a href="mentions-legales.html">mentions légales</a>). En consultant le site, vous les acceptez. Elles peuvent évoluer : la version en ligne, datée en bas de page, est celle qui s'applique.</p>
</section>

<section class="box"><h2>Un service d'information, pas une boutique</h2>
<p>{SITE} présente les dates, lieux, tarifs et programmations de {nb} festivals de musique de France et de Belgique. Le site <strong>ne vend aucun billet, aucun hébergement, aucun transport</strong>, ne perçoit aucune commission et ne vous demande aucun paiement.</p>
<p>Aucun contrat de vente n'étant conclu avec l'éditeur, il n'existe ni conditions générales de vente, ni délai de rétractation, ni procédure de remboursement sur {SITE}. Un achat de billet se fait sur la billetterie officielle du festival, et ce sont ses propres conditions (annulation, report, remboursement) qui s'appliquent.</p>
</section>

<section class="box"><h2>Accès au site</h2>
<p>Le site est accessible gratuitement, sans inscription, à tout moment, sauf interruption pour maintenance ou cas de force majeure. Les frais de connexion restent à votre charge. L'éditeur peut modifier ou retirer une page sans préavis.</p>
</section>

<section class="box"><h2>Exactitude des informations</h2>
<p>Les informations proviennent de sources publiques citées au bas de chaque fiche. Une date n'est marquée « Dates annoncées » que lorsqu'une source officielle la confirme ; sinon la fiche indique « Dates à confirmer ». Malgré ce soin, des erreurs ou des changements postérieurs à la publication restent possibles : les informations sont fournies <strong>à titre indicatif, sans garantie</strong>. Vérifiez sur le site officiel avant d'acheter un billet, de réserver ou de vous déplacer.</p>
<p>Vous repérez une erreur, ou vous êtes organisateur et souhaitez une correction ou un retrait ? Écrivez à <a href="mailto:{CONTACT}">{CONTACT}</a>.</p>
</section>

<section class="box"><h2>Classement et critères</h2>
<p>Par défaut, la page d'accueil classe les festivals par date de début de la prochaine édition, du plus proche au plus lointain (au mois habituel quand les dates ne sont pas encore annoncées). Vous pouvez aussi trier par fréquentation publiée, par prix, par ordre alphabétique ou par distance depuis votre position (« Près de chez moi »). <strong>Aucun festival ne paie pour apparaître ou monter dans le classement</strong>, et les liens vers les sites officiels ne sont pas des liens d'affiliation. Si cela changeait, la mention serait ajoutée clairement sur les pages concernées.</p>
</section>

<section class="box"><h2>Usage autorisé</h2>
<ul class="facts">
<li>Consultation, impression et partage de liens pour un usage personnel : autorisés</li>
<li>Citation courte avec un lien vers la page d'origine : autorisée</li>
<li>Indexation par les moteurs de recherche et consultation par des assistants ou agents d'IA agissant pour un utilisateur, dans le respect du fichier <a href="robots.txt">robots.txt</a> : autorisées</li>
<li>Extraction systématique ou reproduction substantielle de la base, ou usage qui perturbe le fonctionnement du site : interdits sans accord écrit</li>
</ul>
</section>

<section class="box"><h2>Propriété intellectuelle et liens</h2>
<p>Voir les <a href="mentions-legales.html">mentions légales</a> : les noms et marques des festivals appartiennent à leurs titulaires, et le site contient des liens vers des sites tiers dont l'éditeur ne contrôle pas le contenu.</p>
</section>

<section class="box"><h2>Données personnelles et cookies</h2>
<p>{cu_donnees} Détails dans la <a href="confidentialite.html">politique de confidentialité</a> et la <a href="cookies.html">politique de cookies</a>.</p>
</section>

<section class="box"><h2>Droit applicable</h2>
<p>Les présentes conditions sont soumises au droit français. En cas de litige, une solution amiable est recherchée en priorité ; à défaut, et sous réserve des règles impératives de protection du consommateur, les tribunaux français sont compétents.</p>
</section>
''')

    # ---------- confidentialité ----------
    legal_page("confidentialite.html", "Politique de confidentialité",
               (f"Données personnelles sur {SITE} : aucun compte, aucun cookie, ni publicité ni revente. Seule l'alerte e-mail, facultative, collecte votre adresse e-mail."
                if NEWSLETTER_ACTION else
                f"Comment {SITE} traite vos données personnelles : aucune collecte directe, pas de compte, pas de publicité, pas de revente."), f'''
<section class="box"><h2>En résumé</h2>
<ul class="facts">
{resume_collecte}
<li>{ic("check")}<strong>Aucun cookie</strong> déposé par le site lui-même</li>
<li>{ic("check")}<strong>Aucune publicité</strong>, aucun traceur publicitaire, aucun revendeur de données</li>
<li>{ic("check")}<strong>Aucune donnée vendue, louée ou transmise</strong> à des fins commerciales</li>
<li>{ic("alert")}{"Trois autres situations" if NEWSLETTER_ACTION else "Trois situations"} détaillées ci-dessous : les <strong>journaux de l'hébergeur</strong>, les <strong>cartes Google Maps</strong> (qui ne se chargent qu'à votre demande) et le <strong>courriel</strong> que vous choisiriez d'envoyer</li>
</ul>
</section>

<section class="box"><h2>Qui est responsable du traitement</h2>
<p>{EDITEUR}, éditeur de {SITE}, joignable à <a href="mailto:{CONTACT}">{CONTACT}</a>. Le site est un projet personnel sans activité commerciale.</p>
</section>

<section class="box"><h2>Ce que le site collecte lui-même</h2>
{collecte}
</section>
<section class="box"><h2>Bouton « Près de chez moi »</h2>
<p>Sur la page d'accueil, le bouton « Près de chez moi » demande votre position à votre navigateur, qui vous demande d'abord votre accord. Si vous acceptez, la distance jusqu'à chaque festival est calculée <strong>dans la page, sur votre appareil</strong>. Votre position n'est envoyée à aucun serveur, ni à l'éditeur ni à un tiers, et n'est pas enregistrée : elle disparaît quand vous quittez la page. Vous pouvez refuser ou retirer cette autorisation à tout moment dans les réglages de votre navigateur ; le reste du site fonctionne sans.</p>
<p>Le cœur « Ma liste » garde les festivals choisis dans le <strong>stockage local de votre navigateur</strong> (localStorage), sur votre appareil uniquement. Ce n'est pas un cookie : la liste n'est jamais envoyée à l'éditeur ni à un tiers, et vous pouvez l'effacer en retirant chaque festival de la page Ma liste ou en effaçant les données du site dans votre navigateur.</p>
<p>Si vous utilisez le bouton de mode clair ou sombre, votre choix (« clair » ou « sombre ») est gardé de la même façon, sur votre appareil uniquement.</p>
</section>
{newsletter}

<section class="box"><h2>Journaux de connexion de l'hébergeur</h2>
<p>Le site est hébergé par <strong>GitHub Pages</strong> (GitHub, Inc., États-Unis). Comme tout serveur web, GitHub enregistre techniquement les requêtes qu'il reçoit : adresse IP, date et heure, page demandée, navigateur utilisé.</p>
<ul class="facts">
<li><strong>Finalité :</strong> fournir le service, assurer la sécurité du serveur et prévenir les abus</li>
<li><strong>Base légale :</strong> intérêt légitime de l'hébergeur (article 6.1.f du RGPD)</li>
<li><strong>Destinataire :</strong> GitHub, Inc., en sa qualité d'hébergeur</li>
<li><strong>Transfert hors Union européenne :</strong> oui, vers les États-Unis, encadré notamment par des clauses contractuelles types, selon la déclaration de confidentialité de GitHub</li>
</ul>
<p class="small">L'éditeur n'a pas accès à ces journaux et ne peut pas les exploiter. Pour en savoir plus : <a href="https://docs.github.com/fr/site-policy/privacy-policies/github-general-privacy-statement" target="_blank" rel="noopener">déclaration de confidentialité de GitHub{EXT}</a>.</p>
</section>

<section class="box"><h2>Cartes Google Maps</h2>
<p>Chaque fiche de festival propose une carte du lieu. <strong>Cette carte n'est pas chargée automatiquement.</strong> Tant que vous ne cliquez pas sur « Afficher la carte », aucune requête n'est envoyée à Google et aucun cookie n'est déposé.</p>
<p>Si vous choisissez de l'afficher, Google reçoit votre adresse IP, des informations sur votre appareil, et peut déposer des cookies. Le traitement relève alors de Google.</p>
<ul class="facts">
<li><strong>Base légale :</strong> votre consentement, donné par le clic (article 6.1.a du RGPD)</li>
<li><strong>Retrait :</strong> rechargez la page, la carte redevient inactive</li>
<li><strong>Responsable :</strong> Google Ireland Limited et Google LLC</li>
</ul>
<p class="small">Détails sur la page <a href="cookies.html">cookies</a> et dans les <a href="https://policies.google.com/privacy?hl=fr" target="_blank" rel="noopener">règles de confidentialité de Google{EXT}</a>.</p>
</section>

<section class="box"><h2>Mesure d'audience</h2>
{audience}
</section>

<section class="box"><h2>Si vous écrivez à l'éditeur</h2>
<p>L'adresse de contact est la seule porte d'entrée de données personnelles. Si vous envoyez un courriel, l'éditeur reçoit votre adresse électronique, votre message et les informations techniques que votre messagerie y joint.</p>
<ul class="facts">
<li><strong>Finalité :</strong> répondre à votre message (signalement d'une erreur, demande d'exercice de vos droits, question)</li>
<li><strong>Base légale :</strong> intérêt légitime à répondre aux personnes qui le contactent (article 6.1.f du RGPD)</li>
<li><strong>Destinataire :</strong> l'éditeur seul, via son service de messagerie (Gmail, Google Ireland Limited et Google LLC)</li>
<li><strong>Conservation :</strong> le temps de traiter votre demande, puis suppression</li>
</ul>
</section>

<section class="box"><h2>Durée de conservation</h2>
<p>{"Les adresses inscrites à l'alerte e-mail sont conservées jusqu'à la désinscription (voir ci-dessus). En dehors de cela, l'éditeur" if NEWSLETTER_ACTION else "L'éditeur"} ne conserve aucune donnée personnelle. Les journaux de l'hébergeur sont conservés selon la politique de GitHub. Un courriel que vous envoyez à l'adresse de contact est conservé le temps nécessaire au traitement de votre demande, puis supprimé.</p>
</section>

<section class="box"><h2>Vos droits</h2>
<p>Le RGPD vous donne un droit d'accès, de rectification, d'effacement, de limitation, d'opposition et de portabilité sur vos données personnelles.</p>
<p>Pour les exercer, écrivez à <a href="mailto:{CONTACT}">{CONTACT}</a>. {"Pour l'alerte e-mail, l'éditeur traite votre demande avec Brevo. " if NEWSLETTER_ACTION else "L'éditeur ne détenant aucune donnée vous concernant, "}une demande portant sur les journaux de connexion doit être adressée à GitHub, et une demande portant sur les cartes à Google.</p>
<p>Vous pouvez aussi définir des directives relatives au sort de vos données après votre décès (loi Informatique et Libertés, article 85). Si vous estimez que vos droits ne sont pas respectés, vous pouvez saisir la <strong>CNIL</strong> : <a href="https://www.cnil.fr/fr/plaintes" target="_blank" rel="noopener">cnil.fr/fr/plaintes{EXT}</a>, ou 3 place de Fontenoy, TSA 80715, 75334 Paris Cedex 07.</p>
</section>

<section class="box"><h2>Mineurs</h2>
<p>Le site est accessible à tous{". L'alerte e-mail est réservée aux personnes de 15 ans et plus, âge à partir duquel un mineur peut consentir seul en France (loi Informatique et Libertés, article 45)" if NEWSLETTER_ACTION else " et ne collecte aucune donnée, y compris auprès des mineurs"}. Les festivals cités appliquent leurs propres règles d'âge, indiquées sur leurs sites officiels.</p>
</section>
''')

    # ---------- cookies ----------
    legal_page("cookies.html", "Politique de cookies",
               f"Politique de cookies de {SITE} : le site ne dépose aucun cookie et les cartes Google Maps ne se chargent qu'après votre clic, avec votre accord explicite.", f'''
<section class="box"><h2>Ce site ne dépose aucun cookie</h2>
<p>En naviguant sur {SITE}, <strong>aucun cookie n'est déposé sur votre appareil</strong> : ni cookie de session, ni cookie de mesure d'audience, ni cookie publicitaire. Le site ne vous demande donc aucun consentement et n'affiche aucun bandeau, parce qu'il n'a rien à vous faire accepter.</p>
<p class="small">Un bandeau cookies n'est obligatoire que lorsqu'un site dépose des traceurs non strictement nécessaires. Ce n'est pas le cas ici.</p>
</section>

<section class="box"><h2>La seule exception : les cartes Google Maps</h2>
<p>Chaque fiche de festival propose une carte du lieu, fournie par Google Maps. Elle fonctionne selon le principe du <strong>double clic</strong> recommandé par la CNIL :</p>
<ul class="facts">
<li><strong>À l'ouverture de la page :</strong> la carte est remplacée par un encadré gris. Aucune requête n'est envoyée à Google, aucun cookie n'est déposé.</li>
<li><strong>Si vous cliquez sur « Afficher la carte » :</strong> la carte se charge. Google reçoit alors votre adresse IP et peut déposer des cookies, notamment <code>NID</code> et <code>CONSENT</code>, utilisés pour les préférences d'affichage et la sécurité.</li>
<li><strong>Pour revenir en arrière :</strong> rechargez la page. La carte redevient inactive et ne se chargera pas tant que vous ne cliquerez pas à nouveau.</li>
</ul>
<p>Ce choix n'est pas mémorisé d'une page à l'autre, précisément parce que mémoriser votre choix supposerait de déposer un cookie.</p>
<p class="small">Durée de vie et finalité des cookies Google : <a href="https://policies.google.com/technologies/cookies?hl=fr" target="_blank" rel="noopener">règles de Google relatives aux cookies{EXT}</a>.</p>
</section>

{cookies_gc}<section class="box"><h2>Liens vers des sites tiers</h2>
<p>Les liens vers les sites officiels des festivals, leurs billetteries et les sources citées mènent vers des sites qui ont leurs propres pratiques en matière de cookies. Dès que vous quittez {SITE}, c'est la politique du site visité qui s'applique.</p>
</section>

<section class="box"><h2>Gérer les cookies dans votre navigateur</h2>
<p>Vous pouvez à tout moment bloquer ou supprimer les cookies déjà déposés depuis les réglages de votre navigateur :</p>
<ul>
<li><a href="https://support.google.com/chrome/answer/95647?hl=fr" target="_blank" rel="noopener">Google Chrome{EXT}</a></li>
<li><a href="https://support.mozilla.org/fr/kb/protection-renforcee-contre-suivi-firefox-ordinateur" target="_blank" rel="noopener">Mozilla Firefox{EXT}</a></li>
<li><a href="https://support.apple.com/fr-fr/guide/safari/sfri11471/mac" target="_blank" rel="noopener">Safari{EXT}</a></li>
<li><a href="https://support.microsoft.com/fr-fr/microsoft-edge/supprimer-les-cookies-dans-microsoft-edge-63947406-40ac-c3b8-57b9-2a946a29ae09" target="_blank" rel="noopener">Microsoft Edge{EXT}</a></li>
</ul>
<p class="small">Bloquer tous les cookies n'empêche pas de consulter {SITE}, puisqu'il n'en utilise aucun.</p>
</section>

<section class="box"><h2>Si cela change</h2>
<p>Si un outil déposant des cookies (publicité, mesure d'audience avec cookies…) était ajouté au site, cette page serait mise à jour et un véritable bandeau de consentement serait mis en place <strong>avant</strong> tout dépôt de cookie, avec un refus aussi simple que l'acceptation.</p>
</section>
''')


CSS = r'''
@font-face{font-family:"Big Shoulders";src:url(fonts/big-shoulders-display.woff2) format("woff2");font-weight:100 900;font-display:swap}
:root{--panneau:#f4f5f5;--bord:rgba(0,0,0,.08);--r:16px;--ease:cubic-bezier(.23,1,.32,1);--bg:#fff;--card:#fff;--ink:#111;--muted:#5a5a5a;--accent:#234b57;--accent-d:#17323b;--plum:#17323b;--pop:#ff5f52;--pop-d:#c4161c;--line:#e2e2e2;--line-d:#c2c2c2;--ok:#234b57;--warn:#8a5200;--brand:#111;--ink2:#333;--doux:#f1f2f2;--bulle:#fff;--focus:rgba(23,50,59,.35);--hero:#234b57;--dep:rgba(255,255,255,.24);--terre:#14323c;--f-btn:#234b57;--f-btn-h:#17323b;--f-actif:#111;--f-passe:#234b57;--f-prix:#0b0b0b;--f-prog:#2c5b68;--display:"Big Shoulders","Arial Narrow",Impact,sans-serif}
html[data-theme=dark]{color-scheme:dark;--panneau:#191b1c;--bord:rgba(255,255,255,.1);--bg:#0b0b0b;--card:#191b1c;--ink:#fff;--ink2:#dcdcdc;--muted:#b2b6b7;--accent:#93c9d6;--accent-d:#b5dde6;--plum:#b5dde6;--pop-d:#ff7b70;--line:#2b2e2f;--line-d:#4c5152;--ok:#93c9d6;--warn:#f2bd68;--brand:#fff;--doux:#272a2b;--bulle:#191b1c;--focus:rgba(147,201,214,.55);--hero:#234b57;--terre:#14323c;--f-btn:#2f6675;--f-btn-h:#3a7788;--f-actif:#3a7585;--f-passe:#234b57;--f-prix:#191b1c;--f-prog:#2c5b68}
html[data-theme=dark] .gd-classique{background:#8fb0ba}html[data-theme=dark] .gd-electro{background:#6f97ee}html[data-theme=dark] .gd-jazz{background:#c38f5c}html[data-theme=dark] .gd-rock{background:#e8604d}
::placeholder{color:var(--muted);opacity:1}.theme{display:none;width:40px;height:44px;margin:0 -10px 0 -8px;padding:0;border:0;background:none;color:var(--muted);cursor:pointer;border-radius:6px;touch-action:manipulation;transition:transform .12s var(--ease),color .15s var(--ease)}
html[data-theme] .theme{display:inline-flex;align-items:center;justify-content:center}
.theme .i{width:19px;height:19px;margin:0;color:inherit}.theme .i-soleil,html[data-theme=dark] .theme .i-lune{display:none}html[data-theme=dark] .theme .i-soleil{display:block}
.theme:active{transform:scale(.94)}.theme:focus-visible{outline:2px solid var(--accent);outline-offset:-4px}
@media (hover:hover) and (pointer:fine){.theme:hover{color:var(--accent)}}
@media print{.theme{display:none!important}}
*{box-sizing:border-box}
html{-webkit-tap-highlight-color:transparent;-webkit-text-size-adjust:100%;scroll-behavior:smooth;scroll-padding-top:76px}
::selection{background:var(--pop);color:#10262d}
button,a,[role=button],summary{touch-action:manipulation}
button,.btn,.mt,.gc,.tc{-webkit-user-select:none;user-select:none}
body{margin:0;font-family:system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;color:var(--ink);background:var(--bg);line-height:1.55;font-variant-numeric:tabular-nums}
.skip{position:absolute;left:-9999px;top:8px;z-index:100;background:var(--card);color:var(--accent);padding:8px 16px;border-radius:6px;font-weight:600}
.skip:focus{left:8px;outline:3px solid var(--pop-d)}
a:focus-visible,button:focus-visible,input:focus-visible,select:focus-visible{outline:3px solid var(--pop-d);outline-offset:2px}
.wrap{max-width:1260px;margin:0 auto;padding:0 20px}
a{color:var(--accent);text-decoration-thickness:1px;text-underline-offset:.2em;transition:color .15s var(--ease),text-decoration-color .15s var(--ease)}
.i{width:16px;height:16px;flex:none;fill:none;stroke:currentColor;stroke-width:1.5;stroke-linecap:round;stroke-linejoin:round;vertical-align:-3px;margin-right:8px;color:var(--muted)}
.btn .i{color:inherit;margin-right:8px}
.i.ext,.btn .i.ext{width:14px;height:14px;margin:0 0 0 5px;vertical-align:-2px;color:inherit}
/* en-tête */
.top{position:sticky;top:0;z-index:20;background:var(--bg);border-bottom:1px solid var(--line)}
.top .wrap{display:flex;justify-content:space-between;align-items:center;height:60px}
.brand{font-family:var(--display);font-weight:800;font-size:1.75rem;line-height:1;text-transform:uppercase;letter-spacing:.01em;color:var(--brand);text-decoration:none}
.top nav{display:flex;align-items:center;gap:20px;white-space:nowrap}
@media (max-width:560px){.top .lg{display:none}.nl-t{position:absolute;width:1px;height:1px;overflow:hidden;clip-path:inset(50%)}.nav-liste{position:relative}.nav-liste .fav-n{position:absolute;top:0;left:12px;min-width:16px;margin:0;padding:0 4px;font-size:.66rem;line-height:16px}.nav-liste .i{width:20px!important;height:20px!important;margin:0!important}.top nav{gap:14px}.brand{font-size:1.5rem}}
.top nav a{color:var(--muted);text-decoration:none;font-size:.95rem;padding:6px 0;border-bottom:2px solid transparent;transition:color .15s var(--ease),border-color .15s var(--ease)}
/* alerte e-mail */
.nl form{display:flex;flex-wrap:wrap;gap:12px;align-items:flex-end;margin-top:12px}
.nl-l{display:flex;flex-direction:column;gap:4px;font-size:.88rem;color:var(--muted);flex:1 1 220px}
.nl-l input,.nl-l select{height:46px;padding:0 12px;border:1px solid var(--line-d);border-radius:6px;font:inherit;font-size:1rem;color:var(--ink);background:var(--card)}
.nl-ok{flex:1 1 100%;font-size:.86rem;color:var(--muted);display:flex;gap:8px;align-items:flex-start}
.nl-ok input{margin-top:3px;width:18px;height:18px;flex:none}
.nl .btn{border:0;cursor:pointer;font:inherit;font-weight:600;height:46px}
.nl-hp{position:absolute;left:-9999px;width:1px;height:1px;opacity:0}
.fiche .nl{margin-top:28px}
.hero .nl{margin:22px 0 0;padding:14px 18px;max-width:820px;border:1px solid rgba(255,255,255,.28);border-radius:6px;background:rgba(16,38,45,.45);color:#fff}
.hero .nl h2{font-size:1.2rem;color:#fff}
.hero .nl .small,.hero .nl-l,.hero .nl-ok{color:#fff}
.hero .nl-ok a{color:#fff}
.hero .nl .btn{background:var(--pop);color:#17323b!important;font-weight:700}
.hero .nl .btn:focus-visible,.hero .nl input:focus-visible,.hero .nl select:focus-visible{outline-color:#fff}
/* guide */
.toc ol{display:flex;flex-wrap:wrap;gap:4px 22px;margin:24px 0 0;padding:12px 0;list-style:none;border-top:1px solid var(--line);border-bottom:1px solid var(--line);counter-reset:t}
.toc li{counter-increment:t}
.toc li::before{content:counter(t) ". ";color:var(--plum);font-family:var(--display);font-weight:800}
.guide .box p,.guide .facts{max-width:760px}
.guide .box{scroll-margin-top:16px}
.temoin{margin:24px 0 0;padding:4px 0 4px 20px;border-left:4px solid var(--accent);font-size:1.1rem;max-width:760px}
.temoin p{margin:0 0 8px}
.temoin footer{font-size:.9rem;color:var(--muted)}
/* bandeau */
.hero{position:relative;overflow:hidden;color:#fff;padding:40px 0 48px;background:var(--hero)}
.hero{display:flex;flex-direction:column}
.carte{order:2;display:block;width:100%;max-width:680px;height:auto;margin:14px auto 0;overflow:visible;animation:carte .9s var(--ease) .15s both;-webkit-tap-highlight-color:transparent}
.c-pays{fill:var(--terre)}
.c-deps path{fill:transparent;stroke:transparent;stroke-width:3;stroke-linejoin:round}
.c-deps path.on{fill:var(--dep);stroke:#fff}
.c-front{fill:none;stroke:#fff;stroke-width:3;stroke-linecap:round;stroke-linejoin:round;pointer-events:none}
.c-villes{pointer-events:none}
.c-villes text{font-size:29px;font-weight:500;fill:#fff}
.c-grand{display:none}
.c-pt{cursor:pointer}
.c-pt circle{fill:var(--pop);stroke:transparent;stroke-width:3;transition:r .15s var(--ease),stroke .15s}
.c-pt text{font-size:26px;font-weight:700;fill:#10262d;text-anchor:middle;pointer-events:none}
.c-pt.on circle{stroke:#fff;stroke-width:4}
.carte-dep{position:absolute;z-index:6;padding:7px 12px;border-radius:6px;background:#fff;color:#111;text-align:center;white-space:nowrap;pointer-events:none;box-shadow:0 4px 14px rgba(0,0,0,.35)}
.carte-dep[hidden]{display:none}.carte-dep b{display:block;font-size:1rem;line-height:1.25}.carte-dep span{font-size:.84rem;color:#5a5a5a}
.carte-dep.coin{width:212px;padding:0;background:none;box-shadow:none;color:#fff;text-align:left;white-space:normal}
.coin b{font-size:1.05rem;line-height:1.2;text-wrap:balance}.coin span,.coin em{display:block;margin-top:2px;font-size:.86rem;line-height:1.3;font-style:normal;color:#fff}
.coin span{display:-webkit-box;-webkit-box-orient:vertical;-webkit-line-clamp:2;overflow:hidden}.coin em{text-decoration:underline;text-underline-offset:3px}
.coin strong{display:block;margin-top:2px;font-family:var(--display);font-weight:800;font-size:1.55rem;line-height:1;color:var(--pop)}
.carte-bulle{position:absolute;z-index:5;width:min(290px,calc(100% - 24px));max-height:280px;overflow:auto;overscroll-behavior:contain;padding:6px;border-radius:10px;background:var(--bulle);color:var(--ink);box-shadow:0 10px 30px rgba(16,38,45,.35);animation:bulle .16s var(--ease)}
.carte-bulle[hidden]{display:none}
.carte-bulle a{display:block;padding:8px 10px;border-radius:7px;color:inherit;text-decoration:none}
.carte-bulle a+a{border-top:1px solid var(--line)}
.carte-bulle b{display:block;color:var(--accent);font-size:.98rem;line-height:1.25}
.carte-bulle span{display:block;color:var(--muted);font-size:.84rem;margin-top:2px}
.carte-bulle strong{display:block;color:var(--pop-d);font-size:.95rem;margin-top:2px}
.carte-bulle a:focus-visible{outline:2px solid var(--accent);outline-offset:-2px}
@media (hover:hover) and (pointer:fine){.carte-bulle a:hover{background:var(--doux)}.c-pt:hover circle{stroke:#fff}}
@keyframes carte{from{clip-path:circle(0% at 45% 40%)}to{clip-path:circle(75% at 45% 40%)}}
@keyframes bulle{from{opacity:0;transform:translateY(4px)}}
@media (min-width:980px){
.hero{flex-direction:row;align-items:center;min-height:clamp(600px,calc(100svh - 150px),760px)}
.hero .wrap{width:100%}
.c-petit{display:none}.c-grand{display:inline}
.c-villes text{font-size:18px}.c-pt text{font-size:17px}
.carte{--C:min(1220px,calc(100% - 40px));--T:min(460px,calc((var(--C) - 32px)*.4));position:absolute;z-index:2;margin:0;max-width:none;top:16px;bottom:34px;height:calc(100% - 50px);left:calc((100% - var(--C))/2 + var(--T) + 32px);width:calc(var(--C) - var(--T) - 32px)}
.hero .wrap>*{max-width:min(460px,calc((100% - 32px)*.4))}
}
.hero .wrap{position:relative;z-index:1}
.hero p{margin:0;color:#fff;font-size:1.08rem;max-width:580px;text-wrap:pretty}
.hero .wrap>*{animation:rise .5s var(--ease) both}
.hero h1,.fiche h1{animation:balayage .7s var(--ease) both}
@keyframes balayage{from{clip-path:inset(0 100% 0 0)}to{clip-path:inset(0 0 0 0)}}
.vu .hero .wrap>*,.vu .hero h1,.vu .fiche h1,.vu .carte{animation:none}
.hero .wrap>:nth-child(2){animation-delay:60ms}
.hero .wrap>:nth-child(3){animation-delay:120ms}
@keyframes rise{from{opacity:0;transform:translateY(10px)}}
/* filtres */
.geo-btn:active{transform:scale(.97)}
.geo-btn[aria-pressed=true]{background:var(--f-actif);border-color:var(--f-actif);color:#fff}
.geo-btn[aria-pressed=true] .i{stroke:currentColor}
.geo-btn:disabled{opacity:.6;cursor:progress}
.geo-btn:focus-visible{outline:3px solid var(--focus);outline-offset:2px}
.km{color:var(--ink);font-weight:600;font-size:.84rem}
.quick{margin-top:20px}
.mt b{font-size:.84rem;font-weight:400;line-height:1.2;color:var(--muted);margin-top:4px}.mt i{font-style:normal}@media (max-width:980px){.mt{flex-basis:68px}.months .mt span{font-size:1.5rem}.mt b{font-size:.95rem}.mt i{position:absolute;width:1px;height:1px;overflow:hidden;clip-path:inset(50%)}}
.mt span{font-family:var(--display);font-size:1.7rem;font-weight:800;line-height:1;color:var(--ink);text-transform:uppercase}
.mt[aria-pressed=true],.mt[aria-pressed=true]:hover:not(:disabled){background:var(--f-actif)}
.mt[aria-pressed=true] b{color:#fff}
.mt[aria-pressed=true] span{color:#fff}
.mt:disabled{opacity:.4;cursor:default}
.tc b{color:var(--muted);font-weight:400;font-size:.82em;margin-left:3px}
.tc:active{transform:scale(.97)}
.gc b{color:var(--muted);font-weight:400;font-size:.82em;margin-left:3px}
/* liste façon programme */
.card[hidden]{display:none}
.meta .dp{color:var(--muted);font-weight:600;font-variant-numeric:tabular-nums}
.onsite{margin:0;display:grid;grid-template-columns:repeat(auto-fill,minmax(240px,1fr));gap:0 28px}
.onsite div{padding:10px 0;border-bottom:1px solid var(--line)}
.onsite dt{font-family:var(--display);font-weight:800;text-transform:uppercase;font-size:1.05rem;letter-spacing:.01em}
.onsite dd{margin:2px 0 0;font-size:.92rem;line-height:1.45}
.onsite dd a{font-size:.8rem;color:var(--muted)}
.reg{color:var(--muted)}
.styles{margin:2px 0 0;font-size:.88rem;color:var(--muted)}
.vis{color:var(--muted);font-size:.84rem}
.free{color:var(--ok);font-weight:600;font-size:.84rem}
.meta{margin:0;color:var(--muted);font-size:.94rem}
.price{margin:0}
.tags{margin:4px 0}
.tag{display:inline;font-size:.92rem;color:var(--ink)}
.tag+.tag{margin-left:12px}
.btn:active,.mt:active:not(:disabled),.gc:active{transform:scale(.97)}
.linkbtn{background:none;border:0;color:var(--accent);font:inherit;cursor:pointer;text-decoration:underline}
.empty{color:var(--muted);text-align:center;padding:40px}
/* titres de section */
.note p{max-width:760px}
.explore h3{margin:20px 0 4px;font-size:.92rem;font-weight:600;color:var(--muted)}
/* fiches */
.fiche-top{display:grid;grid-template-columns:minmax(0,1fr) clamp(300px,34vw,400px);grid-template-areas:"titre affiche" "passe affiche" "intro affiche";grid-template-rows:auto auto 1fr;column-gap:40px;align-items:start}
.fiche-top h1{grid-area:titre}
.fiche-intro{grid-area:intro;min-width:0}
.affiche{grid-area:affiche;margin:0;align-self:start}
.affiche figcaption{margin-top:8px;font-size:.78rem;color:var(--muted);line-height:1.35}
.aff-ph .i{width:34px;height:34px;opacity:.7}
.aff-ph b{font-family:var(--display);font-size:1.35rem;font-weight:700;text-transform:uppercase;line-height:1;color:var(--ink)}
.aff-ph span{font-size:.85rem}
.passe small{font-size:.88rem;color:rgba(251,248,244,.85)}
.passe b{font-family:var(--display);font-weight:800;font-size:clamp(1.9rem,3.2vw,2.5rem);line-height:1;text-transform:uppercase;letter-spacing:.01em}
.passe b.long{font-size:clamp(1.5rem,2.6vw,1.9rem)}
.passe span{font-size:.95rem;color:rgba(251,248,244,.88);line-height:1.35}
.passe-billet{background:var(--f-prix)}
.passe-billet>b{color:var(--pop);font-size:clamp(3.2rem,6.4vw,4.6rem);line-height:.9;margin-top:12px}
.passe-billet>b.long{font-size:clamp(2.2rem,4.4vw,3.1rem)}
.passe-prix{list-style:none;margin:10px 0 0;padding:0}
.passe-prix li{display:flex;justify-content:space-between;align-items:baseline;gap:16px;padding:5px 0}
.passe-prix b{font-size:1.45rem;white-space:nowrap}
.passe-act{display:flex;flex-wrap:wrap;align-items:center;gap:10px 18px;margin-top:12px}
.passe-btn{white-space:nowrap;background:#fff;color:#111!important}
.passe-lien{color:#fbf8f4;font-size:.95rem;font-weight:600;padding:6px 0}
.passe-prog{grid-column:1/-1;background:var(--f-prog)}
.passe-prog b{font-size:clamp(1.35rem,2.4vw,1.75rem);line-height:1.1}
@media (hover:hover) and (pointer:fine){.passe-btn:hover{background:#fff}}
@media (max-width:640px){.passe{grid-template-columns:minmax(0,1fr)}.passe-btn{flex:1 1 100%}}
.fav .i{width:22px;height:22px;margin:0;transition:fill .15s var(--ease)}
.fav[aria-pressed="true"]{color:var(--accent)}
.fav[aria-pressed="true"] .i{fill:currentColor}
.fav:active{transform:scale(.9)}
.fav.fav-btn .i{width:18px;height:18px;margin-right:8px}
.fav.fav-btn[aria-pressed="true"]{background:var(--doux)}
@media (hover:hover) and (pointer:fine){.fav:hover{color:var(--accent)}}
.nav-liste .i{width:16px;height:16px;margin:0 6px -3px 0}
.fav-n{display:inline-block;min-width:20px;margin-left:6px;padding:1px 6px;border-radius:10px;background:var(--f-btn);color:#fff;font-size:.75rem;font-weight:700;line-height:1.4;text-align:center}
.fav-n[hidden]{display:none}
.fav-list{list-style:none;padding:0;margin:24px 0}
.fav-list li{display:grid;grid-template-columns:minmax(0,1fr) auto;gap:2px 16px;align-items:center;padding:14px 0;border-bottom:1px solid var(--line)}
.fav-list a{font-family:var(--display);font-weight:800;font-size:1.5rem;line-height:1.05;text-transform:uppercase;text-decoration:none;color:var(--ink)}
.fav-list .small{grid-column:1}
.fav-suppr{grid-column:2;grid-row:1/3;padding:10px 14px;border:1px solid var(--line-d);border-radius:6px;background:var(--card);color:var(--ink);font:inherit;font-size:.9rem;cursor:pointer}
.facts{list-style:none;padding:0;margin:0 0 12px}
.facts li{padding:9px 0;border-bottom:1px solid var(--line)}
.small{font-size:.88rem;color:var(--muted)}
.prices{width:100%;border-collapse:collapse}
.prices td{padding:9px 0;border-bottom:1px solid var(--line);vertical-align:top}
.prices td:last-child{text-align:right;font-weight:600;padding-left:12px}
.prices td[colspan]{text-align:left;font-weight:400;color:var(--muted)}
.evo{width:100%;max-width:680px;border-collapse:collapse;font-variant-numeric:tabular-nums;margin:0 0 18px}
.evo caption{text-align:left;font-weight:600;padding:6px 0}
.evo th,.evo td{padding:9px 0;border-bottom:1px solid var(--line);vertical-align:top;text-align:left;font-weight:400}
.evo td,.evo thead th+th{text-align:right;padding-left:12px;white-space:nowrap}
.evo thead th{font-size:.88rem;color:var(--muted)}
.evo.cal td,.evo.cal thead th+th{text-align:left;white-space:normal}
.evo.cal th[scope=row],.evo.cal thead th:first-child{width:30%}
.evo thead+tbody td:last-child,.evo tfoot th,.evo tfoot td{font-weight:600}
.map{width:100%;height:340px;border:0;border-radius:6px;background:var(--doux);display:block}
.map-wrap{width:100%}
.plan-links{display:flex;flex-wrap:wrap;gap:10px;margin:16px 0 6px}
.plan-type{font-weight:400;color:var(--muted)}
.plan-save{margin:10px 0 0}.plan-save summary{cursor:pointer;font-weight:500;padding:6px 0}.plan-save ul{margin:6px 0 8px;padding-left:20px}.plan-save li{margin:4px 0}
h3.utiles{font-size:1rem;font-weight:600;margin:20px 0 6px}
.map-ph-title{margin:0 0 8px;font-weight:600;font-size:1rem}
.map-ph .small{max-width:560px;margin:0 auto 16px}
.map-ph .btn{margin:0 auto 16px;display:inline-block;cursor:pointer;border:0;font-size:1rem;font-family:inherit}
.map-ph .small:last-child{margin-bottom:0}
.src a{word-break:break-word}
.see{margin-top:16px}
/* pages de listes */
.gl-desc{font-size:.98rem;line-height:1.5;max-width:68ch;margin-top:4px}
.saison ul{margin:0;padding-left:1.1em;display:grid;gap:6px}
.box.trajets ul{list-style:none;margin:12px 0 0;padding:0}.trajets li{padding:14px 0;border-top:1px solid var(--line)}.trajets li h3{margin:0 0 4px;font-size:1.05rem}.trajets li h3 small{font-weight:400;color:var(--muted)}.trajets li p{display:grid;grid-template-columns:7.6em minmax(0,1fr);gap:0 10px;margin:4px 0 0}#sans-voiture{scroll-margin-top:90px}
/* pages légales */
.legal{padding-top:28px;padding-bottom:12px;max-width:820px}
.legal h1{margin:0 0 8px;font-family:var(--display);font-weight:800;text-transform:uppercase;font-size:clamp(2.2rem,6vw,3.6rem);line-height:.95}
.legal .box p:last-child{margin-bottom:0}
.legal .facts .i{color:var(--ok)}
.legal code{background:var(--doux);padding:1px 6px;border-radius:4px;font-size:.9em}
.legal .upd{margin:20px 0 0;text-align:center}
/* pied de page */
@media (hover:hover) and (pointer:fine){
.hero .nl .btn:hover{background:#ff8379}
.toc a:hover{color:var(--accent)}
.top nav a:hover{color:var(--accent)}
.mt:hover:not(:disabled){background:var(--doux)}
.btn:hover{background:var(--f-btn-h)}
.top nav a:hover{border-bottom-color:var(--pop)}
a:hover{text-decoration-thickness:2px}
}
.budget{display:grid;grid-template-columns:1fr;gap:6px 0;max-width:420px}
.bf{font-size:.92rem;margin-top:8px}
.bi{padding:10px 12px;border:1px solid var(--line);border-radius:8px;font:inherit;background:var(--card);color:var(--ink)}
.replie{display:none!important}.voir-reste{display:block;width:100%;margin-top:12px}
.budget-total{margin:16px 0 0;font-size:1.1rem;min-height:1.6em}
@view-transition{navigation:auto}
.top{view-transition-name:entete}
::view-transition-old(root){animation:vt-sortie .38s var(--ease) both}
::view-transition-new(root){animation:vt-entree .38s var(--ease) both}
html.vt-retour::view-transition-old(root){animation-name:vt-sortie-retour}
html.vt-retour::view-transition-new(root){animation-name:vt-entree-retour}
@keyframes vt-entree{from{transform:translateX(100%)}}
@keyframes vt-sortie{to{transform:translateX(-30%);opacity:.4}}
@keyframes vt-entree-retour{from{transform:translateX(-30%);opacity:.4}}
@keyframes vt-sortie-retour{to{transform:translateX(100%)}}
html.vt-retour::view-transition-old(root){z-index:2}
/* Code couleur : dates en bleu pétrole, prix et billets en vert, une pastille par famille de genre */
.prices td:last-child{color:var(--pop-d);font-size:1.08rem}
.c-date{color:var(--accent);font-weight:600}
.facts li>.i{color:var(--accent-d)}
.box h2 .i{width:26px;height:26px;stroke-width:1.6;margin-right:10px;vertical-align:-3px;color:var(--accent)}
.onsite dt .i{width:18px;height:18px;margin-right:8px;vertical-align:-2px;color:var(--accent)}
.g{white-space:nowrap}
.styles{display:flex;flex-wrap:wrap;gap:0 12px}
.gd{display:inline-block;width:9px;height:9px;border-radius:50%;margin-right:6px;vertical-align:1px;background:#a0958b}
.gd-electro{background:#3d6fd9}.gd-rock{background:#d1432f}.gd-pop{background:#c98aa6}.gd-rap{background:#d9a521}
.gd-jazz{background:#9a6332}.gd-classique{background:#4f6b73}.gd-monde{background:#e0782f}
.gc .gd{width:8px;height:8px}
/* Fiche : bandeau type + genres, année en couleur, trait vert sous le titre */
/* Petits détails : le cœur rebondit, le compteur de Ma liste saute */
.fav.pop .i{animation:coeur .45s var(--ease)}
@keyframes coeur{0%{transform:scale(1)}35%{transform:scale(1.35)}100%{transform:scale(1)}}
.fav-n.bump{animation:bump .4s var(--ease)}
@keyframes bump{0%{transform:scale(1)}40%{transform:scale(1.4)}100%{transform:scale(1)}}
/* confirmations : pulsation, icônes enchaînées avec un flou, élément qui grandit */
.pulse{animation:pulse .6s var(--ease)}
@keyframes pulse{0%{box-shadow:0 0 0 0 var(--pulse,rgba(35,75,87,.45))}35%{transform:scale(1.045)}100%{box-shadow:0 0 0 14px rgba(35,75,87,0);transform:scale(1)}}
.hero .nl .btn.pulse{--pulse:rgba(255,95,82,.6)}
.ico-swap{display:inline-grid;vertical-align:-3px;margin-right:8px}
.ico-swap>.i{grid-area:1/1;margin:0;transition:opacity .22s var(--ease),filter .22s var(--ease),transform .22s var(--ease)}
.ico-swap>.i+.i,.ok .ico-swap>.i:first-child{opacity:0;filter:blur(4px);transform:scale(.6)}
.ok .ico-swap>.i+.i{opacity:1;filter:none;transform:none}
.lbl{display:inline-block;transition:filter .22s var(--ease),opacity .22s var(--ease)}
.morph{overflow:hidden;white-space:nowrap}
.share-msg{position:absolute;width:1px;height:1px;overflow:hidden;clip-path:inset(50%)}
.share-msg.vis{position:static;width:auto;height:auto;clip-path:none}
/* fin de défilement : effet élastique */
.elastique>*{translate:var(--el-x,0) var(--el-y,0)}
.elastique.retour>*{transition:translate .55s cubic-bezier(.34,1.56,.64,1)}
/* moins de choix affichés d'un coup */
/* cibles assez grandes au doigt (loi de Fitts) */
@media (pointer:coarse){.tc,.gc,.top nav a,.fav-suppr,.carte-bulle a{min-height:44px}.tc,.gc{display:inline-flex;align-items:center}.top nav a{display:inline-flex;align-items:center}}
@media (prefers-reduced-motion:reduce){.pulse,.hero h1,.fiche h1{animation:none}.ico-swap>.i,.lbl,.elastique.retour>*{transition:none}}
@media (prefers-reduced-motion:reduce){.carte,.carte-bulle{animation:none}.c-pt circle{transition:none}}
@media (prefers-reduced-motion:reduce){.fav.pop .i,.fav-n.bump{animation:none}.card:hover,.card:active{transform:none}}
@media (prefers-reduced-motion:reduce){@view-transition{navigation:none}}
@media (prefers-reduced-motion:reduce){html{scroll-behavior:auto}.card,.btn,.mt,.gc,a{transition:none}.hero .wrap>*{animation:none}}
@media (max-width:820px){
.fiche-top{grid-template-columns:minmax(0,1fr);grid-template-areas:"titre" "passe" "affiche" "intro"}
.affiche{width:min(400px,100%);margin:0 auto 20px}
.affiche.vide{width:min(220px,60%)}
}
@media (max-width:640px){
.hero{padding:28px 0 46px}
}
@media (pointer:coarse){input,select,textarea{font-size:16px}}
/* ===== Refonte du 15/12/2026 : blocs arrondis, cartes à affiches, police d'affiche réservée aux H1, prix, mois et artistes ===== */
.btn{display:inline-flex;align-items:center;justify-content:center;gap:0;min-height:48px;padding:0 22px;border:0;border-radius:999px;background:var(--f-btn);color:#fff!important;font:inherit;font-weight:600;line-height:1.2;text-align:center;text-decoration:none;cursor:pointer;transition:background-color .15s var(--ease),transform .12s var(--ease)}
.btn.ghost{background:var(--card);color:var(--ink)!important;border:1px solid var(--line-d)}
/* bandeau d'accueil */
.hero h1{margin:0 0 22px;font-family:var(--display);font-weight:800;text-transform:uppercase;text-wrap:balance;font-size:clamp(2.3rem,4.6vw,3.5rem);line-height:.95;letter-spacing:.005em}
.filters{display:grid;grid-template-columns:1fr 1fr;gap:8px;padding:10px;border-radius:20px;background:var(--card);color:var(--ink)}
.filters input,.filters select{width:100%;min-width:0;height:48px;padding:0 14px;border:1px solid var(--line-d);border-radius:12px;background:var(--card);color:var(--ink);font:inherit;font-size:1rem}
.filters input{grid-column:1/-1;height:54px;font-size:1.08rem}
.filters .btn,.geo-btn{height:48px;border-radius:12px;padding:0 12px}
.filters #voir{background:var(--pop);color:#111!important}
.geo-btn{display:inline-flex;align-items:center;justify-content:center;gap:2px;border:1px solid var(--line-d);background:var(--card);color:var(--ink);font:inherit;font-weight:600;cursor:pointer;touch-action:manipulation;transition:background-color .15s var(--ease),transform .12s var(--ease)}
.hero .geo-msg{margin:10px 2px 0;font-size:.86rem;color:rgba(255,255,255,.88)}
.chiffres{list-style:none;display:flex;gap:10px 26px;margin:24px 0 0;padding:0}
.chiffres li{display:flex;flex-direction:column;gap:3px}
.chiffres b{font-family:var(--display);font-weight:800;font-size:1.9rem;line-height:1;color:#fff}
.chiffres span{font-size:.84rem;line-height:1.25;color:rgba(255,255,255,.88)}
/* raccourcis */
.months{scroll-snap-type:x proximity;scrollbar-width:none;overscroll-behavior-x:contain;display:flex;gap:4px;overflow-x:auto;padding:6px;border-radius:var(--r);background:var(--panneau)}
.mt{position:relative;scroll-snap-align:start;flex:1 0 58px;display:flex;flex-direction:column;align-items:center;padding:12px 4px 10px;border:0;border-radius:11px;background:none;color:var(--ink);font:inherit;cursor:pointer;transition:background-color .15s var(--ease),transform .12s var(--ease)}
.quick{margin-top:28px}
.tchips,.gchips{display:flex;flex-wrap:wrap;gap:8px;margin:12px 0 0}
.tc,.gc{display:inline-flex;align-items:center;gap:3px;min-height:40px;padding:0 15px;border:1px solid var(--line-d);border-radius:999px;background:var(--card);color:var(--ink);font:inherit;font-size:.93rem;white-space:nowrap;cursor:pointer;transition:background-color .15s var(--ease),transform .12s var(--ease)}
.tc[aria-pressed=true],.gc[aria-pressed=true]{background:var(--f-actif);border-color:var(--f-actif);color:#fff}
.tc[aria-pressed=true] b,.gc[aria-pressed=true] b{color:#fff}
/* liste en cartes */
.home{scroll-margin-top:8px;padding-top:40px}
.barre-liste{display:flex;flex-wrap:wrap;align-items:center;gap:8px}
.count{flex:1 1 200px;margin:0;font-size:1.6rem;font-weight:700;line-height:1.1;letter-spacing:-.015em}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(270px,1fr));gap:34px 22px;margin-top:22px}
.card{position:relative;display:flex;flex-direction:column;min-width:0}
.card .thumb{display:flex;align-items:center;justify-content:center;aspect-ratio:4/3;overflow:hidden;border-radius:var(--r);background:var(--panneau);outline:1px solid var(--bord);outline-offset:-1px}
.thumb img{display:block;width:100%;height:100%;object-fit:contain;transition:transform .35s var(--ease)}
.rv .thumb img{opacity:0;transition:opacity .4s var(--ease),transform .35s var(--ease)}
.rv .thumb img.in{opacity:1}
.nom-seul{padding:56px 18px 18px;text-align:center;font-family:var(--display);font-weight:800;font-size:1.75rem;line-height:1;text-transform:uppercase;text-wrap:balance;color:#fff}
.card .t0{background:#234b57}.card .t1{background:#111}.card .t2{background:#ff5f52;color:#111}
.when{position:absolute;top:10px;left:10px;display:flex;flex-direction:column;align-items:center;min-width:52px;padding:7px 10px 6px;border-radius:11px;background:#fff;color:#111;line-height:1;pointer-events:none;box-shadow:0 1px 4px rgba(0,0,0,.22)}
.when span{font-family:var(--display);font-weight:800;font-size:1.02rem;text-transform:uppercase;color:#c4161c}
.when b{margin-top:2px;font-family:var(--display);font-weight:800;font-size:1.45rem;white-space:nowrap}
.when.tbc b{display:none}
.when.tbc .sr{position:static;width:auto;height:auto;clip:auto;margin-top:3px;font-family:inherit;font-weight:500;font-size:.72rem;text-transform:none;color:#444}
.fav{position:relative;z-index:2;display:inline-flex;align-items:center;justify-content:center;width:44px;height:44px;padding:0;border:0;border-radius:50%;background:#fff;color:#111;cursor:pointer;touch-action:manipulation;transition:color .15s var(--ease),transform .12s var(--ease)}
.card .fav{position:absolute;top:8px;right:8px;box-shadow:0 1px 4px rgba(0,0,0,.22)}
.card .fav[aria-pressed=true]{color:#c4161c}
.fav.fav-btn{width:auto;height:auto;min-height:48px;padding:0 20px;border-radius:999px}
.what{padding-top:12px}
.nom{margin:0;font-size:1.14rem;font-weight:700;line-height:1.25;letter-spacing:-.01em;text-wrap:balance}
.nom a{color:var(--ink);text-decoration:none}
.nom a::after{content:"";position:absolute;inset:0;border-radius:var(--r)}
.card .meta{margin:3px 0 0;font-size:.92rem;color:var(--ink2)}
.card .quand{color:var(--accent);font-weight:600}
.card .styles{margin:5px 0 0;font-size:.85rem}
.card .gl-desc{margin:8px 0 0;font-size:.9rem;line-height:1.45;color:var(--ink2)}
.aside{padding-top:8px}
.aside .price{display:flex;flex-wrap:wrap;align-items:baseline;gap:0 8px;font-size:.9rem;color:var(--pop-d)}
.aside .price b{font-family:var(--display);font-weight:800;font-size:1.7rem;line-height:1.1;white-space:nowrap}
.aside .price i{font-style:normal;font-size:.84rem;line-height:1.35;color:var(--muted)}
.aside .price.na{color:var(--muted)}.aside .price .pj{flex-basis:100%}
.infos{display:flex;flex-wrap:wrap;gap:0 10px;margin-top:2px;font-size:.84rem;color:var(--muted)}
.cd:not(:empty){color:var(--accent);font-weight:600}
.plus{margin:34px 0 0;text-align:center}.plus[hidden]{display:none}
/* titres et blocs */
.box h2,.note h2,.nl h2,.news h2{margin:0 0 14px;font-family:inherit;font-size:1.4rem;font-weight:700;line-height:1.2;letter-spacing:-.015em;text-transform:none}
.note{margin:56px auto 0}
.fiche{padding-bottom:32px}
.box{position:relative;margin:20px 0 0;padding:24px;border-radius:var(--r);background:var(--panneau)}
.legal .box{padding:0;margin-top:36px;background:none}
.guide .box{margin-top:16px;max-width:860px}
.fav-list a{font-family:inherit;font-size:1.12rem;font-weight:700;line-height:1.25;text-transform:none}
.fiche .box[id]{scroll-margin-top:56px}
.two{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(300px,100%),1fr));gap:20px;margin:20px 0 0}
.two .box{margin:0}
.box h2 .i{width:22px;height:22px;vertical-align:-3px}
.box ul:not([class]){margin:0;padding-left:1.15em}
.box li+li{margin-top:6px}.facts li+li,.rel li+li,.onsite li+li{margin-top:0}
.box>:last-child,.box>:last-child>:last-child{margin-bottom:0}
.box .src{margin:0;padding-left:1.15em}
.onsite dt{font-family:inherit;font-size:1rem;font-weight:600;text-transform:none;letter-spacing:0}
.facts li:last-child,.prices tr:last-child td,.onsite div:last-child{border-bottom:0}
.prices td:last-child{font-family:var(--display);font-weight:800;font-size:1.25rem;line-height:1.2}
.nl{margin:48px 0 0;padding:28px;border-radius:var(--r);background:var(--f-prog);color:#fff}
.nl .small,.nl-l,.nl-ok,.nl-ok a{color:#fff}
.nl .btn{background:#fff;color:#111!important}
.news{margin:56px 0 0}
.news ol{list-style:none;display:grid;grid-template-columns:repeat(auto-fill,minmax(min(340px,100%),1fr));gap:12px;margin:0;padding:0}
.news li{position:relative;padding:16px 18px;border-radius:var(--r);background:var(--panneau)}
.news time{display:block;font-size:.82rem;color:var(--muted)}
.news a{display:block;margin-top:2px;font-size:1.05rem;font-weight:700;line-height:1.25;color:var(--ink);text-decoration:none}
.news a::after{content:"";position:absolute;inset:0;border-radius:var(--r)}
.news li p{margin:5px 0 0;font-size:.9rem;line-height:1.45;color:var(--muted)}
.news .small{margin-top:10px}
.chips-nav{list-style:none;display:flex;flex-wrap:wrap;gap:8px;margin:0 0 18px;padding:0}
.chips-nav li{margin:0!important}
.chips-nav a,.chips-nav .cur{display:inline-flex;align-items:center;min-height:38px;padding:0 14px;border:1px solid var(--line-d);border-radius:999px;background:var(--card);color:var(--ink);font-size:.93rem;text-decoration:none}
.chips-nav b{margin-left:6px;font-weight:400;font-size:.88em;color:var(--muted)}
.chips-nav .cur{background:var(--f-actif);border-color:var(--f-actif);color:#fff}.chips-nav .cur b{color:#fff}
/* bandeau des fiches, pages de listes et guide : toute la largeur, sans défilement horizontal */
.bandeau{padding:24px 0 44px;background:var(--hero);box-shadow:0 0 0 100vmax var(--hero);clip-path:inset(0 -100vmax);color:#fff}
.bandeau a:not(.btn){color:#fff}
.crumb{margin:0 0 18px;font-size:.92rem;color:rgba(255,255,255,.88)}
.kicker{display:flex;flex-wrap:wrap;align-items:center;gap:8px;margin:0 0 16px;font-size:.9rem}
.k-type,.kicker .g{display:inline-flex;align-items:center;min-height:30px;padding:0 12px;border-radius:999px;background:rgba(0,0,0,.28)}
.kicker .k-type{background:#fff;color:#111;font-weight:600}
.kicker .gd{outline:1px solid rgba(255,255,255,.7)}
.fiche h1{margin:0 0 10px;font-family:var(--display);font-weight:800;text-transform:uppercase;text-wrap:balance;font-size:clamp(2.8rem,7.4vw,5.4rem);line-height:.9;letter-spacing:.005em;color:#fff}
.fiche h1 .an{color:var(--pop)}
.lead{max-width:720px;margin:0 0 8px;font-size:1.08rem;color:inherit}
.bandeau>p:not(.lead):not(.kicker){max-width:760px;margin:12px 0 0;color:rgba(255,255,255,.9)}
.affiche img{display:block;width:100%;height:auto;border-radius:var(--r);background:#fff}
.bandeau .affiche figcaption{color:rgba(255,255,255,.88);font-size:.82rem}
.aff-ph{aspect-ratio:4/3;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:8px;padding:20px;border-radius:var(--r);background:rgba(0,0,0,.22);text-align:center}
.aff-ph,.aff-ph b,.aff-ph .i{color:#fff}
.passe{grid-area:passe;display:grid;grid-template-columns:minmax(0,1.35fr) minmax(0,1fr);gap:12px;margin:18px 0 24px;color:#fff}
.passe>div{display:flex;flex-direction:column;gap:6px;min-width:0;padding:22px 24px;border-radius:var(--r);background:var(--f-prog)}
.passe>.passe-billet{background:#0b0b0b}
.passe small .i{width:15px;height:15px;margin-right:6px;vertical-align:-2px;color:inherit}
.passe-btn{background:#fff;color:#111!important}
.passe-prog{grid-column:1/-1}
.actions{display:flex;flex-wrap:wrap;gap:8px;align-items:center;margin:18px 0 0}
.bandeau .btn.ghost,.bandeau .fav.fav-btn,.bandeau .fav.fav-btn[aria-pressed=true]{border:1px solid rgba(255,255,255,.55);background:transparent;color:#fff!important}
.tiles{list-style:none;display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:12px;margin:24px 0 10px;padding:0}
.tiles li{display:flex;flex-direction:column;gap:4px;padding:16px 18px;border-radius:var(--r);background:var(--panneau)}
.tiles small{font-size:.86rem;color:var(--muted)}
.tiles b,.cd.big:not(:empty){font-family:var(--display);font-size:1.5rem;font-weight:700;line-height:1.05;color:var(--ink)}
.toc{display:flex;flex-wrap:wrap;align-items:center;gap:6px;margin:18px 0 0}
.toc a{display:inline-flex;align-items:center;min-height:40px;padding:0 15px;border:1px solid var(--line-d);border-radius:999px;background:var(--card);color:var(--ink);font-size:.93rem;text-decoration:none}
.toc a:focus-visible{outline:2px solid var(--accent);outline-offset:2px}
.fiche:not(.guide)>.toc{position:sticky;top:60px;z-index:10;margin-inline:-20px;padding:10px 20px;background:var(--bg)}
.fiche:not(.guide)>.toc span{margin-right:6px;font-size:.88rem;color:var(--muted)}
.toc ol{margin:0;padding:0;gap:8px;border:0}.toc li{display:flex;align-items:center}.toc li::before{content:none}
.lineup{display:flex;flex-wrap:wrap;align-items:center;gap:8px;margin:4px 0 14px}
.act{padding:7px 14px;border-radius:999px;background:var(--card);border:1px solid var(--line);font-size:.98rem;font-weight:500;line-height:1.3}
.act.tete,.court .act{padding:0;margin-right:22px;border:0;background:none;font-family:var(--display);font-weight:800;font-size:clamp(2rem,4.6vw,3.1rem);line-height:1;text-transform:uppercase;color:var(--ink)}
.act small{font-size:.86em;font-weight:400;color:var(--muted)}
.act.tete small,.court .act small{display:block;margin-top:2px;font-family:system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;font-size:.92rem;line-height:1.3;letter-spacing:0;text-transform:none}
.saut{flex-basis:100%;height:4px}
.rel{list-style:none;display:grid;grid-template-columns:repeat(auto-fit,minmax(230px,1fr));gap:10px;margin:0;padding:0}
.rel li{position:relative;padding:15px 16px;border-radius:12px;background:var(--card);border:1px solid var(--line)}
.rel a{font-size:1.04rem;font-weight:700;line-height:1.25;color:var(--ink);text-decoration:none}
.rel a::after{content:"";position:absolute;inset:0;border-radius:12px}
.rel .small{display:block;margin-top:3px}
.map-ph{padding:28px 20px;border-radius:12px;background:var(--card);text-align:center}
.map,.bi,.nl-l input,.nl-l select,.fav-suppr{border-radius:12px}
/* barre prix + billetterie, téléphone seulement */
.barre{display:none}
/* pied de page */
footer{margin-top:72px;padding:48px 0 36px;background:#0b0b0b;color:#c9cdce;font-size:.9rem;border-top:1px solid var(--line)}
footer .wrap{display:grid;grid-template-columns:minmax(0,2fr) 1fr 1fr;gap:28px 56px}
footer .brand{color:#fff}footer p{max-width:520px;margin:14px 0 0}
.foot-nav{display:flex;flex-direction:column;align-items:flex-start;gap:2px}
.foot-nav b{margin-bottom:6px;color:#fff;font-weight:600}
.foot-nav a{padding:5px 0;color:#c9cdce;text-decoration:none}
footer .foot-copy{grid-column:1/-1;max-width:none;margin:0;padding-top:20px;border-top:1px solid #2b2e2f;font-size:.85rem}
@media (hover:hover) and (pointer:fine){
.card:hover .thumb img{transform:scale(1.03)}
.card:hover .nom a,.news li:hover a,.rel li:hover a{color:var(--accent)}
.tc:hover:not([aria-pressed=true]),.gc:hover:not([aria-pressed=true]),.chips-nav a:hover,.toc a:hover,.btn.ghost:hover{background:var(--doux);color:var(--ink)}
.mt:hover:not(:disabled):not([aria-pressed=true]){background:var(--card)}
.filters #voir:hover{background:#ff7a6f}.passe-btn:hover,.nl .btn:hover{background:#e9ecec}
.bandeau .btn.ghost:hover,.bandeau .fav.fav-btn:hover{background:rgba(255,255,255,.14)}
.foot-nav a:hover{color:#fff;text-decoration:underline}
}
@media (pointer:coarse){.chips-nav a,.toc a,.foot-nav a{min-height:44px}.foot-nav a{display:inline-flex;align-items:center}}
@media (min-width:980px){
.carte{--T:min(470px,calc((var(--C) - 32px)*.42))}
.hero .wrap>*{max-width:min(470px,calc((100% - 32px)*.42))}
}
@media (max-width:820px){
.affiche{width:min(340px,100%);margin:0 0 22px}
.barre:not([hidden]){position:fixed;z-index:30;left:0;right:0;bottom:0;display:flex;align-items:center;justify-content:space-between;gap:14px;padding:10px 16px calc(10px + env(safe-area-inset-bottom,0px));background:#0b0b0b;color:#fff;border-top:1px solid #2b2e2f}
.barre span{min-width:0}.barre b{display:block;font-family:var(--display);font-weight:800;font-size:1.5rem;line-height:1;color:var(--pop)}
.barre small{display:block;margin-top:3px;font-size:.78rem;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;color:#d6dadb}
.barre .btn{flex:none;min-height:46px;background:#fff;color:#111!important}
.a-barre footer{padding-bottom:110px}
footer .wrap{grid-template-columns:1fr 1fr}.foot-id{grid-column:1/-1}
}
@media (max-width:640px){
.hero{padding:28px 0 30px}
.chiffres{justify-content:space-between;gap:10px}.chiffres b{font-size:1.6rem}.chiffres span{font-size:.78rem}
.tchips,.gchips{flex-wrap:nowrap;overflow-x:auto;scrollbar-width:none;overscroll-behavior-x:contain;margin-inline:-20px;padding-inline:20px}
.tc,.gc{flex:none}
.grid{grid-template-columns:repeat(2,minmax(0,1fr));gap:26px 14px}
.grid.detail{grid-template-columns:minmax(0,1fr)}
.grid:not(.detail) .styles{display:none}
.grid:not(.detail) .nom{font-size:1rem}.grid:not(.detail) .meta{font-size:.85rem}
.grid:not(.detail) .when{top:6px;left:6px;min-width:44px;padding:5px 7px}.grid:not(.detail) .when span{font-size:.86rem}.grid:not(.detail) .when b{font-size:1.15rem}.grid:not(.detail) .when.tbc .sr{font-size:.66rem}
.grid:not(.detail) .card .fav{top:2px;right:2px;width:44px;height:44px;box-shadow:none;background:none}
.grid:not(.detail) .card .fav::before{content:"";position:absolute;inset:5px;z-index:-1;border-radius:50%;background:#fff;box-shadow:0 1px 4px rgba(0,0,0,.22)}
.grid:not(.detail) .fav .i{width:18px;height:18px}
.grid:not(.detail) .nom-seul{padding:44px 8px 8px;font-size:1.15rem}
.aside .price b{font-size:1.45rem}
.box,.nl{padding:20px 18px}
.fiche:not(.guide)>.toc{flex-wrap:nowrap;overflow-x:auto;scrollbar-width:none}.fiche:not(.guide)>.toc span{display:none}.toc a{flex:none}
.passe{grid-template-columns:minmax(0,1fr);gap:10px}.passe-btn{flex:1 1 100%}.passe>div{padding:16px 18px}
/* Fiche sur téléphone : dates avant le prix, affiche réduite, tuiles sur deux colonnes, budget en lignes */
.passe .passe-dates{order:-1}.passe-billet>b{margin-top:4px;font-size:3rem}.fiche .kicker>:nth-child(n+3){display:none}
.fiche .affiche{width:auto;margin:0 0 16px}.fiche .affiche img{width:auto;max-width:100%;max-height:260px}
.tiles{grid-template-columns:1fr 1fr;gap:8px;margin-top:16px}.tiles li{padding:12px 14px}.tiles b,.cd.big:not(:empty){font-size:1.25rem}
.fiche:not(.guide)>.toc{margin-top:0}
.budget{grid-template-columns:minmax(0,1fr) 112px;gap:10px 12px;align-items:center}.budget .bf{margin:0}.budget .bi{min-width:0;width:100%}.budget .small{grid-column:1/-1;margin:0}.budget select.bi{grid-column:1/-1}.budget .bf[for=b-form]{grid-column:1/-1}
.filters .btn,.geo-btn{padding:0 6px;font-size:.95rem;white-space:nowrap}.geo-btn .i{margin-right:4px}
.news li:nth-child(n+5){display:none}
.actions .btn{flex:1 1 auto}
.act{font-size:.92rem;padding:6px 12px}.act.tete,.court .act{margin-right:14px}
}
@media (max-width:340px){.grid{grid-template-columns:minmax(0,1fr)}.chiffres{flex-wrap:wrap}}
@media (prefers-reduced-motion:reduce){.thumb img,.tc,.gc{transition:none}.card:hover .thumb img{transform:none}}
'''

JS = r'''// Outils d'animation communs : l'élément grandit au lieu d'être remplacé, le texte s'enchaîne avec un léger flou, pulsation de confirmation.
var FG = (function () {
  var calme = matchMedia('(prefers-reduced-motion: reduce)');
  function morph(el, change, lbl) {
    if (calme.matches) { change(); return; }
    var w0 = el.getBoundingClientRect().width;
    if (lbl) { lbl.style.transition = 'none'; lbl.style.filter = 'blur(4px)'; lbl.style.opacity = '.25'; }
    change();
    var w1 = el.getBoundingClientRect().width;
    if (Math.abs(w1 - w0) > 1) {
      el.classList.add('morph'); el.style.width = w0 + 'px'; void el.offsetWidth;
      el.style.transition = 'width .3s cubic-bezier(.34,1.3,.64,1), transform .12s'; el.style.width = w1 + 'px';
      clearTimeout(el._m);
      el._m = setTimeout(function () { el.style.width = ''; el.style.transition = ''; el.classList.remove('morph'); }, 320);
    }
    if (lbl) { void lbl.offsetWidth; lbl.style.transition = ''; lbl.style.filter = ''; lbl.style.opacity = ''; }
  }
  function pulse(el) {
    if (calme.matches) return;
    el.classList.remove('pulse'); void el.offsetWidth; el.classList.add('pulse');
    el.addEventListener('animationend', function f(e) { if (e.animationName === 'pulse') { el.classList.remove('pulse'); el.removeEventListener('animationend', f); } });
  }
  // Fin de défilement : la liste dépasse un peu, freinée, puis revient comme un élastique.
  function elastique(el, axe) {
    if (!el || calme.matches) return;
    var off = 0, t = null, v = axe === 'x' ? '--el-x' : '--el-y';
    el.classList.add('elastique');
    el.addEventListener('wheel', function (e) {
      var d = axe === 'x' ? e.deltaX : e.deltaY;
      if (!d) return;
      var max = axe === 'x' ? el.scrollWidth - el.clientWidth : el.scrollHeight - el.clientHeight;
      var pos = axe === 'x' ? el.scrollLeft : el.scrollTop;
      if (max <= 0 || !((pos <= 0 && d < 0) || (pos >= max - 1 && d > 0))) return;
      e.preventDefault();
      el.classList.remove('retour');
      off -= d * 0.35 * (1 - Math.min(Math.abs(off), 40) / 40);
      off = Math.max(-40, Math.min(40, off));
      el.style.setProperty(v, off + 'px');
      clearTimeout(t);
      t = setTimeout(function () { off = 0; el.classList.add('retour'); el.style.setProperty(v, '0px'); }, 90);
    }, { passive: false });
  }
  return { morph: morph, pulse: pulse, elastique: elastique };
})();
FG.elastique(document.querySelector('.months'), 'x');

// Inscription à l'alerte : réponse immédiate (moins de 400 ms) pendant que la page de Brevo charge.
document.querySelectorAll('form[action*="sibforms"]').forEach(function (f) {
  f.addEventListener('submit', function () {
    var b = f.querySelector('button[type=submit], .btn');
    if (!b || b.disabled) return;
    var lbl = b.querySelector('.lbl');
    if (!lbl) { lbl = document.createElement('span'); lbl.className = 'lbl'; lbl.textContent = b.textContent; b.textContent = ''; b.appendChild(lbl); }
    FG.morph(b, function () { lbl.textContent = 'Inscription en cours…'; }, lbl);
    FG.pulse(b);
  });
});

// Affiches de la liste : elles apparaissent en douceur quand on les fait défiler (sans script, elles restent visibles).
(function () {
  var imgs = document.querySelectorAll('.thumb img');
  if (!imgs.length || !('IntersectionObserver' in window) || matchMedia('(prefers-reduced-motion: reduce)').matches) return;
  document.documentElement.classList.add('rv');
  var io = new IntersectionObserver(function (es) {
    es.forEach(function (e) { if (e.isIntersecting) { e.target.classList.add('in'); io.unobserve(e.target); } });
  }, { rootMargin: '0px 0px -40px 0px' });
  imgs.forEach(function (i) { io.observe(i); });
})();
// Cartes : rien n'est demandé à Google tant que le visiteur n'a pas cliqué.
(function () {
  var wrap = document.querySelector('.map-wrap');
  if (!wrap) return;
  var btn = wrap.querySelector('.map-btn');
  if (!btn) return;
  btn.addEventListener('click', function () {
    var src = wrap.getAttribute('data-map-src');
    if (!src) return;
    var frame = document.createElement('iframe');
    frame.className = 'map';
    frame.setAttribute('title', wrap.getAttribute('data-map-title') || 'Carte');
    frame.setAttribute('loading', 'lazy');
    frame.setAttribute('referrerpolicy', 'no-referrer');
    frame.setAttribute('src', src);
    wrap.innerHTML = '';
    wrap.appendChild(frame);
  });
})();

// Fiche sur téléphone : la barre du bas apparaît quand le bloc prix n'est plus à l'écran.
(function () {
  var b = document.querySelector('.barre'), p = document.querySelector('.passe-billet');
  if (!b || !p || !('IntersectionObserver' in window)) return;
  new IntersectionObserver(function (e) { b.hidden = e[0].isIntersecting; }).observe(p);
  document.body.classList.add('a-barre');
})();

// Compte à rebours (calculé dans le navigateur, aucune donnée envoyée).
(function () {
  var day = 86400000, now = new Date(), today = new Date(now.getFullYear(), now.getMonth(), now.getDate());
  function d(s) { var p = s.split('-'); return new Date(+p[0], +p[1] - 1, +p[2]); }
  Array.prototype.forEach.call(document.querySelectorAll('.cd[data-start]'), function (el) {
    var a = d(el.dataset.start), b = d(el.dataset.end), n = Math.round((a - today) / day);
    el.textContent = today > b ? '' : today >= a ? 'En cours' : n === 1 ? 'Demain' : 'Dans ' + n + ' jours';
  });
})();

// Ma liste : cœurs enregistrés dans ce navigateur seulement (localStorage), rien n'est envoyé.
(function () {
  var KEY = 'festiguide-liste';
  function lire() { try { return JSON.parse(localStorage.getItem(KEY)) || []; } catch (e) { return []; } }
  function ecrire(l) { try { localStorage.setItem(KEY, JSON.stringify(l)); } catch (e) {} }
  function maj() {
    var l = lire();
    document.querySelectorAll('.fav').forEach(function (b) {
      var on = l.indexOf(b.dataset.slug) > -1;
      b.setAttribute('aria-pressed', on ? 'true' : 'false');
      var t = b.querySelector('.fav-lbl');
      if (t) t.textContent = on ? 'Dans ma liste' : 'Ajouter à ma liste'; // sur une carte, le nom fixe du bouton + aria-pressed suffisent
    });
    document.querySelectorAll('.fav-n').forEach(function (n) {
      var avant = n.textContent;
      n.textContent = l.length; n.hidden = !l.length;
      if (avant !== '' && avant !== String(l.length)) { n.classList.remove('bump'); void n.offsetWidth; n.classList.add('bump'); }
    });
  }
  document.addEventListener('click', function (e) {
    var b = e.target.closest('.fav');
    if (!b) return;
    e.preventDefault();
    var l = lire(), i = l.indexOf(b.dataset.slug);
    if (i > -1) l.splice(i, 1); else l.push(b.dataset.slug);
    var lbl = b.querySelector('.fav-lbl');
    if (lbl) FG.morph(b, function () { ecrire(l); maj(); }, lbl); else { ecrire(l); maj(); }
    b.classList.remove('pop'); void b.offsetWidth; b.classList.add('pop');
    if (i < 0) FG.pulse(b);
  });
  addEventListener('storage', function (e) { if (e.key === KEY) maj(); });
  addEventListener('fg-liste', maj);
  addEventListener('pageshow', maj);
  maj();
})();

// Chiffres de l'accueil : ils défilent de 0 à leur valeur au chargement (le vrai chiffre est déjà dans la page).
(function () {
  var bs = document.querySelectorAll('.chiffres b');
  if (!bs.length || matchMedia('(prefers-reduced-motion: reduce)').matches) return;
  bs.forEach(function (b) {
    var n = parseInt(b.textContent, 10), t0 = null;
    if (!n) return;
    function pas(t) {
      if (t0 === null) t0 = t;
      var p = Math.min(1, (t - t0) / 900), e = 1 - Math.pow(1 - p, 3);
      b.textContent = Math.round(n * e);
      if (p < 1) requestAnimationFrame(pas);
    }
    b.textContent = '0';
    requestAnimationFrame(pas);
  });
})();

// Bouton Partager : partage natif si disponible, sinon copie du lien.
(function () {
  var b = document.querySelector('.share-btn');
  if (!b) return;
  b.addEventListener('click', function () {
    var msg = document.querySelector('.share-msg'), url = location.href.split('#')[0];
    if (navigator.share) { navigator.share({ title: b.dataset.title, url: url }).catch(function () {}); return; }
    var lbl = b.querySelector('.lbl');
    function fait() {
      msg.textContent = 'Lien copié.'; msg.classList.remove('vis');
      FG.morph(b, function () { b.classList.add('ok'); lbl.textContent = 'Lien copié'; }, lbl); FG.pulse(b);
      clearTimeout(b._t);
      b._t = setTimeout(function () { FG.morph(b, function () { b.classList.remove('ok'); lbl.textContent = 'Partager'; }, lbl); }, 2200);
    }
    function rate() { msg.textContent = url; msg.classList.add('vis'); }
    if (navigator.clipboard) navigator.clipboard.writeText(url).then(fait, rate);
    else rate();
  });
})();

// Fiche sur téléphone : les longues listes montrent l'essentiel, le reste s'ouvre d'un geste. Sans JavaScript, tout est affiché.
(function () {
  if (!document.querySelector('.fiche:not(.guide)') || !window.matchMedia('(max-width:640px)').matches) return;
  [['#prix .prices tr', 4, 'tarifs'], ['#programme>.lineup>.act', 14, 'artistes'], ['.onsite>div', 4, 'services'], ['#y-aller>ul:not(.src)>li', 2, 'conseils'], ['#a-savoir>ul>li', 2, 'conseils'], ['.rel>li', 3, 'festivals'], ['#sources>.src>li', 3, 'sources']].forEach(function (r) {
    var l = [].slice.call(document.querySelectorAll(r[0])), reste = l.slice(r[1]);
    if (reste.length < 2) return; // replier une seule ligne ne ferait rien gagner
    var b = document.createElement('button'), bloc = l[0].closest('table,ul,dl,p');
    b.type = 'button'; b.className = 'btn ghost voir-reste'; b.textContent = 'Voir les ' + reste.length + ' autres ' + r[2];
    reste.forEach(function (e) { e.classList.add('replie'); });
    b.addEventListener('click', function () { reste.forEach(function (e) { e.classList.remove('replie'); }); b.remove(); reste[0].tabIndex = -1; reste[0].focus({ preventScroll: true }); });
    bloc.parentNode.insertBefore(b, bloc.nextSibling);
  });
  addEventListener('beforeprint', function () { document.querySelectorAll('.replie').forEach(function (e) { e.classList.remove('replie'); }); });
})();

// Calculateur de budget : calcul local, aucune donnée enregistrée ni envoyée.
(function () {
  var box = document.querySelector('[data-budget]');
  if (!box) return;
  var out = document.querySelector('.budget-total');
  var ids = ['b-bil', 'b-trans', 'b-loge', 'b-vie'];
  function val(id) { var v = parseFloat(document.getElementById(id).value.replace(',', '.')); return isNaN(v) || v < 0 ? 0 : v; }
  function fmt(n) { return n.toLocaleString('fr-FR', { maximumFractionDigits: 0 }) + ' €'; }
  function calc() {
    var n = Math.max(1, Math.min(20, parseInt(document.getElementById('b-pers').value, 10) || 1));
    var each = 0; ids.forEach(function (i) { each += val(i); });
    var pers = document.getElementById('b-pers'), np = parseFloat(pers.value), faux = [];
    if (pers.value !== '' && !(np >= 1 && np <= 20 && np % 1 === 0)) faux.push(pers);
    ids.forEach(function (i) { var e = document.getElementById(i); if (parseFloat(e.value) < 0) faux.push(e); });
    [pers].concat(ids.map(function (i) { return document.getElementById(i); })).forEach(function (e) { if (faux.indexOf(e) > -1) e.setAttribute('aria-invalid', 'true'); else e.removeAttribute('aria-invalid'); });
    if (faux.length) { out.textContent = faux[0] === pers ? 'Indique un nombre entier de personnes, de 1 à 20.' : 'Un montant ne peut pas être négatif.'; return; }
    if (!each) { out.textContent = ''; return; }
    out.innerHTML = '<strong>Total : ' + fmt(each * n) + '</strong>' + (n > 1 ? ' (' + fmt(each) + ' par personne)' : '');
  }
  var choix = document.getElementById('b-form'), billet = document.getElementById('b-bil');
  box.addEventListener('input', function (e) {
    if (choix && e.target === choix && choix.value) billet.value = choix.value;
    if (choix && e.target === billet) choix.value = [].some.call(choix.options, function (o) { return o.value === billet.value; }) ? billet.value : '';
    calc();
  });
  calc();
})();

(function () {
  var svg = document.querySelector('.carte'), src = document.getElementById('carte-data');
  if (!svg || !src) return;
  var brut = JSON.parse(src.textContent), fiches = brut.f, data = brut.g, hero = svg.parentNode;
  var dep = null, nomDep = document.createElement('div'), fin = matchMedia('(hover: hover) and (pointer: fine)').matches;
  var bulle = document.createElement('div'), fixe = null, actif = null;
  bulle.className = 'carte-bulle'; bulle.hidden = true; hero.appendChild(bulle); FG.elastique(bulle, 'y');
  nomDep.className = fin ? 'carte-dep coin' : 'carte-dep'; nomDep.hidden = true; nomDep.setAttribute('role', 'status'); hero.appendChild(nomDep);
  // Département (ou province belge) sous la souris ou sous le doigt, sauf quand c'est un point qui est visé
  function departement(ev) {
    if (fin) { survol(ev); return; }
    var d = ev && document.elementsFromPoint(ev.clientX, ev.clientY).filter(function (n) { return n.matches('.c-deps path'); })[0] || null;
    if (d !== dep) {
      if (dep) dep.classList.remove('on');
      dep = d;
      if (d) {
        d.classList.add('on');
        var k = +d.getAttribute('data-k');
        nomDep.textContent = '';
        nomDep.appendChild(el('b', d.getAttribute('data-n')));
        nomDep.appendChild(el('span', k ? k + (k > 1 ? ' évènements' : ' évènement') : 'Aucun évènement dans le guide'));
      }
    }
    nomDep.hidden = !d || !bulle.hidden;
    if (nomDep.hidden) return;
    var h = hero.getBoundingClientRect(), x = ev.clientX - h.left, y = ev.clientY - h.top, w = nomDep.offsetWidth, t = nomDep.offsetHeight;
    nomDep.style.left = Math.max(8, Math.min(x - w / 2, h.width - w - 8)) + 'px';
    nomDep.style.top = (y - t - 16 < 8 ? y + 24 : y - t - 16) + 'px';
  }
  // À la souris : tout s'écrit dans le coin libre en haut à gauche (la Manche), jamais sur la carte
  function survol(ev) {
    var sur = ev && bulle.hidden, g = sur && cible(ev);
    // sur un point, seul le point réagit : le département ne s'allume que si on le vise lui
    var d = sur && !g && document.elementsFromPoint(ev.clientX, ev.clientY).filter(function (n) { return n.matches('.c-deps path'); })[0] || null;
    if (bulle.hidden && g !== actif) { if (actif) actif.classList.remove('on'); actif = g || null; if (g) g.classList.add('on'); }
    svg.style.cursor = g ? 'pointer' : '';
    if (d !== dep) { if (dep) dep.classList.remove('on'); dep = d; if (d) d.classList.add('on'); }
    nomDep.hidden = !d && !g;
    if (nomDep.hidden) return;
    nomDep.textContent = '';
    if (g) {
      var ks = data[+g.getAttribute('data-i')][2], f = fiches[ks[0]];
      if (ks.length > 1) {
        nomDep.appendChild(el('b', ks.length + ' évènements'));
        nomDep.appendChild(el('span', ks.slice(0, 2).map(function (k) { return fiches[k][0]; }).join(', ') + (ks.length > 2 ? '…' : '')));
        nomDep.appendChild(el('em', 'Clique pour la liste'));
      } else {
        nomDep.appendChild(el('b', f[0])); nomDep.appendChild(el('span', f[1] + ' · ' + f[2]));
        if (f[4]) nomDep.appendChild(el('strong', f[4]));
      }
    } else {
      var k = +d.getAttribute('data-k');
      nomDep.appendChild(el('b', d.getAttribute('data-n')));
      nomDep.appendChild(el('span', k ? k + (k > 1 ? ' évènements' : ' évènement') : 'Aucun évènement dans le guide'));
    }
    var h = hero.getBoundingClientRect(), r = svg.getBoundingClientRect();
    nomDep.style.left = r.left - h.left + 'px';
    nomDep.style.top = r.top - h.top + 'px';
  }
  function cible(ev) { return ev.target.closest('.c-pt') || proche(ev); }
  function el(t, txt) { var e = document.createElement(t); e.textContent = txt; return e; }
  function ferme() { bulle.hidden = true; fixe = null; if (actif) actif.classList.remove('on'); actif = null; }
  function montre(g) {
    if (actif) actif.classList.remove('on');
    actif = g; g.classList.add('on');
    bulle.textContent = '';
    data[+g.getAttribute('data-i')][2].forEach(function (k) {
      var f = fiches[k];
      var a = document.createElement('a'); a.href = f[3] + '.html';
      a.appendChild(el('b', f[0])); a.appendChild(el('span', f[1] + ' · ' + f[2]));
      if (f[4]) a.appendChild(el('strong', f[4]));
      bulle.appendChild(a);
    });
    bulle.hidden = false;
    var r = g.getBoundingClientRect(), h = hero.getBoundingClientRect();
    var x = r.left + r.width / 2 - h.left, y = r.top + r.height / 2 - h.top, bw = bulle.offsetWidth, bh = bulle.offsetHeight;
    var gx = x + 16 + bw > h.width - 8 ? x - 16 - bw : x + 16;
    bulle.style.left = Math.max(8, gx) + 'px';
    bulle.style.top = Math.max(8, Math.min(y - 24, h.height - bh - 8)) + 'px';
  }
  function proche(ev) {
    // le point le plus proche du clic : facile à viser, sans empêcher de toucher le département au doigt
    var m = svg.getScreenCTM(); if (!m) return null;
    var pt = svg.createSVGPoint(); pt.x = ev.clientX; pt.y = ev.clientY; pt = pt.matrixTransform(m.inverse());
    var best = null, d = Infinity, k = (fin ? 4 : 16) / m.a;
    svg.querySelectorAll('.c-pt').forEach(function (n) {
      if (!n.getClientRects().length) return; // dessin de l'autre taille d'écran, masqué
      var g = data[+n.getAttribute('data-i')], dd = Math.hypot(g[0] - pt.x, g[1] - pt.y) - (fin ? +n.firstChild.getAttribute('r') : 0); // souris : 4 px autour du bord
      if (dd < d) { d = dd; best = n; }
    });
    return d <= k ? best : null;
  }
  svg.addEventListener('click', function (ev) {
    var g = cible(ev);
    if (!g) { ferme(); departement(ev); return; }
    if (fin) { // un seul évènement : sa fiche s'ouvre ; plusieurs : la liste s'affiche près du point
      var ks = data[+g.getAttribute('data-i')][2];
      if (ks.length === 1) {
        var u = fiches[ks[0]][3] + '.html';
        if (ev.ctrlKey || ev.metaKey) window.open(u); else location.href = u;
        return;
      }
    }
    if (fixe === g) { ferme(); departement(null); return; }
    montre(g); fixe = g; departement(null);
    var l = bulle.querySelector('a'); if (l && ev.detail === 0) l.focus();
  });
  if (fin) {
    svg.addEventListener('pointermove', departement);
    svg.addEventListener('pointerleave', function () { departement(null); });
  }
  document.addEventListener('click', function (ev) { if (!bulle.hidden && !svg.contains(ev.target) && !bulle.contains(ev.target)) ferme(); if (dep && !svg.contains(ev.target)) departement(null); });
  document.addEventListener('keydown', function (ev) { if (ev.key === 'Escape' && !bulle.hidden) ferme(); });
  addEventListener('resize', ferme);
})();
'''

# Empreintes ajoutées aux liens : le navigateur recharge le fichier dès qu'il change.
_ici = Path(__file__).parent
CSS = CSS.strip() + "\n" + (_ici / "plateforme.css").read_text(encoding="utf-8")
JS = JS.strip() + "\n" + (_ici / "commun.js").read_text(encoding="utf-8")
CSS_V = hashlib.md5(CSS.strip().encode("utf-8")).hexdigest()[:8]
JS_V = hashlib.md5(JS.strip().encode("utf-8")).hexdigest()[:8]


if __name__ == "__main__":
    data = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    fests = build(data)
    (OUT / "style.css").write_text(CSS.strip() + "\n", encoding="utf-8")
    (OUT / "script.js").write_text(JS.strip() + "\n", encoding="utf-8")
    # Fins de ligne identiques sous Windows et Linux (les .ics restent en CRLF, c'est leur norme)
    for f in [*OUT.glob("*.html"), *OUT.glob("*.js"), *OUT.glob("*.css"), *OUT.glob("*.svg"), *OUT.glob("*.txt"), OUT / "sitemap.xml", OUT / "CNAME", Path(__file__).parent / "lastmod.json"]:
        o = f.read_bytes() if f.exists() else b""
        if b"\r\n" in o:
            f.write_bytes(o.replace(b"\r\n", b"\n"))
    print(f"{len(fests)} fiches générées dans {OUT}")
