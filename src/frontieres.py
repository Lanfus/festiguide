"""Tracé simplifié des frontières pour la carte du bandeau d'accueil.

Source : Natural Earth, « Admin 0 – Countries » au 1:50 m (domaine public),
https://github.com/nvkelso/natural-earth-vector/blob/master/geojson/ne_50m_admin_0_countries.geojson
Départements et villes : Natural Earth 1:10m « Admin 1 – States, Provinces » et « Populated Places (simple) ».
Usage : python src/frontieres.py ne_50m_admin_0_countries.geojson ne_10m_admin_1_states_provinces.geojson ne_10m_populated_places_simple.geojson
Écrit src/frontieres.json (quelques Ko), lu par build.py. À relancer seulement si on change le cadrage.
"""
import json
import math
import sys
from pathlib import Path

# Cadrage : France métropolitaine, Corse et Belgique, avec un peu des pays voisins
LON0, LON1, LAT0, LAT1 = -5.6, 10.0, 41.2, 51.8
KX = math.cos(math.radians((LAT0 + LAT1) / 2))
W = 1000
H = round(W * (LAT1 - LAT0) / ((LON1 - LON0) * KX))
PRINCIPAUX = {"FRA", "BEL"}
VOISINS = {"LUX", "DEU", "CHE", "ITA", "ESP", "AND", "MCO", "NLD", "GBR", "AUT", "LIE"}


def proj(lon, lat):
    return ((lon - LON0) / (LON1 - LON0) * W, (LAT1 - lat) / (LAT1 - LAT0) * H)


def simplifie(pts, tol):
    """Douglas-Peucker."""
    if len(pts) < 3:
        return pts
    (x1, y1), (x2, y2) = pts[0], pts[-1]
    dx, dy = x2 - x1, y2 - y1
    n = math.hypot(dx, dy) or 1e-9
    dmax, imax = 0, 0
    for i in range(1, len(pts) - 1):
        d = abs(dy * pts[i][0] - dx * pts[i][1] + x2 * y1 - y2 * x1) / n
        if d > dmax:
            dmax, imax = d, i
    if dmax <= tol:
        return [pts[0], pts[-1]]
    return simplifie(pts[:imax + 1], tol)[:-1] + simplifie(pts[imax:], tol)


def chemin(anneau, tol=0.9):
    pts = [proj(lon, lat) for lon, lat in anneau]
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    if max(xs) < -50 or min(xs) > W + 50 or max(ys) < -50 or min(ys) > H + 50:
        return ""  # outre-mer et terres hors cadre
    # hors du cadre, on colle les points au bord (invisible) pour alléger le tracé
    pts = [(min(max(x, -30), W + 30), min(max(y, -30), H + 30)) for x, y in pts]
    pts = [p for i, p in enumerate(pts) if i == 0 or p != pts[i - 1]]
    m = len(pts) // 2  # anneau fermé : on simplifie les deux moitiés séparément
    pts = simplifie(pts[:m + 1], tol)[:-1] + simplifie(pts[m:], tol)
    if len(pts) < 4:
        return ""
    return "M" + "L".join(f"{x:.0f} {y:.0f}" for x, y in pts) + "Z"


VILLES_NOMS = {"Brussels": "Bruxelles", "Antwerpen": "Anvers", "Gent": "Gand", "Brugge": "Bruges", "Poitier": "Poitiers",
               "Liège": "Liège"}
VILLES_EXCLUES = {"Melun", "Versailles"}  # trop près de Paris pour une étiquette lisible
VILLES_EN_PLUS = {"Ajaccio", "Bastia", "Pau", "Bayonne", "Avignon", "Valence", "Chambéry", "Annecy"}


def departements(src):
    """Départements français et provinces belges (Natural Earth 1:10m Admin 1, domaine public)."""
    d = json.loads(Path(src).read_text(encoding="utf-8"))
    out = []
    for f in d["features"]:
        p = f["properties"]
        if p.get("adm0_a3") not in PRINCIPAUX or p.get("type_en") == "Overseas department":
            continue
        g = f["geometry"]
        polys = g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]
        chem = "".join(chemin(poly[0], 1.1) for poly in polys)
        if not chem:
            continue
        nom = p.get("name_fr") or p["name"]
        if nom.startswith("d'"):
            nom = nom[2:]
        if p["adm0_a3"] == "BEL":
            nom = (("Province d'" if nom[0] in "AEIOU" else "Province de ") + nom) if p.get("type_en") == "Province" else "Région de Bruxelles-Capitale"
            code = "BE"
        else:
            code = (p.get("iso_3166_2") or "").replace("FR-", "")
        out.append({"n": nom, "c": code, "d": chem})
    out.sort(key=lambda x: (x["c"] == "BE", x["c"], x["n"]))
    return out


def villes(src):
    """Grandes villes (Natural Earth 1:10m Populated Places, domaine public)."""
    d = json.loads(Path(src).read_text(encoding="utf-8"))
    out = []
    for f in d["features"]:
        p = f["properties"]
        if p.get("adm0_a3") not in PRINCIPAUX or p["name"] in VILLES_EXCLUES:
            continue
        if p["pop_max"] < 140000 and p["name"] not in VILLES_EN_PLUS:
            continue
        x, y = proj(p["longitude"], p["latitude"])
        if 0 < x < W and 0 < y < H:
            out.append({"n": VILLES_NOMS.get(p["name"], p["name"]), "x": round(x), "y": round(y), "p": p["pop_max"]})
    out.sort(key=lambda v: -v["p"])
    return out


def main(src, src_dep=None, src_villes=None):
    d = json.loads(Path(src).read_text(encoding="utf-8"))
    out = {"source": "Natural Earth 1:50m Admin 0 – Countries (domaine public)",
           "cadre": [LON0, LON1, LAT0, LAT1], "largeur": W, "hauteur": H, "principaux": "", "voisins": ""}
    for f in d["features"]:
        code = f["properties"].get("ADM0_A3")
        if code not in PRINCIPAUX | VOISINS:
            continue
        g = f["geometry"]
        polys = g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]
        p = "".join(chemin(poly[0]) for poly in polys)
        out["principaux" if code in PRINCIPAUX else "voisins"] += p
    if src_dep:
        out["departements"] = departements(src_dep)
    if src_villes:
        out["villes"] = villes(src_villes)
    Path(__file__).with_name("frontieres.json").write_text(json.dumps(out, ensure_ascii=False), encoding="utf-8")
    print(f"{W}x{H}, {len(out['principaux'])} + {len(out['voisins'])} caractères,",
          f"{len(out.get('departements', []))} départements, {len(out.get('villes', []))} villes")


if __name__ == "__main__":
    main(*sys.argv[1:4])
