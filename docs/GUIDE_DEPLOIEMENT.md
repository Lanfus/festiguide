# Déploiement

`main` est la production : GitHub Pages publie tout ce qui y arrive.

## Avant

```powershell
python src/build.py src/festivals.json .
python src/verif_seo.py
python src/tests.py
python src/controle.py
```

Les trois premières doivent finir sans erreur. Vérifier ensuite que `CNAME` et `robots.txt` n'ont pas changé et que la branche n'a pas de conflit avec `main`.

## Mettre en ligne

Ouvrir la pull request de `refonte/plateforme`, la relire, la fusionner. Le site change en une à deux minutes. Après : ouvrir l'accueil, Explorer, une fiche, sur téléphone aussi.

## Revenir en arrière

Sur la pull request fusionnée, bouton **Revert**, puis fusionner la pull request créée. L'état d'avant est aussi gardé sous l'étiquette `avant-refonte-2026-12-15`.

## Adresses

Aucune adresse n'a disparu : pas de redirection à prévoir. GitHub Pages ne sait pas faire de vraie redirection 301. Pour une fiche retirée un jour, laisser une page avec `<meta http-equiv="refresh">` et un lien canonique vers la nouvelle.

## Après la mise en ligne

Dans Search Console, demander l'indexation d'`explorer.html`, `artistes.html`, `guide-festival.html` et `festivals-avec-camping.html`.
