"""Tests automatiques, sans dépendance : python src/tests.py (après build.py)."""
import hashlib
import html
import json
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from pathlib import Path

sys.dont_write_bytecode = True
import admin
import controle
import indexnow
import modele as M

R = Path(__file__).parent.parent
F = json.loads((R / "src/festivals.json").read_text(encoding="utf-8"))
P = {p.name: p.read_text(encoding="utf-8") for p in R.glob("*.html")}
IDX = json.loads((R / "index-festivals.js").read_text(encoding="utf-8").split("=", 1)[1].rstrip().rstrip(";").replace("<\\/", "</"))
HORS = "la-magnifique-society.html"  # ancienne page, plus produite par le générateur
sans_script = lambda t: re.sub(r"<script.*?</script>", "", t, flags=re.S)
sys.path.insert(0, str(Path(__file__).parent))
import build  # noqa: E402


class Recherche(unittest.TestCase):
    """Le moteur de script.js, exécuté par Node sur le vrai index. Ignoré si Node n'est pas installé."""
    CAS = ["rap belgique", "jazz juillet", "festival rock bretagne", "vieille charrue", "hellfst", "angele belgique", "mars", "zzzzqq", "electro", "les ardentes 2027"]

    @classmethod
    def setUpClass(cls):
        if not shutil.which("node"):
            raise unittest.SkipTest("Node absent")
        js = (R / "script.js").read_text(encoding="utf-8")
        moteur = js[js.index("window.FG_RECH"):js.index("// Suggestions pendant la frappe")]
        code = ("var window={};" + (R / "index-festivals.js").read_text(encoding="utf-8") + moteur
                + "var o={};" + json.dumps(cls.CAS) + ".forEach(function(q){var r=window.FG_RECH(q);o[q]={l:r.l.map(function(f){return f.s}),corr:r.corr}});console.log(JSON.stringify(o))")
        cls.r = json.loads(subprocess.run(["node", "-"], input=code.encode("utf-8"), capture_output=True, check=True).stdout)

    def test_plusieurs_mots(self):
        par = {f["s"]: f for f in IDX["f"]}
        self.assertIn("les-ardentes", self.r["rap belgique"]["l"])
        self.assertTrue(all(par[s]["p"] == "BE" for s in self.r["rap belgique"]["l"]))
        self.assertTrue(all("juillet" in par[s]["m"] for s in self.r["jazz juillet"]["l"]) and self.r["jazz juillet"]["l"])
        self.assertTrue(all(par[s]["r"] == "Bretagne" for s in self.r["festival rock bretagne"]["l"]) and self.r["festival rock bretagne"]["l"])
        self.assertTrue(all(par[s]["p"] == "BE" for s in self.r["angele belgique"]["l"]))

    def test_fautes(self):
        self.assertEqual(self.r["vieille charrue"]["l"], ["vieilles-charrues"])
        self.assertEqual((self.r["hellfst"]["l"], self.r["hellfst"]["corr"]), (["hellfest"], "hellfest"))
        self.assertEqual(self.r["les ardentes 2027"]["l"], ["les-ardentes"])
        self.assertEqual(self.r["zzzzqq"]["l"], [])

    def test_mois_pas_marseille(self):
        self.assertNotIn("marseille-jazz-des-cinq-continents", self.r["mars"]["l"])


class Tarifs(unittest.TestCase):
    """Unité des prix : lue dans la fiche, jamais devinée (src/tarifs.py)."""

    def fiche(self, label, x, prices=(), **k):
        return dict({"slug": "x", "name": "X", "type": "plein-air", "price_label": label, "price_from": x, "prices": [list(p) for p in prices],
                     "iso": ["2027-07-01", "2027-07-04"], "genres": []}, **k)

    def test_unites(self):
        T, pj = build.T, lambda f: build.T.par_jour(build, f)
        self.assertEqual(pj(self.fiche("dès 80 € / jour (2027)", 80.0)), (80.0, False))
        self.assertEqual(pj(self.fiche("389 € le pass 4 jours (2027)", 389.0)), (97.25, True))
        self.assertIsNone(pj(self.fiche("de 2 à 39 € le concert (2027)", 2.0)))
        self.assertIsNone(pj(self.fiche("dès 669 € le séjour de 7 jours (2027)", 669.0)))
        self.assertIsNone(pj(self.fiche("dès 19,80 € (tarif 2026)", 19.8)))  # unité inconnue : pas devinée
        self.assertIsNone(pj(self.fiche("de 42 à 149 € (2027)", 42.0, type="concert")))
        self.assertEqual(T.unite(build, self.fiche("Gratuit", 0))[0], "libre")

    def test_formules(self):
        f = self.fiche("dès 105 € / jour (2027)", 105.0, [
            ("Ticket 1 jour, Wave 1 (2027, épuisé)", "99 €"), ("Ticket 1 jour, Wave 2 (2027)", "105 €"), ("Pass 4 jours (2027)", "275 €"),
            ("Pass 4 jours + camping (2027)", "335 €"), ("Pass 3 jours (2027, non disponible)", "200 €"), ("Pass 4 jours étudiant (2027)", "150 €"),
            ("Pass 2 jours (2026)", "90 €"), ("VIP 1 jour (2027)", "245 €")])
        self.assertEqual(build.T.formules(build, f), [(1, 105.0, False), (4, 275.0, False)])

    def test_pas_de_pass_indisponible_en_haut(self):
        f = self.fiche("dès 57 € le billet jour (2027)", 57.0, [("Billet jour (2027)", "57 €"), ("Pass 4 jours (2027, non disponible)", "209 €"), ("Pass 3 jours (2027)", "157 €")])
        self.assertEqual([v for _, v in build.prix_phares(f)], ["57 €", "157 €"])


class PagesProches(unittest.TestCase):
    """Pages « près de » et petites listes : classées par distance, trajets repris des fiches, jamais inventés."""

    def test_trajets_repris_des_fiches(self):
        for f in F:
            for phrase in build.P.trajet(f):
                if phrase:
                    self.assertIn(phrase, f["access"])
        self.assertEqual(build.P.trajet({"access": ["Parking public, navettes de nuit : informations pas encore publiées"]})[1], None)

    def test_distance_croissante(self):
        defs = [d for d in build.group_defs(F) if d.get("ville")]
        self.assertGreaterEqual(len(defs), 5)
        for d in defs:
            page = P[d["slug"] + ".html"]
            self.assertIn('id="sans-voiture"', page)
            noms = re.findall(r'<li><h3><a href="([^"]+)\.html">', page)
            dist = [round(build.P.km(d["centre"], f["geo"])) for s in noms for f in d["list"] if f["slug"] == s]
            self.assertEqual(dist, sorted(dist), d["slug"])

    def test_titres_essai(self):
        for s, t in build.TITRES_ESSAI.items():
            self.assertLessEqual(len(t.format(an=2027)), 60)
            self.assertIn(s + ".html", P)


class Alternatives(unittest.TestCase):
    def test_complet(self):
        self.assertEqual(build.complet({"price_label": "389 € le pass 4 jours (2027, épuisé)"}), "tout")
        self.assertEqual(build.complet({"price_label": "dès 36 € ; Pass Days 2027 épuisé"}), "partie")
        self.assertIsNone(build.complet({"price_label": "dès 79 € / jour"}))
        self.assertIsNone(build.disponibilite({"price_label": "dès 36 € ; Pass Days 2027 épuisé"}))

    def test_propositions(self):
        vus = 0
        for f in F:
            pj = build.T.par_jour(build, f)
            for g, raisons in build.P.alternatives(build, f, F):
                vus += 1
                self.assertNotEqual(f["slug"], g["slug"])
                self.assertNotEqual(build.complet(g), "tout")
                self.assertTrue(set(f["genres"]) & set(g["genres"]))
                self.assertGreaterEqual(len(raisons), 2)
                if not build.complet(f):
                    self.assertLessEqual(build.T.par_jour(build, g)[0], pj[0] * .75)
                self.assertIn(f'href="{g["slug"]}.html"', P[f["slug"] + ".html"].split('id="alternatives"')[1])
        self.assertGreater(vus, 20)


class Donnees(unittest.TestCase):
    def test_ancienne_programmation_jamais_annoncee(self):
        f = {"iso": ["2027-06-01", "2027-06-02"], "lineup": ["X"], "lineup_edition": "2026"}
        self.assertEqual(M.statut_lineup(f), "passee")
        self.assertEqual(M.statut_lineup({**f, "lineup_edition": "2027"}), "annoncee")
        self.assertEqual(M.statut_lineup({**f, "lineup": []}), "non_publiee")

    def test_index_fidele(self):
        self.assertEqual(len(IDX["f"]), len(F))
        par = {f["slug"]: f for f in F}
        for x in IDX["f"]:
            f = par[x["s"]]
            self.assertEqual(x.get("i"), f.get("iso"))
            self.assertIsInstance(x["m"], list)
            self.assertIsInstance(x["g"], list)
            self.assertEqual(x["st"], M.statut_lineup(f))
        for nom, l in IDX["a"]:
            for i, conf, *_ in l:
                self.assertEqual(bool(conf), IDX["f"][i]["st"] == "annoncee", nom)

    def test_controle_voit_les_defauts(self):
        f = {"slug": "a", "name": "A", "city": "B", "iso": ["2020-07-01", "2020-07-02"], "dates": "2021", "mois": ["mai"], "sources": []}
        m = " ".join(x[2] for x in controle.controler([f, f], {}, {}, "2026-12-15") if x[0] == "erreur")
        for mot in ("terminée", "contredit", "mois de début", "aucune source", "en double"):
            self.assertIn(mot, m)


class Pages(unittest.TestCase):
    def test_liens_internes(self):
        ko = set()
        for n, t in P.items():
            for u in re.findall(r'(?:href|src)="([^"]+)"', sans_script(t)):
                u = html.unescape(u).split("#")[0].split("?")[0]
                if u and not re.match(r"(https?:|mailto:|data:|//)", u) and not (R / u).exists():
                    ko.add((n, u))
        self.assertFalse(ko)

    def test_une_fiche_par_festival(self):
        for f in F:
            self.assertIn(f["slug"] + ".html", P)
            self.assertEqual((R / f"{f['slug']}.ics").exists(), bool(f.get("iso")), f["slug"])

    def test_socle_de_page(self):
        for n, t in P.items():
            if n == HORS:
                continue
            with self.subTest(n):
                self.assertEqual(len(re.findall(r"<h1[ >]", t)), 1)
                self.assertIn('lang="fr"', t)
                self.assertIn('id="contenu"', t)
                ids = re.findall(r'\sid="([^"]+)"', sans_script(t))
                self.assertEqual([i for i in set(ids) if ids.count(i) > 1], [])
                for j in re.findall(r'<script type="application/(?:ld\+)?json"[^>]*>(.*?)</script>', t, re.S):
                    json.loads(j)

    def test_aucun_tiers_automatique(self):
        for n, t in P.items():
            self.assertEqual(re.findall(r'<(?:script|img|iframe|link rel="stylesheet")[^>]+(?:src|href)="(https?:[^"]+)"', t), [], n)

    def test_catalogue_complet_sans_javascript(self):
        self.assertEqual(len(re.findall(r' data-s="', P["explorer.html"])), len(F))

    def test_verification_google_gardee(self):
        self.assertEqual(P["index.html"].count("google-site-verification"), 2)

    def test_verification_bing_gardee(self):
        self.assertEqual(P["index.html"].count('<meta name="msvalidate.01" content="2E24F25867DDFE24180E3C5AF7DFE87C" />'), 1)

    def test_sitemap(self):
        s = (R / "sitemap.xml").read_text(encoding="utf-8")
        for n in ("explorer.html", "artistes.html", "guide-festival.html", "a-propos.html"):
            self.assertIn(f"/{n}</loc>", s)
        for n in ("comparer.html", "ma-liste.html", "trouver-mon-festival.html"):
            self.assertNotIn(n, s)
            self.assertIn("noindex", P[n])

    def test_listes_hors_index(self):
        """Une liste est soit dans le sitemap, soit en noindex, jamais les deux ni aucun des deux."""
        s = (R / "sitemap.xml").read_text(encoding="utf-8")
        for n in (n for n in P if n.startswith("festivals-")):
            self.assertNotEqual(f"/{n}</loc>" in s, '<meta name="robots" content="noindex">' in P[n], n)
        self.assertIn("/festivals-rock.html</loc>", s)
        self.assertNotIn("/festivals-pres-de-paris.html</loc>", s)

    def test_fiches_toujours_indexables(self):
        s = (R / "sitemap.xml").read_text(encoding="utf-8")
        for f in F:
            self.assertIn(f"/{f['slug']}.html</loc>", s)
            self.assertNotIn('content="noindex"', P[f["slug"] + ".html"], f["slug"])

    def test_compteur_sans_recherche(self):
        self.assertNotIn("q: location.search,", (R / "goatcounter.js").read_text(encoding="utf-8"))

    def test_aucun_secret(self):
        for p in [*R.glob("*.js"), *(R / "src").glob("*.py"), *(R / "src").glob("*.js")]:
            self.assertIsNone(re.search(r"(xkeysib-\w|ghp_\w|github_pat_\w|sk-[A-Za-z0-9]{20}|AIza[\w-]{30})", p.read_text(encoding="utf-8")), p.name)


class Admin(unittest.TestCase):
    """Sur une copie temporaire : les vraies données ne sont jamais touchées."""
    def setUp(self):
        self.d = tempfile.TemporaryDirectory()
        d = Path(self.d.name)
        self.avant = (admin.DONNEES, admin.ARCHIVES, admin.HISTO, admin.SAUV)
        admin.DONNEES, admin.ARCHIVES, admin.HISTO, admin.SAUV = d / "f.json", d / "a.json", d / "h.jsonl", d / "s"
        self.f = next(f for f in F if f.get("iso") and f.get("sources"))
        admin.poser(admin.DONNEES, F)
        self.s = admin.serveur(0)
        threading.Thread(target=self.s.serve_forever, daemon=True).start()

    def tearDown(self):
        self.s.shutdown()
        self.s.server_close()
        admin.DONNEES, admin.ARCHIVES, admin.HISTO, admin.SAUV = self.avant
        self.d.cleanup()

    def appel(self, u, b=None, cle=None, **h):
        r = urllib.request.Request(f"http://127.0.0.1:{self.s.server_port}{u}", data=json.dumps(b).encode() if b else None, headers={"X-Cle": admin.CLE if cle is None else cle, **h})
        try:
            with urllib.request.urlopen(r) as x:
                return x.status, x.read().decode("utf-8")
        except urllib.error.HTTPError as e:
            with e:
                return e.code, e.read().decode("utf-8")

    def test_acces(self):
        self.assertEqual(self.appel("/api/liste")[0], 200)
        self.assertEqual(self.appel("/api/liste", cle="")[0], 401)
        self.assertEqual(self.appel("/api/sauver", {"a": 1}, cle="x")[0], 401)
        self.assertEqual(self.appel("/", Host="pirate.example")[0], 403)
        self.assertEqual(self.appel("/../src/festivals.json")[0], 404)
        self.assertNotIn(admin.CLE, self.appel("/")[1])

    def test_enregistrement(self):
        n = {**self.f, "about": "Texte de test"}
        self.assertEqual(self.appel("/api/sauver", {"fiche": n, "origine": self.f, "motif": "t"})[0], 200)
        self.assertEqual(next(f for f in admin.lire(admin.DONNEES, []) if f["slug"] == n["slug"])["about"], "Texte de test")
        self.assertEqual(len(list(admin.SAUV.iterdir())), 1)
        self.assertIn("Texte de test", admin.HISTO.read_text(encoding="utf-8"))
        self.assertEqual(self.appel("/api/sauver", {"fiche": {**n, "about": "B"}, "origine": self.f})[0], 400)  # modifiée entre-temps

    def test_refus(self):
        for k, v in (("iso", ["2020-01-01", "2020-01-02"]), ("official", "javascript:alert(1)"), ("sources", []), ("type", "cinéma"), ("truc", 1),
                     ("releves", {"dates": ["2026"], "lignes": [], "note": ""}), ("calendrier", {"dates": ["2026", "2027"], "lignes": [["Prix", "mars"]], "note": "x"}), ("exemples", [{"titre": "x", "lignes": [["billet", "dès 5 €"]]}])):
            self.assertEqual(self.appel("/api/sauver", {"fiche": {**self.f, k: v}, "origine": self.f})[0], 400, k)
        self.assertEqual(admin.lire(admin.DONNEES, []), F)

    def test_releves_et_exemples_bien_formes(self):
        self.assertEqual([(f["slug"], m) for f in F for m in admin.check.prix_mal(f)], [])

    def test_archive_et_retour(self):
        s = self.f["slug"]
        self.assertEqual(self.appel("/api/archiver", {"slug": s})[0], 400)  # motif obligatoire
        self.assertEqual(self.appel("/api/archiver", {"slug": s, "motif": "t"})[0], 200)
        self.assertEqual(len(admin.lire(admin.DONNEES, [])), len(F) - 1)
        self.assertEqual(self.appel("/api/restaurer", {"slug": s, "motif": "t"})[0], 200)
        self.assertEqual(sorted(f["slug"] for f in admin.lire(admin.DONNEES, [])), sorted(f["slug"] for f in F))

    def test_csv_aller_retour(self):
        self.assertEqual(admin.importer({"csv": admin.exporter()})["plan"], [])
        self.assertEqual(len(admin.importer({"csv": f"slug;venue\n{self.f['slug']};Ailleurs"})["plan"]), 1)
        self.assertEqual(admin.lire(admin.DONNEES, []), F)  # sans accord, rien n'est écrit


class Video(unittest.TestCase):
    # Une conversion de fins de ligne (CRLF → LF) a déjà abîmé ce fichier : mettre à jour l'empreinte si la vidéo change
    def test_video_intacte(self):
        for n, h in {"accueil-av1.mp4": "a4db90ce6e9a7e73c565274f8d903b3055264391d3ad6309df03ee9b6d046326", "accueil-h264.mp4": "fb7fa1d5a55f9175eb152b959efb18453e2419d43a8ed5ff609a760cb3ab2571"}.items():
            for d in ("src/photos", "photos"):
                self.assertEqual(hashlib.sha256((R / d / n).read_bytes()).hexdigest(), h, n)


class IndexNow(unittest.TestCase):
    PLAN = "<url><loc>https://lefestiguide.fr/a.html</loc><lastmod>2026-12-24</lastmod></url><url><loc>https://lefestiguide.fr/b.html</loc><lastmod>2026-12-01</lastmod></url>"

    def test_choix(self):
        self.assertEqual(indexnow.choisir(self.PLAN, "2026-12-20"), ["https://lefestiguide.fr/a.html"])
        self.assertEqual(indexnow.choisir(self.PLAN, pages=["b.html"]), ["https://lefestiguide.fr/b.html"])
        with self.assertRaises(SystemExit):
            indexnow.choisir(self.PLAN, pages=["hors-sitemap.html"])

    def test_cle(self):
        self.assertEqual(len(indexnow.cle()), 32)


if __name__ == "__main__":
    unittest.main(verbosity=1)
