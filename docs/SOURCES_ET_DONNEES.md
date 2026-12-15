# Sources et données

## Ordre de confiance

1. Site officiel du festival. 2. Organisateur et billetterie officielle. 3. Compte officiel. 4. Ville, région, office de tourisme. 5. Deux médias reconnus qui concordent. Un agrégateur seul ne confirme jamais une date.

## Sources ouvertes étudiées le 15/12/2026

| Source | Constat | Décision |
|---|---|---|
| DATAtourisme | API avec clé gratuite, Licence Ouverte 2.0, mise à jour chaque jour | La meilleure piste pour repérer des festivals et vérifier des lieux. Demande la création d'un compte par Florent |
| data.gouv.fr, « Liste des festivals en France » | Licence Ouverte 2.0, données de 2019 | Utile pour repérer des noms, pas pour des dates |
| OpenAgenda | API avec clé, licence des contenus non trouvée | Écartée pour l'instant |
| opendata.brussels.be | Lieux de Bruxelles, licence non vérifiée | À vérifier avant usage |
| VISITWallonia, publiq (Flandre) | Pas de jeu libre confirmé | Consultation à la main |
| Centre national de la musique | Pas de jeu de données trouvé | Aucune |

Aucune donnée n'a été importée en masse.

## Contrôles

`python src/controle.py --liens` écrit [CONTROLE_DONNEES.md](CONTROLE_DONNEES.md) : dates passées ou contradictoires, doublons, sources manquantes, artistes en double, tarifs d'une autre année, images sans source, liens morts, fiches incomplètes.

## Images

Vidéo d'accueil (grand écran) : [Tom Fisk, Pexels](https://www.pexels.com/video/aerial-shot-of-an-outdoor-stage-performance-2361938/), licence Pexels lue le 15/12/2026 (usage sur un site et modification autorisés, crédit non obligatoire). Extrait de 12 s, recadré, sans son. Lieu non indiqué.

Photo d'accueil (téléphone et tablette) : « Festival Musilac - Scènes principales au soleil couchant », Hoolen, [CC BY 4.0, Wikimedia Commons](https://commons.wikimedia.org/wiki/File:Festival_Musilac_-_Sc%C3%A8nes_principales_au_soleil_couchant.jpg), recadrée et réduite. Licence vérifiée le 15/12/2026.

122 fiches ont une affiche, avec sa source dans `src/affiches.json`. Elles appartiennent aux festivals : c'est un usage d'identification, pas une licence. Le retrait est proposé sur la page À propos.
