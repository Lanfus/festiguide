# Administration

Elle tourne sur ton ordinateur, jamais en ligne.

```powershell
python src/admin.py
```

La page s'ouvre dans le navigateur. Pour l'arrêter : Ctrl+C dans le terminal. Pour regarder sans pouvoir modifier : `python src/admin.py --lecture`.

| Besoin | Où |
|---|---|
| Modifier une fiche | La choisir à gauche, changer les champs, écrire la source dans « Motif », Enregistrer |
| Trouver les fiches à revoir | Menu « Avec une erreur », « À vérifier », « Dates à confirmer » |
| Ajouter un festival | Nouvelle fiche. Les mêmes règles que `check.py` s'appliquent, une source est obligatoire |
| Retirer un festival | Écrire un motif, puis Archiver. « Archives » permet de le restaurer |
| Modifier en tableau | Exporter CSV, modifier, Importer CSV. Les changements sont montrés avant d'être appliqués. Une case vide n'efface rien |
| Voir qui a changé quoi | Historique |
| Voir le résultat | Régénérer le site : lance la génération, le contrôle SEO et les tests |

Affiches, équipements sur place et numéros de département restent dans leurs fichiers : `affiches.json`, `sur_place.json`, `departements.json`.

## Sécurité

- Le programme n'écoute que sur `127.0.0.1`, avec une clé tirée au hasard à chaque lancement.
- Chaque enregistrement garde une copie complète dans `.sauvegardes/` (hors de GitHub). Pour revenir en arrière, copier le fichier voulu sur `src/festivals.json`.
- Il y a deux niveaux : modification et lecture. De vrais comptes par personne demanderaient une administration en ligne, donc un serveur.
