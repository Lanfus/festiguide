# Rapport de tests, 15/12/2026

Fait sur la branche `refonte/plateforme`, sur l'ordinateur. Rien n'a été testé en ligne ni sur un vrai téléphone.

| Contrôle | Résultat |
|---|---|
| Tests automatiques (`src/tests.py`) | 17 sur 17 |
| SEO (`src/verif_seo.py`) | 258 adresses, aucune erreur. Aucune adresse disparue, 10 nouvelles |
| Liens internes, balises, JSON-LD | Aucun défaut sur 264 pages |
| Liens externes | 6 liens morts sur les fiches : 5 corrigés ou retirés. Reste le site de Positive Education, expiré et signalé sur sa fiche |
| Largeurs 320, 375, 768, 1200 px | Aucun défilement horizontal sur 10 pages types |
| Contraste, deux thèmes | Aucun texte sous 4,5:1 (3:1 pour les grands) sur 9 pages types |
| Filtres | Électro + France + juillet + 150 € + camping : 9 résultats. Remise à zéro, tris, dates, adresse partageable, page vide : bons |
| Carte | Regroupements, zoom, filtre par département, clavier : bons |
| Artistes | Recherche, éditions passées à part, aucun résultat : bons |
| Comparateur | Ajout, retrait, limite de quatre, nom inconnu : bons |
| Ma liste | Dates en commun, lien de partage ajouté seulement sur accord : bons |
| Position | Accordée (simulée à Lyon) et refusée : bons |
| Administration | Accès sans clé refusé, faux hôte refusé, données fausses refusées, sauvegarde, archive, CSV : bons |

## Lighthouse, mobile, avec la compression de GitHub Pages simulée

| Page | Vitesse | Accessibilité | Bonnes pratiques | SEO |
|---|---|---|---|---|
| Accueil | 100 | 100 | 100 | 100 |
| Explorer | 99 | 100 | 100 | 100 |
| Artistes | 100 | 100 | 100 | 100 |
| Fiche Hellfest | 100 | 100 | 100 | 100 |
| Comparer | 94 | 100 | 100 | 69, volontaire : page hors de Google |

## Défauts trouvés et corrigés

- Les filtres plantaient si un festival n'avait aucun mois.
- Le compteur de visites aurait envoyé le texte des recherches.
- Explorer se décalait à l'ouverture sur téléphone (vitesse 67, puis 99).
- Les dates à cheval sur deux mois s'affichaient « 25–23 ».

## Non testé

Vrai téléphone, Safari et Firefox, lecteur d'écran, envoi réel du formulaire d'alerte (Brevo, inchangé).
