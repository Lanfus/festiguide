"""Couleur de fond des affiches dans les cartes : couleur médiane des bords de chaque visuel, écrite dans
src/affiches.json (champ « fond »). À relancer après l'ajout d'une affiche : python src/fonds_affiches.py
Demande Pillow, seulement ici : build.py n'en a pas besoin (sans « fond », la carte prend un gris neutre)."""
import json
from pathlib import Path
from statistics import median
from PIL import Image

ICI = Path(__file__).parent
p = ICI / "affiches.json"
brut = p.read_text(encoding="utf-8")
A = json.loads(brut)
for slug, a in A.items():
    img = ICI / "affiches" / f"{slug}.webp"
    if not img.exists():
        continue
    im = Image.open(img).convert("RGBA")
    blanc = Image.new("RGBA", im.size, "#fff")
    im = Image.alpha_composite(blanc, im).convert("RGB").resize((60, 60))
    # bords qui touchent le fond dans une case 4:3 : gauche et droite, ou haut et bas pour un visuel très large
    large = a["w"] / a["h"] > 4 / 3
    bord = [im.getpixel((k, y) if large else (y, k)) for k in range(60) for y in (0, 1, 58, 59)]
    a["fond"] = "#%02x%02x%02x" % tuple(round(median(c[i] for c in bord)) for i in range(3))
ind = 1 if '\n "' in brut else 2 if '\n  "' in brut else None
p.write_text(json.dumps(A, ensure_ascii=False, indent=ind) + ("\n" if brut.endswith("\n") else ""), encoding="utf-8", newline="")
print(len(A), "affiches")
