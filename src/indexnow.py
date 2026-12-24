"""Signale les pages modifiées à Bing et aux autres moteurs IndexNow (Google n'en fait pas partie).

  python src/indexnow.py                     montre les pages modifiées aujourd'hui, sans rien envoyer
  python src/indexnow.py --depuis 2026-12-22 pages modifiées depuis cette date
  python src/indexnow.py --page lasemo.html  une page précise (option répétable)
  ... --envoyer                              envoie vraiment, 30 pages au plus par envoi

À lancer après la mise en ligne. La clé est publique par nature : IndexNow la lit sur le site.
"""
import argparse
import datetime
import json
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
HOTE = "lefestiguide.fr"
MAX = 30


def cle(racine=RACINE):
    """La clé est le nom et le contenu du fichier <32 caractères hexadécimaux>.txt à la racine."""
    c = [p.stem for p in racine.glob("*.txt") if re.fullmatch(r"[0-9a-f]{32}", p.stem)]
    if len(c) != 1 or (racine / f"{c[0]}.txt").read_text(encoding="utf8").strip() != c[0]:
        raise SystemExit("Clé IndexNow absente, en double ou différente du nom de son fichier.")
    return c[0]


def choisir(sitemap, depuis=None, pages=()):
    """Adresses du sitemap (donc jamais une page en noindex) à signaler."""
    lignes = re.findall(r"<loc>([^<]+)</loc>\s*<lastmod>([^<]+)</lastmod>", sitemap)
    if pages:
        connues = {u for u, _ in lignes}
        voulues = [f"https://{HOTE}/" + p.lstrip("/") for p in pages]
        absentes = [u for u in voulues if u not in connues]
        if absentes:
            raise SystemExit("Absent du sitemap : " + ", ".join(absentes))
        return voulues
    return [u for u, d in lignes if d[:10] >= depuis]


def main():
    a = argparse.ArgumentParser(description="Signaler des pages à IndexNow")
    a.add_argument("--depuis", default=datetime.date.today().isoformat())
    a.add_argument("--page", action="append", default=[])
    a.add_argument("--envoyer", action="store_true")
    o = a.parse_args()
    k = cle()
    urls = choisir((RACINE / "sitemap.xml").read_text(encoding="utf8"), o.depuis, o.page)
    print("\n".join(urls) or "Aucune page à signaler.")
    if not urls or not o.envoyer:
        print(f"{len(urls)} page(s), rien envoyé.")
        return
    if len(urls) > MAX:
        raise SystemExit(f"{len(urls)} pages : {MAX} au plus par envoi. Choisis-les avec --page.")
    corps = {"host": HOTE, "key": k, "keyLocation": f"https://{HOTE}/{k}.txt", "urlList": urls}
    r = urllib.request.Request("https://api.indexnow.org/indexnow", json.dumps(corps).encode(),
                               {"Content-Type": "application/json; charset=utf-8"})
    try:
        with urllib.request.urlopen(r, timeout=30) as rep:
            print(f"{len(urls)} page(s) signalée(s), réponse {rep.status}.")
    except urllib.error.HTTPError as e:
        raise SystemExit(f"Refusé, réponse {e.code}.")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
