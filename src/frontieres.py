"""Tracé simplifié des frontières pour la carte du bandeau d'accueil.

Source : Natural Earth, « Admin 0 – Countries » au 1:50 m (domaine public),
https://github.com/nvkelso/natural-earth-vector/blob/master/geojson/ne_50m_admin_0_countries.geojson
Usage : python src/frontieres.py chemin/vers/ne_50m_admin_0_countries.geojson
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


def chemin(anneau):
    pts = [proj(lon, lat) for lon, lat in anneau]
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    if max(xs) < -50 or min(xs) > W + 50 or max(ys) < -50 or min(ys) > H + 50:
        return ""  # outre-mer et terres hors cadre
    # hors du cadre, on colle les points au bord (invisible) pour alléger le tracé
    pts = [(min(max(x, -30), W + 30), min(max(y, -30), H + 30)) for x, y in pts]
    pts = [p for i, p in enumerate(pts) if i == 0 or p != pts[i - 1]]
    m = len(pts) // 2  # anneau fermé : on simplifie les deux moitiés séparément
    pts = simplifie(pts[:m + 1], 0.9)[:-1] + simplifie(pts[m:], 0.9)
    if len(pts) < 4:
        return ""
    return "M" + "L".join(f"{x:.0f} {y:.0f}" for x, y in pts) + "Z"


def main(src):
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
    Path(__file__).with_name("frontieres.json").write_text(json.dumps(out, ensure_ascii=False), encoding="utf-8")
    print(f"{W}x{H}, {len(out['principaux'])} + {len(out['voisins'])} caractères")


if __name__ == "__main__":
    main(sys.argv[1])
