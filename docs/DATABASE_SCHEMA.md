# Schéma des données

`src/festivals.json` reste le fichier modifié. `modele.construire()` en tire ces tables, sans rien écrire : la séparation est donc réversible.

| Table | Clé | Contenu | Lignes au 15/12/2026 |
|---|---|---|---|
| festivals | slug | Identité permanente : nom, genres, type, site officiel | 172 |
| editions | slug + année | Dates, statut (`confirmee`, `a_confirmer`, `expiree`), note | 212 |
| venues | slug | Lieu, ville, région, pays, position (centre de la commune) | 172 |
| artists | nom normalisé | Nom affiché | 1 335 |
| performances | artiste + édition | Jour s'il est publié, scène, statut (`annoncee`, `passee`) | 1 894 |
| ticket_offers | édition + libellé | Type de billet, prix écrit par la source, statut | 766 |
| practical_info | slug + rubrique | Accès, camping, parking, accessibilité… | 660 |
| sources | slug + adresse | Titre, type (officiel, billetterie, média…) | 953 |
| images | slug | Fichier, source, édition | 124 |

L'historique (`data_history`) est `src/historique.jsonl`, écrit par l'administration : date, action, motif, valeur avant et après. Git garde le reste.

## Règles

- Une programmation n'est `annoncee` que si son année est celle de l'édition datée. Sinon elle est `passee`, et n'apparaît jamais dans les résultats de recherche par défaut.
- Un prix garde l'année de son édition. Rien n'est converti ni arrondi.
- Une information absente vaut « non relevé », jamais « non ».
- La liste des champs saisis est dans `CLAUDE.md`, section « Contrat de données ».
