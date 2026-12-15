"""Contrôle des données : ce qui est faux, périmé ou incomplet. N'écrit que docs/CONTROLE_DONNEES.md.
    python src/controle.py            contrôle local
    python src/controle.py --liens    teste aussi tous les liens externes (2 à 3 minutes)
Code de sortie 1 s'il reste une erreur."""
import collections
import concurrent.futures
import datetime
import json
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path

sys.dont_write_bytecode = True
import modele as M

ICI = Path(__file__).parent


def lire(n, d=None):
    return json.loads((ICI / n).read_text(encoding="utf-8")) if (ICI / n).exists() else d


def controler(fests, sur_place, affiches, jour=None, liens=None):
    """Liste de (gravité, slug, message). erreur : à corriger. alerte : à vérifier. info : normal mais à suivre."""
    jour = jour or datetime.date.today().isoformat()
    out, noms, cles = [], {}, {}
    for f in fests:
        s = f["slug"]
        dire = lambda g, m: out.append((g, s, m))
        iso, dates = f.get("iso"), f.get("dates") or ""
        if s in noms:
            dire("erreur", "slug en double")
        noms[s] = 1
        if iso:
            cle = (M.norm(f.get("venue") or f.get("city")), tuple(iso))
            if cle in cles and f.get("type") != "concert":
                dire("alerte", f"même lieu et mêmes dates que {cles[cle]} : doublon ?")
            cles.setdefault(cle, s)
            if iso[1] < jour:
                dire("erreur", f"édition terminée le {iso[1]} : passer les dates à confirmer")
            annees = set(re.findall(r"20\d\d", dates))
            if annees and not annees & {iso[0][:4], iso[1][:4]}:
                dire("erreur", f"le texte des dates ({dates}) contredit les dates confirmées ({iso[0]})")
            m = M.MOIS[int(iso[0][5:7]) - 1]
            if f.get("mois") and m not in f["mois"]:
                dire("erreur", f"mois de début ({m}) absent des mois de la fiche")
        else:
            if f.get("status") == "Dates annoncées":
                dire("erreur", "dates dites annoncées sans date confirmée")
            dire("info", "dates à confirmer")
        src = f.get("sources") or []
        if not src:
            dire("erreur", "aucune source")
        elif iso and not any(M.type_source(u, f.get("official")) == "officiel" for _, u in src):
            dire("alerte", "dates confirmées sans source sur le site officiel")
        if not str(f.get("official") or "").startswith("http"):
            dire("alerte", "pas de site officiel")
        st = M.statut_lineup(f)
        if st == "a_verifier":
            dire("alerte", "programmation sans année d'édition")
        elif st == "passee":
            dire("info", f"programmation de l'édition {M.annee_lineup(f)}, la prochaine n'est pas annoncée")
        if f.get("lineup") and len({M.norm(a) for a in f["lineup"]}) < len(f["lineup"]):
            dire("alerte", "artiste en double dans la programmation")
        if iso and f.get("prices") and iso[0][:4] not in json.dumps([f.get("prices_note"), f.get("price_label"), f["prices"]], ensure_ascii=False):
            dire("info", f"tarifs {iso[0][:4]} pas encore relevés")
        if s in affiches and not affiches[s].get("source"):
            dire("alerte", "image sans source")
        if not f.get("geo"):
            dire("info", "pas de position : absent de la carte")
        score, manque = M.completude(f, sur_place.get(s, {}))
        if score < 60:
            dire("info", f"fiche complète à {score} %, manque : {', '.join(manque)}")
        if liens:
            for u, quoi in [(f.get("official"), "site officiel")] + [(u, f"lien « {t} »") for t, u in f.get("liens") or []] + [(u, f"source « {t} »") for t, u in src]:
                if liens.get(u) in (404, 410):
                    dire("alerte" if quoi.startswith("source") else "erreur", f"{quoi} introuvable ({liens[u]}) : {u}")
    return out


def tester_liens(fests):
    urls = {u for f in fests for u in [f.get("official")] + [x[1] for x in (f.get("liens") or []) + (f.get("sources") or [])] if str(u).startswith("http")}

    def un(u):
        try:
            r = urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/130 Safari/537.36"})
            with urllib.request.urlopen(r, timeout=15) as x:
                return u, x.status
        except urllib.error.HTTPError as e:
            return u, e.code
        except Exception:
            return u, 0  # délai dépassé, robot refusé… : pas une preuve que la page a disparu
    with concurrent.futures.ThreadPoolExecutor(16) as p:
        return dict(p.map(un, urls))


def main():
    fests = lire("festivals.json")
    liens = lire("liens.json")
    if "--liens" in sys.argv:
        liens = tester_liens(fests)
        (ICI / "liens.json").write_text(json.dumps(liens), encoding="utf-8")
    res = controler(fests, lire("sur_place.json", {}), lire("affiches.json", {}), liens=liens)
    nb = collections.Counter(g for g, _, _ in res)
    noms = {f["slug"]: f["name"] for f in fests}
    L = ["# Contrôle des données", "", f"Écrit par `python src/controle.py` le {datetime.date.today():%d/%m/%Y}. Ne pas modifier à la main.", "",
         f"{len(fests)} fiches. Erreurs : {nb['erreur']}. Alertes : {nb['alerte']}. À suivre : {nb['info']}.", ""]
    if not liens:
        L += ["Liens externes non testés : lancer avec `--liens`.", ""]
    for g, titre in (("erreur", "Erreurs à corriger"), ("alerte", "À vérifier"), ("info", "À suivre")):
        par = collections.defaultdict(list)
        for x, s, m in res:
            if x == g:
                par[s].append(m)
        L += [f"## {titre}", ""] + ([f"- **{noms[s]}** (`{s}`) : {' ; '.join(ms)}" for s, ms in par.items()] or ["Rien."]) + [""]
    (ICI.parent / "docs" / "CONTROLE_DONNEES.md").write_text("\n".join(L), encoding="utf-8", newline="\n")
    print(f"{len(fests)} fiches : {nb['erreur']} erreur(s), {nb['alerte']} alerte(s), {nb['info']} à suivre. Détail : docs/CONTROLE_DONNEES.md")
    for g, s, m in res:
        if g == "erreur":
            print("  ERREUR", s, ":", m)
    sys.exit(1 if nb["erreur"] else 0)


if __name__ == "__main__":
    main()
