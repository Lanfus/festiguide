# Design

Interface sombre par défaut, thème clair au choix (bouton en haut, mémorisé).

## Couleurs (`:root` et `html[data-theme=dark]` dans `build.py`)

| Variable | Usage |
|---|---|
| `--bg`, `--panneau`, `--card`, `--bulle` | Page, blocs, champs, suggestions |
| `--ink`, `--ink2`, `--muted` | Texte principal, secondaire, discret |
| `--accent`, `--hero`, `--terre` | Pétrole : liens, bandeau, carte |
| `--pop` (fond foncé), `--pop-d` (fond clair) | Rouge : prix et points de carte seulement |
| `--f-btn`, `--f-actif`, `--f-prix`… | Fonds colorés sous du texte blanc |

Toute nouvelle couleur se déclare dans les deux thèmes. Contraste mesuré : 4,5:1 au moins.

## Typographie et formes

- Big Shoulders pour les H1, prix, mois, styles et artistes. Police système pour tout le reste.
- Rayon `--r` (16 px) pour les blocs, 12 à 14 px pour les champs. Cibles tactiles d'au moins 44 px.
- Icônes : une seule série au trait, via `ic()`. Pas d'emoji.

## Composants

`carte_fest()` (carte d'un festival), `.sec-t` (titre de rubrique et lien), `.x-q` (champ de recherche), `.sg` (suggestions), `.x-puce` (filtre actif), `.x-vues` (liste ou carte), `.ar` (artiste), `.statuts` (statut et explication), `.duo` (entrées vers les outils).

## États

- **Vide** : `.x-vide`, une phrase sur ce qui manque et un bouton pour en sortir.
- **Erreur** : message à côté de l'action (position refusée, festival inconnu, quatre au maximum).
- **Chargement** : pas d'écran d'attente, les pages sont déjà complètes. Seule la localisation affiche « Localisation en cours… ».

## À ne pas remettre

Dégradé, halo, badge inutile, emoji, personnage, photo sans licence claire, carte noire, deuxième barre de recherche sur l'accueil.
