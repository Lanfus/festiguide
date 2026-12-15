# Audit initial de FestiGuide

Fait le 15 décembre 2026 sur le site en ligne (`main`, commit `87490a8`). Point de sauvegarde : tag Git `avant-refonte-2026-12-15`.

## 1. État réel du site

| Sujet | Constat |
|---|---|
| Type | Site statique, généré par `src/build.py` (Python, sans dépendance) à partir de `src/festivals.json` |
| Hébergement | GitHub Pages, domaine `lefestiguide.fr`, HTTPS |
| Front | HTML, CSS et JavaScript écrits à la main, aucun framework |
| Contenu | 172 fiches (162 festivals, 10 concerts) : 130 en France, 42 en Belgique |
| Pages | 254 HTML : accueil, fiches, 72 listes (mois, style, lieu, budget), guide sécurité, ma liste, pages légales |
| Services tiers | GoatCounter (mesure sans cookie), Brevo (alerte e-mail), Google Maps (après un clic) |

Mesures Lighthouse 13 sur le site en ligne :

| Page | Performance | Accessibilité | Bonnes pratiques | SEO | LCP mobile | Poids mobile |
|---|---|---|---|---|---|---|
| Accueil | 99 | 99 | 100 | 92 | 1,8 s | 761 Ko |
| Fiche Hellfest | 100 | 100 | 100 | 100 | 1,2 s | 191 Ko |

La base technique est rapide et propre. Il n'y a aucune raison de la remplacer par un framework.

### Organisation

- `src/build.py` (3 097 lignes) : gabarits, CSS, JavaScript et textes légaux dans un seul fichier.
- `src/festivals.json` (730 Ko) : données. `sur_place.json`, `departements.json`, `affiches.json`, `frontieres.json` : compléments.
- `src/check.py`, `src/verif_seo.py` : contrôles.

## 2. Fonctionnalités présentes

| Fonction | État |
|---|---|
| Recherche texte (nom, ville, région, style), mois, région | Fonctionne, mais ignore les artistes |
| Filtres mois, type, style | Fonctionnent. Pas de filtre prix, date, camping ni distance |
| Près de chez moi | Fonctionne, calcul dans le navigateur, rien n'est envoyé |
| Carte d'accueil | Fonctionne à la souris et au doigt. Pas de zoom, pas de filtre, pas de clavier |
| Ma liste | Fonctionne (navigateur seulement). Pas d'export, pas de comparaison |
| Agenda `.ics`, partage, compte à rebours, budget | Fonctionnent |
| Alerte e-mail Brevo | Formulaire conforme (consentement, double confirmation). Envoi réel non retesté |
| Mode clair / sombre | Fonctionne |
| Recherche d'artiste, comparateur, catalogue filtrable, filtres dans l'adresse | Absents |

## 3. Problèmes identifiés

### Données
1. **Éditions mélangées** : chaque fiche réunit le festival permanent et une édition. Les programmations portent sur 2027 pour 99 fiches, 2026 pour 37, 2025 pour 2 et 2024 pour 1, alors que les dates affichées sont celles de 2027.
2. **Jour et scène des artistes** stockés en texte (« Orelsan (dimanche 29 août) ») : impossible de chercher par date.
3. **Prix en texte libre** : 766 lignes de tarif sans statut exploitable (disponible, épuisé) ni type (jour, pass, camping).
4. 38 fiches sans prix chiffré, 33 sans programmation, 32 sans dates confirmées, 2 sans coordonnées.
5. **20 liens morts** (19 erreurs 404 et 1 erreur 410) sur 1 158, dont le site officiel de Positive Education. 49 autres refusent les robots : à ouvrir à la main.
6. 13 fiches citent encore l'agrégateur Music Festival Wizard.
7. Les sources n'ont ni date de consultation ni champ concerné. Les affiches n'ont pas de champ licence ni auteur.

Aucun doublon trouvé (même lieu et mêmes dates), aucune date confirmée déjà passée.

### Code
1. `date_block()` : quand un festival change de mois, les jours s'affichent sans leur mois (« 25–23 » pour Auvers-sur-Oise).
2. Le bouton « Ajouter à ma liste » des fiches a un nom vide pour les lecteurs d'écran.
3. `ma-liste.html` n'est générée que si l'alerte e-mail est activée, alors que toutes les pages la lient.
4. `check.py` : la date plancher est écrite en dur (13/11/2026), donc une date passée peut être acceptée.
5. Deux fichiers agenda restent publiés pour des dates qui ne sont plus confirmées (Calvi on the Rocks, Trans Musicales).
6. `la-magnifique-society.html` est en ligne sans être dans les données : la page n'est plus mise à jour.
7. Code mort : décors `fond-hero.svg`, `motif.svg`, `trame.svg`, fichiers `.pyc` versionnés, 6 fichiers `nouveaux*.json` d'import.

### UX et accessibilité
1. L'accueil fait deux métiers : présenter le site et lister 172 fiches.
2. La carte n'est pas utilisable au clavier.
3. L'accueil passe du H1 aux H3 sans H2.
4. Aucune réponse à « où joue tel artiste ? », la question la plus naturelle pour un festival.

### SEO
1. Lighthouse retire des points à `/index.html` car le lien canonique pointe vers `/`. Voulu et sans effet : les liens internes pointent vers `index.html`, la page canonique est la bonne.
2. Aucune page pour « festival avec camping » ni « festival près de Paris ».

### Sécurité
- Aucun secret dans le code public. Le contenu est échappé partout, les liens externes ont `rel="noopener"`.
- À renforcer : `</` non échappé dans les données structurées, adresses des sources non contrôlées à la génération.

## 4. À préserver

Toutes les adresses existantes, les deux balises Google, `CNAME`, `robots.txt`, les liens canoniques, les données structurées, les textes sourcés, la carte, la recherche unique de l'accueil, les favoris déjà enregistrés (clé `festiguide-liste`), le calculateur, les agendas, le choix clair / sombre, l'absence de cookie.

## 5. Améliorations prioritaires

1. Séparer festival, édition, artiste, passage et tarif.
2. Une page **Explorer** avec filtres cumulables, adresse partageable, liste et carte synchronisées.
3. Une page **Artistes** qui distingue annoncé et édition passée.
4. Un **comparateur** et une liste exportable.
5. Un contrôle automatique des données et un outil d'administration privé.
6. Un accueil recentré sur la découverte.

## 6. Architecture recommandée

Garder le générateur statique et le découper. Détail dans [ARCHITECTURE.md](ARCHITECTURE.md). Pas de base de données en ligne : le site n'a ni compte ni écriture côté visiteur, et une base ajouterait un coût et une surface d'attaque.

## 7. Plan

| Phase | Contenu |
|---|---|
| 2 | Architecture, modèle de données, tests |
| 3 | Design system |
| 4 | Explorer, carte, artistes, comparateur, ma liste, accueil, fiches, guide |
| 5 | Contrôle des données, outil d'administration |
| 6 | Tests de toutes les fonctions |
| 7 | Documentation, proposition de mise en ligne |

## 8. Risques

| Risque | Parade |
|---|---|
| Perte de positions Google | Aucune adresse supprimée, titres et descriptions des fiches inchangés, plan du site comparé avant / après |
| Présenter une ancienne programmation comme actuelle | Statut calculé à partir de l'édition, testé automatiquement |
| Accueil avec moins de liens vers les fiches | Explorer liste les 172 fiches en HTML, sans JavaScript |
| GitHub Pages ne sait pas faire de redirection 301 | Ne pas renommer de page |
| Données migrées de façon irréversible | Le modèle est calculé à partir de `festivals.json`, qui ne change pas de format |
