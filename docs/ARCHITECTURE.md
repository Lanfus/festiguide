# Architecture

Site statique, sans serveur ni base en ligne. Choix gardé : il est gratuit, rapide (Lighthouse 99 à 100), sans compte à protéger, et les adresses déjà dans Google ne bougent pas.

```
src/festivals.json  ──► modele.py ──► build.py ──► pages .html, sitemap, agendas .ics
(source de vérité)         │              └─► plateforme.py ──► Explorer, Artistes, Comparer, Ma liste, guide, à propos
                           ├─► controle.py ──► docs/CONTROLE_DONNEES.md
                           └─► admin.py (sur cet ordinateur seulement)
```

| Fichier | Rôle |
|---|---|
| `src/build.py` | Gabarits communs, accueil, fiches, pages de listes, pages légales. CSS et JS d'origine |
| `src/modele.py` | Sépare festival, édition, artiste, passage, tarif, source. Calcule les statuts |
| `src/plateforme.py` | Pages outils et nouvelles pages de listes (camping, proches d'une ville) |
| `src/plateforme.css`, `src/commun.js` | Ajoutés à `style.css` et `script.js` au moment de la génération |
| `src/explorer.js` | Filtres, carte, artistes, comparateur, Ma liste |
| `src/controle.py` | Contrôle des données, et des liens avec `--liens` |
| `src/admin.py`, `admin.html`, `admin.js` | Administration locale |
| `src/tests.py`, `src/verif_seo.py` | Tests automatiques |

## Choix à connaître

- **Recherche dans le navigateur.** `index-festivals.js` contient l'index de tous les festivals et artistes. Il n'est chargé que sur les pages outils, ou au premier clic dans la recherche de l'accueil. C'est un script et non un JSON pour que le site s'ouvre encore en double-cliquant.
- **Le catalogue marche sans JavaScript** : toutes les cartes sont dans `explorer.html`.
- **Les filtres sont dans l'adresse** (`?style=Électro&pays=FR&mois=juillet&budget=150&camping=1`), donc partageables.
- **La carte est un SVG maison** : aucun service tiers, aucun cookie. Les points sont au centre de la commune, et la page À propos le dit.
- **Vie privée** : position et liste restent dans l'appareil. `goatcounter.js` a été modifié pour ne jamais envoyer une recherche ni une liste partagée.

## Passer un jour à une vraie base

À envisager si plusieurs personnes modifient les données, ou pour des comptes et des alertes personnalisées. `modele.construire()` produit déjà les tables décrites dans [DATABASE_SCHEMA.md](DATABASE_SCHEMA.md). Cela demande un hébergement et un accord de Florent.
