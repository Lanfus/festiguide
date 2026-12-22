"""Pages « outils » de FestiGuide : Explorer (catalogue + carte), Artistes, Comparer, Ma liste, guide pratique, méthode.
Appelé par build.py, qui passe son propre espace de noms (`b`) : les gabarits communs (head, foot, cartes) restent là-bas.
Données : modele.py. Comportement : explorer.js. Styles : plateforme.css (ajouté à style.css)."""
import datetime
import json
import math
import re
import statistics
from collections import Counter

import modele as M
import tarifs as T

# Genres trop vagues ou hors musique : pas proposés en filtre (la recherche texte les trouve toujours).
GENRES_HORS_FILTRE = {"Festival en montagne", "Écoresponsable", "Danse", "Spectacle vivant", "Musique"}
VILLES_PROCHES = [("Paris", 48.8566, 2.3522), ("Lille", 50.6292, 3.0573), ("Bruxelles", 50.8466, 4.3528), ("Lyon", 45.7640, 4.8357),
                  ("Nantes", 47.2184, -1.5536), ("Toulouse", 43.6045, 1.4440), ("Marseille", 43.2965, 5.3698), ("Bordeaux", 44.8378, -0.5792)]
RAYON_PROCHE = 100


def km(a, b):
    r = math.pi / 180
    x, y = math.sin((b[0] - a[0]) * r / 2), math.sin((b[1] - a[1]) * r / 2)
    return 12742 * math.asin(math.sqrt(x * x + math.cos(a[0] * r) * math.cos(b[0] * r) * y * y))


def js(o):
    return json.dumps(o, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")


def zone(b, f):
    """Département (numéro) en France, province en Belgique. None sans coordonnées."""
    return b.province_de(f) if f.get("country") == "Belgique" else b.DEPTS.get(f["slug"])


def index_js(b, fests):
    """index-festivals.js : données communes à la recherche, au catalogue, à la carte, aux artistes et au comparateur.
    Fichier .js et non .json : il se charge aussi quand le site est ouvert en double-cliquant."""
    rang = {f["slug"]: i for i, f in enumerate(fests)}
    out, artistes = [], {}
    for f in fests:
        sp = b.SUR_PLACE.get(f["slug"], {})
        gros, detail = b.prix_coupe(f)
        pj = T.par_jour(b, f)
        out.append({k: v for k, v in {
            "s": f["slug"], "n": f["name"], "c": f.get("city"), "r": f.get("region"), "z": zone(b, f), "p": "BE" if f.get("country") == "Belgique" else "FR",
            "l": f.get("venue"), "d": f.get("dates"), "i": f.get("iso"), "m": f.get("mois") or [], "g": f.get("genres") or [], "t": f.get("type"),
            "x": b.prix_num(f), "xl": gros, "xd": detail, "xa": b.tarif_annee(f), "xj": pj[0] if pj else None, "xc": 1 if pj and pj[1] else None, "fo": [[j, x, 1] if d else [j, x] for j, x, d in T.formules(b, f)] or None, "v": f.get("visiteurs"), "o": f.get("geo"),
            "k": M.camping(f, sp), "sp": {k: v[0] for k, v in sp.items() if k in ("camping", "parking", "pmr", "restauration", "cashless")} or None,
            "ep": {"tout": 2, "partie": 1}.get(b.complet(f)),
            "st": M.statut_lineup(f), "la": M.annee_lineup(f), "af": 1 if b.affiche_src(f) else None, "u": f.get("official"),
        }.items() if k in ("m", "g") or v not in (None, "", [])})  # m et g : toujours des listes, les filtres y cherchent
        st = M.statut_lineup(f)
        for a in f.get("lineup") or []:
            nom, det = M.decoupe_artiste(a)
            j = M.jour_iso(det, f.get("iso")) if st == "annoncee" else None
            cle = M.norm(nom)
            artistes.setdefault(cle, [nom, []])[1].append([rang[f["slug"]], 1 if st == "annoncee" else 0, M.annee_lineup(f) or "", det or "", j or ""])
    a = [artistes[k] for k in sorted(artistes)]
    return f'window.FG_INDEX={js({"f": out, "a": a})};\n', artistes


def opts(paires, vide):
    return f'<option value="">{vide}</option>' + "".join(f'<option value="{v}">{lab}</option>' for v, lab in paires)


def fil(b, titre):
    return f'<nav class="crumb" aria-label="Fil d\'Ariane"><a href="index.html">Accueil</a> › <span>{b.esc(titre)}</span></nav>'


def ld_page(b, titre, fichier):
    return ('<script type="application/ld+json">' + js({"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": 1, "name": "Accueil", "item": f"{b.BASE_URL}/"},
        {"@type": "ListItem", "position": 2, "name": titre, "item": f"{b.BASE_URL}/{fichier}"}]}) + "</script>\n")


def carte_svg(b, fests):
    """Fond de carte (frontières, départements, provinces). Les points sont posés par explorer.js selon les filtres."""
    fr = b.FRONTIERES
    nb = Counter(zone(b, f) for f in fests)
    deps = ""
    for d in sorted(fr["departements"], key=b.taille_dep, reverse=True):
        z = d["n"] if d["c"] == "BE" else d["c"]
        deps += f'<path d="{d["d"]}" data-z="{b.esc(z)}" data-n="{b.esc(d["n"])}{"" if d["c"] == "BE" else " (" + d["c"] + ")"}" data-k="{nb.get(z, 0)}"/>'
    ligne = "L".join(f"{x:.0f} {y:.0f}" for x, y in b._frontiere_belge())
    return (f'<svg id="x-carte" viewBox="40 14 948 970" role="group" aria-label="Carte des festivals"><path class="c-pays" d="{fr["principaux"]}"/>'
            f'<g class="c-deps">{deps}</g><path class="c-front" d="M{ligne}"/><g class="x-villes" aria-hidden="true"></g><g class="x-pts"></g></svg>'
            f'<script type="application/json" id="x-cadre">{js({"c": fr["cadre"], "w": fr["largeur"], "h": fr["hauteur"], "v": fr["villes"], "g": sorted(b.VILLES_MOBILE)})}</script>')


def page_explorer(b, fests):
    e = b.esc
    nz = Counter(zone(b, f) for f in fests if zone(b, f))
    noms = {d["c"]: d["n"] for d in b.FRONTIERES["departements"] if d["c"] != "BE"}
    zones_fr = sorted((z for z in nz if z in noms), key=lambda z: z)
    zones_be = sorted((z for z in nz if z not in noms), key=M.norm)
    g = Counter(x for f in fests for x in f.get("genres") or [])
    styles = sorted((x for x in g if g[x] >= 2 and x not in GENRES_HORS_FILTRE), key=M.norm)
    reg = {}
    for f in fests:
        if f.get("region"):
            reg.setdefault(f.get("country"), set()).add(f["region"])
    regions = "".join(f'<optgroup label="{p}">' + "".join(f'<option>{e(r)}</option>' for r in sorted(reg[p], key=M.norm)) + "</optgroup>" for p in ("France", "Belgique"))
    mois = [m for m in M.MOIS if any(m in (f.get("mois") or []) for f in fests)]
    an = b.annee_cible(fests)
    n_conf = sum(1 for f in fests if f.get("iso"))
    titre = f"Tous les festivals {an} : recherche, filtres et carte"
    cards = "".join(b.carte_fest(f, f' data-s="{f["slug"]}"', titre="h2") for f in fests)
    cards = cards.replace('loading="lazy"', 'fetchpriority="high"', 1).replace('loading="lazy" ', "", 3)  # les premières affiches sont visibles d'emblée
    p = b.head(titre, f"{len(fests)} festivals et concerts en France et en Belgique à filtrer par style, date, prix, région, camping et distance. {n_conf} dates confirmées, en liste ou sur la carte.",
               f"{b.BASE_URL}/explorer.html", ld_page(b, "Explorer", "explorer.html"))
    return p + f'''<main id="contenu" class="wrap x">
<div class="x-tete">{fil(b, "Explorer")}<h1>Explorer les festivals</h1><p class="x-aide"><a href="trouver-mon-festival.html">Tu hésites ? Réponds à quelques questions</a></p></div>
<form id="x-form" class="x-form" action="explorer.html" method="get" role="search" aria-label="Rechercher et filtrer">
<div class="x-barre"><label class="x-q">{b.ic("loupe")}<span class="vh">Festival, artiste, ville ou style</span><input id="q" name="q" type="search" placeholder="Festival, artiste, ville ou style" enterkeyhint="search" autocomplete="off"></label>
<button type="button" class="btn ghost x-ouvre" id="x-ouvre" aria-expanded="false" aria-controls="x-filtres" hidden>{b.ic("filtre")}Filtres <span class="x-nb" hidden></span></button></div>
<div class="x-filtres" id="x-filtres">
<label>Style<select name="style">{opts([(e(s), f"{e(s)} ({g[s]})") for s in styles], "Tous les styles")}</select></label>
<label>Mois<select name="mois">{opts([(m, m.capitalize()) for m in mois], "Toute l'année")}</select></label>
<fieldset class="x-duo"><legend>Entre deux dates</legend><input type="date" name="du" aria-label="À partir du"><input type="date" name="au" aria-label="Jusqu'au"></fieldset>
<label>Pays<select name="pays">{opts([("FR", "France"), ("BE", "Belgique")], "France et Belgique")}</select></label>
<label>Région<select name="region"><option value="">Toutes les régions</option>{regions}</select></label>
<label>Département ou province<select name="zone"><option value="">Tous</option><optgroup label="France">{"".join(f'<option value="{z}">{z} {e(noms[z])} ({nz[z]})</option>' for z in zones_fr)}</optgroup><optgroup label="Belgique">{"".join(f'<option value="{e(z)}">{e(z)} ({nz[z]})</option>' for z in zones_be)}</optgroup></select></label>
<label>Budget du billet<select name="budget">{opts([("0", "Gratuit"), ("30", "30 € ou moins"), ("60", "60 € ou moins"), ("100", "100 € ou moins"), ("150", "150 € ou moins"), ("250", "250 € ou moins")], "Tous les prix")}</select></label>
<label>Format<select name="type">{opts([(t, e(v[0])) for t, v in b.TYPES.items() if any(f.get("type") == t for f in fests)], "Tous les formats")}</select></label>
<label>Distance<select name="rayon">{opts([("50", "À moins de 50 km"), ("100", "À moins de 100 km"), ("200", "À moins de 200 km"), ("400", "À moins de 400 km")], "Peu importe")}</select></label>
<div class="x-cases"><label><input type="checkbox" name="camping" value="1"> Avec camping</label>
<label><input type="checkbox" name="dates" value="1"> Dates confirmées</label>
<label><input type="checkbox" name="lineup" value="1"> Programmation annoncée</label></div>
<p class="small x-note">Prix : le billet le moins cher relevé, parfois celui de l'édition précédente. Distance : à vol d'oiseau, depuis ta position, qui reste sur ton appareil.</p>
<button type="submit" class="btn x-ok" hidden>Voir les résultats</button>
</div>
<div class="x-res">
<div class="x-outils"><p id="count" class="count" role="status">{len(fests)} festivals et concerts</p>
<label class="x-tri"><span class="vh">Trier par</span><select name="tri">{"".join(f'<option value="{v}">{t}</option>' for v, t in [("", "Trier : date"), ("prix", "Trier : prix par jour"), ("nom", "Trier : nom"), ("affluence", "Trier : affluence"), ("distance", "Trier : distance")])}</select></label>
<div class="x-vues" role="group" aria-label="Affichage"><button type="button" data-vue="liste" aria-pressed="true">{b.ic("liste")}Liste</button><button type="button" data-vue="carte" aria-pressed="false">{b.ic("map")}Carte</button></div></div>
<div class="x-actifs" id="x-actifs" hidden></div>
<p id="x-corr" class="small" role="status"></p>
<p id="x-dates" class="small" role="status"></p>
<p id="x-prix" class="small" hidden>Classement au prix d'une journée. Un pass est divisé par son nombre de jours. Les billets pour un seul concert et les séjours viennent ensuite, car ils ne se comparent pas à une journée de festival.</p>
<p id="x-msg" class="small" role="status"></p>
<noscript><p class="small">Les filtres et la carte demandent JavaScript. La liste complète reste affichée.</p></noscript>
<div id="x-vue-carte" class="x-vue-carte" hidden><div class="x-cadre">{carte_svg(b, fests)}
<div class="x-zoom"><button type="button" data-z="1" aria-label="Zoomer">+</button><button type="button" data-z="-1" aria-label="Dézoomer">−</button><button type="button" data-z="0" aria-label="Revoir toute la carte">{b.ic("cadre")}</button></div></div>
<aside class="x-apercu" id="x-apercu" aria-live="polite"></aside></div>
<div class="grid" id="grid">
{cards}</div>
<div id="empty" class="x-vide" hidden><h2>Aucun festival ne correspond</h2><p>Retire un filtre, élargis les dates ou la distance.</p><button type="button" class="btn" id="reset">Effacer tous les filtres</button></div>
<p class="plus" hidden><button type="button" class="btn ghost" id="plus">Afficher plus de festivals</button></p>
</div>
</form>
</main>
{b.foot(b.JS_OUTILS)}</body></html>
'''


def page_artistes(b, fests, artistes):
    e, an = b.esc, b.annee_cible(fests)
    n_conf = sum(1 for _, l in artistes.values() if any(x[1] for x in l))
    tops = sorted((a for a in artistes.values() if len({x[0] for x in a[1] if x[1]}) >= 3), key=lambda a: (-len({x[0] for x in a[1] if x[1]}), M.norm(a[0])))
    reg = sorted({f["region"] for f in fests if f.get("region")}, key=M.norm)
    g = Counter(x for f in fests for x in f.get("genres") or [])
    styles = sorted((x for x in g if g[x] >= 2 and x not in GENRES_HORS_FILTRE), key=M.norm)

    def bloc(a):
        vus, lis = set(), ""
        for i, conf, _, det, _ in sorted(a[1]):
            if conf and i not in vus:
                vus.add(i)
                f = fests[i]
                lis += f'<li><a href="{f["slug"]}.html">{e(f["name"])}</a><span>{e(det or f.get("dates") or "")} · {e(f.get("city") or "")}</span></li>'
        return f'<article class="ar"><h2>{e(a[0])}</h2><p class="ar-n">{len(vus)} festivals ou concerts annoncés</p><ul>{lis}</ul></article>'
    desc = f"Tape un artiste et vois dans quels festivals il est annoncé en {an} : dates, jour, ville. {n_conf} artistes confirmés, éditions passées signalées à part."
    p = b.head(f"Artistes en festival {an} : qui joue où ?", desc, f"{b.BASE_URL}/artistes.html", ld_page(b, "Artistes", "artistes.html"))
    return p + f'''<main id="contenu" class="wrap x">
<div class="x-tete">{fil(b, "Artistes")}<h1>Où joue ton artiste&nbsp;?</h1>
<p class="lead">{b.fmt_n(n_conf)} artistes annoncés pour la prochaine édition d'un festival du guide, d'après les programmations publiées.</p></div>
<form id="ar-form" class="ar-form" role="search" aria-label="Rechercher un artiste" action="artistes.html" method="get">
<label class="x-q">{b.ic("loupe")}<span class="vh">Nom de l'artiste</span><input id="ar-q" name="q" type="search" placeholder="Nom de l'artiste" autocomplete="off" enterkeyhint="search"></label>
<div class="ar-filtres">
<label><span class="vh">Édition</span><select name="edition"><option value="">Annoncés seulement</option><option value="toutes">Avec les éditions passées</option></select></label>
<label><span class="vh">Mois</span><select name="mois">{opts([(m, m.capitalize()) for m in M.MOIS if any(m in (f.get("mois") or []) for f in fests)], "Tous les mois")}</select></label>
<label><span class="vh">Pays</span><select name="pays">{opts([("FR", "France"), ("BE", "Belgique")], "France et Belgique")}</select></label>
<label><span class="vh">Région</span><select name="region">{opts([(e(r), e(r)) for r in reg], "Toutes les régions")}</select></label>
<label><span class="vh">Style du festival</span><select name="style">{opts([(e(s), e(s)) for s in styles], "Style du festival")}</select></label></div></form>
<p id="ar-count" class="count" role="status">Les plus programmés</p>
<div id="ar-liste" class="ar-liste">{"".join(bloc(a) for a in tops)}</div>
<p class="plus" hidden><button type="button" class="btn ghost" id="ar-plus">Afficher plus d'artistes</button></p>
<p class="small">« Annoncé » veut dire que l'artiste figure dans la programmation publiée de la prochaine édition. Les éditions passées restent signalées comme telles : elles ne disent rien de la suivante. Une programmation peut changer, vérifie sur le site du festival.</p>
</main>
{b.foot(b.JS_OUTILS)}</body></html>
'''


def page_comparer(b, fests):
    p = b.head(f"Comparer des festivals | {b.SITE}", "Compare jusqu'à quatre festivals : dates, prix, lieu, camping, accès PMR, styles et artistes en commun.", f"{b.BASE_URL}/comparer.html",
               '<meta name="robots" content="noindex">\n')
    noms = "".join(f'<option value="{b.esc(f["name"])}"></option>' for f in sorted(fests, key=lambda f: M.norm(f["name"])))
    return p + f'''<main id="contenu" class="wrap x">
<div class="x-tete">{fil(b, "Comparer")}<h1>Comparer des festivals</h1><p class="lead">Jusqu'à quatre à la fois. L'adresse de la page garde ta sélection : tu peux la partager.</p></div>
<form id="co-form" class="co-form"><label class="x-q">{b.ic("loupe")}<span class="vh">Ajouter un festival</span><input id="co-q" list="co-noms" placeholder="Ajouter un festival" autocomplete="off"></label><datalist id="co-noms">{noms}</datalist><button class="btn" type="submit">Ajouter</button><button type="button" class="btn ghost" id="co-liste">Prendre ma liste</button></form>
<p id="co-msg" class="small" role="status"></p>
<label class="co-pers" id="co-pers" hidden>Nombre de personnes <input class="bi" type="number" id="co-n" inputmode="numeric" min="1" max="20" step="1" value="1"></label>
<div id="co-table" class="co-table"></div>
<div id="co-vide" class="x-vide"><h2>Rien à comparer pour l'instant</h2><p>Ajoute deux festivals ou plus.</p><a class="btn ghost" href="explorer.html">Explorer les festivals</a></div>
<p class="small">Une case « non relevé » veut dire que l'information n'a pas été trouvée sur une source officielle, pas que le service n'existe pas.</p>
</main>
{b.foot(b.JS_OUTILS)}</body></html>
'''


SEUIL_CHER = 60  # € par jour : au-dessus, la fiche propose moins cher


def ecart_dates(f, g):
    """(jours d'écart, phrase) entre deux festivals, ou None s'ils ne tombent pas dans la même période."""
    if f.get("iso") and g.get("iso"):
        a, z, c, y = (datetime.date.fromisoformat(x) for x in (*f["iso"], *g["iso"]))
        if (z - a).days > 21 or (y - c).days > 21:
            return (10, "Sur la même période") if c <= z and y >= a else None
        if c <= z and y >= a:
            return 0, "Aux mêmes dates"
        n = (c - z).days if c > z else (a - y).days
        return (n, f"{n} jour{'s' if n > 1 else ''} {'après' if c > z else 'avant'}") if n <= 45 else None
    m = [x for x in M.MOIS if x in (f.get("mois") or []) and x in (g.get("mois") or [])]
    return (20, f"Aussi en {m[0]}") if m else None


def alternatives(b, f, fests, n=3):
    """[(festival, [raisons])] quand les billets sont épuisés, ou quand la journée atteint SEUIL_CHER : même style, même période.
    Pour un festival cher, la journée proposée coûte au moins un quart de moins. Jamais un festival complet."""
    plein, pj = b.complet(f), T.par_jour(b, f)
    if f.get("type") in ("saison", "classique") or not (plein or (pj and pj[0] >= SEUIL_CHER)):
        return []
    styles, out = set(f.get("genres") or []) - GENRES_HORS_FILTRE, []
    for g in fests:
        commun = [x for x in g.get("genres") or [] if x in styles]
        if g["slug"] == f["slug"] or g.get("type") not in ("plein-air", "ville", "montagne") or b.complet(g) == "tout" or not commun:
            continue
        e, gj = ecart_dates(f, g), T.par_jour(b, g)
        if not e or (not plein and (not gj or gj[0] > pj[0] * .75)):
            continue
        d = round(km(f["geo"], g["geo"])) if f.get("geo") and g.get("geo") else None
        if not plein and (d or 0) > 500:  # moins cher au bout du pays ne l'est plus, une fois le trajet payé
            continue
        r = ["Même style : " + ", ".join(commun[:3])]
        if gj:
            an = b.tarif_annee(g)
            r.append("Entrée libre" if gj[0] == 0 else f"{'≈' if gj[1] else 'Dès'} {b.fmt_n(round(gj[0]))} € par jour" + (f" (tarif {an})" if an else " (année du tarif non précisée)"))
        r.append(e[1])
        if d is not None:
            r.append(f"À {b.fmt_n(d)} km" if d > 5 else "Au même endroit")
        tous = len(set(g.get("genres") or []) | styles)
        out.append((6 * len(commun) / tous - e[0] / 15 - (500 if d is None else d) / 250 + (1 if g.get("iso") else 0) + (.5 if gj else 0), g, r))
    out.sort(key=lambda x: -x[0])
    return [(g, r) for _, g, r in out[:n]]


def bloc_alternatives(b, f, alt):
    if not alt:
        return ""
    e, c, pj = b.esc, b.complet(f), T.par_jour(b, f)
    titre = "Complet ? D'autres festivals du même style" if c else "Moins cher, dans le même style"
    intro = ("Le billet affiché sur cette fiche est épuisé au dernier relevé." if c == "tout" else "Une partie des billets est épuisée au dernier relevé." if c else
             f"Ici, la journée revient à {'environ ' if pj[1] else ''}{b.fmt_n(round(pj[0]))} €" + (f" (tarif {b.tarif_annee(f)})" if b.tarif_annee(f) else "") + ", sans le transport ni le logement.")
    li = "".join(f'<li><a href="{g["slug"]}.html">{e(g["name"])}</a><span class="small">{e(g.get("city") or "")} · {e(g.get("dates") or "Dates à confirmer")}</span>'
                 f'<ul class="pourquoi">{"".join(f"<li>{e(x)}</li>" for x in r)}</ul></li>' for g, r in alt)
    comp = ",".join([f["slug"], *(g["slug"] for g, _ in alt)])
    criteres = "style, dates et distance à vol d'oiseau" if c else "prix d'une journée, style, dates et distance à vol d'oiseau"
    return (f'<section class="box" id="alternatives"><h2>{titre}</h2><p>{intro}</p><ul class="rel alt">{li}</ul>'
            f'<p class="actions"><a class="btn ghost" rel="nofollow" href="comparer.html?f={comp}">{b.ic("comparer")}Comparer ces festivals</a></p>'
            f'<p class="small">Choisis par calcul : {criteres}. Vérifie les places sur la billetterie officielle.</p></section>\n')


def page_assistant(b, fests):
    e = b.esc
    g = Counter(x for f in fests if f.get("type") != "concert" for x in f.get("genres") or [])
    styles = sorted((x for x in g if g[x] >= 6 and x not in GENRES_HORS_FILTRE), key=lambda x: (-g[x], M.norm(x)))
    mois = [m for m in M.MOIS if any(m in (f.get("mois") or []) for f in fests)]
    types = [(t, e(v[0])) for t, v in b.TYPES.items() if t != "concert" and any(f.get("type") == t for f in fests)]
    p = b.head(f"Trouver mon festival | {b.SITE}", "Style, budget, mois, ville de départ et camping : les festivals qui te correspondent, avec la raison de chaque proposition.",
               f"{b.BASE_URL}/trouver-mon-festival.html", '<meta name="robots" content="noindex">\n')
    return p + f'''<main id="contenu" class="wrap x">
<div class="x-tete">{fil(b, "Trouver mon festival")}<h1>Trouver mon festival</h1><p class="lead">Réponds à ce qui compte pour toi, laisse le reste vide. Chaque proposition dit pourquoi elle est là.</p></div>
<noscript><p>Cette page demande JavaScript. Tu peux parcourir <a href="explorer.html">tous les festivals</a>.</p></noscript>
<form id="as-form" class="as-form" aria-label="Mes critères">
<fieldset class="as-styles"><legend>Quels styles ?</legend><div>{"".join(f'<label><input type="checkbox" name="style" value="{e(s)}"><span>{e(s)}</span></label>' for s in styles)}</div></fieldset>
<div class="as-champs">
<label>Quand ?<select name="mois">{opts([(m, m.capitalize()) for m in mois], "Peu importe")}</select></label>
<label>Budget par jour<select name="budget">{opts([("0", "Gratuit"), ("30", "30 € ou moins"), ("50", "50 € ou moins"), ("80", "80 € ou moins"), ("120", "120 € ou moins")], "Peu importe")}</select></label>
<label>Je pars de<select name="ville">{opts([("ici", "Ma position"), *((v, v) for v, _, _ in sorted(VILLES_PROCHES))], "Peu importe")}</select></label>
<label>Jusqu'à<select name="rayon">{opts([("100", "100 km"), ("200", "200 km"), ("400", "400 km")], "Toutes distances")}</select></label>
<label>Ambiance<select name="type">{opts(types, "Peu importe")}</select></label>
<label class="as-case"><input type="checkbox" name="camping" value="1"> Avec un camping</label>
</div>
<div class="as-fin"><button type="submit" class="btn">Voir mes festivals</button><button type="button" class="linkbtn" id="as-vider" hidden>Tout effacer</button></div>
</form>
<p id="as-msg" class="small" role="status"></p>
<section class="as-res" id="as-res" tabindex="-1" aria-label="Propositions"><div role="status"><h2 id="as-titre"></h2><p id="as-note" class="small"></p></div>
<div id="as-assouplir" class="as-assouplir" hidden></div>
<ol id="as-liste" class="as-liste"></ol>
<p class="actions" id="as-suite" hidden><button type="button" class="btn ghost" id="as-plus">Voir plus de propositions</button><a class="btn ghost" id="as-comparer" href="comparer.html">Comparer les premiers</a></p></section>
<p class="small">Prix par jour : billet 1 jour relevé, ou pass divisé par son nombre de jours, hors transport, frais et logement. Distances à vol d'oiseau. Tes réponses restent dans l'adresse de la page et ta position sur ton appareil : rien n'est envoyé à {b.SITE}.</p>
<script type="application/json" id="as-villes">{js({v: [la, lo] for v, la, lo in VILLES_PROCHES})}</script>
</main>
{b.foot(b.JS_OUTILS)}</body></html>
'''


def page_liste(b, fests):
    p = b.head(f"Ma liste | {b.SITE}", "Les festivals que tu as gardés sur FestiGuide.", f"{b.BASE_URL}/ma-liste.html", '<meta name="robots" content="noindex">\n')
    return p + f'''<main id="contenu" class="wrap x ma-liste">
<div class="x-tete"><h1>Ma liste</h1><p class="lead">Les festivals que tu as gardés, dans l'ordre du calendrier.</p></div>
<p id="ml-msg" role="status" class="small"></p>
<div class="ml-outils" hidden><a class="btn" id="ml-comparer" href="comparer.html">Comparer</a><button type="button" class="btn ghost" id="ml-ics">{b.ic("cal")}Exporter vers mon agenda</button><button type="button" class="btn ghost" id="ml-lien">{b.ic("share")}Copier le lien de ma liste</button></div>
<p class="ml-bilan" hidden></p>
<div class="fav-list" aria-live="polite"></div>
<div class="x-vide fav-vide" hidden><h2>Ta liste est vide</h2><p>Touche le cœur d'un festival pour le garder ici.</p><a class="btn" href="explorer.html">Explorer les festivals</a> <a class="btn ghost" href="trouver-mon-festival.html">M'aider à choisir</a></div>
<p class="small">La liste est enregistrée seulement dans ce navigateur, sur cet appareil : rien n'est envoyé à {b.SITE}. Elle disparaît si tu effaces les données du site. Pour la passer sur un autre appareil, copie son lien.</p>
</main>
{b.foot(b.JS_OUTILS)}</body></html>
'''


def page_guide(b, fests, defs):
    """Guide pratique : conseils généraux et chiffres calculés sur les fiches. Les règles de sécurité restent dans le guide sécurité, sourcé."""
    e = b.esc
    vrais = [f for f in fests if f.get("type") != "concert"]
    prix = sorted(b.prix_num(f) for f in vrais if b.prix_num(f))
    sp = b.SUR_PLACE
    camp = {k: [f for f in vrais if M.camping(f, sp.get(f["slug"], {})) == k] for k in ("oui", "non", "partenaire")}
    gratuit = [f for f in camp["oui"] if "camping gratuit" in M.norm((sp.get(f["slug"], {}).get("camping") or [""])[0]) or "offert" in M.norm((sp.get(f["slug"], {}).get("camping") or [""])[0])]
    cash = sum(1 for f in vrais if sp.get(f["slug"], {}).get("cashless"))
    pmr = [f for f in vrais if sp.get(f["slug"], {}).get("pmr")]
    ville = sum(1 for f in vrais if f.get("type") == "ville")
    plein = sum(1 for f in vrais if f.get("type") == "plein-air")
    slugs = {d["slug"] for d in defs}
    lien = lambda s, t: f'<a href="{s}.html">{t}</a>' if s in slugs else t
    liste = lambda fs: ", ".join(f'<a href="{f["slug"]}.html">{e(f["name"])}</a>' for f in fs)
    S = [
        ("premier", "Ton premier festival", "etoile", f'''<p>Commence près de chez toi, sur une journée : un billet 1 jour coûte moins cher qu'un pass et tu rentres dormir. <a href="explorer.html?proche=1">Cherche les festivals autour de toi</a>.</p>
<ul><li>Vérifie d'abord la <strong>date</strong> et l'<strong>édition</strong> : sur chaque fiche, une date n'est confirmée que si une source officielle la donne.</li>
<li>Regarde l'âge minimum et les objets interdits sur le site du festival : ils changent d'un lieu à l'autre.</li>
<li>Garde ton billet et une pièce d'identité à part du reste.</li></ul>'''),
        ("budget", "Budget", "euro", f'''<p>Sur {len(prix)} festivals payants du guide au prix connu, le billet le moins cher est à <strong>{b.fmt_prix(statistics.median(prix))}</strong> en valeur médiane : la moitié est en dessous, la moitié au-dessus. Certains tarifs datent de l'édition précédente.</p>
<ul><li>Compte le transport, l'hébergement et les repas en plus du billet. Chaque fiche a un calculateur.</li>
<li>Les premiers tarifs sont souvent les plus bas et partent vite.</li>
<li>Vois aussi {lien("festivals-pas-chers", "les festivals pas chers")} et {lien("festivals-gratuits", "les festivals gratuits")}.</li>
<li>{cash} fiches précisent le mode de paiement sur place : certains festivals n'acceptent que leur bracelet, d'autres demandent des espèces.</li></ul>'''),
        ("camping", "Camping", "tente", f'''<p>{len(camp["oui"])} festivals du guide ont leur propre camping, {len(camp["non"])} disent ne pas en avoir. Pour les autres, l'information n'est pas publiée ou pas trouvée. {lien("festivals-avec-camping", "Voir les festivals avec camping")}.</p>
<p>Camping gratuit ou compris avec le billet, d'après le site officiel : {liste(gratuit)}.</p>
<ul><li>Lis les conditions : certains campings demandent un billet à part, une réservation ou interdisent les vans.</li>
<li>Monte la tente avant la nuit et repère les points d'eau et les secours.</li>
<li>Bouchons d'oreilles et lampe frontale servent plus que tout le reste.</li></ul>'''),
        ("transport", "Transport", "train", '''<p>Regarde le retour avant l'aller : après le dernier concert, les trains sont souvent finis. La rubrique « Y aller » de chaque fiche donne les gares, navettes et parkings publiés par le festival.</p>
<ul><li>Navette ou train festival : réserve tôt, les places sont limitées.</li><li>En voiture : fixe le conducteur qui ne boit pas avant de partir.</li><li>Note l'adresse du parking ou prends-le en photo.</li></ul>'''),
        ("hebergement", "Hébergement", "ville", '''<p>Hors camping, réserve dès que les dates sont confirmées, pas avant : une date encore annoncée « à confirmer » peut bouger. Choisis une annulation gratuite, et regarde les communes voisines desservies par la navette.</p>'''),
        ("equipement", "Équipement", "cadenas", '''<ul class="g-check"><li>Billet chargé hors ligne et pièce d'identité</li><li>Chaussures fermées déjà portées</li><li>Veste de pluie légère</li><li>Batterie externe</li><li>Protection auditive</li><li>Crème solaire et casquette</li><li>Gourde souple si le festival l'accepte</li><li>Médicaments avec leur ordonnance</li></ul>
<p>Vérifie la liste des objets refusés : une bouteille en verre, un grand sac ou un parapluie peuvent rester à l'entrée.</p>'''),
        ("sante", "Santé, prévention et sécurité", "alert", f'''<p>Chaleur, bruit, secours, fouilles, faux billets : les règles officielles et leurs sources sont dans le <a href="{b.GUIDE_SLUG}">guide sécurité festival</a>.</p>
<ul><li>Numéro d'urgence européen, en France comme en Belgique : <strong>112</strong>.</li><li>Fixe un point de rendez-vous avec ton groupe dès l'arrivée : le réseau téléphonique sature.</li><li>Un malaise ou une agression : va vers le poste de secours ou un agent de sécurité, tout de suite.</li></ul>'''),
        ("accessibilite", "Accessibilité", "pmr", f'''<p>{len(pmr)} fiches décrivent l'accès prévu pour les personnes handicapées (plateforme, parking, entrée dédiée, accompagnant), avec la page officielle à l'appui. Les demandes se font presque toujours avant le festival : contacte l'organisateur dès l'achat.</p>'''),
        ("plein-air", "En plein air", "soleil", f'''<p>{plein} festivals du guide se tiennent en plein air. Il n'y a pas toujours d'ombre ni d'abri : prévois le soleil et la pluie le même jour. En cas d'orage ou de canicule, l'organisateur ou la préfecture peut interrompre ou annuler : suis les comptes officiels du festival.</p>'''),
        ("en-ville", "En ville", "type", f'''<p>{ville} festivals se jouent en ville et en salles. Les concerts sont répartis sur plusieurs lieux : regarde la distance entre deux salles et arrive en avance pour les plus petites. Un hébergement au centre évite le dernier métro.</p>'''),
        ("organiser", "Organiser ton voyage", "check", '''<ol><li><a href="explorer.html">Choisis</a> deux ou trois festivals et garde-les avec le cœur.</li><li><a href="comparer.html">Compare</a> les dates, les prix et le camping.</li><li>Achète sur la billetterie officielle, liée depuis chaque fiche.</li><li>Exporte les dates vers ton agenda depuis <a href="ma-liste.html">Ma liste</a>.</li><li>Réserve transport et logement.</li></ol>'''),
    ]
    titre = "Guide pratique des festivals : budget, camping, transport"
    p = b.head(titre, "Préparer un festival : premier festival, budget, camping, transport, équipement, accessibilité et sécurité, avec les chiffres tirés des fiches du guide.",
               f"{b.BASE_URL}/guide-festival.html", ld_page(b, "Guide pratique", "guide-festival.html"))
    return p + f'''<main id="contenu" class="wrap fiche guide">
<div class="bandeau">{fil(b, "Guide pratique")}<h1>Guide pratique des festivals</h1><p class="lead">Du choix du festival au retour chez toi. Les chiffres viennent des fiches du guide, mises à jour le {b.UPDATED}.</p></div>
<nav class="toc" aria-label="Sommaire"><ol>{"".join(f'<li><a href="#{i}">{t}</a></li>' for i, t, _, _ in S)}</ol></nav>
{"".join(f'<section class="box" id="{i}"><h2>{b.ic(ico)}{t}</h2>{h}</section>' for i, t, ico, h in S)}
</main>
{b.foot()}</body></html>
'''


def page_methode(b, fests):
    n = len(fests)
    conf = sum(1 for f in fests if f.get("iso"))
    lu = Counter(M.statut_lineup(f) for f in fests)
    ns = sum(len(f.get("sources") or []) for f in fests)
    ts = Counter(M.type_source(u, f.get("official")) for f in fests for _, u in f.get("sources") or [])
    p = b.head("À propos, sources et méthode | FestiGuide", "Qui fait FestiGuide, d'où viennent les dates, prix et programmations, ce que veut dire chaque statut et comment signaler une erreur.",
               f"{b.BASE_URL}/a-propos.html", ld_page(b, "À propos", "a-propos.html"))
    return p + f'''<main id="contenu" class="wrap fiche guide">
<div class="bandeau">{fil(b, "À propos")}<h1>À propos et méthode</h1><p class="lead">FestiGuide est un guide indépendant et gratuit, édité par {b.EDITEUR} Il n'est affilié à aucun festival et ne vend aucun billet.</p></div>
<section class="box"><h2>Ce que contient le guide</h2><p>{n} fiches, {conf} avec des dates confirmées, {lu["annoncee"]} avec la programmation de la prochaine édition. {b.fmt_n(ns)} sources citées, dont {b.fmt_n(ts["officiel"])} sur le site officiel des festivals.</p></section>
<section class="box"><h2>Ce que veulent dire les statuts</h2><dl class="statuts">
<div><dt>Date confirmée</dt><dd>Publiée par le festival, sa billetterie, sa ville ou son office de tourisme.</dd></div>
<div><dt>Date à confirmer</dt><dd>Rien d'officiel. La fiche donne le mois habituel, jamais un jour supposé.</dd></div>
<div><dt>Programmation annoncée</dt><dd>Les artistes publiés pour l'édition affichée.</dd></div>
<div><dt>Édition passée</dt><dd>La dernière programmation connue. Elle ne dit rien de la prochaine.</dd></div>
<div><dt>Tarif d'une autre année</dt><dd>L'année est écrite à côté du prix tant que les nouveaux tarifs ne sont pas publiés.</dd></div>
<div><dt>Non relevé</dt><dd>L'information n'a pas été trouvée. Cela ne veut pas dire qu'elle n'existe pas.</dd></div></dl></section>
<section class="box"><h2>Ordre des sources</h2><ol><li>Site officiel du festival</li><li>Organisateur et billetterie officielle</li><li>Communiqué ou compte officiel</li><li>Ville, région, office de tourisme</li><li>Médias reconnus, quand deux concordent</li></ol><p>Un site qui recopie des listes ne suffit jamais à confirmer une date. Chaque fiche cite ses sources et sa date de mise à jour.</p></section>
<section class="box"><h2>Images et carte</h2><p>Les affiches appartiennent aux festivals et servent à les identifier. Un festival peut en demander le retrait à l'adresse ci-dessous. Sur grand écran, la vidéo de l'accueil est une illustration de <a href="{b.VIDEO_SOURCE}" rel="noopener">Tom Fisk (Pexels)</a>, sans le son : le festival filmé n'est pas précisé. Sur téléphone, la photo de l'accueil montre Musilac en 2026 : elle est de <a href="{b.PHOTO_SOURCE}" rel="noopener">Hoolen</a>, sous licence <a href="https://creativecommons.org/licenses/by/4.0/deed.fr" rel="license noopener">CC BY 4.0</a>, et a été recadrée. Le fond de carte vient de Natural Earth (domaine public). Les points sont placés au centre de la commune, pas à l'entrée du site.</p></section>
<section class="box"><h2>Signaler une erreur</h2><p>Écris à <a href="mailto:{b.CONTACT}">{b.CONTACT}</a> avec le nom du festival et, si possible, le lien officiel.</p></section>
</main>
{b.foot()}</body></html>
'''


def defs_en_plus(b, fests):
    """Pages de listes répondant à une vraie recherche : camping, proximité d'une grande ville. Jamais de page creuse (8 festivals au moins)."""
    out = []
    l = [f for f in fests if M.camping(f, b.SUR_PLACE.get(f["slug"], {})) == "oui"]
    if len(l) >= 8:
        out.append({"slug": "festivals-avec-camping", "h1": "Festivals avec camping", "kind": "proche", "label": "Avec camping", "list": l, "ou": "avec leur propre camping"})
    for v, la, lo in VILLES_PROCHES:
        l = [f for f in fests if f.get("geo") and km((la, lo), f["geo"]) <= RAYON_PROCHE]
        if len(l) >= 8:
            out.append({"slug": f"festivals-pres-de-{b.slugify(v)}", "h1": f"Festivals de musique près de {v}", "kind": "proche", "label": f"Près de {v}", "list": l, "ville": v, "centre": (la, lo),
                        "ou": f"à moins de {RAYON_PROCHE} km de {v}"})
    return out


TRANSPORT = re.compile(r"\b(gares?|trains?|rer|métros?|trams?|tramway|navettes?|sncb|stib|cars?|bus|shuttle|noctiliens?)\b", re.I)
NUIT = re.compile(r"noctilien|noctis|collecto|de nuit|la nuit|dernier métro|derniers concerts|fin des concerts|après 23 h|\d h[–-]\d+ h|horaires habituels|fermeture du site", re.I)
PAS_ALLER = re.compile(r"^(en voiture|voiture|parking|pas de|à vélo|à moto|en taxi|fauteuil|pmr|attention|horaires|les infos|infos|le site officiel indique)|pas inclus|pas encore publié|n'inclut pas|édition 2024|en 2024", re.I)


def trajet(f):
    """(aller sans voiture, retour de nuit) : phrases déjà présentes et sourcées dans la fiche, None quand elle n'en dit rien."""
    acces = [a for a in f.get("access") or [] if TRANSPORT.search(a)]
    nuit = next((a for a in acces if NUIT.search(a) and "pas encore publié" not in a), None)
    aller = [a for a in acces if not PAS_ALLER.search(a)]
    return next((a for a in aller if a != nuit), aller[0] if aller else None), nuit


def lieu_distance(b, d, f):
    n = km(d["centre"], f["geo"])
    return f"à {d['ville']}" if n < 2 or f["city"].split(" (")[0] == d["ville"] else f"{f['city'].split(' (')[0]}, à {round(n)} km"


def bloc_trajets(b, d, lst):
    """Pages « près de » : comment venir depuis la ville et comment rentrer le soir. C'est ce que la page région n'a pas."""
    lis = ""
    for f in lst:
        aller, nuit = trajet(f)
        if not aller and not nuit:
            continue
        lis += (f'<li><h3><a href="{f["slug"]}.html">{b.esc(f["name"])}</a> <small>{b.esc(lieu_distance(b, d, f))}</small></h3>'
                + (f"<p><b>Aller</b> {b.esc(aller)}</p>" if aller and aller != nuit else "")
                + (f"<p><b>{'Retour de nuit' if aller != nuit else 'Aller et retour'}</b> {b.esc(nuit)}</p>" if nuit else "") + "</li>\n")
    return (f'<section class="box trajets" id="sans-voiture"><h2>Y aller depuis {b.esc(d["ville"])} sans voiture</h2>\n'
            "<p class=\"small\">D'après les infos d'accès publiées par chaque festival. Les distances sont à vol d'oiseau, de centre-ville à centre-ville. "
            "Quand une année est indiquée, l'info vient de cette édition : vérifie-la avant de partir.</p>\n"
            f"<ul>\n{lis}</ul></section>\n") if lis else ""


def bloc_bref(b, d, lst):
    """Petites listes : l'essentiel de chaque festival côte à côte."""
    t = ""
    for f in lst:
        aller, _ = trajet(f)
        camp = {"oui": "Oui", "non": "Non", "partenaire": "Partenaire", "pmr": "Réservé PMR"}.get(M.camping(f, b.SUR_PLACE.get(f["slug"], {})), "Non précisé")
        t += (f'<li><h3><a href="{f["slug"]}.html">{b.esc(f["name"])}</a> <small>{b.esc(f["city"].split(" (")[0])}</small></h3>'
              f'<p><b>Dates</b> {b.esc(f.get("dates") or "À confirmer")}</p><p><b>Prix</b> {b.esc(f.get("price_label") or "Pas encore annoncé")}</p>'
              + (f"<p><b>Sans voiture</b> {b.esc(aller)}</p>" if aller else "") + f"<p><b>Camping</b> {camp}</p></li>\n")
    return f'<section class="box trajets"><h2>Dates, prix et accès en un coup d\'œil</h2>\n<ul>\n{t}</ul></section>\n'


def bloc_voisins(b, d, lst, fests):
    """Petites listes d'un mois : les festivals datés les plus proches avant et après, dans la même région s'il y en a une."""
    import datetime
    J = datetime.date.fromisoformat
    an = b.annee_cible(lst)
    if not an:
        return ""
    n = b.MOIS_ORDRE.index(d["mois"]) + 1
    an = int(an)
    deb = datetime.date(an, n, 1)
    fin = datetime.date(an + n // 12, n % 12 + 1, 1) - datetime.timedelta(1)
    av, ap = [], []
    for f in fests:
        if f in lst or not f.get("iso") or f.get("type") == "concert" or (d.get("region") and f.get("region") != d["region"]):
            continue
        a, z = J(f["iso"][0]), J(f["iso"][1])
        if 0 < (deb - z).days <= 45:
            av.append((z, f))
        elif 0 < (a - fin).days <= 45:
            ap.append((a, f))
    av = [f for _, f in sorted(av, key=lambda x: x[0], reverse=True)[:6]][::-1]
    ap = [f for _, f in sorted(ap, key=lambda x: x[0])[:6]]
    if not av and not ap:
        return ""
    lig = lambda t, l: (f"<li><b>{t}</b> : " + " ; ".join(f'<a href="{f["slug"]}.html">{b.esc(f["name"])}</a> ({b.esc(f["city"].split(" (")[0])}, {b.esc(f["dates"])})' for f in l) + "</li>\n") if l else ""
    return (f'<section class="box saison"><h2>Juste avant et juste après {b.esc(d["mois"])}</h2>\n<ul>\n'
            + lig("Avant", av) + lig("Après", ap) + "</ul></section>\n")


def lineup_html(b, f):
    """Programmation : par jour quand les dates de passage sont connues pour presque tous, sinon une seule liste.
    Au-delà de 6 noms sans jours, les 4 premiers en grand (ordre du line-up)."""
    noms = f.get("lineup") or []
    if not noms:
        return '<p class="small">Programmation pas encore annoncée.</p>'
    if M.statut_lineup(f) == "annoncee":
        par = {}
        for a in noms:
            n, det = M.decoupe_artiste(a)
            j = M.jour_iso(det, f.get("iso"))
            par.setdefault(j, []).append((n, det))
        if len(par) - (None in par) >= 2 and len(par.get(None, [])) <= .15 * len(noms):
            out = ""
            for j in sorted(k for k in par if k):
                import datetime
                d = datetime.date.fromisoformat(j)
                lab = f"{M.JOURS[d.weekday()]} {d.day if d.day > 1 else '1er'} {M.MOIS[d.month - 1]}"
                gens = "".join(f'<span class="act">{b.esc(n)}{scene(b, det)}</span> ' for n, det in par[j])
                out += f'<section class="jour"><h3>{b.esc(lab.capitalize())}</h3><p class="lineup">{gens}</p></section>'
            if par.get(None):
                # précision gardée entière : elle peut porter une date hors festival (Sting à Europavox)
                out += '<section class="jour"><h3>Autres artistes</h3><p class="lineup">' + "".join(f'<span class="act">{b.esc(n)}{f" <small>{b.esc(d)}</small>" if d else ""}</span> ' for n, d in par[None]) + "</p></section>"
            return f'<div class="jours">{out}</div>'
    if len(noms) > 6:
        acts = (" ".join(f'<span class="act tete">{b.artiste_html(a)}</span>' for a in noms[:4]) + ' <span class="saut"></span>'
                + " ".join(f'<span class="act">{b.artiste_html(a)}</span>' for a in noms[4:]))
        return f'<p class="lineup">{acts}</p>'
    return '<p class="lineup court">' + " ".join(f'<span class="act">{b.artiste_html(a)}</span>' for a in noms) + "</p>"


def scene(b, det):
    """Ce qui reste de la précision une fois la date retirée : scène, « DJ set », « nuit »…"""
    import re
    t = re.sub(rf"^(?:(?:{'|'.join(M.JOURS)})\s*)?(?:\d{{1,2}}(?:er)?(?:/\d{{1,2}})?\s*)?(?:(?:{'|'.join(M.MOIS)})\s*)?(?:20\d\d)?\s*[,:–-]?\s*", "", det or "", flags=re.I).strip()
    return f" <small>{b.esc(t)}</small>" if t else ""


def fiabilite_html(b, f, maj):
    """Tableau « État des informations » : dit pour chaque bloc de quelle édition il parle."""
    ed, al, ta, st = M.annee_edition(f), M.annee_lineup(f), b.tarif_annee(f), M.statut_lineup(f)
    prix = ("Non relevés" if not f.get("prices") and f.get("price_from") is None and not b.is_free(f) else
            "Entrée libre" if b.is_free(f) else f"Tarifs {ta}" + ("" if ta == ed else ", édition précédente") if ta else "Relevés, année non précisée")
    prog = {"annoncee": f"Annoncée pour {al}", "passee": f"Édition {al}, passée", "a_verifier": "Année à vérifier", "non_publiee": "Non publiée"}[st]
    lignes = [("Dates", "Confirmées" if f.get("iso") else "À confirmer"), ("Billets", prix), ("Programmation", prog), ("Dernière mise à jour", b.date_fr(maj))]
    return '<dl class="statuts">' + "".join(f"<div><dt>{a}</dt><dd>{b.esc(v)}</dd></div>" for a, v in lignes) + "</dl>"


def ecrire(b, fests, defs):
    w = lambda n, t: (b.OUT / n).write_text(t, encoding="utf-8")
    w("explorer.html", page_explorer(b, fests))
    w("artistes.html", page_artistes(b, fests, b.ARTISTES))
    w("comparer.html", page_comparer(b, fests))
    w("ma-liste.html", page_liste(b, fests))
    w("trouver-mon-festival.html", page_assistant(b, fests))
    w("guide-festival.html", page_guide(b, fests, defs))
    w("a-propos.html", page_methode(b, fests))


def preparer(b, fests):
    """Écrit l'index et le script des outils d'abord : leurs empreintes servent dans les liens de toutes les pages."""
    import hashlib
    from pathlib import Path
    h = lambda t: hashlib.md5(t.encode("utf-8")).hexdigest()[:8]
    idx, b.ARTISTES = index_js(b, fests)
    outil = (Path(__file__).parent / "explorer.js").read_text(encoding="utf-8")
    (b.OUT / "index-festivals.js").write_text(idx, encoding="utf-8")
    (b.OUT / "explorer.js").write_text(outil, encoding="utf-8")
    b.IDX_V = h(idx)
    b.JS_OUTILS = f'<script defer src="index-festivals.js?v={b.IDX_V}"></script><script defer src="explorer.js?v={h(outil)}"></script>'
