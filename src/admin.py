"""Administration locale de FestiGuide. Jamais en ligne : elle n'écoute que sur cet ordinateur (127.0.0.1).
    python src/admin.py              ouvre l'administration
    python src/admin.py --lecture    consultation seule
Chaque lancement crée une clé au hasard, exigée à chaque requête. Chaque enregistrement garde une copie des données
(.sauvegardes/) et une ligne d'historique (src/historique.jsonl). Rien n'est publié : seul un push sur main met en ligne."""
import copy
import csv
import datetime
import hmac
import io
import json
import os
import secrets
import subprocess
import sys
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

sys.dont_write_bytecode = True
import check
import controle
import modele as M

ICI = Path(__file__).parent
RACINE = ICI.parent
DONNEES, ARCHIVES, HISTO, SAUV = ICI / "festivals.json", ICI / "archives.json", ICI / "historique.jsonl", RACINE / ".sauvegardes"
PORT = 8799
CLE = secrets.token_urlsafe(24)
LECTURE = "--lecture" in sys.argv
VERROU = threading.Lock()
CSV_CHAMPS = ["slug", "name", "city", "region", "country", "venue", "type", "dates", "iso", "status", "price_from", "price_label", "lineup_edition", "official"]
FORMULE = ("=", "+", "-", "@")
MAX = 5_000_000


class Refus(Exception):
    pass


def lire(p, d):
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else d


def poser(p, o):
    """Écriture atomique : le fichier est complet ou inchangé, même si l'ordinateur s'éteint."""
    t = p.with_suffix(".tmp")
    t.write_text(json.dumps(o, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")
    os.replace(t, p)


def enregistrer(avant, apres, action, slug, motif=""):
    SAUV.mkdir(exist_ok=True)
    poser(SAUV / f"festivals-{datetime.datetime.now():%Y%m%d-%H%M%S-%f}.json", avant)
    poser(DONNEES, apres)
    a, b = ({f["slug"]: f for f in l}.get(slug, {}) for l in (avant, apres))
    champs = {k: [a.get(k), b.get(k)] for k in sorted({*a, *b}) if a.get(k) != b.get(k)}
    with HISTO.open("a", encoding="utf-8", newline="\n") as h:
        h.write(json.dumps({"date": datetime.datetime.now().isoformat(timespec="seconds"), "action": action, "slug": slug, "motif": motif[:2000], "champs": champs}, ensure_ascii=False) + "\n")


def valider(f):
    """Mêmes règles que check.py ; ici tout problème bloque, rien n'est corrigé en silence."""
    if not isinstance(f, dict):
        raise Refus("Fiche illisible.")
    inconnus = set(f) - set(check.REQ) - set(check.OPT)
    if inconnus:
        raise Refus("Champ inconnu : " + ", ".join(sorted(inconnus)))
    pb = []
    c = check.clean(copy.deepcopy(f), pb)
    if f.get("official") and not str(f["official"]).startswith(("http://", "https://")):
        pb.append("official : adresse http(s) attendue")
    for k in ("sources", "liens"):
        if c and len(c[k]) != len(f.get(k) or []):
            pb.append(f"{k} : paires [titre, adresse http(s)] attendues")
    if pb:
        raise Refus(" ; ".join(pb))
    if c["slug"] != f["slug"]:
        raise Refus(f"slug invalide, attendu : {c['slug']}")
    return f


def sauver(b):
    f, motif = valider(b.get("fiche")), str(b.get("motif") or "").strip()
    avant = lire(DONNEES, [])
    i = next((i for i, x in enumerate(avant) if x["slug"] == f["slug"]), None)
    if b.get("nouveau"):
        if i is not None or any(x["slug"] == f["slug"] for x in lire(ARCHIVES, [])):
            raise Refus("Ce slug existe déjà (fiche ou archive).")
        enregistrer(avant, avant + [f], "ajout", f["slug"], motif)
        return "Fiche ajoutée."
    if i is None:
        raise Refus("Fiche introuvable : l'adresse d'une fiche ne se change pas, elle est déjà dans Google.")
    if avant[i] != b.get("origine"):
        raise Refus("La fiche a changé entre-temps. Recharge-la avant d'enregistrer.")
    if avant[i] == f:
        raise Refus("Rien n'a changé.")
    enregistrer(avant, avant[:i] + [f] + avant[i + 1:], "modification", f["slug"], motif)
    return "Fiche enregistrée."


def archiver(b, retour=False):
    l, motif = lire(ARCHIVES if retour else DONNEES, []), str(b.get("motif") or "").strip()
    f = next((x for x in l if x["slug"] == b.get("slug")), None)
    if not f:
        raise Refus("Fiche introuvable.")
    if not motif:
        raise Refus("Écris un motif.")
    avant, reste = lire(DONNEES, []), [x for x in l if x is not f]
    if retour:
        enregistrer(avant, avant + [f], "restauration", f["slug"], motif)
        poser(ARCHIVES, reste)
        return "Fiche restaurée."
    poser(ARCHIVES, lire(ARCHIVES, []) + [f])  # l'archive d'abord : la fiche n'est jamais absente des deux fichiers
    enregistrer(avant, reste, "archivage", f["slug"], motif)
    return "Fiche archivée. Sa page HTML reste dans le dossier : supprime-la ou redirige-la avant de publier."


def importer(b):
    """CSV : ne modifie que les champs simples de fiches existantes. Sans « ok », montre seulement ce qui changerait."""
    avant = lire(DONNEES, [])
    apres, plan, touches = copy.deepcopy(avant), [], set()
    par = {f["slug"]: f for f in apres}
    for n, l in enumerate(csv.DictReader(io.StringIO(str(b.get("csv") or "").lstrip("﻿")), delimiter=";"), 2):
        f = par.get(l.get("slug"))
        if not f:
            raise Refus(f"Ligne {n} : slug inconnu « {l.get('slug')} ».")
        for k in CSV_CHAMPS[1:]:
            v = (l.get(k) or "").strip()
            if not v:
                continue  # case vide : inchangé, jamais effacé
            if v[0] == "'" and v[1:2] in FORMULE:
                v = v[1:]
            v = v.split("/") if k == "iso" else float(v.replace(",", ".")) if k == "price_from" else v
            if f.get(k) != v and str(f.get(k) or "").strip() != v:
                plan.append(f"{f['slug']} · {k} : {f.get(k)} → {v}")
                f[k] = v
                touches.add(f["slug"])
    for s in touches:
        valider(par[s])
    if b.get("ok") and plan:
        enregistrer(avant, apres, "import csv", "", "\n".join(plan))
        return {"message": f"{len(plan)} valeur(s) modifiée(s).", "plan": plan}
    return {"message": f"{len(plan)} valeur(s) à modifier." if plan else "Aucune différence.", "plan": plan}


def exporter():
    s = io.StringIO()
    w = csv.writer(s, delimiter=";", lineterminator="\r\n")
    w.writerow(CSV_CHAMPS)
    for f in lire(DONNEES, []):
        l = ["" if f.get(k) is None else "/".join(f[k]) if k == "iso" else str(f[k]) for k in CSV_CHAMPS]
        w.writerow(["'" + v if v.startswith(FORMULE) else v for v in l])  # un tableur n'exécute pas la case
    return "﻿" + s.getvalue()


def liste():
    fests, sp, pb = lire(DONNEES, []), lire(ICI / "sur_place.json", {}), {}
    for g, s, m in controle.controler(fests, sp, lire(ICI / "affiches.json", {}), liens=lire(ICI / "liens.json", None)):
        pb.setdefault(s, []).append([g, m])
    return {"lecture": LECTURE, "champs": check.REQ + list(check.OPT), "vide": {**{k: "" for k in check.REQ}, **check.OPT}, "archives": lire(ARCHIVES, []),
            "fiches": [{"f": f, "score": M.completude(f, sp.get(f["slug"], {}))[0], "pb": pb.get(f["slug"], [])} for f in fests]}


def reconstruire(_):
    out = ""
    for c in (["build.py", "src/festivals.json", "."], ["verif_seo.py"], ["tests.py"]):
        r = subprocess.run([sys.executable, "-X", "utf8", f"src/{c[0]}", *c[1:]], cwd=RACINE, capture_output=True, text=True, encoding="utf-8", timeout=300)
        out += (r.stdout + r.stderr)[-1500:].strip() + "\n"
        if r.returncode:
            raise Refus(f"{c[0]} a échoué :\n{out}")
    return out + "Site régénéré sur cet ordinateur. Rien n'est en ligne tant que la branche n'est pas fusionnée."


ACTIONS = {"/api/sauver": sauver, "/api/archiver": archiver, "/api/restaurer": lambda b: archiver(b, True), "/api/importer": importer, "/api/reconstruire": reconstruire}


class H(BaseHTTPRequestHandler):
    def envoyer(self, code, corps, typ="application/json; charset=utf-8"):
        o = corps if isinstance(corps, bytes) else (corps if isinstance(corps, str) else json.dumps(corps, ensure_ascii=False)).encode("utf-8")
        self.send_response(code)
        for k, v in [("Content-Type", typ), ("Content-Length", str(len(o))), ("Cache-Control", "no-store"), ("X-Frame-Options", "DENY"),
                     ("X-Content-Type-Options", "nosniff"), ("Referrer-Policy", "no-referrer"),
                     ("Content-Security-Policy", "default-src 'none'; script-src 'self'; style-src 'unsafe-inline'; connect-src 'self'; base-uri 'none'; form-action 'none'")]:
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(o)

    def permis(self):
        # Host vérifié : un site visité au même moment ne peut pas viser cette adresse par un faux nom de domaine
        if self.headers.get("Host") in (f"127.0.0.1:{self.server.server_port}", f"localhost:{self.server.server_port}"):
            return True
        self.envoyer(403, {"erreur": "Hôte refusé."})
        return False

    def cle(self):
        if hmac.compare_digest((self.headers.get("X-Cle") or "").encode(), CLE.encode()):
            return True
        self.envoyer(401, {"erreur": "Clé absente ou périmée : relance l'administration et ouvre l'adresse affichée."})
        return False

    def do_GET(self):
        if not self.permis():
            return
        p = urlparse(self.path).path
        if p == "/":
            self.envoyer(200, (ICI / "admin.html").read_bytes(), "text/html; charset=utf-8")
        elif p == "/admin.js":
            self.envoyer(200, (ICI / "admin.js").read_bytes(), "text/javascript; charset=utf-8")
        elif not p.startswith("/api/"):
            self.envoyer(404, {"erreur": "Introuvable."})
        elif not self.cle():
            return
        elif p == "/api/liste":
            self.envoyer(200, liste())
        elif p == "/api/historique":
            self.envoyer(200, [json.loads(l) for l in HISTO.read_text(encoding="utf-8").splitlines()[-200:]][::-1] if HISTO.exists() else [])
        elif p == "/api/csv":
            self.envoyer(200, exporter(), "text/csv; charset=utf-8")
        elif p == "/api/json":
            self.envoyer(200, DONNEES.read_bytes())
        else:
            self.envoyer(404, {"erreur": "Introuvable."})

    def do_POST(self):
        if not self.permis() or not self.cle():
            return
        try:
            n = int(self.headers.get("Content-Length") or 0)
            if not 0 < n <= MAX:
                raise Refus("Envoi vide ou trop gros.")
            b = json.loads(self.rfile.read(n))
            if LECTURE:
                raise Refus("Consultation seule.")
            a = ACTIONS.get(urlparse(self.path).path)
            if not a or not isinstance(b, dict):
                raise Refus("Demande inconnue.")
            with VERROU:
                r = a(b)
            self.envoyer(200, r if isinstance(r, dict) else {"message": r})
        except (Refus, ValueError, TypeError, KeyError, AttributeError, subprocess.TimeoutExpired) as e:
            self.envoyer(400, {"erreur": str(e) or "Demande refusée."})

    def log_message(self, *a):
        pass


def serveur(port=PORT):
    return ThreadingHTTPServer(("127.0.0.1", port), H)


if __name__ == "__main__":
    s = serveur()
    url = f"http://127.0.0.1:{PORT}/#{CLE}"
    print(f"Administration ouverte{' en consultation seule' if LECTURE else ''} : {url}\nCtrl+C pour arrêter.", flush=True)
    if "--sans-navigateur" not in sys.argv:
        webbrowser.open(url)
    try:
        s.serve_forever()
    except KeyboardInterrupt:
        pass
